"""
One-click UE 5.9 Editor setup script for NOVA PULSE.

Run inside Unreal Engine 5.9 Editor:
    Tools -> Execute Python Script... -> Tools/setup_nova_city_blockout.py

Generates:
  1. /Game/Cities/NovaCity/L_NovaCity_Persistent  (sunlit anime coastal skyline blockout)
     - SkyAtmosphere, Directional Sun, SkyLight, ExponentialHeightFog, VolumetricCloud
     - Coastal boulevard, turquoise ocean bay, elevated monorail, sky-bridges
     - Multi-palette cel-style skyscrapers, neon billboards, cherry blossom trees
     - 16 ANovaGrappleAnchor actors along rooftops/billboards
     - 12 ANovaDestructibleProp actors on the central plaza
     - PlayerStart facing the skyline
  2. Clean anime palette Materials under /Game/Materials/City/
  3. Starter Data Assets:
     - /Game/Characters/DA_Kai, DA_Sora, DA_Ren
     - /Game/Cities/DA_NovaCity_Central, DA_NovaCity_Harbor, DA_NovaCity_OldTown
     - /Game/Quests/DA_Quest_FirstAnomaly
     - /Game/Dialogue/DA_Dialogue_CaptainIntro
     - /Game/Data/Items/DA_Item_MemoryShard, DA_Item_NeonJacket

Safe to re-run (skips already-existing assets).
"""

import unreal

LEVEL_PATH = "/Game/Cities/NovaCity/L_NovaCity_Persistent"
MAT_DIR = "/Game/Materials/City"

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
editor_asset_lib = unreal.EditorAssetLibrary
mat_lib = unreal.MaterialEditingLibrary
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def load_basic_mesh(name: str):
    return unreal.load_asset(f"/Engine/BasicShapes/{name}.{name}")


def get_or_create_color_material(name: str, rgb, roughness=0.65, metallic=0.0, emissive_strength=0.0):
    path = f"{MAT_DIR}/{name}"
    if editor_asset_lib.does_asset_exist(path):
        return unreal.load_asset(path)

    mat = asset_tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        return None

    col_node = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, -100)
    col_node.constant = unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0)
    mat_lib.connect_material_property(col_node, "", unreal.MaterialProperty.MP_BASE_COLOR)

    rough_node = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 100)
    rough_node.r = float(roughness)
    mat_lib.connect_material_property(rough_node, "", unreal.MaterialProperty.MP_ROUGHNESS)

    metal_node = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 220)
    metal_node.r = float(metallic)
    mat_lib.connect_material_property(metal_node, "", unreal.MaterialProperty.MP_METALLIC)

    if emissive_strength > 0.0:
        em_node = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 340)
        em_node.constant = unreal.LinearColor(
            rgb[0] * emissive_strength,
            rgb[1] * emissive_strength,
            rgb[2] * emissive_strength,
            1.0,
        )
        mat_lib.connect_material_property(em_node, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    mat_lib.recompile_material(mat)
    editor_asset_lib.save_asset(path)
    return mat


def spawn_box(label: str, loc, scale, mat, folder="NovaCity/Blockout", mesh_name="Cube"):
    mesh = load_basic_mesh(mesh_name)
    actor = actor_sub.spawn_actor_from_class(
        unreal.StaticMeshActor,
        unreal.Vector(loc[0], loc[1], loc[2]),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    if actor is None:
        return None
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    smc = actor.static_mesh_component
    smc.set_mobility(unreal.ComponentMobility.STATIC)
    if mesh:
        smc.set_static_mesh(mesh)
    actor.set_actor_scale3d(unreal.Vector(scale[0], scale[1], scale[2]))
    if mat:
        smc.set_material(0, mat)
    return actor


def spawn_lighting():
    sun = actor_sub.spawn_actor_from_class(
        unreal.DirectionalLight,
        unreal.Vector(0.0, 0.0, 5000.0),
        unreal.Rotator(-38.0, -35.0, 0.0),
    )
    if sun:
        sun.set_actor_label("Sun_CoastalDay")
        sun.set_folder_path("NovaCity/Lighting")
        lc = sun.light_component
        lc.set_mobility(unreal.ComponentMobility.MOVABLE)
        lc.set_editor_property("intensity", 8.5)
        lc.set_editor_property("light_color", unreal.Color(255, 246, 232, 255))
        lc.set_editor_property("atmosphere_sun_light", True)

    sky_atm = actor_sub.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    if sky_atm:
        sky_atm.set_actor_label("SkyAtmosphere_NovaCity")
        sky_atm.set_folder_path("NovaCity/Lighting")

    sky_light = actor_sub.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 2000.0), unreal.Rotator(0, 0, 0))
    if sky_light:
        sky_light.set_actor_label("SkyLight_NovaCity")
        sky_light.set_folder_path("NovaCity/Lighting")
        slc = sky_light.light_component
        slc.set_mobility(unreal.ComponentMobility.MOVABLE)
        slc.set_editor_property("real_time_capture", True)
        slc.set_editor_property("intensity", 1.15)

    fog = actor_sub.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 120.0), unreal.Rotator(0, 0, 0))
    if fog:
        fog.set_actor_label("HeightFog_Coastal")
        fog.set_folder_path("NovaCity/Lighting")
        fog.component.set_editor_property("fog_density", 0.008)
        fog.component.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.55, 0.78, 0.98, 1.0))

    cloud = actor_sub.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    if cloud:
        cloud.set_actor_label("VolumetricCloud_Anime")
        cloud.set_folder_path("NovaCity/Lighting")


def build_city_level():
    if editor_asset_lib.does_asset_exist(LEVEL_PATH):
        unreal.log(f"[NovaPulse] Opening existing level: {LEVEL_PATH}")
        level_sub.load_level(LEVEL_PATH)
        return

    unreal.log(f"[NovaPulse] Creating sunlit Nova City blockout at {LEVEL_PATH}...")
    if not level_sub.new_level(LEVEL_PATH):
        unreal.log_error(f"[NovaPulse] Could not create level {LEVEL_PATH}")
        return

    # Curated Ananta-inspired coastal daylight anime palette
    mats = {
        "road": get_or_create_color_material("M_City_Road", (0.14, 0.16, 0.20), roughness=0.8),
        "plaza": get_or_create_color_material("M_City_Plaza", (0.86, 0.87, 0.90), roughness=0.72),
        "ocean": get_or_create_color_material("M_City_Ocean", (0.04, 0.56, 0.74), roughness=0.14, metallic=0.05),
        "ivory": get_or_create_color_material("M_City_Ivory", (0.94, 0.95, 0.97), roughness=0.45),
        "slate": get_or_create_color_material("M_City_Slate", (0.31, 0.41, 0.56), roughness=0.4, metallic=0.15),
        "coral": get_or_create_color_material("M_City_Coral", (0.96, 0.36, 0.38), roughness=0.42),
        "cyan": get_or_create_color_material("M_City_Cyan", (0.12, 0.76, 0.86), roughness=0.35),
        "amber": get_or_create_color_material("M_City_Amber", (0.98, 0.72, 0.16), roughness=0.42),
        "bb_cyan": get_or_create_color_material("M_City_Billboard_Cyan", (0.06, 0.82, 0.96), roughness=0.2, emissive_strength=3.2),
        "bb_coral": get_or_create_color_material("M_City_Billboard_Coral", (1.0, 0.32, 0.36), roughness=0.2, emissive_strength=3.0),
        "trunk": get_or_create_color_material("M_City_Trunk", (0.32, 0.22, 0.18), roughness=0.9),
        "sakura": get_or_create_color_material("M_City_CherryBlossom", (0.98, 0.68, 0.78), roughness=0.68),
        "prop": get_or_create_color_material("M_City_Prop", (0.96, 0.44, 0.22), roughness=0.45),
    }

    spawn_lighting()

    # Ground: central avenue, sidewalks/plaza, and coastal ocean bay
    spawn_box("Ocean_Bay", (0.0, 12000.0, -90.0), (700.0, 380.0, 1.0), mats["ocean"], "NovaCity/Terrain")
    spawn_box("Main_Plaza", (0.0, 0.0, -50.0), (260.0, 180.0, 1.0), mats["plaza"], "NovaCity/Terrain")
    spawn_box("Central_Boulevard", (0.0, 0.0, -45.0), (260.0, 26.0, 1.0), mats["road"], "NovaCity/Terrain")
    spawn_box("Cross_Avenue", (0.0, 0.0, -44.0), (26.0, 180.0, 1.0), mats["road"], "NovaCity/Terrain")
    spawn_box("Harbor_Boardwalk", (0.0, 8200.0, -40.0), (280.0, 18.0, 1.0), mats["ivory"], "NovaCity/Terrain")

    # Skyscraper blocks flanking the boulevard (width, depth, height in UE units via Cube 100cm scale)
    towers = [
        # (x, y, sx, sy, sz, mat_key, billboard_key)
        (-4200, -3400, 28, 28, 72, "ivory", "bb_cyan"),
        (-1200, -3600, 24, 24, 96, "slate", "bb_coral"),
        (1600, -3400, 30, 26, 82, "ivory", "bb_cyan"),
        (4600, -3600, 28, 30, 64, "coral", None),
        (-4600, 3400, 26, 26, 88, "slate", "bb_cyan"),
        (-1400, 3500, 28, 24, 110, "ivory", "bb_coral"),
        (1800, 3500, 26, 28, 76, "amber", "bb_cyan"),
        (4800, 3400, 30, 26, 92, "slate", "bb_coral"),
        (-8200, -1800, 30, 32, 102, "ivory", "bb_cyan"),
        (-8200, 2200, 28, 28, 74, "coral", None),
        (8200, -2000, 30, 30, 94, "ivory", "bb_coral"),
        (8200, 2000, 28, 30, 118, "slate", "bb_cyan"),
    ]

    anchor_cls = unreal.load_class(None, "/Script/NovaPulse.NovaGrappleAnchor")
    anchor_idx = 0

    for i, (x, y, sx, sy, sz, mkey, bb_key) in enumerate(towers):
        center_z = sz * 50.0
        spawn_box(f"Skyscraper_{i:02d}", (x, y, center_z), (sx, sy, sz), mats[mkey], "NovaCity/Skyscrapers")

        if bb_key:
            face_y = y + (sy * 52.0 if y < 0 else -sy * 52.0)
            spawn_box(
                f"Billboard_{i:02d}",
                (x, face_y, sz * 58.0),
                (sx * 0.62, 0.8, 7.5),
                mats[bb_key],
                "NovaCity/Billboards",
            )

        # Place rooftop / mid-rise grapple anchor facing the boulevard
        if anchor_cls:
            ay = y + (sy * 55.0 if y < 0 else -sy * 55.0)
            az = sz * 72.0
            a = actor_sub.spawn_actor_from_class(anchor_cls, unreal.Vector(x, ay, az), unreal.Rotator(0, 0, 0))
            if a:
                a.set_actor_label(f"GrappleAnchor_{anchor_idx:02d}")
                a.set_folder_path("NovaCity/GrappleAnchors")
                anchor_idx += 1

    # Sky-bridges spanning the boulevard for dynamic swinging arcs
    for idx, bx in enumerate((-3200.0, 2600.0)):
        spawn_box(f"SkyBridge_{idx}", (bx, 0.0, 2400.0), (5.0, 62.0, 2.2), mats["cyan"], "NovaCity/Transit")
        if anchor_cls:
            a = actor_sub.spawn_actor_from_class(anchor_cls, unreal.Vector(bx, 0.0, 2550.0), unreal.Rotator(0, 0, 0))
            if a:
                a.set_actor_label(f"GrappleAnchor_Bridge_{idx}")
                a.set_folder_path("NovaCity/GrappleAnchors")

    # Elevated monorail viaduct along the harbor edge
    spawn_box("Monorail_Track", (0.0, 6400.0, 1400.0), (240.0, 6.0, 1.8), mats["ivory"], "NovaCity/Transit")
    for px in (-9000.0, -4500.0, 0.0, 4500.0, 9000.0):
        spawn_box(f"Monorail_Pillar_{int(px)}", (px, 6400.0, 700.0), (2.2, 2.2, 14.0), mats["slate"], "NovaCity/Transit")

    # Cherry blossom trees lining the sunlit boulevard
    for idx, tx in enumerate(range(-7000, 7500, 2000)):
        for side in (-1650.0, 1650.0):
            spawn_box(f"SakuraTrunk_{idx}_{int(side)}", (float(tx), side, 220.0), (0.8, 0.8, 4.4), mats["trunk"], "NovaCity/Foliage", "Cylinder")
            spawn_box(f"SakuraCanopy_{idx}_{int(side)}", (float(tx), side, 520.0), (4.6, 4.6, 3.8), mats["sakura"], "NovaCity/Foliage", "Sphere")

    # Destructible interactive street props along the central plaza
    prop_cls = unreal.load_class(None, "/Script/NovaPulse.NovaDestructibleProp")
    cube_mesh = load_basic_mesh("Cube")
    if prop_cls:
        for i in range(12):
            px = -2600.0 + (i % 6) * 1050.0
            py = -1050.0 if i < 6 else 1050.0
            p = actor_sub.spawn_actor_from_class(prop_cls, unreal.Vector(px, py, 85.0), unreal.Rotator(0, 0, 0))
            if p:
                p.set_actor_label(f"UrbanProp_{i:02d}")
                p.set_folder_path("NovaCity/Props")
                comps = p.get_components_by_class(unreal.StaticMeshComponent)
                if comps:
                    if cube_mesh:
                        comps[0].set_static_mesh(cube_mesh)
                    comps[0].set_world_scale3d(unreal.Vector(0.95, 0.95, 1.5))
                    if mats["prop"]:
                        comps[0].set_material(0, mats["prop"])

    # PlayerStart looking down the boulevard toward the skyline & ocean
    ps = actor_sub.spawn_actor_from_class(
        unreal.PlayerStart,
        unreal.Vector(-5200.0, 0.0, 140.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    if ps:
        ps.set_actor_label("PlayerStart_NovaCentral")
        ps.set_folder_path("NovaCity/Spawns")

    level_sub.save_current_level()
    unreal.log("[NovaPulse] Saved Nova City blockout level!")


def create_data_asset(asset_name: str, folder: str, class_path: str):
    full_path = f"{folder}/{asset_name}"
    if editor_asset_lib.does_asset_exist(full_path):
        return unreal.load_asset(full_path)

    asset_cls = unreal.load_class(None, class_path)
    if asset_cls is None:
        unreal.log_warning(f"[NovaPulse] Class not found: {class_path}")
        return None

    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", asset_cls)
    asset = asset_tools.create_asset(asset_name, folder, asset_cls, factory)
    return asset


def safe_set(obj, prop: str, value):
    try:
        obj.set_editor_property(prop, value)
    except Exception as exc:
        unreal.log_warning(f"[NovaPulse] Could not set {prop} on {obj.get_name()}: {exc}")


def build_starter_data_assets():
    unreal.log("[NovaPulse] Generating starter Esper, District, Quest, Dialogue, and Item data assets...")

    # Playable Esper Squad (Kai, Sora, Ren)
    squad = [
        ("DA_Kai", "Kai", "Vanguard Striker", (0.02, 0.72, 0.90), 1000.0, 125.0),
        ("DA_Sora", "Sora", "Kinetics Breaker", (0.98, 0.30, 0.34), 1200.0, 140.0),
        ("DA_Ren", "Ren", "Volt Tactician", (1.00, 0.72, 0.08), 920.0, 135.0),
    ]
    for asset_name, name, role, rgb, hp, atk in squad:
        da = create_data_asset(asset_name, "/Game/Characters", "/Script/NovaPulse.NovaCharacterDataAsset")
        if da:
            safe_set(da, "display_name", unreal.Text(name))
            safe_set(da, "role_title", unreal.Text(role))
            safe_set(da, "accent_color", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
            safe_set(da, "base_max_health", hp)
            safe_set(da, "base_attack_power", atk)
            editor_asset_lib.save_asset(f"/Game/Characters/{asset_name}")

    # Streamable Urban Districts
    districts = [
        ("DA_NovaCity_Central", "Nova City — Central", 2, 900),
        ("DA_NovaCity_Harbor", "Nova City — Harbor Bay", 2, 750),
        ("DA_NovaCity_OldTown", "Nova City — Old Town", 2, 650),
    ]
    for asset_name, name, chunk_id, budget in districts:
        da = create_data_asset(asset_name, "/Game/Cities", "/Script/NovaPulse.NovaDistrictDataAsset")
        if da:
            safe_set(da, "display_name", unreal.Text(name))
            safe_set(da, "pak_chunk_id", chunk_id)
            safe_set(da, "memory_budget_mb", budget)
            editor_asset_lib.save_asset(f"/Game/Cities/{asset_name}")

    # Starter Quest
    q = create_data_asset("DA_Quest_FirstAnomaly", "/Game/Quests", "/Script/NovaPulse.NovaQuestDataAsset")
    if q:
        safe_set(q, "quest_id", "Q_FirstAnomaly")
        safe_set(q, "title", unreal.Text("Signal Over Nova Bay"))
        safe_set(q, "summary", unreal.Text("Investigate the rooftop anomaly overlooking Central Boulevard."))
        safe_set(q, "reward_credits", 1200)
        editor_asset_lib.save_asset("/Game/Quests/DA_Quest_FirstAnomaly")

    # Starter Dialogue
    d = create_data_asset("DA_Dialogue_CaptainIntro", "/Game/Dialogue", "/Script/NovaPulse.NovaDialogueDataAsset")
    if d:
        safe_set(d, "entry_node_id", "intro_01")
        editor_asset_lib.save_asset("/Game/Dialogue/DA_Dialogue_CaptainIntro")

    # Starter Non-Gacha Items
    for asset_name, item_id, title, desc, max_stack in [
        ("DA_Item_MemoryShard", "Item_MemoryShard", "Memory Shard", "Recovered urban anomaly fragment.", 999),
        ("DA_Item_NeonJacket", "Item_NeonJacket", "Coastal Tech Jacket", "Unlockable outfit for Kai.", 1),
    ]:
        it = create_data_asset(asset_name, "/Game/Data/Items", "/Script/NovaPulse.NovaItemDataAsset")
        if it:
            safe_set(it, "item_id", item_id)
            safe_set(it, "display_name", unreal.Text(title))
            safe_set(it, "description", unreal.Text(desc))
            safe_set(it, "max_stack", max_stack)
            editor_asset_lib.save_asset(f"/Game/Data/Items/{asset_name}")


def main():
    build_city_level()
    build_starter_data_assets()
    unreal.log("[NovaPulse] DONE! Press Play or fly around Nova City in the viewport!")


if __name__ == "__main__":
    main()
