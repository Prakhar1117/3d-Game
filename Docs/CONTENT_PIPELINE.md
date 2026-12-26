# Content Pipeline & Anime Lookdev Guide

## 1. Importing High-Poly Anime Characters (Blender / VRM / FBX / glTF)
1. Export character from Blender as **FBX** (Y-up/Z-up handled by UE5 importer, UE Mannequin-compatible bone names recommended for easy retargeting!).
2. Place under `/Game/Characters/<AgentName>/` following UE5 prefixes:
   - Skeletal Mesh: `SK_<AgentName>`
   - Textures: `T_<AgentName>_Base`, `T_<AgentName>_ILM` (inner line / shadow mask / spec mask)
   - Material Instance: `MI_<AgentName>_Toon`
   - Anim Blueprint: `ABP_<AgentName>`
3. Create a Data Asset (`UNovaCharacterDataAsset`): `DA_<AgentName>` and assign soft references (`CharacterMesh`, `AnimBlueprintClass`, `PortraitTexture`, `UniqueVehicleClass`, `StartingAbilities`).
4. Add `DA_Kai`, `DA_Sora`, `DA_Ren` into `BP_NovaHeroCharacter` → `SquadRoster`.

## 2. Wiring the Anime Cel-Shading Shader (`Shaders/NovaToonLighting.ush`)
1. Open UE5 Material Editor → create `M_NovaToon_Master` (Shading Model: **Unlit** or **Default Lit** with custom ramp node).
2. Add a **Custom** node and include:
   ```hlsl
   #include "/Project/Shaders/NovaToonLighting.ush"
   ```
3. Expose parameters:
   - `BaseColor` (Texture)
   - `ShadowTint` (Vector3 — cool indigo `(0.58, 0.64, 0.85)` for **Coastal Day**, warm plum `(0.62, 0.44, 0.62)` for **Golden Hour**)
   - `RimColor` (Vector3 — cyan/gold silhouette separation)
   - `HitFlashAmount` (Scalar `0..1` — automatically driven by `ANovaCharacterBase::SetToonFlashIntensity()`)
4. For crisp **inverted-hull anime outlines**, duplicate mesh pass with flipped normals extruded along smoothed vertex normals (or attach a lightweight Post-Process Depth+Normal edge outline material!).

## 3. World Partition District Setup
1. Create a new **World Partition** map at `/Game/Cities/NovaCity/L_NovaCity_Persistent`.
2. Add **Data Layer Assets**: `DL_NovaCity_Central`, `DL_NovaCity_Harbor`, `DL_NovaCity_OldTown`.
3. Create `UNovaDistrictDataAsset` entries (`DA_NovaCity_Central`, etc.) referencing each Data Layer and `PakChunkId`.
4. Place `ANovaGrappleAnchor` actors along rooftops, billboards, cranes, and sky-trains.
5. Place `ANovaDestructibleProp` actors (vending machines, cones, crates, drones) along street plazas!
