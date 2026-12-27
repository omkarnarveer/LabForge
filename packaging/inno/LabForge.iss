; LabForge v1.0 Inno Setup 6 Script
#define AppName "LabForge"
#define AppVersion "1.0.0"

[Setup]
AppId={{8F4C7F1A-6B0D-4A21-A42D-4948D001C100}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
OutputBaseFilename=LabForge-Setup-v1.0-win-x64
SetupIconFile=..\..\assets\labforge.ico
Compression=lzma2/ultra64
SolidCompression=yes
PrivilegesRequiredOverridesAllowed=dialog

[Files]
Source: "..\..\dist\LabForge-Portable-v1.0-win-x64.exe"; DestDir: "{app}"; DestName: "LabForge.exe"; Flags: ignoreversion
Source: "..\..\dist\LabForge-Tray.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\assets\labforge.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\LabForge.exe"; Parameters: "--system"; IconFilename: "{app}\labforge.ico"
Name: "{group}\{#AppName} System Tray"; Filename: "{app}\LabForge-Tray.exe"; IconFilename: "{app}\labforge.ico"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\LabForge.exe"; Parameters: "--system"; IconFilename: "{app}\labforge.ico"

[Run]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\labforge-firewall.ps1"""; Flags: runhidden; StatusMsg: "Adding scoped Windows Firewall rules..."
Filename: "{app}\LabForge.exe"; Parameters: "--system"; Description: "Launch {#AppName}"; Flags: nowait postinstall skipifsilent
