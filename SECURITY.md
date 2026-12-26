# Security Architecture & Threat Model — Nova Pulse

No client-side software running on a user-owned PC can honestly be guaranteed 100% "unhackable" against someone with physical/kernel access to their own machine. **Nova Pulse** implements **defense-in-depth** across binary hardening, asset encryption/signing, save integrity, mod sandboxing, and future online anti-cheat readiness:

## 1. Binary & Engine Hardening (Windows Shipping `.exe`)
- UE 5.9 `Shipping` builds disable console, exec functions, verbose logging, and dev checks **by default** (no need to override `Shared` build environment flags in `Target.cs`).
- `Source/NovaPulse/NovaPulse.Build.cs` defines `NOVA_SHIPPING_HARDENED=1` and `NOVA_ALLOW_DEV_MODS=0` at compile time for `Shipping`.
- Standard UE5 Win64 MSVC builds ship with **ASLR**, **DEP/NX**, and **stack buffer security (`/GS`)**.

## 2. Encrypted & Signed Game Archives (`.pak` / IoStore)
- `Config/DefaultGame.ini` enables **IoStore (`bUseIoStore=True`)** and **binary configs (`bMakeBinaryConfig=True`)**.
- `Config/DefaultCrypto.ini.template` + `Tools/generate_crypto_keys.ps1` generate local **AES-256** encryption keys (gitignored — **never commit real keys!**).
- Enable **RSA-2048 Pak Signing** in UE5 (`Project Settings → Crypto`) so modified/injected `.pak` files are rejected at mount time.
- `UNovaSecuritySubsystem::VerifyContentManifestSHA256` performs **constant-time SHA-256** checks against `Content/Data/Manifests/content_manifest.sha256`.

## 3. Authenticated, Tamper-Evident Local Saves
- `Source/NovaPulse/Public/Security/NovaCryptoCore.h` implements:
  - **FIPS 180-4 SHA-256**
  - **RFC 2104 HMAC-SHA256** with constant-time tag comparison (`ConstantTimeEqual`)
  - **`NVPS` Save Envelope** (`magic + version + nonce + length + ciphertext + HMAC-SHA256`) with strict 2 MiB max payload cap
  - **Windows DPAPI (`CryptProtectData`) + `BCryptGenRandom` CSPRNG** key protection in `UNovaSaveGameSubsystem`
  - **Atomic write-then-rename** (`.nvps.tmp → .nvps`) + automatic `.nvps.bak` rollback
- Every restored inventory count, credit balance, squad slot, and quest ID is **strictly bounds-checked** to prevent integer overflow or item duplication.

## 4. Anti-Tamper Memory Wrapper
- `NovaSecurity::ProtectedValue<T>` stores sensitive client values XOR-masked with a checksum (`IsTampered()`), deterring casual memory-scanner edits.

## 5. Sandboxed Data-Only Modding Pipeline
- Disabled by default in Shipping (`bAllowUserModsInShipping=False` in `DefaultGame.ini`).
- `UNovaModManagerSubsystem` and `Tools/pack_and_sign_tool.py validate-mod`:
  - Reject executable/script files (`.dll`, `.exe`, `.bat`, `.ps1`, `.py`, `.js`, `.sh`, `.so`, `.msi`)
  - Block symlinks and path traversal (`..`, absolute paths, drive letters)
  - Cap total mod archive size (`MaxModArchiveSizeMB=256`)
  - Validate JSON syntax strictly

## 6. Input Sanitization & Static Hygiene
- `NovaSecurity::SanitizeDisplayText()` strips control characters, HTML/markup brackets, quotes, and caps length.
- `Tools/asset_pipeline_validator.py` scans `Source/` to ban unsafe C functions (`strcpy`, `sprintf`, `gets`, `system`, `LoadLibrary`).

## 7. Next Steps Before Online / Multiplayer Launch
If you ever add co-op, PvP, leaderboards, or a store:
1. Run an **authoritative dedicated server** (never trust client-reported HP, damage, position, credits, or inventory!).
2. Integrate a kernel/user-mode anti-cheat SDK (e.g., **Easy Anti-Cheat** via Epic Online Services).
3. Code-sign `NovaPulse.exe` with an **Authenticode EV certificate** so Windows SmartScreen trusts the executable.
4. Keep signing private keys inside an **offline HSM / CI secret vault**, never on developer laptops or git.
