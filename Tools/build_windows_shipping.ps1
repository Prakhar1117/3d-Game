# Copyright Nova Pulse Project. All Rights Reserved.
# Packages NovaPulse into a hardened Windows (Win64) Shipping .exe build
# with IoStore + Oodle Kraken compression and enforces the <= 50 GB size limit.

param(
    [Parameter(Mandatory=$true)]
    [string]$UE5Root,

    [string]$OutputDir = "$PSScriptRoot\..\Packaged\Windows",
    [double]$BudgetGB = 50.0
)

$ErrorActionPreference = "Stop"
$ProjectPath = Resolve-Path "$PSScriptRoot\..\NovaPulse.uproject"
$RunUAT = Join-Path $UE5Root "Engine\Build\BatchFiles\RunUAT.bat"
$CryptoFile = "$PSScriptRoot\..\Config\DefaultCrypto.ini"

if (-not (Test-Path $RunUAT)) {
    throw "RunUAT.bat not found at $RunUAT. Verify -UE5Root points to your UE 5.9 install."
}

if (-not (Test-Path $CryptoFile)) {
    Write-Warning "Config\DefaultCrypto.ini not found! Run Tools\generate_crypto_keys.ps1 before public release."
}

Write-Host "==> Generating SHA-256 content integrity manifest..." -ForegroundColor Cyan
python "$PSScriptRoot\pack_and_sign_tool.py" generate-manifest "$PSScriptRoot\..\Content" --out "$PSScriptRoot\..\Content\Data\Manifests\content_manifest.sha256"

Write-Host "==> Running RunUAT BuildCookRun (Win64 Shipping, IoStore, Oodle)..." -ForegroundColor Cyan
& $RunUAT BuildCookRun `
    -project="$ProjectPath" `
    -noP4 `
    -platform=Win64 `
    -clientconfig=Shipping `
    -cook `
    -build `
    -stage `
    -pak `
    -iostore `
    -compressed `
    -prereqs `
    -archive `
    -archivedirectory="$OutputDir" `
    -utf8output

if ($LASTEXITCODE -ne 0) {
    throw "UE5 Shipping build failed with exit code $LASTEXITCODE"
}

Write-Host "==> Verifying <= $BudgetGB GB packaged budget..." -ForegroundColor Cyan
python "$PSScriptRoot\pack_and_sign_tool.py" check-budget "$OutputDir" --budget-gb $BudgetGB
if ($LASTEXITCODE -ne 0) {
    throw "Packaged build exceeded the $BudgetGB GB budget!"
}

Write-Host "==> SUCCESS: Hardened Windows Shipping build ready at $OutputDir" -ForegroundColor Green
