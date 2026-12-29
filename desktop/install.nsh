!macro NSIS_HOOK_PREINSTALL
  ${If} $INSTDIR == "$LOCALAPPDATA\${PRODUCTNAME}"
    StrCpy $INSTDIR "$LOCALAPPDATA\Programs\${PRODUCTNAME}"
  ${EndIf}
  ${If} ${FileExists} "$INSTDIR\Uninstall ${PRODUCTNAME}.exe"
    ExecWait '"$INSTDIR\Uninstall ${PRODUCTNAME}.exe" /S /currentuser _?=$INSTDIR'
    Delete "$INSTDIR\Uninstall ${PRODUCTNAME}.exe"
  ${EndIf}
  SetOutPath "$INSTDIR"
!macroend
