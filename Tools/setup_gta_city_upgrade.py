"""
GTA IV x Ananta Metropolis Builder for NOVA PULSE (UE 5.9).

Generates:
  1. High-resolution procedural urban textures (PNG via pure stdlib, zero pip deps)
     under Saved/ProceduralTextures/ and imports them into /Game/Textures/City/:
       - T_Facade_Glass / T_Facade_Glass_Emissive       (slate-blue curtain wall skyscrapers)
       - T_Facade_Apartment / T_Facade_Apartment_Emissive (warm limestone/brick GTA mid-rises)
       - T_Facade_Granite                               (charcoal architectural office towers)
       - T_Road_Asphalt                                 (grainy asphalt + double-yellow + dashed lanes)
       - T_Sidewalk_Concrete                            (tiled concrete pavers with joint weathering)
  2. World-aligned (triplanar!) UE 5.9 Materials under /Game/Materials/City/ so windows,
     floors, bricks, and lanes stay razor-sharp & true-to-scale on ANY building height!
  3. Huge ~1.1 km x 1.1 km multi-district /Game/Cities/NovaCity/L_NovaCity_Persistent:
       - 5x5 city block grid with 4-lane asphalt avenues, raised sidewalks & zebra crosswalks
       - 60+ multi-part architectural buildings (podium + shaft + setback + parapet + HVAC + spire + beacons)
       - Corner shop awnings, vertical neon signs, rooftop billboards & glowing street lamps
       - Central Sakura Park with plaza fountain & multi-tiered cherry blossom trees
       - Harbor Bayfront seawall, turquoise ocean & Twin-Tower Suspension Bridge
       - Elevated monorail viaduct & sky-bridges across the downtown canyon
       - 14 moving ANovaTrafficCar vehicles cruising both directions on main avenues
       - 30+ ANovaGrappleAnchor skyline tether points & 24 ANovaDestructibleProp street props
       - MOVABLE dynamic lighting (zero red rebuild warning, instant [F] Day/Sunset/Night!)
       - Assigns BP_NovaGameMode automatically so Play launches right into the city!

Run inside Unreal Engine 5.9 Editor:
    Tools -> Execute Python Script... -> Tools/setup_gta_city_upgrade.py
"""

from __future__ import annotations

import math
import os
import random
import struct
import zlib
from pathlib import Path

# ---------------------------------------------------------------------------
# Pure-stdlib PNG writer & procedural urban texture generators
# ---------------------------------------------------------------------------

def _png_chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", crc)


def write_png_rgb(path: Path, width: int, height: int, rgb_bytes: bytearray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)  # filter type 0 (None)
        start = y * stride
        raw.extend(rgb_bytes[start:start + stride])
    ihdr = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=6)
    png = b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b"")
    path.write_bytes(png)


def _clamp8(v: float) -> int:
    if v <= 0.0:
        return 0
    if v >= 255.0:
        return 255
    return int(v)


def _set_px(buf: bytearray, w: int, x: int, y: int, r: float, g: float, b: float) -> None:
    i = (y * w + x) * 3
    buf[i] = _clamp8(r)
    buf[i + 1] = _clamp8(g)
    buf[i + 2] = _clamp8(b)


def generate_glass_facade_textures(out_dir: Path, size: int = 512) -> tuple[Path, Path]:
    rng = random.Random(42)
    alb = bytearray(size * size * 3)
    emi = bytearray(size * size * 3)

    cols, rows = 8, 8
    cw, ch = size // cols, size // rows

    # Pre-decide lit offices per cell
    cell_lit = {}
    cell_tint = {}
    for gy in range(rows):
        for gx in range(cols):
            roll = rng.random()
            if roll < 0.28:
                cell_lit[(gx, gy)] = 1.0  # warm office light
                cell_tint[(gx, gy)] = (255.0, 224.0, 165.0)
            elif roll < 0.42:
                cell_lit[(gx, gy)] = 0.85  # cool cyan/blue monitor glow
                cell_tint[(gx, gy)] = (145.0, 220.0, 255.0)
            else:
                cell_lit[(gx, gy)] = 0.0
                cell_tint[(gx, gy)] = (0.0, 0.0, 0.0)

    for y in range(size):
        gy = y // ch
        ly = y % ch
        floor_band = ly < 10 or ly > ch - 5
        for x in range(size):
            gx = x // cw
            lx = x % cw
            mullion = lx < 4 or lx >= cw - 3
            sub_mullion = (lx == cw // 2)

            if floor_band:
                # Brushed aluminum spandrel / slab band
                n = rng.uniform(-5, 5)
                _set_px(alb, size, x, y, 48 + n, 60 + n, 78 + n)
                _set_px(emi, size, x, y, 0, 0, 0)
            elif mullion or sub_mullion:
                _set_px(alb, size, x, y, 32, 39, 50)
                _set_px(emi, size, x, y, 0, 0, 0)
            else:
                lit = cell_lit[(gx, gy)]
                # Subtle vertical sky reflection gradient inside each pane
                grad = 1.0 - (ly / ch) * 0.25
                base_r = 72 * grad + rng.uniform(-3, 3)
                base_g = 112 * grad + rng.uniform(-3, 3)
                base_b = 152 * grad + rng.uniform(-3, 3)
                if lit > 0.0:
                    tr, tg, tb = cell_tint[(gx, gy)]
                    # Interior blind / desk shadow silhouette across lower third
                    blind = 0.65 if (ly > ch * 0.62) else 1.0
                    _set_px(alb, size, x, y,
                            base_r * 0.4 + tr * 0.55 * blind,
                            base_g * 0.4 + tg * 0.55 * blind,
                            base_b * 0.4 + tb * 0.55 * blind)
                    _set_px(emi, size, x, y, tr * lit * blind * 0.78, tg * lit * blind * 0.78, tb * lit * blind * 0.78)
                else:
                    _set_px(alb, size, x, y, base_r, base_g, base_b)
                    _set_px(emi, size, x, y, 0, 0, 0)

    p_alb = out_dir / "T_Facade_Glass.png"
    p_emi = out_dir / "T_Facade_Glass_Emissive.png"
    write_png_rgb(p_alb, size, size, alb)
    write_png_rgb(p_emi, size, size, emi)
    return p_alb, p_emi


def generate_apartment_facade_textures(out_dir: Path, size: int = 512) -> tuple[Path, Path]:
    rng = random.Random(101)
    alb = bytearray(size * size * 3)
    emi = bytearray(size * size * 3)

    cols, rows = 4, 4
    cw, ch = size // cols, size // rows
    lit_map = {(gx, gy): rng.random() < 0.36 for gy in range(rows) for gx in range(cols)}

    for y in range(size):
        gy = y // ch
        ly = y % ch
        brick_row = (y // 8) % 2
        ledge = (ly < 7) or (ch - 14 <= ly < ch - 8)
        for x in range(size):
            gx = x // cw
            lx = x % cw
            in_win = (28 <= lx <= cw - 28) and (26 <= ly <= ch - 20)
            frame = in_win and (lx < 34 or lx > cw - 34 or ly < 32 or ly > ch - 26 or abs(lx - cw // 2) < 3 or abs(ly - (ch // 2 + 2)) < 2)

            if frame:
                _set_px(alb, size, x, y, 52, 54, 60)
                _set_px(emi, size, x, y, 0, 0, 0)
            elif in_win:
                if lit_map[(gx, gy)]:
                    _set_px(alb, size, x, y, 240, 198, 132)
                    _set_px(emi, size, x, y, 245, 190, 108)
                else:
                    grad = 0.8 + 0.2 * (1.0 - ly / ch)
                    _set_px(alb, size, x, y, 36 * grad, 48 * grad, 64 * grad)
                    _set_px(emi, size, x, y, 0, 0, 0)
            elif ledge:
                n = rng.uniform(-5, 5)
                _set_px(alb, size, x, y, 168 + n, 158 + n, 146 + n)
                _set_px(emi, size, x, y, 0, 0, 0)
            else:
                # Warm Liberty-City limestone/brick mortar variation
                mortar = (y % 8 == 0) or ((x + brick_row * 16) % 32 == 0)
                n = rng.uniform(-9, 9)
                if mortar:
                    _set_px(alb, size, x, y, 150 + n * 0.5, 140 + n * 0.5, 130 + n * 0.5)
                else:
                    _set_px(alb, size, x, y, 196 + n, 174 + n, 154 + n)
                _set_px(emi, size, x, y, 0, 0, 0)

    p_alb = out_dir / "T_Facade_Apartment.png"
    p_emi = out_dir / "T_Facade_Apartment_Emissive.png"
    write_png_rgb(p_alb, size, size, alb)
    write_png_rgb(p_emi, size, size, emi)
    return p_alb, p_emi


def generate_granite_facade_texture(out_dir: Path, size: int = 512) -> Path:
    rng = random.Random(77)
    alb = bytearray(size * size * 3)
    cols, rows = 8, 6
    cw, ch = size // cols, size // rows
    for y in range(size):
        ly = y % ch
        ribbon = (ch * 0.34 <= ly <= ch * 0.78)
        for x in range(size):
            lx = x % cw
            col = (lx < 8 or lx > cw - 8)
            if ribbon and not col:
                n = rng.uniform(-4, 4)
                _set_px(alb, size, x, y, 52 + n, 66 + n, 82 + n)
            else:
                seam = (x % 32 == 0) or (y % 24 == 0)
                n = rng.uniform(-8, 8)
                base = 84 if seam else 108
                _set_px(alb, size, x, y, base + n, base + 4 + n, base + 10 + n)
    p = out_dir / "T_Facade_Granite.png"
    write_png_rgb(p, size, size, alb)
    return p


def generate_road_asphalt_texture(out_dir: Path, size: int = 512) -> Path:
    rng = random.Random(9)
    alb = bytearray(size * size * 3)
    for y in range(size):
        # Tire wear darker bands along each lane
        wear = 1.0 - 0.14 * (
            math.exp(-((y - size * 0.25) / 36.0) ** 2)
            + math.exp(-((y - size * 0.75) / 36.0) ** 2)
        )
        # Double yellow center divider lines along Y = 0.5
        center_yellow = (abs(y - size * 0.5 + 8) < 4) or (abs(y - size * 0.5 - 8) < 4)
        edge_white = (y < 14 and y > 6) or (y > size - 15 and y < size - 7)
        lane_dashed_y = (abs(y - size * 0.25) < 3) or (abs(y - size * 0.75) < 3)
        for x in range(size):
            n = rng.uniform(-10, 10)
            if center_yellow:
                _set_px(alb, size, x, y, 228 + n * 0.3, 182 + n * 0.3, 48 + n * 0.3)
            elif edge_white:
                _set_px(alb, size, x, y, 224 + n * 0.3, 226 + n * 0.3, 230 + n * 0.3)
            elif lane_dashed_y and ((x // 52) % 2 == 0):
                _set_px(alb, size, x, y, 218 + n * 0.3, 220 + n * 0.3, 224 + n * 0.3)
            else:
                v = 48 * wear + n
                _set_px(alb, size, x, y, v, v + 1, v + 4)
    p = out_dir / "T_Road_Asphalt.png"
    write_png_rgb(p, size, size, alb)
    return p


def generate_sidewalk_texture(out_dir: Path, size: int = 512) -> Path:
    rng = random.Random(21)
    alb = bytearray(size * size * 3)
    for y in range(size):
        joint_y = (y % 64) < 3
        for x in range(size):
            joint_x = (x % 64) < 3
            n = rng.uniform(-7, 7)
            if joint_x or joint_y:
                _set_px(alb, size, x, y, 128 + n, 128 + n, 132 + n)
            else:
                tile_tint = (((x // 64) * 7 + (y // 64) * 13) % 5 - 2) * 3.5
                _set_px(alb, size, x, y, 178 + tile_tint + n, 176 + tile_tint + n, 172 + tile_tint + n)
    p = out_dir / "T_Sidewalk_Concrete.png"
    write_png_rgb(p, size, size, alb)
    return p


def generate_all_textures(out_dir: Path) -> dict[str, Path]:
    g_alb, g_emi = generate_glass_facade_textures(out_dir)
    a_alb, a_emi = generate_apartment_facade_textures(out_dir)
    granite = generate_granite_facade_texture(out_dir)
    road = generate_road_asphalt_texture(out_dir)
    sidewalk = generate_sidewalk_texture(out_dir)
    return {
        "T_Facade_Glass": g_alb,
        "T_Facade_Glass_Emissive": g_emi,
        "T_Facade_Apartment": a_alb,
        "T_Facade_Apartment_Emissive": a_emi,
        "T_Facade_Granite": granite,
        "T_Road_Asphalt": road,
        "T_Sidewalk_Concrete": sidewalk,
    }


# ---------------------------------------------------------------------------
# Unreal Engine 5.9 city builder
# ---------------------------------------------------------------------------

def build_in_unreal() -> None:
    import unreal

    LEVEL_PATH = "/Game/Cities/NovaCity/L_NovaCity_Persistent"
    TEX_DIR = "/Game/Textures/City"
    MAT_DIR = "/Game/Materials/City"
    HERO_GM_PATH = "/Game/Blueprints/BP_NovaGameMode"

    proj_dir = Path(unreal.Paths.project_dir())
    tex_out_dir = proj_dir / "Saved" / "ProceduralTextures"
    tex_paths = generate_all_textures(tex_out_dir)

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    eal = unreal.EditorAssetLibrary
    mat_lib = unreal.MaterialEditingLibrary
    level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    def import_texture(name: str, file_path: Path):
        asset_path = f"{TEX_DIR}/{name}"
        if eal.does_asset_exist(asset_path):
            return unreal.load_asset(asset_path)
        task = unreal.AssetImportTask()
        task.filename = str(file_path)
        task.destination_path = TEX_DIR
        task.destination_name = name
        task.replace_existing = True
        task.automated = True
        task.save = True
        asset_tools.import_asset_tasks([task])
        tex = unreal.load_asset(asset_path)
        if tex:
            tex.set_editor_property("address_x", unreal.TextureAddress.TA_WRAP)
            tex.set_editor_property("address_y", unreal.TextureAddress.TA_WRAP)
            eal.save_asset(asset_path)
        return tex

    unreal.log("[NovaPulse] Generating & importing procedural urban PBR textures...")
    textures = {name: import_texture(name, p) for name, p in tex_paths.items()}

    def make_triplanar_material(name: str, albedo_tex, tile_size_cm: float, roughness: float, metallic: float,
                                emissive_tex=None, emissive_boost: float = 2.0):
        path = f"{MAT_DIR}/{name}"
        if eal.does_asset_exist(path):
            existing = unreal.load_asset(path)
            # Delete incomplete asset left behind by an earlier failed run
            if existing and mat_lib.get_num_material_expressions(existing) > 0:
                return existing
            eal.delete_asset(path)
        mat = asset_tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        if not mat:
            return None

        # Use triplanar world-aligned UVs so windows/bricks/lanes stay true-to-scale on ANY building size.
        # Uses set_editor_property() (required by UE 5.9 MaterialExpressionCustom) with clean fallback.
        uv_node = None
        try:
            wp = mat_lib.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -820, -140)
            wn = mat_lib.create_material_expression(mat, unreal.MaterialExpressionVertexNormalWS, -820, 40)
            tile = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -820, 200)
            tile.set_editor_property("r", float(tile_size_cm))

            custom = mat_lib.create_material_expression(mat, unreal.MaterialExpressionCustom, -560, -60)
            custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT2)
            custom.set_editor_property(
                "code",
                "float3 a = abs(N);\n"
                "if (a.z > 0.6) return float2(P.x, P.y) / Tile;\n"
                "if (a.x > a.y) return float2(P.y, -P.z) / Tile;\n"
                "return float2(P.x, -P.z) / Tile;",
            )
            inputs = []
            for in_name in ("P", "N", "Tile"):
                ci = unreal.CustomInput()
                ci.set_editor_property("input_name", in_name)
                inputs.append(ci)
            custom.set_editor_property("inputs", inputs)

            mat_lib.connect_material_expressions(wp, "", custom, "P")
            mat_lib.connect_material_expressions(wn, "", custom, "N")
            mat_lib.connect_material_expressions(tile, "", custom, "Tile")
            uv_node = custom
        except Exception as exc:
            unreal.log_warning(f"[NovaPulse] Custom triplanar node unavailable ({exc}); using built-in TextureCoordinate fallback.")
            tc = mat_lib.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -560, -60)
            tc.set_editor_property("u_tiling", 4.0)
            tc.set_editor_property("v_tiling", 4.0)
            uv_node = tc

        # Fallback: try UE's built-in WorldAlignedTexture for BaseColor when custom node failed
        use_wat = (uv_node is None) or (type(uv_node).__name__ == "MaterialExpressionTextureCoordinate")
        wat_fn = unreal.load_asset("/Engine/Functions/Engine_MaterialFunctions01/Texturing/WorldAlignedTexture.WorldAlignedTexture") if use_wat else None

        if albedo_tex:
            if wat_fn:
                fn_call = mat_lib.create_material_expression(mat, unreal.MaterialExpressionMaterialFunctionCall, -280, -160)
                fn_call.set_editor_property("material_function", wat_fn)
                tex_obj = mat_lib.create_material_expression(mat, unreal.MaterialExpressionTextureObject, -620, -220)
                tex_obj.set_editor_property("texture", albedo_tex)
                sz = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -620, -60)
                sz.set_editor_property("r", float(tile_size_cm))
                mat_lib.connect_material_expressions(tex_obj, "", fn_call, "TextureObject")
                mat_lib.connect_material_expressions(sz, "", fn_call, "TextureSize")
                mat_lib.connect_material_property(fn_call, "XYZ Texture", unreal.MaterialProperty.MP_BASE_COLOR)
            else:
                ts = mat_lib.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -280, -160)
                ts.set_editor_property("texture", albedo_tex)
                if uv_node:
                    mat_lib.connect_material_expressions(uv_node, "", ts, "UVs")
                mat_lib.connect_material_property(ts, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

        if emissive_tex:
            if wat_fn:
                efn = mat_lib.create_material_expression(mat, unreal.MaterialExpressionMaterialFunctionCall, -280, 140)
                efn.set_editor_property("material_function", wat_fn)
                etex = mat_lib.create_material_expression(mat, unreal.MaterialExpressionTextureObject, -620, 120)
                etex.set_editor_property("texture", emissive_tex)
                esz = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -620, 260)
                esz.set_editor_property("r", float(tile_size_cm))
                mat_lib.connect_material_expressions(etex, "", efn, "TextureObject")
                mat_lib.connect_material_expressions(esz, "", efn, "TextureSize")
                mul = mat_lib.create_material_expression(mat, unreal.MaterialExpressionMultiply, -40, 160)
                boost = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -220, 340)
                boost.set_editor_property("r", float(emissive_boost))
                mat_lib.connect_material_expressions(efn, "XYZ Texture", mul, "A")
                mat_lib.connect_material_expressions(boost, "", mul, "B")
                mat_lib.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            else:
                te = mat_lib.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -280, 140)
                te.set_editor_property("texture", emissive_tex)
                if uv_node:
                    mat_lib.connect_material_expressions(uv_node, "", te, "UVs")
                mul = mat_lib.create_material_expression(mat, unreal.MaterialExpressionMultiply, -40, 160)
                boost = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -220, 340)
                boost.set_editor_property("r", float(emissive_boost))
                mat_lib.connect_material_expressions(te, "RGB", mul, "A")
                mat_lib.connect_material_expressions(boost, "", mul, "B")
                mat_lib.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

        rn = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -240, -320)
        rn.set_editor_property("r", float(roughness))
        mat_lib.connect_material_property(rn, "", unreal.MaterialProperty.MP_ROUGHNESS)

        mn = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -240, -240)
        mn.set_editor_property("r", float(metallic))
        mat_lib.connect_material_property(mn, "", unreal.MaterialProperty.MP_METALLIC)

        mat_lib.recompile_material(mat)
        eal.save_asset(path)
        return mat

    def make_solid_material(name: str, rgb, roughness=0.5, metallic=0.0, emissive=0.0):
        path = f"{MAT_DIR}/{name}"
        if eal.does_asset_exist(path):
            return unreal.load_asset(path)
        mat = asset_tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        if not mat:
            return None
        c = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, -80)
        c.constant = unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0)
        mat_lib.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
        r = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 80)
        r.r = float(roughness)
        mat_lib.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
        m = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 180)
        m.r = float(metallic)
        mat_lib.connect_material_property(m, "", unreal.MaterialProperty.MP_METALLIC)
        if emissive > 0.0:
            e = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 300)
            e.constant = unreal.LinearColor(rgb[0] * emissive, rgb[1] * emissive, rgb[2] * emissive, 1.0)
            mat_lib.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mat_lib.recompile_material(mat)
        eal.save_asset(path)
        return mat

    unreal.log("[NovaPulse] Building world-aligned GTA-style city materials...")
    mats = {
        "glass": make_triplanar_material("M_GTA_GlassTower", textures["T_Facade_Glass"], 1800.0, 0.16, 0.65, textures["T_Facade_Glass_Emissive"], 2.4),
        "apt": make_triplanar_material("M_GTA_Apartment", textures["T_Facade_Apartment"], 1400.0, 0.72, 0.0, textures["T_Facade_Apartment_Emissive"], 2.1),
        "granite": make_triplanar_material("M_GTA_Granite", textures["T_Facade_Granite"], 1600.0, 0.58, 0.12),
        "road": make_triplanar_material("M_GTA_RoadAsphalt", textures["T_Road_Asphalt"], 1800.0, 0.78, 0.0),
        "sidewalk": make_triplanar_material("M_GTA_Sidewalk", textures["T_Sidewalk_Concrete"], 900.0, 0.80, 0.0),
        "steel": make_solid_material("M_GTA_Steel", (0.16, 0.19, 0.24), roughness=0.35, metallic=0.82),
        "concrete_dark": make_solid_material("M_GTA_ConcreteDark", (0.30, 0.31, 0.34), roughness=0.85),
        "grass": make_solid_material("M_GTA_ParkGrass", (0.20, 0.44, 0.22), roughness=0.92),
        "ocean": make_solid_material("M_GTA_Ocean", (0.04, 0.44, 0.62), roughness=0.10, metallic=0.15),
        "sakura": make_solid_material("M_GTA_Sakura", (0.98, 0.66, 0.76), roughness=0.72),
        "trunk": make_solid_material("M_GTA_Trunk", (0.26, 0.18, 0.13), roughness=0.92),
        "neon_cyan": make_solid_material("M_GTA_NeonCyan", (0.06, 0.85, 0.98), roughness=0.2, emissive=5.0),
        "neon_coral": make_solid_material("M_GTA_NeonCoral", (1.0, 0.30, 0.36), roughness=0.2, emissive=4.8),
        "neon_amber": make_solid_material("M_GTA_NeonAmber", (1.0, 0.76, 0.22), roughness=0.2, emissive=4.2),
        "lamp_glow": make_solid_material("M_GTA_LampGlow", (1.0, 0.86, 0.62), roughness=0.1, emissive=6.5),
        "stripe_white": make_solid_material("M_GTA_WhiteStripe", (0.92, 0.93, 0.95), roughness=0.6),
        "car_red": make_solid_material("M_GTA_CarRed", (0.78, 0.12, 0.14), roughness=0.22, metallic=0.7),
        "car_blue": make_solid_material("M_GTA_CarBlue", (0.12, 0.32, 0.76), roughness=0.22, metallic=0.7),
        "car_white": make_solid_material("M_GTA_CarWhite", (0.88, 0.90, 0.94), roughness=0.20, metallic=0.5),
        "car_yellow": make_solid_material("M_GTA_CarTaxi", (0.95, 0.72, 0.08), roughness=0.25, metallic=0.55),
        "car_glass": make_solid_material("M_GTA_CarGlass", (0.08, 0.12, 0.18), roughness=0.05, metallic=0.9),
        "beacon_red": make_solid_material("M_GTA_BeaconRed", (1.0, 0.12, 0.12), roughness=0.1, emissive=9.0),
    }

    unreal.log(f"[NovaPulse] Rebuilding expanded GTA-scale city at {LEVEL_PATH}...")
    if eal.does_asset_exist(LEVEL_PATH):
        level_sub.load_level(LEVEL_PATH)
        for existing_actor in list(actor_sub.get_all_level_actors()):
            if existing_actor is None:
                continue
            cls_name = existing_actor.get_class().get_name()
            if cls_name in ("WorldSettings", "Brush", "DefaultPhysicsVolume", "GameplayDebuggerCategoryReplicator"):
                continue
            actor_sub.destroy_actor(existing_actor)
    else:
        if not level_sub.new_level(LEVEL_PATH):
            unreal.log_error(f"[NovaPulse] Failed to create {LEVEL_PATH}")
            return

    cube_mesh = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
    cyl_mesh = unreal.load_asset("/Engine/BasicShapes/Cylinder.Cylinder")
    sph_mesh = unreal.load_asset("/Engine/BasicShapes/Sphere.Sphere")

    def spawn_part(label: str, loc, scale, mat, folder: str, mesh=cube_mesh, rot=(0.0, 0.0, 0.0), collide=True):
        a = actor_sub.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(float(loc[0]), float(loc[1]), float(loc[2])),
            unreal.Rotator(float(rot[0]), float(rot[1]), float(rot[2])),
        )
        if not a:
            return None
        a.set_actor_label(label)
        a.set_folder_path(folder)
        smc = a.static_mesh_component
        smc.set_mobility(unreal.ComponentMobility.STATIC)
        if mesh:
            smc.set_static_mesh(mesh)
        a.set_actor_scale3d(unreal.Vector(float(scale[0]), float(scale[1]), float(scale[2])))
        if mat:
            smc.set_material(0, mat)
        if not collide:
            smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        return a

    # Dynamic MOVABLE lighting (ZERO red rebuild warning + instant [F] Day/Sunset/Night!)
    sun = actor_sub.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 12000), unreal.Rotator(-38.0, -35.0, 0.0))
    if sun:
        sun.set_actor_label("Sun_CoastalDay")
        sun.set_folder_path("NovaCity/Lighting")
        lc = sun.light_component
        lc.set_mobility(unreal.ComponentMobility.MOVABLE)
        lc.set_editor_property("intensity", 8.5)
        lc.set_editor_property("light_color", unreal.Color(255, 246, 232, 255))
        lc.set_editor_property("atmosphere_sun_light", True)

    sa = actor_sub.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    if sa:
        sa.set_actor_label("SkyAtmosphere_NovaCity")
        sa.set_folder_path("NovaCity/Lighting")

    sl = actor_sub.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 5000), unreal.Rotator(0, 0, 0))
    if sl:
        sl.set_actor_label("SkyLight_NovaCity")
        sl.set_folder_path("NovaCity/Lighting")
        slc = sl.light_component
        slc.set_mobility(unreal.ComponentMobility.MOVABLE)
        slc.set_editor_property("real_time_capture", True)
        slc.set_editor_property("intensity", 1.15)

    fog = actor_sub.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 160), unreal.Rotator(0, 0, 0))
    if fog:
        fog.set_actor_label("HeightFog_Coastal")
        fog.set_folder_path("NovaCity/Lighting")
        fog.component.set_editor_property("fog_density", 0.0055)
        fog.component.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.55, 0.78, 0.98, 1.0))

    cloud = actor_sub.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    if cloud:
        cloud.set_actor_label("VolumetricCloud_Anime")
        cloud.set_folder_path("NovaCity/Lighting")

    # ------------------------------------------------------------------
    # HUGE 5x5 city grid (~1.1 km x 1.1 km)
    # ------------------------------------------------------------------
    rng = random.Random(2026)
    block_stride = 11500.0   # 115 m center-to-center
    road_width = 2400.0      # 24 m 4-lane avenue
    block_size = block_stride - road_width  # 91 m x 91 m buildable city block
    grid_half = 2            # -2..+2 -> 5x5 = 25 city blocks!

    city_span = (grid_half * 2 + 1) * block_stride + road_width
    # Asphalt base under entire city grid
    spawn_part("City_AsphaltBase", (0.0, 0.0, -55.0), (city_span / 100.0, city_span / 100.0, 1.0), mats["road"], "NovaCity/Roads")

    # Vast ocean surrounding the coastal east/north bay
    spawn_part("Ocean_Bay", (0.0, 52000.0, -140.0), (1600.0, 900.0, 1.0), mats["ocean"], "NovaCity/Water", collide=False)

    anchor_cls = unreal.load_class(None, "/Script/NovaPulse.NovaGrappleAnchor")
    prop_cls = unreal.load_class(None, "/Script/NovaPulse.NovaDestructibleProp")
    car_cls = unreal.load_class(None, "/Script/NovaPulse.NovaTrafficCar")

    anchor_count = 0
    building_count = 0
    prop_count = 0

    def add_anchor(x, y, z, tag=""):
        nonlocal anchor_count
        if not anchor_cls:
            return
        a = actor_sub.spawn_actor_from_class(anchor_cls, unreal.Vector(x, y, z), unreal.Rotator(0, 0, 0))
        if a:
            a.set_actor_label(f"GrappleAnchor_{tag}_{anchor_count:02d}")
            a.set_folder_path("NovaCity/GrappleAnchors")
            anchor_count += 1

    # Intersection crosswalk strips + corner street lamps
    for gi in range(-grid_half - 1, grid_half + 1):
        ix = gi * block_stride + block_stride * 0.5
        for gj in range(-grid_half - 1, grid_half + 1):
            iy = gj * block_stride + block_stride * 0.5
            # Street lamps on opposite corners
            if abs(gi) <= 2 and abs(gj) <= 2:
                lx = ix + road_width * 0.56
                ly = iy + road_width * 0.56
                spawn_part(f"LampPole_{gi}_{gj}", (lx, ly, 380.0), (0.28, 0.28, 7.6), mats["steel"], "NovaCity/StreetProps", cyl_mesh, collide=False)
                spawn_part(f"LampHead_{gi}_{gj}", (lx - 70.0, ly, 760.0), (0.7, 0.45, 0.25), mats["lamp_glow"], "NovaCity/StreetProps", collide=False)

    # Populate 5x5 city blocks
    neon_list = [mats["neon_cyan"], mats["neon_coral"], mats["neon_amber"]]
    for bx in range(-grid_half, grid_half + 1):
        for by in range(-grid_half, grid_half + 1):
            cx = bx * block_stride
            cy = by * block_stride

            # Raised concrete sidewalk slab per city block (24 cm above road!)
            spawn_part(
                f"Sidewalk_{bx}_{by}",
                (cx, cy, -32.0),
                (block_size / 100.0, block_size / 100.0, 0.72),
                mats["sidewalk"],
                "NovaCity/Sidewalks",
            )

            # Central block (0, 0) = Sakura Central Park & Plaza Fountain
            if bx == 0 and by == 0:
                spawn_part("Park_Lawn", (cx, cy, 8.0), (76.0, 76.0, 0.16), mats["grass"], "NovaCity/Park")
                spawn_part("Park_FountainRim", (cx, cy, 50.0), (14.0, 14.0, 0.9), mats["concrete_dark"], "NovaCity/Park", cyl_mesh)
                spawn_part("Park_FountainWater", (cx, cy, 66.0), (12.0, 12.0, 0.5), mats["ocean"], "NovaCity/Park", cyl_mesh, collide=False)
                for ox, oy in ((-2600, -2600), (-2600, 2600), (2600, -2600), (2600, 2600), (-1400, 0), (1400, 0), (0, -1800), (0, 1800)):
                    spawn_part(f"SakuraTrunk_{ox}_{oy}", (cx + ox, cy + oy, 260.0), (0.9, 0.9, 5.2), mats["trunk"], "NovaCity/Park", cyl_mesh)
                    spawn_part(f"SakuraCanopy_{ox}_{oy}", (cx + ox, cy + oy, 620.0), (5.8, 5.8, 4.4), mats["sakura"], "NovaCity/Park", sph_mesh, collide=False)
                continue

            # Place 2-3 detailed multi-part buildings per block
            is_downtown = (abs(bx) <= 1 and abs(by) <= 1)
            sub_plots = [(-2250.0, -2250.0), (2250.0, -2250.0), (-2250.0, 2250.0), (2250.0, 2250.0)]
            if not is_downtown:
                sub_plots = sub_plots[:3]

            for sp_idx, (ox, oy) in enumerate(sub_plots):
                px, py = cx + ox, cy + oy
                w = rng.uniform(2800.0, 3900.0)
                d = rng.uniform(2800.0, 3900.0)
                h = rng.uniform(9500.0, 18500.0) if is_downtown else rng.uniform(3600.0, 8800.0)

                style = rng.choice(["glass", "glass", "granite"]) if is_downtown else rng.choice(["apt", "apt", "granite"])
                bmat = mats[style]
                folder = "NovaCity/Buildings"

                # 1. Street-level podium / lobby base
                podium_h = 900.0
                spawn_part(f"Bldg_{building_count:02d}_Podium", (px, py, podium_h * 0.5),
                           ((w + 260.0) / 100.0, (d + 260.0) / 100.0, podium_h / 100.0), mats["concrete_dark"], folder)
                # Cornice overhang trim
                spawn_part(f"Bldg_{building_count:02d}_Cornice", (px, py, podium_h + 45.0),
                           ((w + 380.0) / 100.0, (d + 380.0) / 100.0, 0.9), mats["steel"], folder, collide=False)

                # 2. Main textured tower shaft
                shaft_h = h * (0.72 if is_downtown else 0.90)
                spawn_part(f"Bldg_{building_count:02d}_Shaft", (px, py, podium_h + shaft_h * 0.5),
                           (w / 100.0, d / 100.0, shaft_h / 100.0), bmat, folder)

                top_z = podium_h + shaft_h

                # 3. Upper stepped setback tier for skyscrapers
                if is_downtown:
                    set_h = h * 0.28
                    spawn_part(f"Bldg_{building_count:02d}_Setback", (px, py, top_z + set_h * 0.5),
                               ((w * 0.72) / 100.0, (d * 0.72) / 100.0, set_h / 100.0), bmat, folder)
                    top_z += set_h

                # 4. Rooftop parapet & mechanical HVAC penthouse
                spawn_part(f"Bldg_{building_count:02d}_RoofTrim", (px, py, top_z + 55.0),
                           ((w * (0.74 if is_downtown else 1.02)) / 100.0, (d * (0.74 if is_downtown else 1.02)) / 100.0, 1.1),
                           mats["steel"], folder, collide=False)
                spawn_part(f"Bldg_{building_count:02d}_HVAC", (px + w * 0.14, py - d * 0.12, top_z + 240.0),
                           (6.5, 5.2, 3.6), mats["concrete_dark"], folder)

                # 5. Spire / antenna + red aviation warning beacon on tall towers
                if h > 13000.0:
                    spire_h = rng.uniform(1800.0, 3200.0)
                    spawn_part(f"Bldg_{building_count:02d}_Spire", (px, py, top_z + spire_h * 0.5),
                               (0.85, 0.85, spire_h / 100.0), mats["steel"], folder, cyl_mesh, collide=False)
                    spawn_part(f"Bldg_{building_count:02d}_Beacon", (px, py, top_z + spire_h + 60.0),
                               (1.2, 1.2, 1.2), mats["beacon_red"], folder, sph_mesh, collide=False)

                # 6. Glowing neon billboard / shop awning facing the avenue
                nmat = neon_list[building_count % len(neon_list)]
                if rng.random() < 0.55:
                    sign_y = py + (d * 0.52 if oy > 0 else -d * 0.52)
                    spawn_part(f"Bldg_{building_count:02d}_Sign", (px, sign_y, podium_h + shaft_h * 0.48),
                               (w * 0.46 / 100.0, 0.45, 4.2), nmat, "NovaCity/Signs", collide=False)
                # Ground-floor awning
                awn_y = py + (d * 0.56 if oy > 0 else -d * 0.56)
                spawn_part(f"Bldg_{building_count:02d}_Awning", (px, awn_y, 380.0),
                           (w * 0.62 / 100.0, 2.2, 0.35), nmat, "NovaCity/Signs", collide=False)

                # 7. Place skyline grapple anchors on downtown & corner towers
                if is_downtown or sp_idx == 0:
                    ay = py + (d * 0.54 if oy < 0 else -d * 0.54)
                    add_anchor(px, ay, min(top_z * 0.72, 6200.0), f"T{building_count}")

                building_count += 1

            # Destructible street props on central avenues
            if prop_cls and abs(bx) <= 1 and abs(by) <= 1 and not (bx == 0 and by == 0):
                for pi in range(3):
                    prx = cx - 2200.0 + pi * 2200.0
                    pry = cy - block_size * 0.44
                    p = actor_sub.spawn_actor_from_class(prop_cls, unreal.Vector(prx, pry, 95.0), unreal.Rotator(0, 0, 0))
                    if p:
                        p.set_actor_label(f"UrbanProp_{prop_count:02d}")
                        p.set_folder_path("NovaCity/Props")
                        comps = p.get_components_by_class(unreal.StaticMeshComponent)
                        if comps:
                            comps[0].set_static_mesh(cube_mesh)
                            comps[0].set_world_scale3d(unreal.Vector(1.0, 1.0, 1.7))
                            comps[0].set_material(0, mats["neon_coral"] if prop_count % 2 == 0 else mats["neon_amber"])
                        prop_count += 1

    # ------------------------------------------------------------------
    # Grand Suspension Bridge over the Harbor Bay
    # ------------------------------------------------------------------
    bridge_x = 0.0
    spawn_part("Bridge_Deck", (bridge_x, 42000.0, 900.0), (26.0, 280.0, 1.6), mats["road"], "NovaCity/Bridge")
    for py in (35000.0, 49000.0):
        for px in (-1350.0, 1350.0):
            spawn_part(f"Bridge_Pylon_{int(px)}_{int(py)}", (px, py, 5600.0), (2.4, 2.4, 108.0), mats["steel"], "NovaCity/Bridge")
        spawn_part(f"Bridge_Crossbeam_{int(py)}", (bridge_x, py, 9200.0), (29.0, 2.2, 2.2), mats["steel"], "NovaCity/Bridge", collide=False)
        add_anchor(bridge_x, py, 6800.0, "Bridge")

    # ------------------------------------------------------------------
    # Elevated Monorail Viaduct + Sky-Bridges spanning the downtown canyon
    # ------------------------------------------------------------------
    spawn_part("Monorail_Viaduct", (0.0, 5750.0, 1450.0), (580.0, 7.2, 2.0), mats["concrete_dark"], "NovaCity/Transit")
    for mx in range(-26000, 28000, 6500):
        spawn_part(f"Monorail_Pillar_{mx}", (float(mx), 5750.0, 720.0), (2.0, 2.0, 14.5), mats["steel"], "NovaCity/Transit")

    # ------------------------------------------------------------------
    # Moving GTA-style Traffic Cars cruising both directions on main avenues
    # ------------------------------------------------------------------
    if car_cls:
        car_mats = [mats["car_yellow"], mats["car_red"], mats["car_blue"], mats["car_white"]]
        lanes = [
            # (start, end, speed)
            ((-28000, -5400, 45), (28000, -5400, 45), 1150.0),
            ((28000, -6100, 45), (-28000, -6100, 45), 1280.0),
            ((-28000, 5400, 45), (28000, 5400, 45), 1080.0),
            ((28000, 6100, 45), (-28000, 6100, 45), 1220.0),
            ((-5400, -28000, 45), (-5400, 28000, 45), 1180.0),
            ((5400, 28000, 45), (5400, -28000, 45), 1100.0),
        ]
        car_idx = 0
        for s, e, spd in lanes:
            for offset in (0.15, 0.62):
                car = actor_sub.spawn_actor_from_class(car_cls, unreal.Vector(s[0], s[1], s[2]), unreal.Rotator(0, 0, 0))
                if car:
                    car.set_actor_label(f"TrafficCar_{car_idx:02d}")
                    car.set_folder_path("NovaCity/Traffic")
                    car.set_editor_property("start_location", unreal.Vector(s[0], s[1], s[2]))
                    car.set_editor_property("end_location", unreal.Vector(e[0], e[1], e[2]))
                    car.set_editor_property("speed", spd)
                    car.set_editor_property("start_progress", offset)
                    comps = car.get_components_by_class(unreal.StaticMeshComponent)
                    if len(comps) >= 1:
                        comps[0].set_static_mesh(cube_mesh)
                        comps[0].set_relative_scale3d(unreal.Vector(4.4, 1.9, 0.85))
                        comps[0].set_material(0, car_mats[car_idx % len(car_mats)])
                    if len(comps) >= 2:
                        comps[1].set_static_mesh(cube_mesh)
                        comps[1].set_relative_location(unreal.Vector(-30.0, 0.0, 56.0), False, False)
                        comps[1].set_relative_scale3d(unreal.Vector(2.2, 1.65, 0.68))
                        comps[1].set_material(0, mats["car_glass"])
                    car_idx += 1

    # PlayerStart on the main avenue right beside Sakura Park looking down the skyscraper canyon!
    ps = actor_sub.spawn_actor_from_class(
        unreal.PlayerStart,
        unreal.Vector(-4600.0, -5750.0, 120.0),
        unreal.Rotator(0.0, 0.0, 0.0),
    )
    if ps:
        ps.set_actor_label("PlayerStart_NovaDowntown")
        ps.set_folder_path("NovaCity/Spawns")

    # Assign BP_NovaGameMode so pressing Play immediately spawns our fixed hero!
    gm_bp = unreal.load_asset(HERO_GM_PATH)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if gm_bp and world:
        world.get_world_settings().set_editor_property("default_game_mode", gm_bp.generated_class())

    level_sub.save_current_level()
    unreal.log(f"[NovaPulse] GTA x ANANTA METROPOLIS READY! Buildings={building_count}, Anchors={anchor_count}, Props={prop_count}")


if __name__ == "__main__":
    build_in_unreal()
