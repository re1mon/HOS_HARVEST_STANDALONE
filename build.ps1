param(
    [switch]$Sign,
    [string]$CertificateThumbprint,
    [string]$TimestampServer = "http://timestamp.digicert.com"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Venv = Join-Path $Root ".build-venv"
$Dist = Join-Path $Root "dist"
$Build = Join-Path $Root "build"
$Name = "HOS_HARVEST"

$Python = Join-Path $Venv "Scripts\python.exe"
if (-not (Test-Path $Python)) {
    $LocalPython = Join-Path $Root ".venv\Scripts\python.exe"
    if (Test-Path $LocalPython) {
        $Python = $LocalPython
    } else {
        $PyLauncher = Get-Command py -ErrorAction SilentlyContinue
        if (-not $PyLauncher) { throw "Python 3.10+ was not found. Install Python 3.10 or newer first." }
        foreach ($Version in @("3.13", "3.12", "3.11", "3.10")) {
            & $PyLauncher.Source -$Version -c "import sys" 2>$null
            if ($LASTEXITCODE -eq 0) {
                & $PyLauncher.Source -$Version -m venv $Venv
                $Python = Join-Path $Venv "Scripts\python.exe"
                break
            }
        }
        if (-not (Test-Path $Python)) { throw "Python 3.10+ was not found. Install Python 3.10 or newer first." }
    }
}

if ($Python -ne (Join-Path $Root ".venv\Scripts\python.exe")) {
    & $Python -m pip install --upgrade pip
    & $Python -m pip install ".[ui,build]"
} else {
    Write-Host "Using the existing project virtual environment; skipping dependency installation."
}
& $Python -m PyInstaller --noconfirm --clean --onedir --windowed --name $Name --paths (Join-Path $Root "src") `
    --add-data ((Join-Path $Root "assets\logo_linkedin.png") + ";assets") `
    --add-data ((Join-Path $Root "assets\hos_harvest.ico") + ";assets") `
    --icon (Join-Path $Root "assets\hos_harvest.ico") `
    --hidden-import cv2 --hidden-import scenedetect --hidden-import PIL --hidden-import numpy `
    (Join-Path $Root "src\hos_harvest\__main__.py")

$Exe = Join-Path $Dist "$Name\$Name.exe"
if (-not (Test-Path $Exe)) { throw "PyInstaller did not create $Exe" }

if ($Sign) {
    if (-not $CertificateThumbprint) { throw "-CertificateThumbprint is required when -Sign is used." }
    $signtool = Get-Command signtool.exe -ErrorAction SilentlyContinue
    if (-not $signtool) { throw "signtool.exe was not found. Install the Windows SDK." }
    & $signtool.Source sign /sha1 $CertificateThumbprint /fd SHA256 /tr $TimestampServer /td SHA256 $Exe
}

$Hash = (Get-FileHash -Algorithm SHA256 $Exe).Hash
$Hash | Set-Content -LiteralPath (Join-Path $Dist "$Name.sha256") -Encoding ascii
if (Test-Path (Join-Path $Root "licenses")) {
    Copy-Item -LiteralPath (Join-Path $Root "licenses") -Destination (Join-Path $Dist "$Name\licenses") -Recurse -Force
}
if (Test-Path (Join-Path $Root "THIRD_PARTY_NOTICES.md")) {
    Copy-Item -LiteralPath (Join-Path $Root "THIRD_PARTY_NOTICES.md") -Destination (Join-Path $Dist "$Name\THIRD_PARTY_NOTICES.md") -Force
}
if (Test-Path (Join-Path $Root "LICENSE")) {
    Copy-Item -LiteralPath (Join-Path $Root "LICENSE") -Destination (Join-Path $Dist "$Name\LICENSE") -Force
}
$Zip = Join-Path $Dist "HOS_HARVEST_windows_x64.zip"
if (Test-Path $Zip) { Remove-Item -LiteralPath $Zip -Force }
Compress-Archive -Path (Join-Path $Dist "$Name\*") -DestinationPath $Zip -CompressionLevel Optimal
Write-Host "Built: $Exe"
Write-Host "ZIP: $Zip"
Write-Host "SHA256: $Hash"
Write-Host "Distribution mode: onedir portable folder (zip it without modifying contents)."

