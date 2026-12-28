Unicode true
!include LogicLib.nsh
!include FileFunc.nsh
Name "VailerFootball"
OutFile "${OUT}"
Icon "${ICON}"
UninstallIcon "${ICON}"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\Programs\VailerFootball"
!ifdef FAST
SetCompressor zlib
!else
SetCompressor /SOLID lzma
SetCompressorDictSize 64
!endif
ManifestDPIAware true
AutoCloseWindow true
ShowInstDetails nevershow
ShowUninstDetails nevershow
BrandingText "VailerFootball ${VERSION}"
LoadLanguageFile "${NSISDIR}\Contrib\Language files\Hebrew.nlf"
VIProductVersion "${VERSION}.0"
VIAddVersionKey /LANG=1037 "ProductName" "VailerFootball"
VIAddVersionKey /LANG=1037 "FileDescription" "VailerFootball Setup"
VIAddVersionKey /LANG=1037 "FileVersion" "${VERSION}"
VIAddVersionKey /LANG=1037 "LegalCopyright" ""
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles
!define UN "Software\Microsoft\Windows\CurrentVersion\Uninstall\VailerFootball"

; המשחק פתוח? לא סוגרים אותו בכוח, כדי לא לאבד ליגה. מחכים שהוא ייסגר
!macro WaitClosed
  StrCpy $1 0
  ${Do}
    ${IfNot} ${FileExists} "$INSTDIR\VailerFootball.exe"
      ${ExitDo}
    ${EndIf}
    ClearErrors
    FileOpen $0 "$INSTDIR\VailerFootball.exe" a
    ${IfNot} ${Errors}
      FileClose $0
      ${ExitDo}
    ${EndIf}
    IntOp $1 $1 + 1
    ${If} $1 > 40
      ${If} ${Silent}
        SetErrorLevel 2
        Quit
      ${EndIf}
      MessageBox MB_OKCANCEL|MB_ICONINFORMATION "המשחק עדיין פתוח. סוגרים אותו ולוחצים על אישור." IDOK +2
      Quit
      StrCpy $1 30
    ${EndIf}
    Sleep 500
  ${Loop}
!macroend

Section
  !insertmacro WaitClosed
  RMDir /r "$INSTDIR\resources\app"
  SetOutPath "$INSTDIR"
  File /r "${SRC}\*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortCut "$DESKTOP\VailerFootball.lnk" "$INSTDIR\VailerFootball.exe"
  CreateShortCut "$SMPROGRAMS\VailerFootball.lnk" "$INSTDIR\VailerFootball.exe"
  WriteRegStr HKCU "${UN}" "DisplayName" "VailerFootball"
  WriteRegStr HKCU "${UN}" "DisplayIcon" "$INSTDIR\VailerFootball.exe"
  WriteRegStr HKCU "${UN}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${UN}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegDWORD HKCU "${UN}" "NoModify" 1
  WriteRegDWORD HKCU "${UN}" "NoRepair" 1
SectionEnd

Function .onInstSuccess
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "/RUN" $1
  ${IfNot} ${Errors}
  ${OrIfNot} ${Silent}
    Exec '"$INSTDIR\VailerFootball.exe"'
  ${EndIf}
FunctionEnd

; הליגות יושבות ב־%APPDATA%\vailerfootball ולא נמחקות בהסרה
Section Uninstall
  !insertmacro WaitClosed
  SetOutPath "$TEMP"
  RMDir /r "$INSTDIR"
  RMDir /r "$LOCALAPPDATA\VailerFootball"
  Delete "$DESKTOP\VailerFootball.lnk"
  Delete "$SMPROGRAMS\VailerFootball.lnk"
  DeleteRegKey HKCU "${UN}"
SectionEnd
