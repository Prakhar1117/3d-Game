"""
One-click UE 5.9 playable hero + Enhanced Input + GameMode setup for NOVA PULSE.

Run inside Unreal Engine 5.9 Editor (with L_NovaCity_Persistent open):
    Tools -> Execute Python Script... -> Tools/setup_playable_hero.py

Creates & wires:
  1. /Game/Input/Actions/IA_*          (12 Enhanced Input Actions)
  2. /Game/Input/IMC_NovaDefault       (WASD, Mouse2D, Space, E, Shift, LMB, Q, R, V, 1/2/3)
  3. /Game/Materials/Hero/M_Hero_*     (vibrant Kai/Sora/Ren + HoverBike emissive accents)
  4. /Game/Blueprints/BP_NovaHoverBike (stylized hover-bike proxy mesh)
  5. /Game/Blueprints/BP_NovaHeroCharacter
     - Wires DefaultMappingContext, all 12 InputActions, SquadRoster [DA_Kai, DA_Sora, DA_Ren]
     - Adds visible stylized hero proxy meshes (body + visor head)
  6. /Game/Blueprints/BP_NovaGameMode
     - Sets DefaultPawnClass = BP_NovaHeroCharacter
     - Sets L_NovaCity_Persistent WorldSettings GameMode Override = BP_NovaGameMode

Safe to re-run!
"""

import unreal

INPUT_DIR = "/Game/Input"
ACTIONS_DIR = "/Game/Input/Actions"
BP_DIR = "/Game/Blueprints"
HERO_MAT_DIR = "/Game/Materials/Hero"
LEVEL_PATH = "/Game/Cities/NovaCity/L_NovaCity_Persistent"

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mat_lib = unreal.MaterialEditingLibrary
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def get_or_create_input_action(name: str, value_type):
    path = f"{ACTIONS_DIR}/{name}"
    if eal.does_asset_exist(path):
        return unreal.load_asset(path)

    factory = unreal.InputAction_Factory() if hasattr(unreal, "InputAction_Factory") else None
    action = asset_tools.create_asset(name, ACTIONS_DIR, unreal.InputAction, factory)
    if action:
        action.set_editor_property("value_type", value_type)
        eal.save_asset(path)
    return action


def get_or_create_imc(name: str):
    path = f"{INPUT_DIR}/{name}"
    if eal.does_asset_exist(path):
        return unreal.load_asset(path)

    factory = unreal.InputMappingContext_Factory() if hasattr(unreal, "InputMappingContext_Factory") else None
    imc = asset_tools.create_asset(name, INPUT_DIR, unreal.InputMappingContext, factory)
    if imc:
        eal.save_asset(path)
    return imc


def make_key(key_name: str):
    key = unreal.Key()
    key.import_text(key_name)
    return key


def apply_modifiers_on_last_mapping(imc, action, key_name: str, modifiers):
    """Map key -> action and attach Enhanced Input modifiers cleanly."""
    mapping = imc.map_key(action, make_key(key_name))
    if not modifiers:
        return
    try:
        # Read-modify-write the mappings array because UE Python returns structs by value
        mappings = list(imc.get_editor_property("mappings"))
        if mappings:
            last = mappings[-1]
            last.set_editor_property("modifiers", modifiers)
            mappings[-1] = last
            imc.set_editor_property("mappings", mappings)
    except Exception as exc:
        unreal.log_warning(f"[NovaPulse] Could not attach modifiers for {key_name}: {exc}")
        _ = mapping


def build_input_assets():
    unreal.log("[NovaPulse] Creating Enhanced Input actions and IMC_NovaDefault...")
    bool_t = unreal.InputActionValueType.BOOLEAN
    axis2d_t = unreal.InputActionValueType.AXIS2D

    actions = {
        "MoveAction": get_or_create_input_action("IA_Move", axis2d_t),
        "LookAction": get_or_create_input_action("IA_Look", axis2d_t),
        "JumpAction": get_or_create_input_action("IA_Jump", bool_t),
        "GrappleAction": get_or_create_input_action("IA_Grapple", bool_t),
        "DashAction": get_or_create_input_action("IA_Dash", bool_t),
        "AttackAction": get_or_create_input_action("IA_Attack", bool_t),
        "TelekinesisAction": get_or_create_input_action("IA_Telekinesis", bool_t),
        "BurstAction": get_or_create_input_action("IA_Burst", bool_t),
        "VehicleToggleAction": get_or_create_input_action("IA_VehicleToggle", bool_t),
        "SwitchSlot1Action": get_or_create_input_action("IA_SwitchSlot1", bool_t),
        "SwitchSlot2Action": get_or_create_input_action("IA_SwitchSlot2", bool_t),
        "SwitchSlot3Action": get_or_create_input_action("IA_SwitchSlot3", bool_t),
    }

    imc = get_or_create_imc("IMC_NovaDefault")
    if imc:
        imc.unmap_all()

        # Swizzle/Negate helpers (owned by IMC outer)
        def make_swizzle():
            m = unreal.InputModifierSwizzleAxis(outer=imc)
            m.set_editor_property("order", unreal.InputAxisSwizzle.YXZ)
            return m

        def make_negate(x=True, y=True, z=True):
            m = unreal.InputModifierNegate(outer=imc)
            m.set_editor_property("x", x)
            m.set_editor_property("y", y)
            m.set_editor_property("z", z)
            return m

        # Movement: D = +X, A = -X, W = +Y, S = -Y
        apply_modifiers_on_last_mapping(imc, actions["MoveAction"], "D", [])
        apply_modifiers_on_last_mapping(imc, actions["MoveAction"], "A", [make_negate(True, False, False)])
        apply_modifiers_on_last_mapping(imc, actions["MoveAction"], "W", [make_swizzle()])
        apply_modifiers_on_last_mapping(imc, actions["MoveAction"], "S", [make_swizzle(), make_negate(False, True, False)])

        # Camera look: invert Y so moving mouse up looks up
        apply_modifiers_on_last_mapping(imc, actions["LookAction"], "Mouse2D", [make_negate(False, True, False)])

        # Actions
        for act_key, key_name in [
            ("JumpAction", "SpaceBar"),
            ("GrappleAction", "E"),
            ("DashAction", "LeftShift"),
            ("AttackAction", "LeftMouseButton"),
            ("TelekinesisAction", "Q"),
            ("BurstAction", "R"),
            ("VehicleToggleAction", "V"),
            ("SwitchSlot1Action", "One"),
            ("SwitchSlot2Action", "Two"),
            ("SwitchSlot3Action", "Three"),
        ]:
            if actions[act_key]:
                imc.map_key(actions[act_key], make_key(key_name))

        eal.save_asset(f"{INPUT_DIR}/IMC_NovaDefault")

    return imc, actions


def get_or_create_hero_material(name: str, rgb, emissive=0.0):
    path = f"{HERO_MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        return unreal.load_asset(path)
    mat = asset_tools.create_asset(name, HERO_MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if not mat:
        return None
    c = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, -80)
    c.constant = unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0)
    mat_lib.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 80)
    r.r = 0.35
    mat_lib.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    if emissive > 0.0:
        e = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 200)
        e.constant = unreal.LinearColor(rgb[0] * emissive, rgb[1] * emissive, rgb[2] * emissive, 1.0)
        mat_lib.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mat_lib.recompile_material(mat)
    eal.save_asset(path)
    return mat


def get_or_create_blueprint(name: str, parent_class_path: str):
    path = f"{BP_DIR}/{name}"
    if eal.does_asset_exist(path):
        return unreal.load_asset(path)

    parent_cls = unreal.load_class(None, parent_class_path)
    if not parent_cls:
        unreal.log_error(f"[NovaPulse] Parent class missing: {parent_class_path}")
        return None

    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", parent_cls)
    bp = asset_tools.create_asset(name, BP_DIR, unreal.Blueprint, factory)
    if bp:
        unreal.BlueprintEditorLibrary.compile_blueprint(bp)
        eal.save_asset(path)
    return bp


def add_proxy_mesh(bp, mesh_name: str, rel_loc, rel_scale, mat, label: str):
    """Attach a stylized static mesh proxy to the BP root component (best-effort)."""
    try:
        sub_sys = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
        lib = unreal.SubobjectDataBlueprintFunctionLibrary
        handles = sub_sys.k2_gather_subobject_data_for_blueprint(bp)
        if not handles:
            return
        for h in handles:
            existing = lib.get_object(lib.get_data(h))
            if existing and label in existing.get_name():
                return
        root_handle = handles[0]
        params = unreal.AddNewSubobjectParams(
            parent_handle=root_handle,
            new_class=unreal.StaticMeshComponent,
            blueprint_context=bp,
        )
        new_handle, fail_reason = sub_sys.add_new_subobject(params)
        if not lib.is_handle_valid(new_handle):
            unreal.log_warning(f"[NovaPulse] Proxy mesh '{label}' skipped: {fail_reason}")
            return
        sub_sys.rename_subobject(new_handle, unreal.Text(label))
        comp = lib.get_object(lib.get_data(new_handle))
        mesh = unreal.load_asset(f"/Engine/BasicShapes/{mesh_name}.{mesh_name}")
        if comp:
            if mesh:
                comp.set_static_mesh(mesh)
            if mat:
                comp.set_material(0, mat)
            comp.set_relative_location(unreal.Vector(rel_loc[0], rel_loc[1], rel_loc[2]), False, False)
            comp.set_relative_scale3d(unreal.Vector(rel_scale[0], rel_scale[1], rel_scale[2]))
            comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    except Exception as exc:
        unreal.log_warning(f"[NovaPulse] Could not add proxy mesh '{label}': {exc}")


def safe_set(obj, prop: str, value):
    try:
        obj.set_editor_property(prop, value)
        return True
    except Exception as exc:
        unreal.log_warning(f"[NovaPulse] Could not set {prop} on {obj.get_name()}: {exc}")
        return False


def main():
    imc, actions = build_input_assets()

    mat_coat = get_or_create_hero_material("M_Hero_Jacket", (0.94, 0.96, 0.99))
    mat_visor = get_or_create_hero_material("M_Hero_CyanVisor", (0.04, 0.80, 0.96), emissive=2.8)
    mat_bike = get_or_create_hero_material("M_Bike_Pulse", (0.98, 0.30, 0.36), emissive=1.8)

    # 1. Hover-Bike Blueprint
    bike_bp = get_or_create_blueprint("BP_NovaHoverBike", "/Script/NovaPulse.NovaHoverBikePawn")
    if bike_bp:
        bike_cdo = unreal.get_default_object(bike_bp.generated_class())
        comps = bike_cdo.get_components_by_class(unreal.StaticMeshComponent)
        cube = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
        if comps and cube:
            comps[0].set_static_mesh(cube)
            comps[0].set_relative_scale3d(unreal.Vector(2.2, 0.72, 0.45))
            if mat_bike:
                comps[0].set_material(0, mat_bike)
        unreal.BlueprintEditorLibrary.compile_blueprint(bike_bp)
        eal.save_asset(f"{BP_DIR}/BP_NovaHoverBike")

    # 2. Hero Blueprint
    hero_bp = get_or_create_blueprint("BP_NovaHeroCharacter", "/Script/NovaPulse.NovaHeroCharacter")
    if hero_bp:
        add_proxy_mesh(hero_bp, "Cylinder", (0.0, 0.0, -10.0), (0.58, 0.52, 1.15), mat_coat, "ProxyBody")
        add_proxy_mesh(hero_bp, "Sphere", (0.0, 0.0, 62.0), (0.48, 0.48, 0.48), mat_coat, "ProxyHead")
        add_proxy_mesh(hero_bp, "Cube", (22.0, 0.0, 64.0), (0.14, 0.36, 0.14), mat_visor, "ProxyVisor")

        unreal.BlueprintEditorLibrary.compile_blueprint(hero_bp)
        hero_cdo = unreal.get_default_object(hero_bp.generated_class())
        safe_set(hero_cdo, "default_mapping_context", imc)
        for prop_name, action in actions.items():
            snake = "".join(["_" + ch.lower() if ch.isupper() else ch for ch in prop_name]).lstrip("_")
            if not safe_set(hero_cdo, snake, action):
                # Fallback for UE Python digit-splitting (e.g. switch_slot_1_action)
                alt = "".join(["_" + ch.lower() if (ch.isupper() or ch.isdigit()) else ch for ch in prop_name]).lstrip("_")
                if alt != snake:
                    safe_set(hero_cdo, alt, action)

        # Wire SquadRoster [DA_Kai, DA_Sora, DA_Ren] and their hover-bike class
        roster = []
        for path in ("/Game/Characters/DA_Kai", "/Game/Characters/DA_Sora", "/Game/Characters/DA_Ren"):
            da = unreal.load_asset(path)
            if da:
                if bike_bp:
                    safe_set(da, "unique_vehicle_class", bike_bp.generated_class())
                    eal.save_asset(path)
                roster.append(da)
        if roster:
            safe_set(hero_cdo, "squad_roster", roster)

        unreal.BlueprintEditorLibrary.compile_blueprint(hero_bp)
        eal.save_asset(f"{BP_DIR}/BP_NovaHeroCharacter")

    # 3. GameMode Blueprint
    gm_bp = get_or_create_blueprint("BP_NovaGameMode", "/Script/NovaPulse.NovaGameMode")
    if gm_bp and hero_bp:
        gm_cdo = unreal.get_default_object(gm_bp.generated_class())
        safe_set(gm_cdo, "default_pawn_class", hero_bp.generated_class())
        unreal.BlueprintEditorLibrary.compile_blueprint(gm_bp)
        eal.save_asset(f"{BP_DIR}/BP_NovaGameMode")

    # 4. Assign BP_NovaGameMode to L_NovaCity_Persistent World Settings
    if eal.does_asset_exist(LEVEL_PATH):
        level_sub.load_level(LEVEL_PATH)
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        if world and gm_bp:
            ws = world.get_world_settings()
            ws.set_editor_property("default_game_mode", gm_bp.generated_class())
            level_sub.save_current_level()
            unreal.log("[NovaPulse] Assigned BP_NovaGameMode to L_NovaCity_Persistent!")

    unreal.log("[NovaPulse] PLAYABLE HERO READY! Click the green Play button in UE 5.9!")


if __name__ == "__main__":
    main()
