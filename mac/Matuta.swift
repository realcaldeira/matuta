import AppKit
import Carbon.HIToolbox
import WebKit

@MainActor final class Matuta: NSObject, NSApplicationDelegate, NSWindowDelegate, WKNavigationDelegate, WKUIDelegate {
  private let folder = URL.homeDirectory.appending(path: "Library/Application Support/MatutaGemma")
  private var window: NSWindow!
  private var web: WKWebView!
  private var status: NSStatusItem!
  private var server: Process?
  private var input: Pipe?
  private var home: URL?
  private var hotKey: EventHotKeyRef?

  func applicationDidFinishLaunching(_ notification: Notification) {
    NSApp.mainMenu = menu()
    let settings = WKWebViewConfiguration()
    settings.websiteDataStore = .nonPersistent()
    web = WKWebView(frame: .zero, configuration: settings)
    web.navigationDelegate = self
    web.uiDelegate = self
    let night = NSColor(srgbRed: 0.035, green: 0.055, blue: 0.071, alpha: 1)
    web.underPageBackgroundColor = night
    web.setValue(false, forKey: "drawsBackground")
    window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1080, height: 760), styleMask: [.titled, .closable, .miniaturizable, .resizable],
                      backing: .buffered, defer: false)
    window.title = "Matuta"
    window.backgroundColor = night
    window.contentView = web
    window.contentMinSize = NSSize(width: 420, height: 560)
    window.isReleasedWhenClosed = false
    window.delegate = self
    window.center()
    window.setFrameAutosaveName("Matuta")
    status = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
    status.button?.image = mark()
    status.button?.target = self
    status.button?.action = #selector(toggle)
    status.button?.toolTip = "Matuta (⌃⌥M)"
    NSWorkspace.shared.notificationCenter.addObserver(self, selector: #selector(appChanged), name: NSWorkspace.didActivateApplicationNotification, object: nil)
    listenToHotKey()
    startServer()
    show()
  }

  func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows: Bool) -> Bool {
    show()
    return true
  }

  func applicationWillTerminate(_ notification: Notification) {
    server?.terminationHandler = nil
    try? input?.fileHandleForWriting.close()
    let limit = Date.now.addingTimeInterval(3)
    while server?.isRunning == true, Date.now < limit { usleep(50_000) }
    if server?.isRunning == true { server?.terminate() }
  }

  @objc private func show() {
    if server?.isRunning != true { startServer() }
    NSApp.activate(ignoringOtherApps: true)
    window.makeKeyAndOrderFront(nil)
    window.makeFirstResponder(web)
    web.evaluateJavaScript("window.arrive?.()") { _, _ in }
  }

  @objc func toggle() {
    if window.isVisible, window.isKeyWindow, NSApp.isActive { NSApp.hide(nil) } else { show() }
  }

  @objc private func appChanged(_ note: Notification) {
    guard let app = note.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication, app != .current,
          app.activationPolicy == .regular, let id = app.bundleIdentifier else { return }
    web.callAsyncJavaScript("window.frontApp?.(id)", arguments: ["id": id], in: nil, in: .page) { _ in }
  }

  private func mark() -> NSImage? {
    let art = #"<svg xmlns="http://www.w3.org/2000/svg" width="20" height="18" viewBox="0 0 40 36"><path d="M0 32 9 4h7l4 13 4-13h7l9 28h-8l-5-17-5 17h-4l-5-17-5 17Z"/></svg>"#
    let image = NSImage(data: Data(art.utf8))
    image?.isTemplate = true
    image?.accessibilityDescription = "Matuta"
    return image
  }

  private func python() -> String {
    struct Tools: Decodable { let python: String? }
    let saved = (try? Data(contentsOf: folder.appending(path: "tools.json"))).flatMap { try? JSONDecoder().decode(Tools.self, from: $0) }
    let places = [saved?.python, "/opt/homebrew/bin/python3", "/usr/local/bin/python3", "/usr/bin/python3"].compactMap { $0 }
    return places.first { FileManager.default.isExecutableFile(atPath: $0) } ?? "/usr/bin/python3"
  }

  private func startServer() {
    guard server?.isRunning != true else { return }
    let process = Process(), output = Pipe(), input = Pipe()
    try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    if let bundled = Bundle.main.resourceURL?.appending(path: "server/matuta-server"), FileManager.default.isExecutableFile(atPath: bundled.path) {
      process.executableURL = bundled
    } else {
      process.executableURL = URL(filePath: python())
      process.arguments = ["-IB", folder.appending(path: "chat.py").path]
    }
    process.currentDirectoryURL = folder
    process.standardInput = input
    process.standardOutput = output
    process.standardError = FileHandle.nullDevice
    process.terminationHandler = { _ in
      Task { @MainActor [weak self] in self?.stopped() }
    }
    do { try process.run() } catch { return stopped() }
    server = process
    self.input = input
    Task.detached {
      struct Hello: Decodable { let url: URL }
      var line = Data()
      while let byte = try? output.fileHandleForReading.read(upToCount: 1), !byte.isEmpty, byte != Data([10]) { line += byte }
      guard let hello = try? JSONDecoder().decode(Hello.self, from: line) else { return }
      await MainActor.run { [weak self] in
        self?.home = hello.url
        self?.web.load(URLRequest(url: hello.url))
      }
    }
  }

  private func stopped() {
    let alert = NSAlert()
    alert.messageText = "O Matuta parou"
    alert.informativeText = "Abra de novo. Se não resolver, instale o Matuta outra vez."
    alert.addButton(withTitle: "Abrir de novo")
    alert.addButton(withTitle: "Sair")
    NSApp.activate(ignoringOtherApps: true)
    if alert.runModal() == .alertFirstButtonReturn { startServer() } else { NSApp.terminate(nil) }
  }

  private func listenToHotKey() {
    var event = EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyPressed))
    InstallEventHandler(GetApplicationEventTarget(), { _, _, _ in
      MainActor.assumeIsolated { (NSApp.delegate as? Matuta)?.toggle() }
      return noErr
    }, 1, &event, nil, nil)
    RegisterEventHotKey(UInt32(kVK_ANSI_M), UInt32(controlKey | optionKey), EventHotKeyID(signature: 0x4D545554, id: 1), GetApplicationEventTarget(), 0, &hotKey)
  }

  private func isOurs(_ url: URL) -> Bool { url.scheme == "http" && url.host() == home?.host() && url.port == home?.port }

  func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction) async -> WKNavigationActionPolicy {
    guard let url = action.request.url else { return .cancel }
    if isOurs(url), action.targetFrame != nil { return .allow }
    if action.navigationType == .linkActivated, ["http", "https"].contains(url.scheme) { NSWorkspace.shared.open(url) }
    return .cancel
  }

  func webView(_ webView: WKWebView, runOpenPanelWith parameters: WKOpenPanelParameters, initiatedByFrame frame: WKFrameInfo) async -> [URL]? {
    let panel = NSOpenPanel()
    panel.canChooseDirectories = parameters.allowsDirectories
    panel.canChooseFiles = !parameters.allowsDirectories
    panel.allowsMultipleSelection = parameters.allowsMultipleSelection && !parameters.allowsDirectories
    if parameters.allowsDirectories { panel.message = "Escolha a pasta que o Matuta pode ler" }
    panel.prompt = "Escolher"
    return await panel.beginSheetModal(for: window) == .OK ? panel.urls : nil
  }

  private func menu() -> NSMenu {
    let app = NSMenu(title: "Matuta")
    app.addItem(withTitle: "Ocultar Matuta", action: #selector(NSApplication.hide(_:)), keyEquivalent: "h")
    app.addItem(.separator())
    app.addItem(withTitle: "Sair do Matuta", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
    let edit = NSMenu(title: "Editar")
    edit.addItem(withTitle: "Desfazer", action: Selector(("undo:")), keyEquivalent: "z")
    edit.addItem(withTitle: "Refazer", action: Selector(("redo:")), keyEquivalent: "Z")
    edit.addItem(.separator())
    edit.addItem(withTitle: "Recortar", action: #selector(NSText.cut(_:)), keyEquivalent: "x")
    edit.addItem(withTitle: "Copiar", action: #selector(NSText.copy(_:)), keyEquivalent: "c")
    edit.addItem(withTitle: "Colar", action: #selector(NSText.paste(_:)), keyEquivalent: "v")
    edit.addItem(withTitle: "Selecionar tudo", action: #selector(NSText.selectAll(_:)), keyEquivalent: "a")
    let view = NSMenu(title: "Janela")
    view.addItem(withTitle: "Fechar", action: #selector(NSWindow.performClose(_:)), keyEquivalent: "w")
    view.addItem(withTitle: "Minimizar", action: #selector(NSWindow.performMiniaturize(_:)), keyEquivalent: "m")
    let bar = NSMenu()
    for menu in [app, edit, view] {
      let item = NSMenuItem()
      item.submenu = menu
      bar.addItem(item)
    }
    return bar
  }
}

@main struct Main {
  @MainActor static func main() {
    let delegate = Matuta()
    NSApplication.shared.delegate = delegate
    NSApplication.shared.setActivationPolicy(.regular)
    withExtendedLifetime(delegate) { NSApplication.shared.run() }
  }
}
