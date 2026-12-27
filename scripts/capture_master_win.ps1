# Captures the Master Windows PC OS partition (C:) into a deployable .wim clone using native DISM
# Run in Elevated PowerShell — for full multi-partition disk clones (Win + Linux dual-boot), boot RAM-resident Linux agent.
param(
  [string]$SourceDrive = "C:\",
  [string]$OutFile = "$PSScriptRoot\..\dist\data\images\master-os-clone.wim",
  [string]$Name = "MasterPC-Golden-Clone"
)
$ErrorActionPreference = 'Stop'

$OutDir = Split-Path -Parent $OutFile
New-Item -ItemType Directory -Force $OutDir | Out-Null

Write-Host "Capturing $SourceDrive -> $OutFile via DISM (compressed fast)..." -ForegroundColor Cyan
Write-Host "TIP: Run 'sysprep /generalize /oobe /shutdown' first if deploying across different motherboard vendors." -ForegroundColor Yellow

dism /Capture-Image /ImageFile:"$OutFile" /CaptureDir:"$SourceDrive" /Name:"$Name" /Compress:fast /Verify
if ($LASTEXITCODE -ne 0) { throw "DISM capture failed ($LASTEXITCODE). Run from WinPE/Recovery if NTFS files are locked." }

Write-Host "Done! Select '$OutFile' inside LabForge -> Images & Software -> Select ISO / Image." -ForegroundColor Green
