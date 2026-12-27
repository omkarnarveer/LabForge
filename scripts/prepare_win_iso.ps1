# Mounts an 8.6 GB Windows 10/11 ISO and extracts WinPE/install.wim for parallel PXE HTTP/wimboot deployment
param(
  [Parameter(Mandatory=$true)][string]$IsoPath,
  [string]$DataDir = "$PSScriptRoot\..\dist\data"
)
$ErrorActionPreference = 'Stop'

if (-not (Test-Path $IsoPath)) { throw "ISO not found: $IsoPath" }
$WinPeDir = Join-Path $DataDir "boot\winpe"
New-Item -ItemType Directory -Force $WinPeDir | Out-Null

Write-Host "Mounting Windows ISO: $IsoPath" -ForegroundColor Cyan
$Img = Mount-DiskImage -ImagePath $IsoPath -PassThru
try {
  $Vol = ($Img | Get-Volume).DriveLetter + ":"
  Write-Host "Mounted at $Vol" -ForegroundColor Green

  $Targets = @(
    @{ Src = "$Vol\bootmgr.efi"; Dst = "$WinPeDir\bootmgr.efi" },
    @{ Src = "$Vol\boot\bcd"; Dst = "$WinPeDir\bcd" },
    @{ Src = "$Vol\boot\boot.sdi"; Dst = "$WinPeDir\boot.sdi" },
    @{ Src = "$Vol\sources\boot.wim"; Dst = "$WinPeDir\boot.wim" }
  )
  foreach ($t in $Targets) {
    if (Test-Path $t.Src) {
      Write-Host "  Copying $($t.Src) -> $($t.Dst)"
      Copy-Item $t.Src $t.Dst -Force
    }
  }

  # Also copy install.wim / install.esd to data\images for parallel HTTP Range / Multicast serving
  $ImagesDir = Join-Path $DataDir "images"
  New-Item -ItemType Directory -Force $ImagesDir | Out-Null
  foreach ($nm in @("install.wim","install.esd")) {
    $src = "$Vol\sources\$nm"
    if (Test-Path $src) {
      Write-Host "  Copying $src -> $ImagesDir\$nm (this takes 1-2 min for 8.6 GB ISO)..." -ForegroundColor Yellow
      Copy-Item $src "$ImagesDir\$nm" -Force
    }
  }

  Write-Host "`nDone! Ready for parallel iPXE wimboot + HTTP Range install." -ForegroundColor Green
} finally {
  Dismount-DiskImage -ImagePath $IsoPath | Out-Null
}
