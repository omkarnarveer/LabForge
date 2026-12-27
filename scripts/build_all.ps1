# Production Build Script — Preserves dist\data while rebuilding Portable, Tray, Uninstaller & Setup EXEs
$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root
$Csc = "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"

Write-Host "[1/6] Generating multi-resolution LabForge icons..." -ForegroundColor Cyan
python scripts\generate_icons.py

Write-Host "[2/6] Compiling native System Tray & GUI Uninstaller helpers..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force "$Root\dist" | Out-Null
New-Item -ItemType Directory -Force "$Root\build" | Out-Null
$TrayExe = "$Root\dist\LabForge-Tray.exe"
$UninstExe = "$Root\build\Uninstall.exe"

& $Csc /nologo /optimize+ /target:winexe "/out:$TrayExe" "/win32icon:$Root\assets\labforge.ico" `
  /r:System.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll "$Root\installer\LabForgeTray.cs"
if ($LASTEXITCODE -ne 0) { throw "Tray compile failed" }

& $Csc /nologo /optimize+ /target:winexe "/out:$UninstExe" "/win32icon:$Root\assets\labforge.ico" `
  /r:System.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll "$Root\installer\LabForgeUninstaller.cs"
if ($LASTEXITCODE -ne 0) { throw "Uninstaller compile failed" }

Write-Host "[3/6] Building Portable single-file executable (PyInstaller)..." -ForegroundColor Cyan
$OldArtifacts = @('LabForge-Portable-v1.0-win-x64.exe','LabForge-Portable-v1.0-win-x64.zip','LabForge-Setup-v1.0-win-x64.exe','SHA256SUMS.txt')
foreach ($oa in $OldArtifacts) { $p = Join-Path "$Root\dist" $oa; if (Test-Path $p) { Remove-Item -Force $p } }

python -m PyInstaller --noconfirm --clean --onefile --windowed `
  --name "LabForge-Portable-v1.0-win-x64" `
  --icon "$Root\assets\labforge.ico" `
  --add-data "$Root\web;web" `
  --add-data "$Root\assets;assets" `
  --add-data "$Root\agent;agent" `
  --hidden-import "engineio.async_drivers.threading" `
  --hidden-import "simple_websocket" `
  --hidden-import "webview" `
  --hidden-import "webview.platforms.edgechromium" `
  "$Root\main.py"
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }

$PortableExe = "$Root\dist\LabForge-Portable-v1.0-win-x64.exe"
$FwScript = @'
# LabForge Windows Firewall Rules (Private/Domain)
$ErrorActionPreference = 'Stop'
New-NetFirewallRule -DisplayName 'LabForge HTTP & WebSocket' -Direction Inbound -Protocol TCP -LocalPort 8080,8443 -Action Allow -Profile Private,Domain -ErrorAction SilentlyContinue | Out-Null
New-NetFirewallRule -DisplayName 'LabForge ProxyDHCP & TFTP' -Direction Inbound -Protocol UDP -LocalPort 67,69,4011 -Action Allow -Profile Private,Domain -ErrorAction SilentlyContinue | Out-Null
New-NetFirewallRule -DisplayName 'LabForge Multicast Out' -Direction Outbound -Protocol UDP -LocalPort 9000-9050 -Action Allow -Profile Private,Domain -ErrorAction SilentlyContinue | Out-Null
New-NetFirewallRule -DisplayName 'LabForge Wake-on-LAN' -Direction Outbound -Protocol UDP -LocalPort 7,9 -Action Allow -Profile Private,Domain -ErrorAction SilentlyContinue | Out-Null
Write-Host 'LabForge firewall rules applied cleanly.' -ForegroundColor Green
'@

Write-Host "[4/6] Packaging Portable USB ZIP..." -ForegroundColor Cyan
$PortStage = "$Root\build\portable_stage"
if (Test-Path $PortStage) { Remove-Item -Recurse -Force $PortStage }
New-Item -ItemType Directory -Force $PortStage | Out-Null
Copy-Item $PortableExe "$PortStage\LabForge-Portable-v1.0-win-x64.exe"
Copy-Item $TrayExe "$PortStage\LabForge-Tray.exe"
Copy-Item "$Root\assets\labforge.ico" "$PortStage\labforge.ico"
Set-Content "$PortStage\portable.flag" "1.0.0" -Encoding ASCII
Set-Content "$PortStage\labforge-firewall.ps1" $FwScript -Encoding UTF8
Copy-Item "$Root\README.md" "$PortStage\README.md"
Compress-Archive -Path "$PortStage\*" -DestinationPath "$Root\dist\LabForge-Portable-v1.0-win-x64.zip" -Force

Write-Host "[5/6] Compiling Setup Installer EXE (GUI + Silent /S + /SYSTEM)..." -ForegroundColor Cyan
$PayloadStage = "$Root\build\setup_payload"
if (Test-Path $PayloadStage) { Remove-Item -Recurse -Force $PayloadStage }
New-Item -ItemType Directory -Force $PayloadStage | Out-Null
Copy-Item $PortableExe "$PayloadStage\LabForge.exe"
Copy-Item $TrayExe "$PayloadStage\LabForge-Tray.exe"
Copy-Item $UninstExe "$PayloadStage\Uninstall.exe"
Copy-Item "$Root\assets\labforge.ico" "$PayloadStage\labforge.ico"
Set-Content "$PayloadStage\labforge-firewall.ps1" $FwScript -Encoding UTF8
Copy-Item "$Root\README.md" "$PayloadStage\README.md"
$PayloadZip = "$Root\build\LabForge-Payload.zip"
if (Test-Path $PayloadZip) { Remove-Item -Force $PayloadZip }
Compress-Archive -Path "$PayloadStage\*" -DestinationPath $PayloadZip -Force

$SetupExe = "$Root\dist\LabForge-Setup-v1.0-win-x64.exe"
& $Csc /nologo /optimize+ /target:winexe `
  "/out:$SetupExe" `
  "/win32icon:$Root\assets\labforge.ico" `
  "/resource:$PayloadZip,LabForge-Payload.zip" `
  "/resource:$Root\assets\labforge-64.png,labforge-64.png" `
  /r:System.dll /r:System.Core.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll `
  /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /r:Microsoft.CSharp.dll `
  "$Root\installer\LabForgeSetup.cs"
if ($LASTEXITCODE -ne 0) { throw "Setup compile failed" }

Write-Host "[6/6] Computing SHA256SUMS.txt..." -ForegroundColor Cyan
$Files = Get-ChildItem "$Root\dist" -File | Where-Object { $_.Name -ne 'SHA256SUMS.txt' }
$Hashes = foreach ($f in $Files) { "$((Get-FileHash $f.FullName -Algorithm SHA256).Hash.ToLower())  $($f.Name)" }
Set-Content "$Root\dist\SHA256SUMS.txt" $Hashes -Encoding ASCII

Get-ChildItem "$Root\dist" -File | Format-Table Name, @{N='Size_MB';E={[math]::Round($_.Length/1MB,2)}} -AutoSize
