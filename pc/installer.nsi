; NearMic PC installer
!include "MUI2.nsh"
!include "FileFunc.nsh"

Name "NearMic"
OutFile "NearMic-PC-Setup-v1.1.0.exe"
InstallDir "$PROGRAMFILES64\NearMic"
RequestExecutionLevel admin

VIProductVersion "1.1.0.0"
VIAddVersionKey "ProductName" "NearMic"
VIAddVersionKey "FileVersion" "1.1.0"
VIAddVersionKey "ProductVersion" "1.1.0"
VIAddVersionKey "CompanyName" "NearMic"
VIAddVersionKey "LegalCopyright" "2026 NearMic"

!define MUI_ICON "icon.ico"
!define MUI_UNICON "icon.ico"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"

Section "NearMic" SEC_MAIN
    SetOutPath "$INSTDIR"
    File /r "dist\NearMic-PC\*.*"
    File "icon.ico"
    CreateDirectory "$SMPROGRAMS\NearMic"
    CreateShortCut "$SMPROGRAMS\NearMic\NearMic.lnk" "$INSTDIR\NearMic-PC.exe" "" "$INSTDIR\icon.ico"
    CreateShortCut "$SMPROGRAMS\NearMic\Uninstall NearMic.lnk" "$INSTDIR\uninstall.exe"
    CreateShortCut "$DESKTOP\NearMic.lnk" "$INSTDIR\NearMic-PC.exe" "" "$INSTDIR\icon.ico"
    WriteUninstaller "$INSTDIR\uninstall.exe"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NearMic" "DisplayName" "NearMic"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NearMic" "UninstallString" "$INSTDIR\uninstall.exe"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NearMic" "DisplayIcon" "$INSTDIR\icon.ico"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NearMic" "DisplayVersion" "1.1.0"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NearMic" "Publisher" "NearMic"
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NearMic" "NoModify" 1
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NearMic" "NoRepair" 1
SectionEnd

Section "Uninstall"
    Delete "$SMPROGRAMS\NearMic\NearMic.lnk"
    Delete "$SMPROGRAMS\NearMic\Uninstall NearMic.lnk"
    RMDir "$SMPROGRAMS\NearMic"
    Delete "$DESKTOP\NearMic.lnk"
    RMDir /r "$INSTDIR"
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\NearMic"
SectionEnd
