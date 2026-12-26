# Copyright Nova Pulse Project. All Rights Reserved.
# Generates a local gitignored Config\DefaultCrypto.ini with a fresh CSPRNG AES-256 key.
# For RSA-2048 pak signing, also generate & export keys inside UE5:
#   Project Settings -> Crypto -> Generate New Encryption Key & Signing Keys

$ErrorActionPreference = "Stop"
$OutPath = "$PSScriptRoot\..\Config\DefaultCrypto.ini"

if (Test-Path $OutPath) {
    Write-Warning "$OutPath already exists. Refusing to overwrite existing encryption key!"
    exit 1
}

$KeyBytes = New-Object byte[] 32
$Rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$Rng.GetBytes($KeyBytes)
$AesBase64 = [Convert]::ToBase64String($KeyBytes)

@"
; LOCAL SECRET - GITIGNORED! Back up securely offline.
[/Script/CryptoKeys.CryptoKeysSettings]
EncryptionKey=$AesBase64
bEncryptPakIniFiles=True
bEncryptPakIndex=True
bEncryptUAssetFiles=True
bEncryptAllAssetFiles=True
bEnablePakSigning=True
"@ | Set-Content -Path $OutPath -Encoding UTF8

Write-Host "Generated fresh CSPRNG AES-256 key at $OutPath (gitignored)." -ForegroundColor Green
Write-Host "Next: Open UE5 Project Settings -> Crypto -> click 'Generate New Signing Keys' for RSA-2048 pak signing." -ForegroundColor Cyan
