#![cfg_attr(windows, windows_subsystem = "windows")]

use std::io::{BufRead, BufReader, Error, Read, Result};
use std::process::{Child, ChildStdin, Command, Stdio};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Mutex, OnceLock};
use std::time::{Duration, Instant};

use tauri::webview::{Color, NewWindowResponse};
use tauri::{AppHandle, Manager, RunEvent, Url, WebviewUrl, WebviewWindow, WebviewWindowBuilder};
use tauri_plugin_dialog::{DialogExt, MessageDialogButtons, MessageDialogKind};
use tauri_plugin_global_shortcut::{GlobalShortcutExt, ShortcutState};
use tauri_plugin_opener::OpenerExt;

#[derive(Default)]
struct Matuta {
    home: Mutex<Option<Url>>,
    server: Mutex<Option<(Child, ChildStdin)>>,
    leaving: AtomicBool,
}

fn window(app: &AppHandle) -> Option<WebviewWindow> {
    app.get_webview_window("main")
}

fn show(app: &AppHandle) {
    if let Some(window) = window(app) {
        let _ = window.unminimize();
        let _ = window.show();
        let _ = window.set_focus();
        let _ = window.eval("window.arrive?.()");
    }
}

fn is_ours(app: &AppHandle, address: &Url) -> bool {
    let home = app.state::<Matuta>().home.lock().unwrap().clone();
    address.as_str() == "about:blank" || home.is_some_and(|home| home.origin() == address.origin())
}

fn open_outside(app: &AppHandle, address: &Url) {
    if matches!(address.scheme(), "http" | "https") {
        let _ = app.opener().open_url(address.as_str(), None::<&str>);
    }
}

fn start(app: &AppHandle) -> Result<()> {
    let folder = app.path().resource_dir().map_err(Error::other)?;
    let program = folder.join("server").join(format!("matuta-server{}", std::env::consts::EXE_SUFFIX));
    let mut command = Command::new(program);
    command.stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null());
    #[cfg(windows)]
    std::os::windows::process::CommandExt::creation_flags(&mut command, 0x0800_0000);
    let mut child = command.spawn()?;
    let mut output = BufReader::new(child.stdout.take().ok_or_else(|| Error::other("stdout"))?);
    let input = child.stdin.take().ok_or_else(|| Error::other("stdin"))?;
    let state = app.state::<Matuta>();
    *state.server.lock().unwrap() = Some((child, input));
    let mut line = String::new();
    output.read_line(&mut line)?;
    let hello: serde_json::Value = serde_json::from_str(&line)?;
    let home = hello["url"].as_str().and_then(|url| Url::parse(url).ok()).ok_or_else(|| Error::other("url"))?;
    *state.home.lock().unwrap() = Some(home.clone());
    if let Some(window) = window(app) {
        window.navigate(home).map_err(Error::other)?;
    }
    output.read_to_end(&mut Vec::new())?;
    Ok(())
}

fn finish(app: &AppHandle, patience: Duration) {
    let Some((mut child, input)) = app.state::<Matuta>().server.lock().unwrap().take() else { return };
    drop(input);
    let limit = Instant::now() + patience;
    while matches!(child.try_wait(), Ok(None)) && Instant::now() < limit {
        std::thread::sleep(Duration::from_millis(50));
    }
    let _ = child.kill();
    let _ = child.wait();
}

fn keep_running(app: AppHandle) {
    loop {
        let _ = start(&app);
        if app.state::<Matuta>().leaving.load(Ordering::SeqCst) {
            return;
        }
        finish(&app, Duration::from_secs(2));
        let again = app
            .dialog()
            .message("Abra de novo. Se não resolver, instale o Matuta outra vez.")
            .title("O Matuta parou")
            .kind(MessageDialogKind::Warning)
            .buttons(MessageDialogButtons::OkCancelCustom("Abrir de novo".into(), "Sair".into()))
            .blocking_show();
        if !again {
            return app.exit(0);
        }
    }
}

#[cfg(target_os = "linux")]
fn choose_folders(window: &WebviewWindow) -> tauri::Result<()> {
    use gtk::prelude::*;
    use webkit2gtk::{FileChooserRequestExt, WebViewExt};

    window.with_webview(|webview| {
        webview.inner().connect_run_file_chooser(|view, request| {
            if !request.mime_types().iter().any(|kind| kind == "inode/directory") {
                return false;
            }
            let parent = view.toplevel().and_then(|top| top.downcast::<gtk::Window>().ok());
            let chooser = gtk::FileChooserNative::new(
                Some("Escolha a pasta que o Matuta pode ler"),
                parent.as_ref(),
                gtk::FileChooserAction::SelectFolder,
                Some("Escolher"),
                Some("Cancelar"),
            );
            chooser.set_current_folder(gtk::glib::home_dir());
            match (chooser.run(), chooser.filename()) {
                (gtk::ResponseType::Accept, Some(folder)) => request.select_files(&[&*folder.to_string_lossy()]),
                _ => request.cancel(),
            }
            true
        });
    })
}

fn build(app: &mut tauri::App) -> std::result::Result<(), Box<dyn std::error::Error>> {
    let (inside, outside) = (app.handle().clone(), app.handle().clone());
    let page = WebviewWindowBuilder::new(app, "main", WebviewUrl::External("about:blank".parse()?))
        .title("Matuta")
        .inner_size(1080.0, 760.0)
        .min_inner_size(436.0, 600.0)
        .prevent_overflow()
        .center()
        .background_color(Color(0x17, 0x13, 0x47, 0xff))
        .on_navigation(move |address| {
            let ours = is_ours(&inside, address);
            if !ours {
                open_outside(&inside, address);
            }
            ours
        })
        .on_new_window(move |address, _| {
            open_outside(&outside, &address);
            NewWindowResponse::Deny
        })
        .build()?;
    #[cfg(target_os = "linux")]
    choose_folders(&page)?;
    #[cfg(not(target_os = "linux"))]
    drop(page);
    let _ = app.global_shortcut().on_shortcut("Control+Alt+M", |app, _, event| {
        if event.state != ShortcutState::Pressed {
            return;
        }
        match window(app) {
            Some(window) if window.is_focused().unwrap_or(false) => drop(window.minimize()),
            _ => show(app),
        }
    });
    let app = app.handle().clone();
    std::thread::spawn(move || keep_running(app));
    Ok(())
}

fn main() {
    static ENDED: OnceLock<()> = OnceLock::new();
    tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _, _| show(app)))
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_opener::init())
        .plugin(tauri_plugin_global_shortcut::Builder::new().build())
        .manage(Matuta::default())
        .setup(build)
        .build(tauri::generate_context!())
        .expect("the window could not be opened")
        .run(|app, event| {
            if let RunEvent::ExitRequested { .. } | RunEvent::Exit = event {
                app.state::<Matuta>().leaving.store(true, Ordering::SeqCst);
                ENDED.get_or_init(|| finish(app, Duration::from_secs(12)));
            }
        });
}
