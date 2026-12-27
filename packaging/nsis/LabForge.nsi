; LabForge v1.0 NSIS Installer Script (supports /S silent install & upgrade)
Name "LabForge"
OutFile "..\..\dist\LabForge-NSIS-v1.0-win-x64.exe"
InstallDir "$PROGRAMFILES64\LabForge"
RequestExecutionLevel admin
Icon "..\..\assets\labforge.ico"

Section "LabForge Core"
  SetOutPath "$INSTDIR"
  File "/oname=LabForge.exe" "..\..\dist\LabForge-Portable-v1.0-win-x64.exe"
  File "..\..\dist\LabForge-Tray.exe"
  File "..\..\assets\labforge.ico"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateDirectory "$SMPROGRAMS\LabForge"
  CreateShortCut "$SMPROGRAMS\LabForge\LabForge.lnk" "$INSTDIR\LabForge.exe" "--system" "$INSTDIR\labforge.ico"
  CreateShortCut "$DESKTOP\LabForge.lnk" "$INSTDIR\LabForge.exe" "--system" "$INSTDIR\labforge.ico"
SectionEnd

Section "Uninstall"
  Delete "$INSTDIR\LabForge.exe"
  Delete "$INSTDIR\LabForge-Tray.exe"
  Delete "$INSTDIR\labforge.ico"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir /r "$SMPROGRAMS\LabForge"
  Delete "$DESKTOP\LabForge.lnk"
SectionEnd
