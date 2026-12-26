# Nova Pulse — Ananta-Inspired 3D Anime Urban Action RPG (UE5 PC Foundation)

**Nova Pulse** is a **Windows PC (`Win64` `.exe`) Unreal Engine 5.9** C++ game architecture inspired by *Ananta*'s urban open-world anime action RPG style — built with a **≤ 50 GB Shipping budget**, tuned to develop smoothly on **16 GB RAM**, and hardened with **defense-in-depth security**.

> **Honest Scope Note:** This repository is the **complete C++ engine foundation, shaders, configs, security core, packaging/modding tools, and automated tests** — ready to open locally in Unreal Engine 5.9 so you can import your own high-poly anime meshes, animations, audio, and city art up to 50 GB. It does not include 50 GB of pre-rendered AAA assets.

---

## Key Systems Built
- **Stamina-Free 3C Urban Traversal (`Movement/NovaMovementComponent`)**: Pendulum **grapple swinging** between skyscraper anchors, **wall-running** + wall-jump boost, **air-dash**, parkour vault hooks, and a transformable **hover-bike pawn** (`Character/NovaHoverBikePawn`).
- **Esper Squad & GAS Combat (`AbilitySystem/`, `Core/NovaPlayerState`)**: Persistent `UAbilitySystemComponent` & `UNovaAttributeSet` so HP, Energy, Burst Charge, and cooldowns survive seamless **squad character switching (`1`/`2`/`3`)**. Includes 3-hit melee combo chaining, anime hitstop freeze frames, telekinetic urban prop impulses (`ANovaDestructibleProp`), and Esper Burst ultimates.
- **Multi-City World Partition Streaming (`World/`)**: `UNovaDistrictDataAsset` & `UNovaWorldStreamingSubsystem` with Data Layer activation/unloading (16 GB RAM friendly) and **Coastal Day / Golden Hour / Neon Night** atmosphere presets.
- **Data-Driven Quest, Dialogue & Inventory (`Quest/`, `Dialogue/`, `Inventory/`)**: Multi-objective quest tracker, branching NPC dialogue graphs with soft-referenced VO clips, and overflow-safe inventory/cosmetics (non-gacha progression).
- **Anime Cel-Shading Shaders (`Shaders/`)**: Custom HLSL `NovaToonLighting.ush` (stepped ramp, cool/warm shadow tint, Fresnel rim, anisotropic hair sheen, hit-flash) & `NovaCityBillboard.ush` (HDR-clamped animated urban signage).
- **Hardened Security Stack (`Security/`, `Tools/`)**: Standalone C++20 `NovaCryptoCore.h` (SHA-256, HMAC-SHA256, authenticated `NVPS` save envelopes, input sanitizer, traversal guard, `ProtectedValue<T>`), Win64 DPAPI/BCrypt save subsystem, manifest SHA-256 verifier, sandboxed data-only mod validator, and encrypted/signed `.pak` / IoStore Shipping build scripts.

---

## Documentation
- **[UE 5.9 Install Checklist & 16 GB RAM Guide](Docs/UE5_INSTALL_AND_16GB_GUIDE.md)** — Exact Epic Games Launcher options & Visual Studio 2026 components
- **[50 GB Windows Shipping Budget](Docs/FIFTY_GB_BUDGET.md)** — Chunk allocation & Oodle/IoStore compression plan
- **[Content Pipeline & Anime Lookdev Guide](Docs/CONTENT_PIPELINE.md)** — Importing anime models, rigging, and wiring shaders
- **[Security Architecture & Threat Model](SECURITY.md)** — Defenses, limitations, and online launch checklist

---

## Repository Structure
```text
NovaPulse.uproject            # UE 5.9 Windows-only project (lean plugins for 16 GB RAM)
Config/                       # Engine, Packaging (IoStore/Oodle), Scalability, Tags, Crypto template
Source/NovaPulse/             # Modular C++20 UE5 gameplay, GAS, streaming, quest, dialogue, security
Shaders/                      # Custom HLSL anime toon & billboard shader libraries
Tools/                        # Packaging/signing CLI, hygiene validator, Win64 Shipping PowerShell scripts
Tools/tests/                  # Verified C++20 crypto unit tests + Python security/tool unit tests
Docs/                         # Setup, 16 GB RAM tuning, 50 GB budget, and lookdev guides
```

## Run Automated Security & Tool Tests (Linux or Windows)
```bash
g++ -std=c++20 -Wall -Wextra -Werror -ISource/NovaPulse/Public Tools/tests/test_crypto_core.cpp -o Tools/tests/test_crypto_core && ./Tools/tests/test_crypto_core
python3 -m unittest discover -s Tools/tests -v
python3 Tools/asset_pipeline_validator.py
```