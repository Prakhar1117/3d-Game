# Unreal Engine 5 Install Checklist & 16 GB RAM Setup Guide

Because **Nova Pulse** targets a full-fledged **Windows (`.exe`) Shipping build** up to **50 GB** while keeping your workstation responsive on **16 GB RAM**, follow this exact install list.

---

## 1. Epic Games Launcher — Unreal Engine 5.9 Modules

Install **Unreal Engine 5.9** (already configured in `NovaPulse.uproject`).

Click the dropdown arrow next to the engine version → **Options** and configure:

| Component / Option | Install? | Why |
| :--- | :---: | :--- |
| **Core Components** | **YES (Required)** | Editor, Windows compiler pipeline, base engine |
| **Templates and Feature Packs** | **Optional (YES if learning)** | Useful if you want Third Person reference meshes/rigs |
| **Starter Content** | **NO (Skip)** | Saves ~2 GB; we use custom anime assets |
| **Engine Source** | **NO (Skip)** | Huge disk/RAM cost; not needed for game modules |
| **Editor symbols for debugging** | **NO (Skip for 16 GB)** | Adds ~35+ GB disk & slows debugging on 16 GB RAM |
| **Target Platforms → Windows** | **YES (Always included)** | Required for `.exe` builds |
| **Target Platforms → Android / iOS / Linux / tvOS / Mac / Web** | **NO (Uncheck all)** | Saves 20–40 GB disk space (Windows PC only!) |

### Built-in UE5 Plugins Enabled by `NovaPulse.uproject`
No marketplace download needed — these ship inside UE 5.9:
- `EnhancedInput` (modern input bindings)
- `GameplayAbilities` (GAS — Esper abilities, cooldowns, attributes)
- `MotionWarping` (smooth parkour vaults & finishers)
- `ChaosVehiclesPlugin` (urban vehicles & traffic)
- `Niagara` (anime slash arcs, sparks, neon VFX)
- `CommonUI` (responsive HUD/menus)
- `GameFeatures` & `ModularGameplay` (scalable DLC/city expansion)
- `ModelViewViewModel` (clean HUD data binding)
- `PythonScriptPlugin` & `EditorScriptingUtilities` (editor asset automation)

*(Legacy `OculusVR`/`SteamVR` entries are removed for UE 5.9 compatibility; `OpenXR`, `WebBrowserWidget`, `MediaCompositing`, and `ModelingToolsEditorMode` are explicitly disabled to save RAM!)*

---

## 2. Visual Studio 2026 Community (Recommended for UE 5.9)

Install **Visual Studio 2026 Community** (free) with:
- **Workload:** `Game development with C++`
- **Individual components (verify checked):**
  - **MSVC v14.50 LTSC x64/x86 build tools** (`Microsoft.VisualStudio.Component.VC.14.50.18.0.x86.x64`) — *note: if on VS 2026 18.10+, explicitly pick **14.50 LTSC**; **14.51 is not supported** by UE 5.9!*
  - **Windows 11 SDK (`10.0.26100.0` recommended; minimum `10.0.22621.0`)**
  - **C++ profiling tools** & **C++ AddressSanitizer** (recommended by Epic)
  - **Unreal Engine installer / IDE support for Unreal Engine** (nice quality-of-life)

*(Fallback: Visual Studio 2022 **17.14+** with MSVC `14.38`–`14.44` also works as the minimum supported toolchain for UE 5.9.)*

---

## 3. Crucial 16 GB RAM Tuning Checklist

UE5 *can* run comfortably on 16 GB RAM if you keep background bloat off:

1. **Set Windows Pagefile to 16–32 GB on your SSD** (`System Properties → Performance → Advanced → Virtual Memory`). Prevents shader-compilation out-of-memory crashes!
2. **Close Chrome/Discord/heavy apps** while compiling C++ or cooking builds.
3. **Use the project's pre-tuned configs** (already saved in this repo!):
   - `Config/DefaultEngine.ini`: Hardware Ray Tracing **OFF**, Virtual Shadow Maps **OFF** (crisp anime CSM shadows instead!), `r.Streaming.PoolSize=1500`, `wp.Runtime.MaxLoadingStreamingCells=4`.
   - `Config/DefaultEditor.ini`: Limits shader compile jobs (`MaxShaderJobs=16`) and turns off background realtime viewport rendering (`bRealtime=False`).
   - `Config/DefaultScalability.ini`: Start in **Medium (1)** viewport quality while authoring.
4. **First Launch**: Expect a 5–15 min shader compile once. After that, Derived Data Cache makes launches fast!

---

## 4. Generating Project Files & Opening Nova Pulse

1. Run local encryption key generation (never committed to git):
   ```powershell
   powershell -ExecutionPolicy Bypass -File Tools\generate_crypto_keys.ps1
   ```
2. Right-click `NovaPulse.uproject` → **Generate Visual Studio project files**.
3. Open `NovaPulse.sln` → set configuration to **Development Editor / Win64** → Build (`Ctrl+Shift+B`).
4. Double-click `NovaPulse.uproject` to launch UE 5.9 Editor!
5. When ready for a hardened **Windows `.exe` Shipping build**:
   ```powershell
   powershell -ExecutionPolicy Bypass -File Tools\build_windows_shipping.ps1 -UE5Root "C:\Program Files\Epic Games\UE_5.9"
   ```
