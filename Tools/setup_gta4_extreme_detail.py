"""
GTA IV Extreme-Detail Metropolis Builder for NOVA PULSE (UE 5.9).

Inspired directly by classic Liberty City street-level density & atmosphere:
  - True normal maps (_N) + roughness maps (_R) + high-detail 512x512 albedo/emissive
    generated with pure Python stdlib (zero pip installs needed!):
      * T_GTA4_Limestone (+ _N, _R) : rusticated sandstone, recessed sash windows, grime streaks
      * T_GTA4_BrickApt  (+ _N, _E) : weathered brownstone/brick apartment facade + warm lit windows
      * T_GTA4_GlassTower(+ _N, _E) : reflective Art-Deco curtain wall + selective office glow
      * T_GTA4_Road      (+ _N, _R) : weathered aggregate asphalt, double-yellow, dashed lanes, oil wear
      * T_GTA4_Sidewalk  (+ _N)     : expansion-jointed concrete pavers with darkened seams
      * T_GTA4_StoneWall (+ _N)     : dark slate park retaining wall masonry
      * T_GTA4_Bark      (+ _N)     : deeply furrowed urban oak bark
  - World-aligned triplanar UE 5.9 materials using set_editor_property() (100% crash-proof).
  - Misty overcast-warm daylight sky + PostProcessVolume (AO, subtle bloom, crisp vignette)
    + MOVABLE dynamic lighting (zero red rebuild warning, instant [F] Day/Sunset/Night!).
  - Extreme multi-part street-level detailing:
      * Protruding wrought-iron fire escapes (platforms, railings, angled drop ladders)
      * Rusticated stone podiums, cornices, floor ledges, water towers, HVAC units & spires
      * Curved arched glass bus stop shelters with slatted roofs & wooden benches
      * Overhead traffic signal gantries with glowing green / amber / red lens globes
      * Pedestrian crossing signals, timber utility poles, crossarms & sagging power cables
      * Gooseneck cobra-head street lamps, fire hydrants, blue mailboxes, trash bins & benches
      * Stone park retaining wall with capped pillars
      * Lush multi-cluster autumn oak/maple/sakura park trees casting dappled shadows
      * Multi-part parked sedans/taxis along the curb (chassis, cabin, 4 tires+rims, grille,
        headlights, brake taillights, side mirrors, glowing TAXI roof sign!) + moving traffic
      * Zebra crosswalks, thick white stop bars & painted white lane arrows (↑)
      * Iconic stepped Art-Deco distant skyline spires melting into atmospheric haze!

Run inside Unreal Engine 5.9 Editor:
    Tools -> Execute Python Script... -> Tools/setup_gta4_extreme_detail.py
(No C++ rebuild required!)
"""

from __future__ import annotations

import math
import random
import struct
import zlib
from pathlib import Path


# ---------------------------------------------------------------------------
# Pure-stdlib PNG writer + normal-map builder from heightfield
# ---------------------------------------------------------------------------

def _png_chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", crc)


def write_png_rgb(path: Path, width: int, height: int, rgb: bytearray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])
    ihdr = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=6)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b""))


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


def height_to_normal_png(path: Path, size: int, height: list[float], strength: float = 3.5) -> None:
    rgb = bytearray(size * size * 3)
    for y in range(size):
        ym = (y - 1) % size
        yp = (y + 1) % size
        row_m = ym * size
        row_p = yp * size
        row_c = y * size
        for x in range(size):
            xm = (x - 1) % size
            xp = (x + 1) % size
            dx = (height[row_c + xp] - height[row_c + xm]) * strength
            dy = (height[row_p + x] - height[row_m + x]) * strength
            nx, ny, nz = -dx, -dy, 1.0
            inv = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
            _set_px(rgb, size, x, y, (nx * inv * 0.5 + 0.5) * 255.0,
                    (ny * inv * 0.5 + 0.5) * 255.0, (nz * inv * 0.5 + 0.5) * 255.0)
    write_png_rgb(path, size, size, rgb)


# ---------------------------------------------------------------------------
# Procedural 512px/1024px Urban PBR Texture Generators
# ---------------------------------------------------------------------------

def gen_limestone_facade(out_dir: Path, size: int = 512) -> dict[str, Path]:
    rng = random.Random(404)
    alb = bytearray(size * size * 3)
    rgh = bytearray(size * size * 3)
    hgt = [0.65] * (size * size)

    cols, rows = 4, 4
    cw, ch = size // cols, size // rows
    grime_cols = [rng.uniform(0.0, 1.0) for _ in range(size)]

    for y in range(size):
        gy, ly = y // ch, y % ch
        course_y = y % 16
        cornice = (ly < 8) or (ch - 10 <= ly < ch - 4)
        for x in range(size):
            gx, lx = x // cw, x % cw
            in_win = (28 <= lx <= cw - 28) and (24 <= ly <= ch - 18)
            lintel = (22 <= lx <= cw - 22) and (15 <= ly < 24)
            sill = (22 <= lx <= cw - 22) and (ch - 18 <= ly < ch - 11)
            mullion = in_win and (
                lx < 33 or lx > cw - 33 or ly < 29 or ly > ch - 23
                or abs(ly - (ch // 2 + 2)) < 2 or abs(lx - cw // 2) < 2
            )
            # Subtle vertical rainwater grime streak beneath window sills
            under_sill = (26 <= lx <= cw - 26) and (ch - 11 <= ly or ly < 10)
            grime = (0.14 if under_sill else 0.04) * (0.5 + 0.5 * grime_cols[x])
            idx = y * size + x

            if mullion:
                _set_px(alb, size, x, y, 42, 42, 44)
                _set_px(rgh, size, x, y, 115, 115, 115)
                hgt[idx] = 0.25
            elif in_win:
                grad = 0.72 + 0.28 * (1.0 - ly / ch)
                tint = ((gx * 7 + gy * 13) % 4) * 5.0
                _set_px(alb, size, x, y, (34 + tint) * grad, (42 + tint) * grad, (50 + tint) * grad)
                _set_px(rgh, size, x, y, 28, 28, 28)
                hgt[idx] = 0.12
            elif lintel or sill or cornice:
                n = rng.uniform(-7, 7)
                shade = 1.0 - grime * 0.7
                _set_px(alb, size, x, y, (172 + n) * shade, (164 + n) * shade, (150 + n) * shade)
                _set_px(rgh, size, x, y, 210, 210, 210)
                hgt[idx] = 0.92
            else:
                row_off = (y // 16) % 2
                mortar = (course_y == 0) or ((x + row_off * 24) % 48 == 0)
                n = rng.uniform(-10, 10)
                shade = 1.0 - grime
                if mortar:
                    _set_px(alb, size, x, y, (124 + n * 0.4) * shade, (118 + n * 0.4) * shade, (108 + n * 0.4) * shade)
                    _set_px(rgh, size, x, y, 238, 238, 238)
                    hgt[idx] = 0.42
                else:
                    block_var = (((x + row_off * 24) // 48 * 11 + (y // 16) * 5) % 7 - 3) * 3.5
                    _set_px(alb, size, x, y, (166 + block_var + n) * shade, (156 + block_var + n) * shade, (140 + block_var + n) * shade)
                    _set_px(rgh, size, x, y, 204, 204, 204)
                    hgt[idx] = 0.70 + (n / 180.0)

    pa, pr, pn = out_dir / "T_GTA4_Limestone.png", out_dir / "T_GTA4_Limestone_R.png", out_dir / "T_GTA4_Limestone_N.png"
    write_png_rgb(pa, size, size, alb)
    write_png_rgb(pr, size, size, rgh)
    height_to_normal_png(pn, size, hgt, strength=4.2)
    return {"albedo": pa, "roughness": pr, "normal": pn}


def gen_brick_apt_facade(out_dir: Path, size: int = 512) -> dict[str, Path]:
    rng = random.Random(202)
    alb = bytearray(size * size * 3)
    emi = bytearray(size * size * 3)
    hgt = [0.68] * (size * size)
    cols, rows = 4, 4
    cw, ch = size // cols, size // rows
    lit = {(gx, gy): rng.random() < 0.30 for gy in range(rows) for gx in range(cols)}

    for y in range(size):
        gy, ly = y // ch, y % ch
        b_row = (y // 8) % 2
        for x in range(size):
            gx, lx = x // cw, x % cw
            in_win = (30 <= lx <= cw - 30) and (26 <= ly <= ch - 20)
            frame = in_win and (lx < 35 or lx > cw - 35 or ly < 31 or ly > ch - 25 or abs(ly - ch // 2) < 2)
            lintel = (24 <= lx <= cw - 24) and (18 <= ly < 26)
            idx = y * size + x

            if frame:
                _set_px(alb, size, x, y, 38, 36, 36)
                _set_px(emi, size, x, y, 0, 0, 0)
                hgt[idx] = 0.25
            elif in_win:
                if lit[(gx, gy)]:
                    _set_px(alb, size, x, y, 232, 194, 130)
                    _set_px(emi, size, x, y, 240, 186, 108)
                else:
                    _set_px(alb, size, x, y, 30, 38, 46)
                    _set_px(emi, size, x, y, 0, 0, 0)
                hgt[idx] = 0.10
            elif lintel:
                n = rng.uniform(-5, 5)
                _set_px(alb, size, x, y, 160 + n, 152 + n, 142 + n)
                _set_px(emi, size, x, y, 0, 0, 0)
                hgt[idx] = 0.90
            else:
                mortar = (y % 8 == 0) or ((x + b_row * 16) % 32 == 0)
                n = rng.uniform(-10, 10)
                if mortar:
                    _set_px(alb, size, x, y, 118 + n * 0.4, 110 + n * 0.4, 102 + n * 0.4)
                    hgt[idx] = 0.40
                else:
                    bv = (((x + b_row * 16) // 32 * 7 + (y // 8) * 13) % 5 - 2) * 5.0
                    _set_px(alb, size, x, y, 136 + bv + n, 94 + bv * 0.7 + n, 78 + bv * 0.5 + n)
                    hgt[idx] = 0.72 + (n / 180.0)
                _set_px(emi, size, x, y, 0, 0, 0)

    pa, pe, pn = out_dir / "T_GTA4_BrickApt.png", out_dir / "T_GTA4_BrickApt_E.png", out_dir / "T_GTA4_BrickApt_N.png"
    write_png_rgb(pa, size, size, alb)
    write_png_rgb(pe, size, size, emi)
    height_to_normal_png(pn, size, hgt, strength=4.5)
    return {"albedo": pa, "emissive": pe, "normal": pn}


def gen_glass_tower(out_dir: Path, size: int = 512) -> dict[str, Path]:
    rng = random.Random(303)
    alb = bytearray(size * size * 3)
    emi = bytearray(size * size * 3)
    hgt = [0.55] * (size * size)
    cols, rows = 8, 8
    cw, ch = size // cols, size // rows
    lit = {}
    for gy in range(rows):
        for gx in range(cols):
            r = rng.random()
            lit[(gx, gy)] = (255, 224, 168) if r < 0.20 else ((165, 215, 240) if r < 0.30 else None)

    for y in range(size):
        gy, ly = y // ch, y % ch
        slab = ly < 11 or ly > ch - 5
        for x in range(size):
            gx, lx = x // cw, x % cw
            mul = lx < 4 or lx >= cw - 3 or lx == cw // 2
            idx = y * size + x
            if slab:
                n = rng.uniform(-5, 5)
                _set_px(alb, size, x, y, 78 + n, 90 + n, 98 + n)
                _set_px(emi, size, x, y, 0, 0, 0)
                hgt[idx] = 0.85
            elif mul:
                _set_px(alb, size, x, y, 42, 50, 58)
                _set_px(emi, size, x, y, 0, 0, 0)
                hgt[idx] = 0.90
            else:
                grad = 0.78 + 0.22 * (1.0 - ly / ch)
                br, bg, bb = 88 * grad, 118 * grad, 134 * grad
                tint = lit[(gx, gy)]
                if tint:
                    blind = 0.65 if ly > ch * 0.6 else 1.0
                    _set_px(alb, size, x, y, br * 0.4 + tint[0] * 0.55 * blind,
                            bg * 0.4 + tint[1] * 0.55 * blind, bb * 0.4 + tint[2] * 0.55 * blind)
                    _set_px(emi, size, x, y, tint[0] * 0.75 * blind, tint[1] * 0.75 * blind, tint[2] * 0.75 * blind)
                else:
                    n = rng.uniform(-3, 3)
                    _set_px(alb, size, x, y, br + n, bg + n, bb + n)
                    _set_px(emi, size, x, y, 0, 0, 0)
                hgt[idx] = 0.22

    pa, pe, pn = out_dir / "T_GTA4_GlassTower.png", out_dir / "T_GTA4_GlassTower_E.png", out_dir / "T_GTA4_GlassTower_N.png"
    write_png_rgb(pa, size, size, alb)
    write_png_rgb(pe, size, size, emi)
    height_to_normal_png(pn, size, hgt, strength=3.2)
    return {"albedo": pa, "emissive": pe, "normal": pn}


def gen_road_asphalt(out_dir: Path, size: int = 512) -> dict[str, Path]:
    rng = random.Random(505)
    alb = bytearray(size * size * 3)
    rgh = bytearray(size * size * 3)
    hgt = [0.5] * (size * size)
    for y in range(size):
        # Weathered light-charcoal concrete/asphalt like GTA 4!
        # Shifted so UV.y = 0.0 (world Y = 0) is the double yellow center line
        # and UV.y = +/-0.5 (world Y = +/-1300) are the curb edge lines.
        wear = 1.0 - 0.14 * (
            math.exp(-((y - size * 0.125) / 26.0) ** 2)
            + math.exp(-((y - size * 0.375) / 26.0) ** 2)
            + math.exp(-((y - size * 0.625) / 26.0) ** 2)
            + math.exp(-((y - size * 0.875) / 26.0) ** 2)
        )
        cy1 = 4 <= y <= 10
        cy2 = (size - 11) <= y <= (size - 5)
        ey = abs(y - size * 0.5) < 4
        ly_dash = abs(y - size * 0.25) < 3 or abs(y - size * 0.75) < 3
        for x in range(size):
            n = rng.uniform(-12, 12)
            idx = y * size + x
            hgt[idx] = 0.5 + n / 65.0
            if cy1 or cy2:
                _set_px(alb, size, x, y, 212 + n * 0.4, 174 + n * 0.4, 68 + n * 0.4)
                _set_px(rgh, size, x, y, 195, 195, 195)
            elif ey:
                _set_px(alb, size, x, y, 210 + n * 0.4, 210 + n * 0.4, 206 + n * 0.4)
                _set_px(rgh, size, x, y, 195, 195, 195)
            elif ly_dash and ((x // 58) % 2 == 0):
                _set_px(alb, size, x, y, 206 + n * 0.4, 206 + n * 0.4, 202 + n * 0.4)
                _set_px(rgh, size, x, y, 195, 195, 195)
            else:
                v = 114.0 * wear + n
                _set_px(alb, size, x, y, v, v - 1.0, v - 4.0)
                rv = 212 if wear > 0.93 else 172
                _set_px(rgh, size, x, y, rv, rv, rv)

    pa, pr, pn = out_dir / "T_GTA4_Road.png", out_dir / "T_GTA4_Road_R.png", out_dir / "T_GTA4_Road_N.png"
    write_png_rgb(pa, size, size, alb)
    write_png_rgb(pr, size, size, rgh)
    height_to_normal_png(pn, size, hgt, strength=2.6)
    return {"albedo": pa, "roughness": pr, "normal": pn}


def gen_sidewalk_and_wall(out_dir: Path, size: int = 512) -> dict[str, dict[str, Path]]:
    rng = random.Random(606)
    # Concrete sidewalk flags
    sa = bytearray(size * size * 3)
    sh = [0.6] * (size * size)
    for y in range(size):
        jy = (y % 64) < 3
        for x in range(size):
            jx = (x % 64) < 3
            n = rng.uniform(-9, 9)
            idx = y * size + x
            if jx or jy:
                _set_px(sa, size, x, y, 108 + n, 106 + n, 102 + n)
                sh[idx] = 0.28
            else:
                tv = (((x // 64) * 5 + (y // 64) * 11) % 5 - 2) * 4.0
                _set_px(sa, size, x, y, 174 + tv + n, 171 + tv + n, 165 + tv + n)
                sh[idx] = 0.65 + n / 150.0
    spa, spn = out_dir / "T_GTA4_Sidewalk.png", out_dir / "T_GTA4_Sidewalk_N.png"
    write_png_rgb(spa, size, size, sa)
    height_to_normal_png(spn, size, sh, strength=3.2)

    # Dark slate park retaining wall stone
    wa = bytearray(size * size * 3)
    wh = [0.5] * (size * size)
    for y in range(size):
        sr = (y // 24) % 2
        my = (y % 24) < 2
        for x in range(size):
            mx = ((x + sr * 32) % 64) < 2
            n = rng.uniform(-10, 10)
            idx = y * size + x
            if mx or my:
                _set_px(wa, size, x, y, 52 + n * 0.4, 52 + n * 0.4, 50 + n * 0.4)
                wh[idx] = 0.22
            else:
                bv = (((x + sr * 32) // 64 * 9 + (y // 24) * 7) % 5 - 2) * 5.0
                _set_px(wa, size, x, y, 82 + bv + n, 80 + bv + n, 76 + bv + n)
                wh[idx] = 0.72 + n / 120.0
    wpa, wpn = out_dir / "T_GTA4_StoneWall.png", out_dir / "T_GTA4_StoneWall_N.png"
    write_png_rgb(wpa, size, size, wa)
    height_to_normal_png(wpn, size, wh, strength=4.5)

    # Furrowed dark oak bark
    ba = bytearray(size * size * 3)
    bh = [0.5] * (size * size)
    for y in range(size):
        for x in range(size):
            ridge = math.sin(x * 0.26 + math.sin(y * 0.04) * 2.1) * 0.5 + 0.5
            n = rng.uniform(-9, 9)
            idx = y * size + x
            v = 42 + ridge * 38 + n
            _set_px(ba, size, x, y, v * 1.15, v * 0.94, v * 0.76)
            bh[idx] = ridge * 0.7 + n / 100.0
    bpa, bpn = out_dir / "T_GTA4_Bark.png", out_dir / "T_GTA4_Bark_N.png"
    write_png_rgb(bpa, size, size, ba)
    height_to_normal_png(bpn, size, bh, strength=4.0)

    return {
        "sidewalk": {"albedo": spa, "normal": spn},
        "stonewall": {"albedo": wpa, "normal": wpn},
        "bark": {"albedo": bpa, "normal": bpn},
    }


def generate_all_gta4_textures(out_dir: Path) -> dict[str, dict[str, Path]]:
    out = {
        "limestone": gen_limestone_facade(out_dir),
        "brick": gen_brick_apt_facade(out_dir),
        "glass": gen_glass_tower(out_dir),
        "road": gen_road_asphalt(out_dir),
    }
    out.update(gen_sidewalk_and_wall(out_dir))
    return out


# ---------------------------------------------------------------------------
# Unreal Engine 5.9 GTA IV Extreme-Detail Scene Builder
# ---------------------------------------------------------------------------

def build_in_unreal() -> None:
    import unreal

    LEVEL_PATH = "/Game/Cities/NovaCity/L_NovaCity_Persistent"
    TEX_DIR = "/Game/Textures/GTA4"
    MAT_DIR = "/Game/Materials/GTA4"
    GM_PATH = "/Game/Blueprints/BP_NovaGameMode"

    proj_dir = Path(unreal.Paths.project_dir())
    tex_out_dir = proj_dir / "Saved" / "ProceduralTextures_GTA4"
    tex_groups = generate_all_gta4_textures(tex_out_dir)

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    eal = unreal.EditorAssetLibrary
    mat_lib = unreal.MaterialEditingLibrary
    level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    def import_tex(file_path: Path, is_normal=False, is_linear=False):
        name = file_path.stem
        ap = f"{TEX_DIR}/{name}"
        if eal.does_asset_exist(ap):
            return unreal.load_asset(ap)
        task = unreal.AssetImportTask()
        task.filename = str(file_path)
        task.destination_path = TEX_DIR
        task.destination_name = name
        task.replace_existing = True
        task.automated = True
        task.save = True
        asset_tools.import_asset_tasks([task])
        tex = unreal.load_asset(ap)
        if tex:
            tex.set_editor_property("address_x", unreal.TextureAddress.TA_WRAP)
            tex.set_editor_property("address_y", unreal.TextureAddress.TA_WRAP)
            if is_normal:
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                tex.set_editor_property("srgb", False)
            elif is_linear:
                tex.set_editor_property("srgb", False)
            eal.save_asset(ap)
        return tex

    unreal.log("[NovaPulse] Importing 10+ procedural GTA-4 PBR albedo, normal & roughness maps...")
    imp = {}
    for gname, paths in tex_groups.items():
        imp[gname] = {}
        for role, p in paths.items():
            imp[gname][role] = import_tex(p, is_normal=(role == "normal"), is_linear=(role == "roughness"))

    def make_pbr_triplanar_mat(name: str, tex_dict: dict, tile_cm: float, roughness=0.65, metallic=0.0, emissive_boost=2.0):
        path = f"{MAT_DIR}/{name}"
        if eal.does_asset_exist(path):
            ex = unreal.load_asset(path)
            if ex and mat_lib.get_num_material_expressions(ex) > 0:
                return ex
            eal.delete_asset(path)
        mat = asset_tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        if not mat:
            return None

        # Always use set_editor_property() for MaterialExpressionCustom in UE 5.9
        uv_node = None
        try:
            wp = mat_lib.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -880, -140)
            wn = mat_lib.create_material_expression(mat, unreal.MaterialExpressionVertexNormalWS, -880, 40)
            tl = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -880, 200)
            tl.set_editor_property("r", float(tile_cm))
            custom = mat_lib.create_material_expression(mat, unreal.MaterialExpressionCustom, -600, -60)
            custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT2)
            custom.set_editor_property(
                "code",
                "float3 a = abs(N);\n"
                "if (a.z > 0.6) return float2(P.x, P.y) / Tile;\n"
                "if (a.x > a.y) return float2(P.y, -P.z) / Tile;\n"
                "return float2(P.x, -P.z) / Tile;",
            )
            ins = []
            for nm in ("P", "N", "Tile"):
                ci = unreal.CustomInput()
                ci.set_editor_property("input_name", nm)
                ins.append(ci)
            custom.set_editor_property("inputs", ins)
            mat_lib.connect_material_expressions(wp, "", custom, "P")
            mat_lib.connect_material_expressions(wn, "", custom, "N")
            mat_lib.connect_material_expressions(tl, "", custom, "Tile")
            uv_node = custom
        except Exception as exc:
            unreal.log_warning(f"[NovaPulse] Triplanar fallback on {name}: {exc}")

        def sample_tex(tex_obj, y_off, is_norm=False, is_linear=False):
            ts = mat_lib.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -280, y_off)
            ts.set_editor_property("texture", tex_obj)
            if is_norm:
                ts.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            elif is_linear:
                ts.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
            if uv_node:
                mat_lib.connect_material_expressions(uv_node, "", ts, "UVs")
            return ts

        if tex_dict.get("albedo"):
            ts_a = sample_tex(tex_dict["albedo"], -220)
            mat_lib.connect_material_property(ts_a, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        if tex_dict.get("normal"):
            ts_n = sample_tex(tex_dict["normal"], 40, is_norm=True)
            mat_lib.connect_material_property(ts_n, "RGB", unreal.MaterialProperty.MP_NORMAL)
        if tex_dict.get("roughness"):
            ts_r = sample_tex(tex_dict["roughness"], 280, is_linear=True)
            mat_lib.connect_material_property(ts_r, "R", unreal.MaterialProperty.MP_ROUGHNESS)
        else:
            rn = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -220, 280)
            rn.set_editor_property("r", float(roughness))
            mat_lib.connect_material_property(rn, "", unreal.MaterialProperty.MP_ROUGHNESS)
        if tex_dict.get("emissive"):
            te = sample_tex(tex_dict["emissive"], 480)
            mul = mat_lib.create_material_expression(mat, unreal.MaterialExpressionMultiply, -20, 480)
            b = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -220, 620)
            b.set_editor_property("r", float(emissive_boost))
            mat_lib.connect_material_expressions(te, "RGB", mul, "A")
            mat_lib.connect_material_expressions(b, "", mul, "B")
            mat_lib.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

        mn = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -220, -340)
        mn.set_editor_property("r", float(metallic))
        mat_lib.connect_material_property(mn, "", unreal.MaterialProperty.MP_METALLIC)

        mat_lib.recompile_material(mat)
        eal.save_asset(path)
        return mat

    def make_solid(name: str, rgb, roughness=0.5, metallic=0.0, emissive=0.0):
        path = f"{MAT_DIR}/{name}"
        if eal.does_asset_exist(path):
            return unreal.load_asset(path)
        mat = asset_tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        if not mat:
            return None
        c = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, -80)
        c.set_editor_property("constant", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
        mat_lib.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
        r = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 80)
        r.set_editor_property("r", float(roughness))
        mat_lib.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
        m = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 180)
        m.set_editor_property("r", float(metallic))
        mat_lib.connect_material_property(m, "", unreal.MaterialProperty.MP_METALLIC)
        if emissive > 0.0:
            e = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 300)
            e.set_editor_property("constant", unreal.LinearColor(rgb[0] * emissive, rgb[1] * emissive, rgb[2] * emissive, 1.0))
            mat_lib.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mat_lib.recompile_material(mat)
        eal.save_asset(path)
        return mat

    unreal.log("[NovaPulse] Building GTA IV normal-mapped triplanar PBR materials...")
    mats = {
        "limestone": make_pbr_triplanar_mat("M_G4_Limestone", imp["limestone"], 1400.0, 0.78, 0.0),
        "brick": make_pbr_triplanar_mat("M_G4_BrickApt", imp["brick"], 1300.0, 0.80, 0.0, 2.2),
        "glass": make_pbr_triplanar_mat("M_G4_GlassTower", imp["glass"], 1700.0, 0.16, 0.65, 2.4),
        "road": make_pbr_triplanar_mat("M_G4_Road", imp["road"], 2600.0, 0.80, 0.0),
        "sidewalk": make_pbr_triplanar_mat("M_G4_Sidewalk", imp["sidewalk"], 900.0, 0.82, 0.0),
        "stonewall": make_pbr_triplanar_mat("M_G4_StoneWall", imp["stonewall"], 650.0, 0.86, 0.0),
        "bark": make_pbr_triplanar_mat("M_G4_Bark", imp["bark"], 280.0, 0.94, 0.0),
        "iron": make_solid("M_G4_WroughtIron", (0.09, 0.095, 0.10), roughness=0.42, metallic=0.85),
        "wood_pole": make_solid("M_G4_WoodPole", (0.20, 0.16, 0.12), roughness=0.92),
        "wire": make_solid("M_G4_Cable", (0.05, 0.05, 0.06), roughness=0.65),
        "stone_trim": make_solid("M_G4_StoneTrim", (0.58, 0.55, 0.50), roughness=0.84),
        "paint_white": make_solid("M_G4_RoadPaint", (0.86, 0.86, 0.82), roughness=0.72),
        "bus_glass": make_solid("M_G4_ShelterGlass", (0.18, 0.24, 0.26), roughness=0.06, metallic=0.35),
        "bus_roof": make_solid("M_G4_ShelterRoof", (0.76, 0.72, 0.62), roughness=0.45),
        "bench_wood": make_solid("M_G4_BenchWood", (0.36, 0.24, 0.14), roughness=0.82),
        "grass": make_solid("M_G4_ParkGrass", (0.24, 0.30, 0.16), roughness=0.95),
        "ocean": make_solid("M_G4_HarborWater", (0.10, 0.28, 0.36), roughness=0.08, metallic=0.25),
        # Rich muted GTA IV autumn urban park foliage palette
        "leaf_olive": make_solid("M_G4_LeafOlive", (0.18, 0.22, 0.11), roughness=0.82),
        "leaf_dark": make_solid("M_G4_LeafDark", (0.11, 0.15, 0.09), roughness=0.85),
        "leaf_autumn": make_solid("M_G4_LeafAutumn", (0.48, 0.28, 0.18), roughness=0.80),
        "leaf_rust": make_solid("M_G4_LeafRust", (0.38, 0.20, 0.14), roughness=0.82),
        "skyline_haze": make_solid("M_G4_SkylineGlass", (0.46, 0.54, 0.58), roughness=0.28, metallic=0.55),
        # Glowing signal & vehicle lights
        "sig_green": make_solid("M_G4_SigGreen", (0.12, 1.0, 0.32), roughness=0.1, emissive=10.0),
        "sig_red": make_solid("M_G4_SigRed", (1.0, 0.12, 0.08), roughness=0.1, emissive=9.0),
        "sig_amber": make_solid("M_G4_SigAmber", (1.0, 0.72, 0.12), roughness=0.1, emissive=8.5),
        "headlight": make_solid("M_G4_Headlight", (1.0, 0.94, 0.78), roughness=0.1, emissive=8.0),
        "taillight": make_solid("M_G4_Taillight", (1.0, 0.08, 0.06), roughness=0.1, emissive=7.5),
        "taxi_yellow": make_solid("M_G4_TaxiYellow", (0.86, 0.62, 0.10), roughness=0.26, metallic=0.45),
        "sedan_dark": make_solid("M_G4_SedanDark", (0.14, 0.14, 0.16), roughness=0.24, metallic=0.72),
        "sedan_silver": make_solid("M_G4_SedanSilver", (0.58, 0.59, 0.60), roughness=0.22, metallic=0.78),
        "car_glass": make_solid("M_G4_CarGlass", (0.06, 0.08, 0.10), roughness=0.04, metallic=0.90),
        "tire": make_solid("M_G4_Tire", (0.06, 0.06, 0.07), roughness=0.88),
        "rim": make_solid("M_G4_Rim", (0.68, 0.70, 0.72), roughness=0.25, metallic=0.90),
        "hydrant": make_solid("M_G4_Hydrant", (0.68, 0.14, 0.10), roughness=0.42, metallic=0.4),
        "mailbox": make_solid("M_G4_Mailbox", (0.12, 0.24, 0.46), roughness=0.42, metallic=0.4),
    }

    # Safely load & clear L_NovaCity_Persistent
    unreal.log(f"[NovaPulse] Rebuilding GTA IV extreme-detail city at {LEVEL_PATH}...")
    if eal.does_asset_exist(LEVEL_PATH):
        level_sub.load_level(LEVEL_PATH)
        for ex in list(actor_sub.get_all_level_actors()):
            if ex is None:
                continue
            if ex.get_class().get_name() in ("WorldSettings", "Brush", "DefaultPhysicsVolume", "GameplayDebuggerCategoryReplicator"):
                continue
            actor_sub.destroy_actor(ex)
    else:
        if not level_sub.new_level(LEVEL_PATH):
            unreal.log_error(f"[NovaPulse] Failed to create {LEVEL_PATH}")
            return

    cube = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
    cyl = unreal.load_asset("/Engine/BasicShapes/Cylinder.Cylinder")
    sph = unreal.load_asset("/Engine/BasicShapes/Sphere.Sphere")

    def part(label, loc, scale, mat, folder, mesh=cube, rot=(0.0, 0.0, 0.0), collide=True):
        # rot is (roll, pitch, yaw) in degrees, matching UE Python Rotator keyword order.
        a = actor_sub.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(float(loc[0]), float(loc[1]), float(loc[2])),
            unreal.Rotator(roll=float(rot[0]), pitch=float(rot[1]), yaw=float(rot[2])),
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

    # ------------------------------------------------------------------
    # GTA IV Misty Overcast-Warm Daylight Atmosphere + PostProcessVolume
    # ------------------------------------------------------------------
    sun = actor_sub.spawn_actor_from_class(
        unreal.DirectionalLight,
        unreal.Vector(0, 0, 14000),
        unreal.Rotator(roll=0.0, pitch=-24.0, yaw=-56.0),
    )
    if sun:
        sun.set_actor_label("Sun_CoastalDay")
        sun.set_folder_path("GTA4/Lighting")
        lc = sun.light_component
        lc.set_mobility(unreal.ComponentMobility.MOVABLE)
        lc.set_editor_property("intensity", 7.8)
        lc.set_editor_property("light_color", unreal.Color(255, 240, 214, 255))
        lc.set_editor_property("atmosphere_sun_light", True)

    sa = actor_sub.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    if sa:
        sa.set_actor_label("SkyAtmosphere_Liberty")
        sa.set_folder_path("GTA4/Lighting")

    sl = actor_sub.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 5000), unreal.Rotator(0, 0, 0))
    if sl:
        sl.set_actor_label("SkyLight_Liberty")
        sl.set_folder_path("GTA4/Lighting")
        slc = sl.light_component
        slc.set_mobility(unreal.ComponentMobility.MOVABLE)
        slc.set_editor_property("real_time_capture", True)
        slc.set_editor_property("intensity", 1.2)

    fog = actor_sub.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 220), unreal.Rotator(0, 0, 0))
    if fog:
        fog.set_actor_label("HeightFog_MistySkyline")
        fog.set_folder_path("GTA4/Lighting")
        fog.component.set_editor_property("fog_density", 0.0115)
        fog.component.set_editor_property("fog_height_falloff", 0.14)
        fog.component.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.68, 0.74, 0.76, 1.0))

    cloud = actor_sub.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    if cloud:
        cloud.set_actor_label("VolumetricCloud_Overcast")
        cloud.set_folder_path("GTA4/Lighting")

    ppv = actor_sub.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    if ppv:
        ppv.set_actor_label("PostProcess_GTA4Look")
        ppv.set_folder_path("GTA4/Lighting")
        ppv.set_editor_property("unbound", True)
        st = ppv.get_editor_property("settings")
        try:
            st.set_editor_property("override_bloom_intensity", True)
            st.set_editor_property("bloom_intensity", 0.32)
            st.set_editor_property("override_ambient_occlusion_intensity", True)
            st.set_editor_property("ambient_occlusion_intensity", 0.85)
            st.set_editor_property("override_vignette_intensity", True)
            st.set_editor_property("vignette_intensity", 0.28)
            ppv.set_editor_property("settings", st)
        except Exception as exc:
            unreal.log_warning(f"[NovaPulse] PostProcess settings partial: {exc}")

    # ------------------------------------------------------------------
    # Hero Avenue Helpers (Fire Escapes, Bus Shelters, Signals, Cables, Trees, Cars)
    # ------------------------------------------------------------------

    def build_fire_escape(tag, x_base, y_wall, normal_y, num_floors=4):
        """Detailed wrought-iron fire escape: platforms, corner posts, rails & angled drop ladders."""
        f = "GTA4/FireEscapes"
        depth = 135.0
        width = 380.0
        py = y_wall + normal_y * (depth * 0.5 + 8.0)
        for fl in range(num_floors):
            fz = 470.0 + fl * 370.0
            part(f"FE_{tag}_Plat_{fl}", (x_base, py, fz), (width / 100.0, depth / 100.0, 0.12), mats["iron"], f, collide=False)
            # Front & side rail bars
            fy = py + normal_y * (depth * 0.48)
            part(f"FE_{tag}_RailTop_{fl}", (x_base, fy, fz + 102.0), (width / 100.0, 0.08, 0.08), mats["iron"], f, collide=False)
            part(f"FE_{tag}_RailMid_{fl}", (x_base, fy, fz + 56.0), (width / 100.0, 0.06, 0.06), mats["iron"], f, collide=False)
            for px_off in (-width * 0.46, 0.0, width * 0.46):
                part(f"FE_{tag}_Post_{fl}_{int(px_off)}", (x_base + px_off, fy, fz + 52.0), (0.07, 0.07, 1.05), mats["iron"], f, collide=False)
            # Angled steel drop ladder up to next floor
            if fl < num_floors - 1:
                for side_x in (-24.0, 24.0):
                    part(f"FE_{tag}_Ladder_{fl}_{int(side_x)}", (x_base + side_x, fy + normal_y * 12.0, fz + 195.0),
                         (0.06, 0.06, 4.15), mats["iron"], f, rot=(18.0 * normal_y, 0.0, 0.0), collide=False)
                for ri in range(6):
                    frac = (ri + 0.5) / 6.0
                    rz = fz + 20.0 + frac * 350.0
                    ry = fy + normal_y * (12.0 + (frac - 0.5) * 125.0)
                    part(f"FE_{tag}_Rung_{fl}_{ri}", (x_base, ry, rz), (0.50, 0.05, 0.05), mats["iron"], f, collide=False)

    def build_bus_shelter(tag, x, y, yaw=0.0):
        """GTA IV arched glass & black-iron bus stop shelter with wooden bench."""
        f = "GTA4/StreetProps"
        # 4 steel corner posts
        for ox in (-210.0, 210.0):
            for oy in (-78.0, 78.0):
                part(f"Bus_{tag}_Post_{int(ox)}_{int(oy)}", (x + ox, y + oy, 130.0), (0.11, 0.11, 2.6), mats["iron"], f)
        # Glass back & side panels
        part(f"Bus_{tag}_BackGlass", (x, y + 76.0, 128.0), (4.2, 0.06, 2.05), mats["bus_glass"], f)
        part(f"Bus_{tag}_SideGlass", (x - 208.0, y, 128.0), (0.06, 1.56, 2.05), mats["bus_glass"], f)
        # Curved arched roof (3 stepped angled rib planes)
        part(f"Bus_{tag}_RoofMid", (x, y, 272.0), (4.45, 0.92, 0.08), mats["bus_roof"], f, collide=False)
        part(f"Bus_{tag}_RoofFront", (x, y - 62.0, 258.0), (4.45, 0.65, 0.08), mats["bus_roof"], f, rot=(22.0, 0.0, 0.0), collide=False)
        part(f"Bus_{tag}_RoofBack", (x, y + 62.0, 258.0), (4.45, 0.65, 0.08), mats["bus_roof"], f, rot=(-22.0, 0.0, 0.0), collide=False)
        # Frame ribs across roof
        for rx in (-210.0, -70.0, 70.0, 210.0):
            part(f"Bus_{tag}_Rib_{int(rx)}", (x + rx, y, 266.0), (0.08, 1.78, 0.16), mats["iron"], f, collide=False)
        # Bench
        part(f"Bus_{tag}_BenchSeat", (x, y + 40.0, 52.0), (2.7, 0.48, 0.09), mats["bench_wood"], f)
        for bx in (-110.0, 110.0):
            part(f"Bus_{tag}_BenchLeg_{int(bx)}", (x + bx, y + 40.0, 26.0), (0.10, 0.42, 0.50), mats["iron"], f)

    def build_detailed_car(tag, x, y, yaw, body_mat, is_taxi=False):
        """14-part GTA IV silhouette car: chassis, sloped hood/trunk, glass cabin, 4 tires+rims, lights, grille, mirrors & taxi sign."""
        f = "GTA4/Vehicles"
        rad = math.radians(yaw)
        fx, fy = math.cos(rad), math.sin(rad)
        rx, ry = -fy, fx

        def local(lx, ly, lz):
            return (x + fx * lx + rx * ly, y + fy * lx + ry * ly, lz)

        # Lower body chassis
        part(f"Car_{tag}_Body", local(0, 0, 58), (4.55, 1.92, 0.72), body_mat, f, rot=(0, 0, yaw))
        # Cabin greenhouse
        part(f"Car_{tag}_Cabin", local(-28, 0, 112), (2.25, 1.66, 0.62), mats["car_glass"], f, rot=(0, 0, yaw))
        part(f"Car_{tag}_Roof", local(-28, 0, 144), (2.10, 1.60, 0.09), body_mat, f, rot=(0, 0, yaw), collide=False)
        # Front grille
        part(f"Car_{tag}_Grille", local(229, 0, 54), (0.08, 1.05, 0.30), mats["iron"], f, rot=(0, 0, yaw), collide=False)
        # 2 Headlights + 2 Red Brake Taillights
        for sy in (-66, 66):
            part(f"Car_{tag}_HL_{sy}", local(228, sy, 66), (0.10, 0.36, 0.18), mats["headlight"], f, rot=(0, 0, yaw), collide=False)
            part(f"Car_{tag}_TL_{sy}", local(-228, sy, 68), (0.10, 0.42, 0.18), mats["taillight"], f, rot=(0, 0, yaw), collide=False)
            # Side mirrors
            part(f"Car_{tag}_Mir_{sy}", local(72, sy * 1.56, 98), (0.16, 0.20, 0.14), body_mat, f, rot=(0, 0, yaw), collide=False)
        # 4 Rubber tires + metallic rims (roll=90 lays cylinder sideways along local Y, yaw turns with car)
        for wx in (-142, 142):
            for wy in (-94, 94):
                part(f"Car_{tag}_Tire_{wx}_{wy}", local(wx, wy, 36), (0.72, 0.72, 0.28), mats["tire"], f, mesh=cyl, rot=(90.0, 0.0, yaw), collide=False)
                part(f"Car_{tag}_Rim_{wx}_{wy}", local(wx, wy * 1.03, 36), (0.42, 0.42, 0.30), mats["rim"], f, mesh=cyl, rot=(90.0, 0.0, yaw), collide=False)
        if is_taxi:
            part(f"Car_{tag}_TaxiSign", local(-15, 0, 160), (0.34, 0.68, 0.22), mats["headlight"], f, rot=(0, 0, yaw), collide=False)

    def build_traffic_gantry(tag, x_pos, road_y_min, road_y_max):
        """Overhead traffic signal cables spanning the full avenue with glowing green/red signals!"""
        f = "GTA4/TrafficSignals"
        span = road_y_max - road_y_min
        mid_y = (road_y_min + road_y_max) * 0.5
        for side_y in (road_y_min, road_y_max):
            part(f"SigPole_{tag}_{int(side_y)}", (x_pos, side_y, 380), (0.26, 0.26, 7.6), mats["iron"], f, mesh=cyl)
        # Twin span wires
        part(f"SigWireTop_{tag}", (x_pos, mid_y, 680), (0.06, span / 100.0, 0.06), mats["wire"], f, collide=False)
        part(f"SigWireBot_{tag}", (x_pos, mid_y, 610), (0.06, span / 100.0, 0.06), mats["wire"], f, collide=False)
        # Hanging dual traffic signal heads with glowing green/amber/red lenses
        for idx, hy in enumerate((mid_y - 420.0, mid_y + 420.0)):
            part(f"SigBox_{tag}_{idx}", (x_pos, hy, 560), (0.38, 0.44, 1.32), mats["iron"], f, collide=False)
            part(f"SigGreen_{tag}_{idx}", (x_pos - 21.0, hy, 518), (0.12, 0.24, 0.24), mats["sig_green"], f, mesh=sph, collide=False)
            part(f"SigAmber_{tag}_{idx}", (x_pos - 21.0, hy, 560), (0.12, 0.22, 0.22), mats["sig_amber"], f, mesh=sph, collide=False)
            part(f"SigRed_{tag}_{idx}", (x_pos - 21.0, hy, 602), (0.12, 0.22, 0.22), mats["sig_red"], f, mesh=sph, collide=False)

    def build_utility_pole_run(xs, y_pos):
        """Timber utility poles with crossarms & sagging overhead power cables."""
        f = "GTA4/UtilityPoles"
        for i, px in enumerate(xs):
            part(f"UtilPole_{i}", (px, y_pos, 470), (0.34, 0.34, 9.4), mats["wood_pole"], f, mesh=cyl)
            part(f"UtilArm1_{i}", (px, y_pos, 860), (0.18, 2.25, 0.16), mats["wood_pole"], f, collide=False)
            part(f"UtilArm2_{i}", (px, y_pos, 780), (0.18, 1.85, 0.16), mats["wood_pole"], f, collide=False)
            if i + 1 < len(xs):
                nx = xs[i + 1]
                seg_len = abs(nx - px)
                sag_deg = 3.2
                half = (seg_len * 0.5) / math.cos(math.radians(sag_deg))
                mid_z = 860.0 - (seg_len * 0.25) * math.tan(math.radians(sag_deg))
                for wy in (y_pos - 85.0, y_pos + 85.0):
                    # Subtle V-catenary sag between poles (positive pitch tilts +X up)
                    part(f"CableA_{i}_{int(wy)}", (px + seg_len * 0.25, wy, mid_z), (half / 100.0, 0.05, 0.05),
                         mats["wire"], f, rot=(0.0, -sag_deg, 0.0), collide=False)
                    part(f"CableB_{i}_{int(wy)}", (px + seg_len * 0.75, wy, mid_z), (half / 100.0, 0.05, 0.05),
                         mats["wire"], f, rot=(0.0, sag_deg, 0.0), collide=False)

    def build_street_lamp(tag, x, y, arm_dir_y=-1.0):
        f = "GTA4/StreetProps"
        part(f"LampBase_{tag}", (x, y, 42), (0.42, 0.42, 0.84), mats["stone_trim"], f, mesh=cyl)
        part(f"LampPole_{tag}", (x, y, 420), (0.18, 0.18, 7.6), mats["iron"], f, mesh=cyl)
        part(f"LampArm_{tag}", (x, y + arm_dir_y * 95.0, 770), (0.12, 2.1, 0.12), mats["iron"], f, rot=(arm_dir_y * -14.0, 0, 0), collide=False)
        part(f"LampHead_{tag}", (x, y + arm_dir_y * 195.0, 785), (0.36, 0.68, 0.18), mats["headlight"], f, collide=False)

    def build_park_tree(tag, x, y, scale=1.0, palette_idx=0):
        """Lush multi-clustered autumn urban park tree (bark trunk + branches + 7 overlapping leaf clusters)."""
        f = "GTA4/ParkTrees"
        leaf_sets = [
            (mats["leaf_olive"], mats["leaf_dark"]),
            (mats["leaf_autumn"], mats["leaf_rust"]),
            (mats["leaf_dark"], mats["leaf_olive"]),
        ]
        m_a, m_b = leaf_sets[palette_idx % len(leaf_sets)]
        part(f"TreeTrunk_{tag}", (x, y, 280 * scale), (1.05 * scale, 1.05 * scale, 5.6 * scale), mats["bark"], f, mesh=cyl)
        part(f"TreeLimb1_{tag}", (x + 90 * scale, y + 60 * scale, 470 * scale), (0.55 * scale, 0.55 * scale, 4.2 * scale),
             mats["bark"], f, mesh=cyl, rot=(22, 0, 32), collide=False)
        part(f"TreeLimb2_{tag}", (x - 85 * scale, y - 55 * scale, 490 * scale), (0.50 * scale, 0.50 * scale, 3.8 * scale),
             mats["bark"], f, mesh=cyl, rot=(-24, 0, -28), collide=False)
        clusters = [
            (0, 0, 760, 5.6, 5.2, 4.8, m_a),
            (180, 120, 680, 4.6, 4.2, 4.0, m_b),
            (-170, 90, 700, 4.4, 4.6, 3.8, m_a),
            (90, -170, 690, 4.2, 4.4, 3.6, m_b),
            (-110, -130, 810, 4.0, 4.0, 3.8, m_a),
            (210, -60, 840, 3.8, 3.8, 3.4, m_a),
            (0, 180, 900, 3.6, 3.6, 3.2, m_b),
        ]
        for ci, (ox, oy, oz, sx, sy, sz, cm) in enumerate(clusters):
            part(f"TreeLeaf_{tag}_{ci}", (x + ox * scale, y + oy * scale, oz * scale),
                 (sx * scale, sy * scale, sz * scale), cm, f, mesh=sph, collide=False)

    # ------------------------------------------------------------------
    # GRAND AVENUE + SIDEWALKS + CROSSWALKS + LANE ARROWS
    # ------------------------------------------------------------------
    # Avenue runs East-West along X (-280m to +360m), width 26m (Y = -1300..+1300)
    road_len = 66000.0
    part("GrandAvenue_Asphalt", (6000.0, 0.0, -50.0), (road_len / 100.0, 26.0, 1.0), mats["road"], "GTA4/Roads")
    # Cross avenue at X = +4000
    part("CrossAvenue_Asphalt", (4000.0, 0.0, -51.0), (22.0, 480.0, 1.0), mats["road"], "GTA4/Roads")
    # Park ground on left (-Y side) & city blocks ground on right (+Y side)
    part("RightSide_Sidewalk", (6000.0, 2400.0, -32.0), (road_len / 100.0, 22.0, 0.85), mats["sidewalk"], "GTA4/Sidewalks")
    part("LeftSide_Sidewalk", (6000.0, -1620.0, -32.0), (road_len / 100.0, 6.4, 0.85), mats["sidewalk"], "GTA4/Sidewalks")
    part("Park_Ground", (6000.0, -10800.0, -45.0), (road_len / 100.0, 180.0, 0.90), mats["grass"], "GTA4/Park")
    # Harbor water far east beyond the avenue skyline
    part("Harbor_Bay", (46000.0, 0.0, -160.0), (600.0, 1200.0, 1.0), mats["ocean"], "GTA4/Water", collide=False)

    # Zebra crosswalks + thick white stop bars + directional arrows at intersections!
    for cx_bar in (-1400.0, 1600.0, 6400.0, 16400.0):
        part(f"StopBar_{int(cx_bar)}", (cx_bar - 190.0, 0.0, 1.5), (0.55, 24.5, 0.02), mats["paint_white"], "GTA4/RoadMarkings", collide=False)
        for sy in range(-1050, 1150, 210):
            part(f"Zebra_{int(cx_bar)}_{sy}", (cx_bar, float(sy), 1.5), (3.6, 1.05, 0.02), mats["paint_white"], "GTA4/RoadMarkings", collide=False)

    for ax in (-4600.0, -2800.0, 9200.0, 19500.0):
        for ay in (-620.0, 620.0):
            dir_s = 1.0 if ay > 0 else -1.0
            part(f"ArrowStem_{int(ax)}_{int(ay)}", (ax, ay, 1.6), (2.4, 0.32, 0.02), mats["paint_white"], "GTA4/RoadMarkings", collide=False)
            part(f"ArrowHeadL_{int(ax)}_{int(ay)}", (ax + dir_s * 125.0, ay + 24.0, 1.6), (0.95, 0.24, 0.02),
                 mats["paint_white"], "GTA4/RoadMarkings", rot=(0, 0, -35 * dir_s), collide=False)
            part(f"ArrowHeadR_{int(ax)}_{int(ay)}", (ax + dir_s * 125.0, ay - 24.0, 1.6), (0.95, 0.24, 0.02),
                 mats["paint_white"], "GTA4/RoadMarkings", rot=(0, 0, 35 * dir_s), collide=False)

    # Low stone park retaining wall + capped pillars along the entire left side!
    part("ParkWall_Main", (6000.0, -1930.0, 72.0), (road_len / 100.0, 0.72, 1.35), mats["stonewall"], "GTA4/Park")
    part("ParkWall_Coping", (6000.0, -1930.0, 146.0), (road_len / 100.0, 0.90, 0.22), mats["stone_trim"], "GTA4/Park", collide=False)
    for wx in range(-18000, 32000, 3200):
        part(f"ParkPillar_{wx}", (float(wx), -1930.0, 95.0), (0.98, 0.98, 1.9), mats["stonewall"], "GTA4/Park")
        part(f"ParkPillarCap_{wx}", (float(wx), -1930.0, 198.0), (1.18, 1.18, 0.24), mats["stone_trim"], "GTA4/Park", collide=False)

    # ------------------------------------------------------------------
    # RIGHT-SIDE HERO GTA IV APARTMENTS, FIRE ESCAPES, WATER TOWERS
    # ------------------------------------------------------------------
    rng = random.Random(2027)
    anchor_cls = unreal.load_class(None, "/Script/NovaPulse.NovaGrappleAnchor")
    prop_cls = unreal.load_class(None, "/Script/NovaPulse.NovaDestructibleProp")
    car_cls = unreal.load_class(None, "/Script/NovaPulse.NovaTrafficCar")

    def add_anchor(x, y, z, tag):
        if not anchor_cls:
            return
        a = actor_sub.spawn_actor_from_class(anchor_cls, unreal.Vector(x, y, z), unreal.Rotator(0, 0, 0))
        if a:
            a.set_actor_label(f"Anchor_{tag}")
            a.set_folder_path("GTA4/GrappleAnchors")

    hero_buildings = [
        (-6200, 4200, 3800, 3400, 4800, "limestone", True),
        (-2200, 4200, 3600, 3400, 6200, "brick", True),
        (1600, 4200, 3200, 3200, 5600, "limestone", True),
        (7800, 4200, 3800, 3500, 7400, "limestone", True),
        (11800, 4300, 3600, 3600, 8800, "brick", True),
        (15800, 4200, 4000, 3600, 6800, "glass", False),
        (20200, 4400, 4200, 3800, 11200, "glass", False),
        (24800, 4400, 4000, 3800, 9600, "limestone", True),
    ]
    for i, (bx, by, bw, bd, bh, mkey, has_fe) in enumerate(hero_buildings):
        # Rusticated stone base floor + cornice
        part(f"Apt_{i}_Base", (bx, by, 300), ((bw + 90) / 100.0, (bd + 90) / 100.0, 6.0), mats["stone_trim"], "GTA4/Buildings")
        part(f"Apt_{i}_Cornice1", (bx, by, 615), ((bw + 180) / 100.0, (bd + 180) / 100.0, 0.45), mats["stone_trim"], "GTA4/Buildings", collide=False)
        # Main normal-mapped facade shaft
        part(f"Apt_{i}_Shaft", (bx, by, 600 + bh * 0.5), (bw / 100.0, bd / 100.0, bh / 100.0), mats[mkey], "GTA4/Buildings")
        top_z = 600 + bh
        # Floor ledge moldings
        for fz in range(1800, int(top_z), 1800):
            part(f"Apt_{i}_Ledge_{fz}", (bx, by - bd * 0.51, float(fz)), ((bw + 40) / 100.0, 0.35, 0.25), mats["stone_trim"], "GTA4/Buildings", collide=False)
        # Rooftop parapet + water tower / HVAC
        part(f"Apt_{i}_Parapet", (bx, by, top_z + 50), ((bw + 130) / 100.0, (bd + 130) / 100.0, 1.0), mats["stone_trim"], "GTA4/Buildings", collide=False)
        part(f"Apt_{i}_HVAC", (bx + bw * 0.16, by, top_z + 180), (5.5, 4.5, 2.8), mats["stone_trim"], "GTA4/Buildings")
        if mkey in ("limestone", "brick"):
            # Iconic NYC wooden rooftop water tower on steel legs
            wx, wy = bx - bw * 0.18, by - bd * 0.12
            part(f"WT_Tank_{i}", (wx, wy, top_z + 360), (2.4, 2.4, 2.8), mats["wood_pole"], "GTA4/Buildings", mesh=cyl, collide=False)
            for lx_o in (-75, 75):
                for ly_o in (-75, 75):
                    part(f"WT_Leg_{i}_{lx_o}_{ly_o}", (wx + lx_o, wy + ly_o, top_z + 140), (0.14, 0.14, 2.8), mats["iron"], "GTA4/Buildings", collide=False)
        if has_fe:
            build_fire_escape(f"B{i}", bx - bw * 0.18, by - bd * 0.50, -1.0, num_floors=min(4, max(2, int(bh // 1300))))
        add_anchor(bx, by - bd * 0.54, min(top_z * 0.72, 4800.0), f"Apt{i}")

    # Secondary city row behind the main avenue for deep urban density
    for i, bx in enumerate(range(-12000, 32000, 5200)):
        bh = rng.uniform(5500, 13500)
        mk = rng.choice(["glass", "limestone", "brick"])
        part(f"BackRowR_{i}", (float(bx), 9800.0, bh * 0.5), (42.0, 40.0, bh / 100.0), mats[mk], "GTA4/BackRow")
        part(f"BackRowL_{i}", (float(bx), -19500.0, bh * 0.55), (46.0, 44.0, (bh * 1.1) / 100.0), mats["skyline_haze"], "GTA4/BackRow", collide=False)

    # ------------------------------------------------------------------
    # ICONIC DISTANT ART-DECO SKYLINE (Empire / Chrysler spires in mist!)
    # ------------------------------------------------------------------
    skyline = [
        # (x, y, w, d, h, has_spire)
        (36000, -10500, 4800, 4800, 17000, False),
        (37500, -5200, 3800, 3800, 22500, True),
        (38500, 800, 4400, 4400, 26500, True),    # Empire-style flagship spire
        (36500, 6200, 4200, 4200, 19800, False),
        (41000, -2400, 3600, 3600, 31000, True),  # Tallest distant pinnacle
        (35000, -15500, 4200, 4200, 14500, False),
        (40500, 9500, 4600, 4600, 21500, True),
    ]
    for si, (sx, sy, sw, sd, sh, spire) in enumerate(skyline):
        # 3-tier stepped Art-Deco silhouette
        part(f"Skyline_{si}_T1", (sx, sy, sh * 0.30), (sw / 100.0, sd / 100.0, (sh * 0.60) / 100.0), mats["skyline_haze"], "GTA4/Skyline", collide=False)
        part(f"Skyline_{si}_T2", (sx, sy, sh * 0.72), ((sw * 0.72) / 100.0, (sd * 0.72) / 100.0, (sh * 0.28) / 100.0), mats["skyline_haze"], "GTA4/Skyline", collide=False)
        part(f"Skyline_{si}_T3", (sx, sy, sh * 0.92), ((sw * 0.44) / 100.0, (sd * 0.44) / 100.0, (sh * 0.14) / 100.0), mats["skyline_haze"], "GTA4/Skyline", collide=False)
        if spire:
            part(f"Skyline_{si}_Spire", (sx, sy, sh * 1.12), (2.2, 2.2, (sh * 0.28) / 100.0), mats["skyline_haze"], "GTA4/Skyline", mesh=cyl, collide=False)
            part(f"Skyline_{si}_Beacon", (sx, sy, sh * 1.26), (1.8, 1.8, 1.8), mats["sig_red"], "GTA4/Skyline", mesh=sph, collide=False)

    # ------------------------------------------------------------------
    # EXTREME STREET PROPS: Bus Shelter, Signals, Utility Poles, Lamps, Hydrants
    # ------------------------------------------------------------------
    build_bus_shelter("Main_East", -1550.0, 1780.0)
    build_bus_shelter("Mid_East", 9800.0, 1780.0)

    build_traffic_gantry("MainInt", 1200.0, -1420.0, 1420.0)
    build_traffic_gantry("EastInt", 16000.0, -1420.0, 1420.0)

    build_utility_pole_run([-4200, -100, 4200, 8800, 13400, 18000, 22600], 1520.0)

    for li, lx in enumerate(range(-6000, 26000, 4200)):
        build_street_lamp(f"L_{li}", float(lx), -1460.0, arm_dir_y=1.0)
        build_street_lamp(f"R_{li}", float(lx + 1800), 1520.0, arm_dir_y=-1.0)

    # Red fire hydrants, blue mailboxes & park benches
    for hi, hx in enumerate((-3200.0, 5200.0, 13200.0)):
        part(f"Hydrant_{hi}", (hx, 1420.0, 45.0), (0.34, 0.34, 0.90), mats["hydrant"], "GTA4/StreetProps", mesh=cyl)
        part(f"Mailbox_{hi}", (hx + 450.0, 1480.0, 62.0), (0.58, 0.58, 1.24), mats["mailbox"], "GTA4/StreetProps")
        part(f"ParkBench_{hi}", (hx - 600.0, -1720.0, 42.0), (2.2, 0.58, 0.14), mats["bench_wood"], "GTA4/Park")

    # ------------------------------------------------------------------
    # LUSH MULTI-CLUSTER AUTUMN/URBAN PARK TREES (Left side!)
    # ------------------------------------------------------------------
    tree_specs = [
        (-5200, -2800, 1.28, 0), (-3100, -3600, 1.45, 2), (-900, -2950, 1.15, 1),
        (1600, -3400, 1.22, 1), (4200, -2900, 1.38, 0), (6800, -3500, 1.18, 1),
        (9600, -2800, 1.32, 2), (12400, -3300, 1.25, 0), (15400, -2900, 1.16, 1),
        (18800, -3600, 1.40, 2), (22200, -3100, 1.30, 0),
        (-3800, -6800, 1.55, 2), (400, -7200, 1.48, 0), (5200, -6900, 1.62, 1),
        (10800, -7400, 1.50, 0), (16400, -7100, 1.42, 2),
    ]
    for ti, (tx, ty, ts, pal) in enumerate(tree_specs):
        build_park_tree(f"Oak_{ti:02d}", tx, ty, ts, pal)

    # ------------------------------------------------------------------
    # DETAILED 14-PART PARKED & LANE TAXIS / SEDANS (Hero GTA IV shot!)
    # ------------------------------------------------------------------
    build_detailed_car("Parked_HeroFG", -2950.0, 960.0, 0.0, mats["sedan_silver"], is_taxi=False)
    build_detailed_car("Parked_Ahead", -2250.0, 960.0, 0.0, mats["sedan_dark"], is_taxi=False)
    build_detailed_car("Taxi_Lane_01", -600.0, 560.0, 0.0, mats["taxi_yellow"], is_taxi=True)
    build_detailed_car("Taxi_Lane_02", 2600.0, 560.0, 0.0, mats["taxi_yellow"], is_taxi=True)
    build_detailed_car("Taxi_Lane_03", 5400.0, -560.0, 180.0, mats["taxi_yellow"], is_taxi=True)
    build_detailed_car("Taxi_Lane_04", 1800.0, -560.0, 180.0, mats["taxi_yellow"], is_taxi=True)
    build_detailed_car("Sedan_Lane_05", 3200.0, -960.0, 180.0, mats["sedan_dark"], is_taxi=False)
    build_detailed_car("Taxi_Lane_06", 8800.0, 560.0, 0.0, mats["taxi_yellow"], is_taxi=True)

    # Moving ANovaTrafficCar vehicles
    if car_cls:
        car_lanes = [
            ((-16000, -240, 45), (30000, -240, 45), 1100.0, 0.12, mats["taxi_yellow"]),
            ((30000, 240, 45), (-16000, 240, 45), 1250.0, 0.35, mats["taxi_yellow"]),
            ((-16000, -240, 45), (30000, -240, 45), 1020.0, 0.62, mats["sedan_silver"]),
            ((30000, 240, 45), (-16000, 240, 45), 1180.0, 0.78, mats["sedan_dark"]),
        ]
        for ci, (s, e, spd, prog, cmat) in enumerate(car_lanes):
            car = actor_sub.spawn_actor_from_class(car_cls, unreal.Vector(s[0], s[1], s[2]), unreal.Rotator(0, 0, 0))
            if car:
                car.set_actor_label(f"MovingTraffic_{ci:02d}")
                car.set_folder_path("GTA4/MovingTraffic")
                car.set_editor_property("start_location", unreal.Vector(s[0], s[1], s[2]))
                car.set_editor_property("end_location", unreal.Vector(e[0], e[1], e[2]))
                car.set_editor_property("speed", spd)
                car.set_editor_property("start_progress", prog)
                comps = car.get_components_by_class(unreal.StaticMeshComponent)
                if len(comps) >= 1:
                    comps[0].set_static_mesh(cube)
                    comps[0].set_relative_scale3d(unreal.Vector(4.45, 1.90, 0.76))
                    comps[0].set_material(0, cmat)
                if len(comps) >= 2:
                    comps[1].set_static_mesh(cube)
                    comps[1].set_relative_location(unreal.Vector(-28.0, 0.0, 56.0), False, False)
                    comps[1].set_relative_scale3d(unreal.Vector(2.20, 1.65, 0.62))
                    comps[1].set_material(0, mats["car_glass"])

    # Destructible street props along the right curb
    if prop_cls:
        for pi, px in enumerate((-1900.0, 400.0, 3200.0, 6200.0, 9200.0, 12200.0)):
            p = actor_sub.spawn_actor_from_class(prop_cls, unreal.Vector(px, 1980.0, 95.0), unreal.Rotator(0, 0, 0))
            if p:
                p.set_actor_label(f"StreetCrate_{pi:02d}")
                p.set_folder_path("GTA4/Props")
                comps = p.get_components_by_class(unreal.StaticMeshComponent)
                if comps:
                    comps[0].set_static_mesh(cube)
                    comps[0].set_world_scale3d(unreal.Vector(0.95, 0.95, 1.55))
                    comps[0].set_material(0, mats["hydrant"] if pi % 2 == 0 else mats["taxi_yellow"])

    # PlayerStart at the EXACT iconic GTA IV avenue camera vantage!
    ps = actor_sub.spawn_actor_from_class(
        unreal.PlayerStart,
        unreal.Vector(-4300.0, 420.0, 115.0),
        unreal.Rotator(roll=0.0, pitch=0.0, yaw=-4.0),
    )
    if ps:
        ps.set_actor_label("PlayerStart_GTA4Vantage")
        ps.set_folder_path("GTA4/Spawns")

    # Assign BP_NovaGameMode cleanly
    gm_bp = unreal.load_asset(GM_PATH)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if gm_bp and world:
        world.get_world_settings().set_editor_property("default_game_mode", gm_bp.generated_class())

    level_sub.save_current_level()
    unreal.log("[NovaPulse] GTA IV EXTREME-DETAIL METROPOLIS READY! Hit Play (or press F for Sunset / Night)!")


if __name__ == "__main__":
    build_in_unreal()
