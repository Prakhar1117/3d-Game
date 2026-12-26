# 50 GB Windows Shipping Budget Breakdown

`NovaPulse` uses **IoStore (`.utoc` / `.ucas`) + Oodle Kraken compression** (`Config/DefaultGame.ini`) and enforces a **hard ≤ 50.0 GiB gate** in `Tools/build_windows_shipping.ps1`.

| Category | Chunk ID | Target Budget | Notes |
| :--- | :---: | :---: | :--- |
| Core Engine, Shaders, UI & Common Assets | `0` | **2.5 GB** | Shared shader libraries (`bShareMaterialShaderCode=True`) |
| Playable Esper Squad (Kai, Sora, Ren + Outfits) | `1` | **4.5 GB** | 2K–4K packed ORM textures, morph targets, anim sets |
| Nova City — Central, Harbor & Old Town | `2` | **16.0 GB** | World Partition HLODs, modular skyscrapers, props, interiors |
| Expansion City (Chongxiao Skyline slot) | `3` | **10.0 GB** | Streamed separately via `UNovaDistrictDataAsset` |
| Enemies, Chaos Bosses & Interactive Vehicles | `4` | **3.5 GB** | Hover-bikes, traffic cars, drones, boss arenas |
| Audio (OST, SFX, Ambience) | `5` | **4.0 GB** | Bink Audio / Vorbis compressed streaming banks |
| Voice Acting (`en` + `ja` localized banks) | `6` | **3.5 GB** | Optional split-language staging to save space |
| Pre-rendered Anime Cutscenes (Bink/AV1) | `7` | **3.5 GB** | 1080p/1440p capped bitrate |
| Safety Headroom for Patches / Hotfixes | — | **2.5 GB** | Reserved buffer below 50 GB cap |
| **TOTAL SHIPPING TARGET** | — | **≤ 50.0 GB** | Hard-checked by `pack_and_sign_tool.py check-budget` |

## Space-Saving Rules
- Author textures at 4K source, cap **non-hero props** at `1024–2048` LOD bias in UE5.
- Reuse modular building kits with Material Instances + vertex colors/decals instead of unique meshes per skyscraper.
- Always package with `-pak -iostore -compressed` (`Oodle` + `Kraken`).
- Run `python Tools/asset_pipeline_validator.py` before every release milestone.
