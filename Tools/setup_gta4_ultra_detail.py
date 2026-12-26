"""
NOVA PULSE — GTA IV Ultra-Detail Metropolis, Smooth Vehicles, Hero, Crowd & HISM Builder (UE 5.9).

Solves all three visual goals cleanly without crashing a 16 GB RAM PC:
  1. Up to 1,000,000 micro-detail instances via GPU-culled HISM (ANovaInstancedDetailCluster):
       - Spawning 1,000,000 individual AActors crashes UE5 (multi-GB GC/Outliner OOM).
       - HISM packs 100,000 to 1,000,000 low-poly 2-tri/12-tri micro-details into ~10 Actors
         with native C++ scatter generation (< 0.1s), zero physics cost, and GPU frustum culling!
       - Switch DETAIL_PRESET below: "balanced" (100k, recommended for 16 GB RAM),
         "ultra" (350k), or "extreme_1m" (1,000,000 instances).
  2. 34+ procedural PBR textures (pure Python stdlib, zero pip installs):
       - Reuses/generates all 18 GTA 4 facade/road/wall/bark albedo+normal+roughness+emissive maps
       - PLUS 16+ NEW maps: metallic car-paint flake, woven fabric, skin, glowing storefronts,
         dappled foliage, roof gravel, cobblestone, rusted wrought iron, neon billboard, license plate!
  3. Huge car & character ("person") graphics upgrade:
       - Generates smooth-shaded curved 3D .obj meshes (with UV + smooth vertex normals):
         SM_SedanBody, SM_SedanCabin, SM_HeroTorso, SM_HeroHead, SM_HeroHair, SM_HeroLimb,
         SM_TreeCanopy, SM_LowPolyTile (2 tris), SM_MicroBox (12 tris).
       - Upgrades BP_NovaHeroCharacter to a 17-part stylized Ananta x GTA IV hero.
       - Upgrades ALL parked cars AND moving ANovaTrafficCar vehicles to sculpted 20-part cars
         with metallic clearcoat paint, chrome bumpers, plates, lights & 4 SPINNING wheels!
       - Spawns 18 articulated walking ANovaPedestrian citizens strolling both sidewalks.
       - Adds glowing ground-floor storefronts, 2 glowing billboards & wet curb reflection puddles!

Run inside Unreal Engine 5.9 Editor (AFTER rebuilding NovaPulseEditor in Visual Studio 2026):
    Tools -> Execute Python Script... -> Tools/setup_gta4_ultra_detail.py
"""

from __future__ import annotations

import math
import random
import struct
import sys
import zlib
from pathlib import Path

# ---------------------------------------------------------------------------
# Configurable GPU-Instanced Micro-Detail Density Preset
#   "balanced"   -> ~100,000 HISM instances (recommended for 16 GB RAM)
#   "ultra"      -> ~350,000 HISM instances (faster dedicated GPU recommended)
#   "extreme_1m" -> 1,000,000 HISM instances (10 HISM actors, 2-tri/12-tri meshes)
# ---------------------------------------------------------------------------
DETAIL_PRESET = "balanced"

PRESET_COUNTS = {
    "balanced": {
        "leaves_park": 28000,
        "leaves_curb": 14000,
        "grass_tufts": 22000,
        "sidewalk_litter": 14000,
        "road_grit": 10000,
        "roof_gravel": 8000,
        "cobble_accents": 2500,
        "wall_chips": 1500,
    },
    "ultra": {
        "leaves_park": 95000,
        "leaves_curb": 50000,
        "grass_tufts": 80000,
        "sidewalk_litter": 50000,
        "road_grit": 35000,
        "roof_gravel": 25000,
        "cobble_accents": 10000,
        "wall_chips": 5000,
    },
    "extreme_1m": {
        "leaves_park": 270000,
        "leaves_curb": 140000,
        "grass_tufts": 240000,
        "sidewalk_litter": 140000,
        "road_grit": 100000,
        "roof_gravel": 70000,
        "cobble_accents": 25000,
        "wall_chips": 15000,
    },
}

# Import base GTA 4 texture helpers cleanly whether invoked from Tools/ or repo root
_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

import setup_gta4_extreme_detail as base_g4  # noqa: E402


# ---------------------------------------------------------------------------
# Pure-stdlib Smooth-Shaded 3D .OBJ Mesh Generator (centimeter scale, UVs+Normals)
# ---------------------------------------------------------------------------

def _v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _v_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _v_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _v_norm(v):
    l = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if l < 1e-8:
        return (0.0, 0.0, 1.0)
    return (v[0] / l, v[1] / l, v[2] / l)


def _write_obj(path: Path, verts, uvs, faces, smooth=True):
    """Write standard Wavefront OBJ with computed smooth vertex normals and UVs."""
    path.parent.mkdir(parents=True, exist_ok=True)
    normals = [(0.0, 0.0, 0.0)] * len(verts)
    for f in faces:
        a, b, c = f[0], f[1], f[2]
        n = _v_cross(_v_sub(verts[b], verts[a]), _v_sub(verts[c], verts[a]))
        for idx in (a, b, c):
            normals[idx] = _v_add(normals[idx], n)
    normals = [_v_norm(n) for n in normals]

    lines = ["# NOVA PULSE procedural UE 5.9 mesh"]
    for v in verts:
        lines.append(f"v {v[0]:.3f} {v[1]:.3f} {v[2]:.3f}")
    for uv in uvs:
        lines.append(f"vt {uv[0]:.4f} {uv[1]:.4f}")
    for n in normals:
        lines.append(f"vn {n[0]:.4f} {n[1]:.4f} {n[2]:.4f}")
    if smooth:
        lines.append("s 1")
    for a, b, c in faces:
        lines.append(f"f {a+1}/{a+1}/{a+1} {b+1}/{b+1}/{b+1} {c+1}/{c+1}/{c+1}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _build_lofted_shell(path: Path, rings, close_ends=True):
    """
    Build a closed lofted shell along X from a list of rings.
    Each ring is a list of (x, y, z) points (same count N per ring).
    """
    n_rings = len(rings)
    n_seg = len(rings[0])
    verts = []
    uvs = []
    for ri, ring in enumerate(rings):
        u = ri / max(1, n_rings - 1)
        for si, pt in enumerate(ring):
            verts.append(pt)
            uvs.append((u, si / n_seg))

    faces = []
    for ri in range(n_rings - 1):
        for si in range(n_seg):
            sn = (si + 1) % n_seg
            a = ri * n_seg + si
            b = (ri + 1) * n_seg + si
            c = (ri + 1) * n_seg + sn
            d = ri * n_seg + sn
            faces.append((a, b, c))
            faces.append((a, c, d))

    if close_ends:
        # Back cap
        c0 = tuple(sum(p[k] for p in rings[0]) / n_seg for k in range(3))
        i0 = len(verts)
        verts.append(c0)
        uvs.append((0.0, 0.5))
        for si in range(n_seg):
            sn = (si + 1) % n_seg
            faces.append((i0, sn, si))
        # Front cap
        c1 = tuple(sum(p[k] for p in rings[-1]) / n_seg for k in range(3))
        i1 = len(verts)
        verts.append(c1)
        uvs.append((1.0, 0.5))
        base = (n_rings - 1) * n_seg
        for si in range(n_seg):
            sn = (si + 1) % n_seg
            faces.append((i1, base + si, base + sn))

    _write_obj(path, verts, uvs, faces, smooth=True)


def gen_sedan_body_obj(path: Path) -> Path:
    """Sculpted 4-door sedan lower body in UE cm (length 455 cm along X, width 192 cm along Y)."""
    # (x, half_width, bottom_z, belt_z, bevel_inset)
    stations = [
        (-228.0, 74.0, 34.0, 82.0, 12.0),   # rear bumper taper
        (-216.0, 88.0, 26.0, 90.0, 10.0),   # rear quarter
        (-168.0, 96.0, 24.0, 95.0, 8.0),    # rear fender flare
        (-110.0, 94.0, 22.0, 96.0, 7.0),    # rear door
        (0.0,    95.0, 22.0, 96.0, 7.0),    # mid door
        (95.0,   94.0, 22.0, 94.0, 7.0),    # cowl / front door
        (165.0,  96.0, 24.0, 89.0, 9.0),    # front fender flare
        (216.0,  86.0, 26.0, 80.0, 11.0),   # nose cone
        (229.0,  72.0, 32.0, 70.0, 12.0),   # front bumper taper
    ]
    rings = []
    for x, hw, bz, tz, bv in stations:
        mid_z = (bz + tz) * 0.52
        ring = [
            (x, -hw + bv, bz),
            (x, -hw, bz + 12.0),
            (x, -hw - 1.5, mid_z),
            (x, -hw + bv * 0.7, tz - 6.0),
            (x, -hw * 0.45, tz + 2.5),  # subtle hood/trunk crown
            (x,  hw * 0.45, tz + 2.5),
            (x,  hw - bv * 0.7, tz - 6.0),
            (x,  hw + 1.5, mid_z),
            (x,  hw, bz + 12.0),
            (x,  hw - bv, bz),
        ]
        rings.append(ring)
    _build_lofted_shell(path, rings, close_ends=True)
    return path


def gen_sedan_cabin_obj(path: Path) -> Path:
    """Sleek slanted windshield & rounded roof greenhouse sitting atop SM_SedanBody."""
    stations = [
        (-168.0, 68.0, 91.0, 98.0),
        (-125.0, 76.0, 92.0, 134.0),  # rear C-pillar slope
        (-65.0,  78.0, 92.0, 147.0),  # rounded roof peak
        (12.0,   77.0, 92.0, 147.0),
        (68.0,   75.0, 91.0, 136.0),  # top of windshield
        (106.0,  80.0, 89.0, 93.0),   # base of windshield
    ]
    rings = []
    for x, hw, bz, tz in stations:
        ring = [
            (x, -hw, bz),
            (x, -hw * 0.88, tz - 6.0),
            (x, -hw * 0.50, tz),
            (x,  hw * 0.50, tz),
            (x,  hw * 0.88, tz - 6.0),
            (x,  hw, bz),
        ]
        rings.append(ring)
    _build_lofted_shell(path, rings, close_ends=True)
    return path


def gen_uv_sphere_scaled(path: Path, rx: float, ry: float, rz: float,
                         segs: int = 14, rings_n: int = 10, lump: float = 0.0,
                         taper_fn=None) -> Path:
    verts = []
    uvs = []
    rng = random.Random(int((rx + ry + rz) * 100) + 77)
    lump_phases = [(rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(1.8, 3.6)) for _ in range(4)]

    for ri in range(rings_n + 1):
        v = ri / rings_n
        theta = v * math.pi
        st, ct = math.sin(theta), math.cos(theta)
        tf = taper_fn(ct) if taper_fn else 1.0
        for si in range(segs):
            u = si / segs
            phi = u * 2.0 * math.pi
            dx, dy, dz = st * math.cos(phi), st * math.sin(phi), ct
            disp = 1.0
            if lump > 0.0:
                acc = 0.0
                for p1, p2, freq in lump_phases:
                    acc += math.sin(dx * freq + p1) * math.cos(dy * freq + p2) * math.sin(dz * freq + p1 * 0.5)
                disp = 1.0 + lump * (acc / len(lump_phases))
            verts.append((dx * rx * tf * disp, dy * ry * tf * disp, dz * rz * disp))
            uvs.append((u, v))

    faces = []
    for ri in range(rings_n):
        for si in range(segs):
            sn = (si + 1) % segs
            a = ri * segs + si
            b = (ri + 1) * segs + si
            c = (ri + 1) * segs + sn
            d = ri * segs + sn
            if ri > 0:
                faces.append((a, b, c))
            if ri < rings_n - 1:
                faces.append((a, c, d))

    _write_obj(path, verts, uvs, faces, smooth=True)
    return path


def gen_hero_torso_obj(path: Path) -> Path:
    """Athletic stylized torso centered around origin (height ~100 units for uniform scaling)."""
    def taper(z_unit):
        # Broad shoulders near top (+0.5..+0.8), slim waist near bottom (-0.6..0)
        return 0.72 + 0.34 * max(0.0, z_unit + 0.3) - 0.14 * max(0.0, z_unit - 0.72)

    return gen_uv_sphere_scaled(path, 50.0, 50.0, 50.0, segs=16, rings_n=12, lump=0.0, taper_fn=taper)


def gen_hero_head_obj(path: Path) -> Path:
    """Sculpted humanoid head with gentle jaw/chin taper (radius ~50 units for UE BasicShape scale parity)."""
    def jaw(z_unit):
        if z_unit < -0.1:
            return max(0.55, 1.0 + (z_unit + 0.1) * 0.34)
        return 1.0 + 0.06 * math.sin(z_unit * math.pi)

    return gen_uv_sphere_scaled(path, 50.0, 48.0, 52.0, segs=16, rings_n=12, lump=0.0, taper_fn=jaw)


def gen_hero_hair_obj(path: Path) -> Path:
    """Layered anime/urban swept hair crown."""
    return gen_uv_sphere_scaled(path, 54.0, 52.0, 48.0, segs=16, rings_n=10, lump=0.38)


def gen_hero_limb_obj(path: Path) -> Path:
    """Smooth tapered capsule-like limb (diameter ~100 units, height ~100 units)."""
    def muscle(z_unit):
        return 0.78 + 0.28 * math.cos(z_unit * 1.1)

    return gen_uv_sphere_scaled(path, 48.0, 48.0, 50.0, segs=12, rings_n=10, lump=0.0, taper_fn=muscle)


def gen_tree_canopy_obj(path: Path) -> Path:
    """Irregular organic lumpy oak foliage crown (replaces smooth spheres)."""
    return gen_uv_sphere_scaled(path, 52.0, 50.0, 46.0, segs=14, rings_n=10, lump=0.52)


def gen_low_poly_tile_obj(path: Path) -> Path:
    """Ultra-lightweight 2-triangle quad for 100k-1M HISM micro-detail scatter."""
    verts = [(-50.0, -50.0, 0.0), (50.0, -50.0, 0.0), (50.0, 50.0, 0.0), (-50.0, 50.0, 0.0)]
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    faces = [(0, 1, 2), (0, 2, 3)]
    _write_obj(path, verts, uvs, faces, smooth=False)
    return path


def gen_micro_box_obj(path: Path) -> Path:
    """Clean 12-triangle unit box (100 cm) for low-cost HISM instanced tufts/gravel/vents."""
    s = 50.0
    verts = [
        (-s, -s, -s), (s, -s, -s), (s, s, -s), (-s, s, -s),
        (-s, -s,  s), (s, -s,  s), (s, s,  s), (-s, s,  s),
    ]
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0), (1, 0), (1, 1), (0, 1)]
    faces = [
        (0, 2, 1), (0, 3, 2),  # bottom
        (4, 5, 6), (4, 6, 7),  # top
        (0, 1, 5), (0, 5, 4),  # front
        (2, 3, 7), (2, 7, 6),  # back
        (0, 4, 7), (0, 7, 3),  # left
        (1, 2, 6), (1, 6, 5),  # right
    ]
    _write_obj(path, verts, uvs, faces, smooth=False)
    return path


def generate_all_ultra_meshes(out_dir: Path) -> dict[str, Path]:
    return {
        "sedan_body": gen_sedan_body_obj(out_dir / "SM_SedanBody.obj"),
        "sedan_cabin": gen_sedan_cabin_obj(out_dir / "SM_SedanCabin.obj"),
        "hero_torso": gen_hero_torso_obj(out_dir / "SM_HeroTorso.obj"),
        "hero_head": gen_hero_head_obj(out_dir / "SM_HeroHead.obj"),
        "hero_hair": gen_hero_hair_obj(out_dir / "SM_HeroHair.obj"),
        "hero_limb": gen_hero_limb_obj(out_dir / "SM_HeroLimb.obj"),
        "tree_canopy": gen_tree_canopy_obj(out_dir / "SM_TreeCanopy.obj"),
        "low_poly_tile": gen_low_poly_tile_obj(out_dir / "SM_LowPolyTile.obj"),
        "micro_box": gen_micro_box_obj(out_dir / "SM_MicroBox.obj"),
    }


# ---------------------------------------------------------------------------
# Expanded Pure-Python PBR Texture Generators (16+ NEW maps -> 34+ total!)
# ---------------------------------------------------------------------------

def gen_car_paint_maps(out_dir: Path, size: int = 256) -> dict[str, Path]:
    rng = random.Random(701)
    rgh = bytearray(size * size * 3)
    hgt = [0.5] * (size * size)
    for y in range(size):
        for x in range(size):
            flake = rng.uniform(-18, 18)
            idx = y * size + x
            hgt[idx] = 0.5 + flake / 120.0
            rv = 42 + rng.uniform(-10, 12)
            base_g4._set_px(rgh, size, x, y, rv, rv, rv)
    pr, pn = out_dir / "T_U_CarPaint_R.png", out_dir / "T_U_CarPaint_N.png"
    base_g4.write_png_rgb(pr, size, size, rgh)
    base_g4.height_to_normal_png(pn, size, hgt, strength=1.2)
    return {"roughness": pr, "normal": pn}


def gen_fabric_maps(out_dir: Path, size: int = 256) -> dict[str, Path]:
    rng = random.Random(702)
    alb = bytearray(size * size * 3)
    hgt = [0.5] * (size * size)
    for y in range(size):
        for x in range(size):
            warp = math.sin(x * 0.95) * 0.5 + 0.5
            weft = math.sin(y * 0.95) * 0.5 + 0.5
            weave = (warp if ((x // 4 + y // 4) % 2 == 0) else weft)
            n = rng.uniform(-6, 6)
            v = 195 + weave * 32 + n
            base_g4._set_px(alb, size, x, y, v, v, v)
            hgt[y * size + x] = 0.35 + weave * 0.45
    pa, pn = out_dir / "T_U_Fabric.png", out_dir / "T_U_Fabric_N.png"
    base_g4.write_png_rgb(pa, size, size, alb)
    base_g4.height_to_normal_png(pn, size, hgt, strength=3.0)
    return {"albedo": pa, "normal": pn}


def gen_skin_maps(out_dir: Path, size: int = 256) -> dict[str, Path]:
    rng = random.Random(703)
    alb = bytearray(size * size * 3)
    rgh = bytearray(size * size * 3)
    for y in range(size):
        for x in range(size):
            n = rng.uniform(-5, 5)
            base_g4._set_px(alb, size, x, y, 224 + n, 182 + n, 152 + n)
            rv = 148 + rng.uniform(-12, 12)
            base_g4._set_px(rgh, size, x, y, rv, rv, rv)
    pa, pr = out_dir / "T_U_Skin.png", out_dir / "T_U_Skin_R.png"
    base_g4.write_png_rgb(pa, size, size, alb)
    base_g4.write_png_rgb(pr, size, size, rgh)
    return {"albedo": pa, "roughness": pr}


def gen_storefront_maps(out_dir: Path, size: int = 512) -> dict[str, Path]:
    """Liberty City ground-floor shopfront: dark frame, striped awning, warm glowing displays & signage."""
    rng = random.Random(704)
    alb = bytearray(size * size * 3)
    emi = bytearray(size * size * 3)
    hgt = [0.6] * (size * size)
    for y in range(size):
        for x in range(size):
            idx = y * size + x
            in_sign = (22 <= y <= 88) and (20 <= x <= size - 20)
            in_awning = (96 <= y <= 160)
            in_win = (176 <= y <= size - 56) and ((x % 128) >= 14) and ((x % 128) <= 114)
            if in_sign:
                stripe = ((x // 48) % 2 == 0)
                if stripe:
                    base_g4._set_px(alb, size, x, y, 178, 46, 38)
                    base_g4._set_px(emi, size, x, y, 185, 62, 42)
                else:
                    base_g4._set_px(alb, size, x, y, 238, 224, 184)
                    base_g4._set_px(emi, size, x, y, 225, 200, 145)
                hgt[idx] = 0.85
            elif in_awning:
                sw = (x // 22) % 2 == 0
                n = rng.uniform(-6, 6)
                if sw:
                    base_g4._set_px(alb, size, x, y, 36 + n, 92 + n, 66 + n)
                else:
                    base_g4._set_px(alb, size, x, y, 212 + n, 204 + n, 186 + n)
                base_g4._set_px(emi, size, x, y, 0, 0, 0)
                hgt[idx] = 0.92 - ((y - 96) / 180.0)
            elif in_win:
                shelf = (y % 42) < 6
                if shelf:
                    base_g4._set_px(alb, size, x, y, 64, 48, 36)
                    base_g4._set_px(emi, size, x, y, 40, 28, 16)
                else:
                    base_g4._set_px(alb, size, x, y, 238, 206, 142)
                    base_g4._set_px(emi, size, x, y, 245, 202, 126)
                hgt[idx] = 0.14
            else:
                n = rng.uniform(-8, 8)
                base_g4._set_px(alb, size, x, y, 62 + n, 58 + n, 54 + n)
                base_g4._set_px(emi, size, x, y, 0, 0, 0)
                hgt[idx] = 0.68
    pa, pe, pn = out_dir / "T_U_Storefront.png", out_dir / "T_U_Storefront_E.png", out_dir / "T_U_Storefront_N.png"
    base_g4.write_png_rgb(pa, size, size, alb)
    base_g4.write_png_rgb(pe, size, size, emi)
    base_g4.height_to_normal_png(pn, size, hgt, strength=4.2)
    return {"albedo": pa, "emissive": pe, "normal": pn}


def gen_foliage_maps(out_dir: Path, size: int = 256) -> dict[str, Path]:
    rng = random.Random(705)
    alb = bytearray(size * size * 3)
    hgt = [0.5] * (size * size)
    for y in range(size):
        for x in range(size):
            d = math.sin(x * 0.22) * math.cos(y * 0.24) + math.sin((x + y) * 0.16) * 0.6
            n = rng.uniform(-16, 16)
            base = 0.5 + 0.5 * math.tanh(d)
            r = 44 + base * 88 + n
            g = 56 + base * 66 + n
            b = 26 + base * 22 + n * 0.5
            base_g4._set_px(alb, size, x, y, r, g, b)
            hgt[y * size + x] = base * 0.8 + n / 150.0
    pa, pn = out_dir / "T_U_Foliage.png", out_dir / "T_U_Foliage_N.png"
    base_g4.write_png_rgb(pa, size, size, alb)
    base_g4.height_to_normal_png(pn, size, hgt, strength=4.5)
    return {"albedo": pa, "normal": pn}


def gen_roof_gravel_maps(out_dir: Path, size: int = 256) -> dict[str, Path]:
    rng = random.Random(706)
    alb = bytearray(size * size * 3)
    hgt = [0.5] * (size * size)
    for y in range(size):
        for x in range(size):
            n = rng.uniform(-22, 22)
            v = 86 + n
            base_g4._set_px(alb, size, x, y, v, v - 2, v - 4)
            hgt[y * size + x] = 0.5 + n / 60.0
    pa, pn = out_dir / "T_U_RoofGravel.png", out_dir / "T_U_RoofGravel_N.png"
    base_g4.write_png_rgb(pa, size, size, alb)
    base_g4.height_to_normal_png(pn, size, hgt, strength=4.2)
    return {"albedo": pa, "normal": pn}


def gen_cobble_maps(out_dir: Path, size: int = 256) -> dict[str, Path]:
    rng = random.Random(707)
    alb = bytearray(size * size * 3)
    hgt = [0.5] * (size * size)
    for y in range(size):
        row = (y // 24) % 2
        my = (y % 24) < 3
        for x in range(size):
            mx = ((x + row * 16) % 32) < 3
            n = rng.uniform(-11, 11)
            idx = y * size + x
            if mx or my:
                base_g4._set_px(alb, size, x, y, 56 + n * 0.4, 54 + n * 0.4, 52 + n * 0.4)
                hgt[idx] = 0.20
            else:
                bv = (((x + row * 16) // 32 * 7 + (y // 24) * 11) % 5 - 2) * 8.0
                base_g4._set_px(alb, size, x, y, 116 + bv + n, 112 + bv + n, 108 + bv + n)
                hgt[idx] = 0.78 + n / 120.0
    pa, pn = out_dir / "T_U_Cobblestone.png", out_dir / "T_U_Cobblestone_N.png"
    base_g4.write_png_rgb(pa, size, size, alb)
    base_g4.height_to_normal_png(pn, size, hgt, strength=4.6)
    return {"albedo": pa, "normal": pn}


def gen_rust_metal_maps(out_dir: Path, size: int = 256) -> dict[str, Path]:
    rng = random.Random(708)
    alb = bytearray(size * size * 3)
    rgh = bytearray(size * size * 3)
    hgt = [0.5] * (size * size)
    for y in range(size):
        for x in range(size):
            patch = math.sin(x * 0.08 + math.cos(y * 0.07) * 2.0) * 0.5 + 0.5
            n = rng.uniform(-10, 10)
            rust = 1.0 if patch > 0.62 else 0.0
            r = (48 + rust * 54) + n
            g = (50 + rust * 20) + n
            b = (52 - rust * 12) + n
            base_g4._set_px(alb, size, x, y, r, g, b)
            rv = 105 + rust * 110 + n
            base_g4._set_px(rgh, size, x, y, rv, rv, rv)
            hgt[y * size + x] = 0.62 - rust * 0.18 + n / 140.0
    pa, pr, pn = out_dir / "T_U_RustMetal.png", out_dir / "T_U_RustMetal_R.png", out_dir / "T_U_RustMetal_N.png"
    base_g4.write_png_rgb(pa, size, size, alb)
    base_g4.write_png_rgb(pr, size, size, rgh)
    base_g4.height_to_normal_png(pn, size, hgt, strength=3.4)
    return {"albedo": pa, "roughness": pr, "normal": pn}


def gen_billboard_maps(out_dir: Path, size: int = 512) -> dict[str, Path]:
    """Vibrant Ananta x Liberty City neon commercial billboard."""
    alb = bytearray(size * size * 3)
    emi = bytearray(size * size * 3)
    for y in range(size):
        t = y / size
        for x in range(size):
            u = x / size
            # Diagonal vibrant cyan-to-coral gradient with crisp graphic bars
            diag = 0.5 + 0.5 * math.sin((u * 1.6 + t * 0.9) * math.pi)
            r = 24 + diag * 215
            g = 175 - diag * 110
            b = 235 - diag * 75
            # Bold white/yellow graphic stripes mimicking urban ad typography
            if (0.28 < t < 0.42 and 0.10 < u < 0.72 and int(u * 26) % 3 != 0) or (
                0.52 < t < 0.60 and 0.10 < u < 0.55 and int(u * 34) % 4 != 0
            ):
                r, g, b = 250, 246, 232
            if t < 0.05 or t > 0.95 or u < 0.03 or u > 0.97:
                r, g, b = 22, 24, 30
            base_g4._set_px(alb, size, x, y, r, g, b)
            base_g4._set_px(emi, size, x, y, r * 0.92, g * 0.92, b * 0.92)
    pa, pe = out_dir / "T_U_Billboard.png", out_dir / "T_U_Billboard_E.png"
    base_g4.write_png_rgb(pa, size, size, alb)
    base_g4.write_png_rgb(pe, size, size, emi)
    return {"albedo": pa, "emissive": pe}


def gen_plate_texture(out_dir: Path, w: int = 128, h: int = 64) -> dict[str, Path]:
    alb = bytearray(w * h * 3)
    for y in range(h):
        for x in range(w):
            if y < 5 or y >= h - 5 or x < 5 or x >= w - 5:
                base_g4._set_px(alb, w, x, y, 24, 42, 86)
            elif 20 <= y <= 44 and 18 <= x <= w - 18 and ((x // 12) % 2 == 0):
                base_g4._set_px(alb, w, x, y, 28, 38, 68)
            else:
                base_g4._set_px(alb, w, x, y, 234, 188, 64)
    p = out_dir / "T_U_Plate.png"
    base_g4.write_png_rgb(p, w, h, alb)
    return {"albedo": p}


def generate_all_ultra_textures(out_dir: Path) -> dict[str, dict[str, Path]]:
    # All 18 GTA 4 base PBR textures + 18 NEW Ultra textures = 36 crisp textures!
    out = base_g4.generate_all_gta4_textures(out_dir)
    out.update({
        "carpaint": gen_car_paint_maps(out_dir),
        "fabric": gen_fabric_maps(out_dir),
        "skin": gen_skin_maps(out_dir),
        "storefront": gen_storefront_maps(out_dir),
        "foliage": gen_foliage_maps(out_dir),
        "roofgravel": gen_roof_gravel_maps(out_dir),
        "cobble": gen_cobble_maps(out_dir),
        "rustmetal": gen_rust_metal_maps(out_dir),
        "billboard": gen_billboard_maps(out_dir),
        "plate": gen_plate_texture(out_dir),
    })
    return out


# ---------------------------------------------------------------------------
# Unreal Engine 5.9 Ultra-Detail Scene + Car + Hero + Crowd + HISM Builder
# ---------------------------------------------------------------------------

def build_in_unreal() -> None:
    import unreal

    LEVEL_PATH = "/Game/Cities/NovaCity/L_NovaCity_Persistent"
    TEX_DIR = "/Game/Textures/Ultra"
    MAT_DIR = "/Game/Materials/Ultra"
    MESH_DIR = "/Game/Meshes/Ultra"
    HERO_BP_PATH = "/Game/Blueprints/BP_NovaHeroCharacter"
    GM_PATH = "/Game/Blueprints/BP_NovaGameMode"

    counts = PRESET_COUNTS.get(DETAIL_PRESET, PRESET_COUNTS["balanced"])
    total_instances = sum(counts.values())
    unreal.log(f"[NovaPulse] Ultra preset '{DETAIL_PRESET}' -> {total_instances:,} GPU-instanced micro-details via HISM!")

    proj_dir = Path(unreal.Paths.project_dir())
    tex_out = proj_dir / "Saved" / "ProceduralTextures_Ultra"
    mesh_out = proj_dir / "Saved" / "ProceduralMeshes_Ultra"

    tex_groups = generate_all_ultra_textures(tex_out)
    mesh_paths = generate_all_ultra_meshes(mesh_out)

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

    def import_mesh(file_path: Path):
        name = file_path.stem
        ap = f"{MESH_DIR}/{name}"
        if eal.does_asset_exist(ap):
            return unreal.load_asset(ap)
        try:
            task = unreal.AssetImportTask()
            task.filename = str(file_path)
            task.destination_path = MESH_DIR
            task.destination_name = name
            task.replace_existing = True
            task.automated = True
            task.save = True
            asset_tools.import_asset_tasks([task])
            mesh = unreal.load_asset(ap)
            if mesh:
                eal.save_asset(ap)
            return mesh
        except Exception as exc:
            unreal.log_warning(f"[NovaPulse] Mesh import skipped for {name} (using fallback): {exc}")
            return None

    unreal.log("[NovaPulse] Importing 39 procedural PBR textures...")
    imp = {}
    for gname, paths in tex_groups.items():
        imp[gname] = {}
        for role, p in paths.items():
            imp[gname][role] = import_tex(p, is_normal=(role == "normal"), is_linear=(role == "roughness"))

    unreal.log("[NovaPulse] Importing smooth sculpted 3D .obj meshes...")
    um = {k: import_mesh(p) for k, p in mesh_paths.items()}

    cube = unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
    cyl = unreal.load_asset("/Engine/BasicShapes/Cylinder.Cylinder")
    sph = unreal.load_asset("/Engine/BasicShapes/Sphere.Sphere")

    has_custom_car = bool(um.get("sedan_body")) and bool(um.get("sedan_cabin"))
    m_sedan_body = um.get("sedan_body") or cube
    m_sedan_cabin = um.get("sedan_cabin") or cube
    m_hero_torso = um.get("hero_torso") or cube
    m_hero_head = um.get("hero_head") or sph
    m_hero_hair = um.get("hero_hair") or sph
    m_hero_limb = um.get("hero_limb") or cyl
    m_canopy = um.get("tree_canopy") or sph
    m_tile = um.get("low_poly_tile") or cube
    m_micro = um.get("micro_box") or cube

    def make_triplanar(name: str, tex_dict: dict, tile_cm: float, roughness=0.65, metallic=0.0, emissive_boost=2.0, tint=None):
        path = f"{MAT_DIR}/{name}"
        if eal.does_asset_exist(path):
            ex = unreal.load_asset(path)
            if ex and mat_lib.get_num_material_expressions(ex) > 0:
                return ex
            eal.delete_asset(path)
        mat = asset_tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        if not mat:
            return None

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

        def sample(tex_obj, y_off, is_norm=False, is_linear=False):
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
            ts_a = sample(tex_dict["albedo"], -220)
            if tint:
                tc = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -280, -390)
                tc.set_editor_property("constant", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
                ml = mat_lib.create_material_expression(mat, unreal.MaterialExpressionMultiply, -40, -240)
                mat_lib.connect_material_expressions(ts_a, "RGB", ml, "A")
                mat_lib.connect_material_expressions(tc, "", ml, "B")
                mat_lib.connect_material_property(ml, "", unreal.MaterialProperty.MP_BASE_COLOR)
            else:
                mat_lib.connect_material_property(ts_a, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        elif tint:
            tc = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -220, -220)
            tc.set_editor_property("constant", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
            mat_lib.connect_material_property(tc, "", unreal.MaterialProperty.MP_BASE_COLOR)

        if tex_dict.get("normal"):
            ts_n = sample(tex_dict["normal"], 40, is_norm=True)
            mat_lib.connect_material_property(ts_n, "RGB", unreal.MaterialProperty.MP_NORMAL)
        if tex_dict.get("roughness"):
            ts_r = sample(tex_dict["roughness"], 280, is_linear=True)
            mat_lib.connect_material_property(ts_r, "R", unreal.MaterialProperty.MP_ROUGHNESS)
        else:
            rn = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -220, 280)
            rn.set_editor_property("r", float(roughness))
            mat_lib.connect_material_property(rn, "", unreal.MaterialProperty.MP_ROUGHNESS)
        if tex_dict.get("emissive"):
            te = sample(tex_dict["emissive"], 480)
            mul = mat_lib.create_material_expression(mat, unreal.MaterialExpressionMultiply, -20, 480)
            b = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -220, 620)
            b.set_editor_property("r", float(emissive_boost))
            mat_lib.connect_material_expressions(te, "RGB", mul, "A")
            mat_lib.connect_material_expressions(b, "", mul, "B")
            mat_lib.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

        mn = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -220, -480)
        mn.set_editor_property("r", float(metallic))
        mat_lib.connect_material_property(mn, "", unreal.MaterialProperty.MP_METALLIC)
        mat_lib.recompile_material(mat)
        eal.save_asset(path)
        return mat

    def make_uv_mat(name: str, tex_dict: dict, roughness=0.5, metallic=0.0, emissive_boost=0.0, tint=None):
        """Standard UV material (ideal for sculpted cars, hero, pedestrians, billboards & plates)."""
        path = f"{MAT_DIR}/{name}"
        if eal.does_asset_exist(path):
            return unreal.load_asset(path)
        mat = asset_tools.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        if not mat:
            return None

        def s_uv(tex_obj, y_off, is_norm=False, is_linear=False):
            ts = mat_lib.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -280, y_off)
            ts.set_editor_property("texture", tex_obj)
            if is_norm:
                ts.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
            elif is_linear:
                ts.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
            return ts

        if tex_dict.get("albedo"):
            ts_a = s_uv(tex_dict["albedo"], -200)
            if tint:
                tc = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -280, -360)
                tc.set_editor_property("constant", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
                ml = mat_lib.create_material_expression(mat, unreal.MaterialExpressionMultiply, -40, -220)
                mat_lib.connect_material_expressions(ts_a, "RGB", ml, "A")
                mat_lib.connect_material_expressions(tc, "", ml, "B")
                mat_lib.connect_material_property(ml, "", unreal.MaterialProperty.MP_BASE_COLOR)
            else:
                mat_lib.connect_material_property(ts_a, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        elif tint:
            tc = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -220, -180)
            tc.set_editor_property("constant", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
            mat_lib.connect_material_property(tc, "", unreal.MaterialProperty.MP_BASE_COLOR)

        if tex_dict.get("normal"):
            ts_n = s_uv(tex_dict["normal"], 40, is_norm=True)
            mat_lib.connect_material_property(ts_n, "RGB", unreal.MaterialProperty.MP_NORMAL)
        if tex_dict.get("roughness"):
            ts_r = s_uv(tex_dict["roughness"], 260, is_linear=True)
            mat_lib.connect_material_property(ts_r, "R", unreal.MaterialProperty.MP_ROUGHNESS)
        else:
            rn = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -220, 260)
            rn.set_editor_property("r", float(roughness))
            mat_lib.connect_material_property(rn, "", unreal.MaterialProperty.MP_ROUGHNESS)
        if tex_dict.get("emissive") and emissive_boost > 0.0:
            te = s_uv(tex_dict["emissive"], 460)
            ml = mat_lib.create_material_expression(mat, unreal.MaterialExpressionMultiply, -20, 460)
            b = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -220, 580)
            b.set_editor_property("r", float(emissive_boost))
            mat_lib.connect_material_expressions(te, "RGB", ml, "A")
            mat_lib.connect_material_expressions(b, "", ml, "B")
            mat_lib.connect_material_property(ml, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

        mn = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -220, -450)
        mn.set_editor_property("r", float(metallic))
        mat_lib.connect_material_property(mn, "", unreal.MaterialProperty.MP_METALLIC)
        mat_lib.recompile_material(mat)
        eal.save_asset(path)
        return mat

    def make_solid(name: str, rgb, roughness=0.5, metallic=0.0, emissive=0.0):
        return make_uv_mat(name, {}, roughness=roughness, metallic=metallic, emissive_boost=0.0, tint=rgb) if emissive <= 0.0 else _make_emissive_solid(name, rgb, roughness, metallic, emissive)

    def _make_emissive_solid(name: str, rgb, roughness, metallic, emissive):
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
        e = mat_lib.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, 300)
        e.set_editor_property("constant", unreal.LinearColor(rgb[0] * emissive, rgb[1] * emissive, rgb[2] * emissive, 1.0))
        mat_lib.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mat_lib.recompile_material(mat)
        eal.save_asset(path)
        return mat

    unreal.log("[NovaPulse] Building Ultra PBR materials (metallic flake cars, fabric, skin, storefronts, foliage, billboards)...")
    mats = {
        "limestone": make_triplanar("M_U_Limestone", imp["limestone"], 1400.0, 0.78, 0.0),
        "brick": make_triplanar("M_U_BrickApt", imp["brick"], 1300.0, 0.80, 0.0, 2.2),
        "glass": make_triplanar("M_U_GlassTower", imp["glass"], 1700.0, 0.14, 0.72, 2.6),
        "road": make_triplanar("M_U_Road", imp["road"], 2600.0, 0.76, 0.0),
        "sidewalk": make_triplanar("M_U_Sidewalk", imp["sidewalk"], 900.0, 0.80, 0.0),
        "stonewall": make_triplanar("M_U_StoneWall", imp["stonewall"], 650.0, 0.86, 0.0),
        "bark": make_triplanar("M_U_Bark", imp["bark"], 260.0, 0.94, 0.0),
        "storefront": make_triplanar("M_U_Storefront", imp["storefront"], 900.0, 0.55, 0.0, 2.1),
        "roofgravel": make_triplanar("M_U_RoofGravel", imp["roofgravel"], 450.0, 0.92, 0.0),
        "cobble": make_triplanar("M_U_Cobblestone", imp["cobble"], 420.0, 0.76, 0.0),
        "iron": make_triplanar("M_U_RustIron", imp["rustmetal"], 240.0, 0.48, 0.82),
        "leaf_olive": make_triplanar("M_U_LeafOlive", imp["foliage"], 180.0, 0.80, 0.0, tint=(0.68, 0.76, 0.48)),
        "leaf_dark": make_triplanar("M_U_LeafDark", imp["foliage"], 180.0, 0.84, 0.0, tint=(0.42, 0.52, 0.34)),
        "leaf_autumn": make_triplanar("M_U_LeafAutumn", imp["foliage"], 180.0, 0.78, 0.0, tint=(1.35, 0.72, 0.38)),
        "leaf_rust": make_triplanar("M_U_LeafRust", imp["foliage"], 180.0, 0.80, 0.0, tint=(1.12, 0.48, 0.32)),
        "billboard": make_uv_mat("M_U_Billboard", imp["billboard"], roughness=0.22, emissive_boost=2.4),
        "plate": make_uv_mat("M_U_Plate", imp["plate"], roughness=0.32, metallic=0.25),
        # High-gloss metallic flake clearcoat car paints!
        "taxi_yellow": make_uv_mat("M_U_TaxiYellow", imp["carpaint"], roughness=0.16, metallic=0.58, tint=(0.90, 0.65, 0.09)),
        "sedan_dark": make_uv_mat("M_U_SedanDark", imp["carpaint"], roughness=0.14, metallic=0.84, tint=(0.11, 0.12, 0.15)),
        "sedan_silver": make_uv_mat("M_U_SedanSilver", imp["carpaint"], roughness=0.13, metallic=0.90, tint=(0.62, 0.64, 0.66)),
        "sedan_burgundy": make_uv_mat("M_U_SedanBurgundy", imp["carpaint"], roughness=0.14, metallic=0.78, tint=(0.42, 0.10, 0.11)),
        "sedan_navy": make_uv_mat("M_U_SedanNavy", imp["carpaint"], roughness=0.14, metallic=0.82, tint=(0.10, 0.19, 0.34)),
        # Character ("Person") woven fabric & skin PBR materials!
        "skin": make_uv_mat("M_U_Skin", imp["skin"], roughness=0.58, metallic=0.0),
        "hero_jacket": make_uv_mat("M_U_HeroJacket", imp["fabric"], roughness=0.68, tint=(0.14, 0.19, 0.28)),
        "hero_scarf": make_uv_mat("M_U_HeroScarf", imp["fabric"], roughness=0.72, tint=(0.90, 0.94, 0.98)),
        "hero_pants": make_uv_mat("M_U_HeroPants", imp["fabric"], roughness=0.78, tint=(0.10, 0.10, 0.13)),
        "hero_hair": make_solid("M_U_HeroHair", (0.10, 0.11, 0.16), roughness=0.45),
        "hero_visor": _make_emissive_solid("M_U_HeroVisor", (0.08, 0.88, 1.0), 0.10, 0.2, 5.5),
        "ped_jackets": [
            make_uv_mat("M_U_PedJkt0", imp["fabric"], roughness=0.78, tint=(0.36, 0.30, 0.26)),
            make_uv_mat("M_U_PedJkt1", imp["fabric"], roughness=0.78, tint=(0.18, 0.24, 0.34)),
            make_uv_mat("M_U_PedJkt2", imp["fabric"], roughness=0.78, tint=(0.48, 0.22, 0.20)),
            make_uv_mat("M_U_PedJkt3", imp["fabric"], roughness=0.78, tint=(0.24, 0.32, 0.24)),
            make_uv_mat("M_U_PedJkt4", imp["fabric"], roughness=0.78, tint=(0.56, 0.50, 0.42)),
        ],
        "ped_pants": [
            make_uv_mat("M_U_PedPnt0", imp["fabric"], roughness=0.84, tint=(0.14, 0.16, 0.22)),
            make_uv_mat("M_U_PedPnt1", imp["fabric"], roughness=0.84, tint=(0.10, 0.10, 0.11)),
            make_uv_mat("M_U_PedPnt2", imp["fabric"], roughness=0.84, tint=(0.24, 0.20, 0.16)),
        ],
        "ped_hair": [
            make_solid("M_U_PedHair0", (0.11, 0.08, 0.06), roughness=0.58),
            make_solid("M_U_PedHair1", (0.28, 0.19, 0.12), roughness=0.58),
            make_solid("M_U_PedHair2", (0.06, 0.06, 0.07), roughness=0.58),
        ],
        "wood_pole": make_solid("M_U_WoodPole", (0.20, 0.16, 0.12), roughness=0.92),
        "wire": make_solid("M_U_Cable", (0.05, 0.05, 0.06), roughness=0.65),
        "stone_trim": make_solid("M_U_StoneTrim", (0.58, 0.55, 0.50), roughness=0.84),
        "paint_white": make_solid("M_U_RoadPaint", (0.86, 0.86, 0.82), roughness=0.72),
        "puddle": make_solid("M_U_WetPuddle", (0.08, 0.10, 0.12), roughness=0.04, metallic=0.35),
        "bus_glass": make_solid("M_U_ShelterGlass", (0.16, 0.22, 0.25), roughness=0.06, metallic=0.40),
        "bus_roof": make_solid("M_U_ShelterRoof", (0.76, 0.72, 0.62), roughness=0.45),
        "bench_wood": make_solid("M_U_BenchWood", (0.36, 0.24, 0.14), roughness=0.82),
        "grass": make_solid("M_U_ParkGrass", (0.22, 0.29, 0.14), roughness=0.95),
        "litter_paper": make_solid("M_U_Litter", (0.64, 0.61, 0.55), roughness=0.88),
        "ocean": make_solid("M_U_HarborWater", (0.10, 0.28, 0.36), roughness=0.08, metallic=0.25),
        "skyline_haze": make_solid("M_U_SkylineGlass", (0.46, 0.54, 0.58), roughness=0.26, metallic=0.58),
        "sig_green": _make_emissive_solid("M_U_SigGreen", (0.12, 1.0, 0.32), 0.1, 0.0, 10.0),
        "sig_red": _make_emissive_solid("M_U_SigRed", (1.0, 0.12, 0.08), 0.1, 0.0, 9.0),
        "sig_amber": _make_emissive_solid("M_U_SigAmber", (1.0, 0.72, 0.12), 0.1, 0.0, 8.5),
        "headlight": _make_emissive_solid("M_U_Headlight", (1.0, 0.94, 0.78), 0.1, 0.0, 8.5),
        "taillight": _make_emissive_solid("M_U_Taillight", (1.0, 0.08, 0.06), 0.1, 0.0, 8.0),
        "car_glass": make_solid("M_U_CarGlass", (0.04, 0.06, 0.09), roughness=0.03, metallic=0.92),
        "tire": make_solid("M_U_Tire", (0.05, 0.05, 0.06), roughness=0.88),
        "rim": make_solid("M_U_Rim", (0.76, 0.78, 0.80), roughness=0.20, metallic=0.94),
        "hydrant": make_solid("M_U_Hydrant", (0.68, 0.14, 0.10), roughness=0.40, metallic=0.42),
        "mailbox": make_solid("M_U_Mailbox", (0.12, 0.24, 0.46), roughness=0.40, metallic=0.42),
    }

    # ------------------------------------------------------------------
    # UPGRADE PLAYABLE HERO CHARACTER ("Person") on BP_NovaHeroCharacter
    # ------------------------------------------------------------------
    def upgrade_hero_character():
        if not eal.does_asset_exist(HERO_BP_PATH):
            unreal.log_warning(f"[NovaPulse] Hero BP not found at {HERO_BP_PATH} — run setup_playable_hero.py first.")
            return
        bp = unreal.load_asset(HERO_BP_PATH)
        if not bp:
            return
        try:
            sub_sys = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
            lib = unreal.SubobjectDataBlueprintFunctionLibrary
            handles = list(sub_sys.k2_gather_subobject_data_for_blueprint(bp))
            if not handles:
                return
            root_handle = handles[0]
            # Remove prior simple proxy subobjects cleanly so we don't stack duplicates
            for h in handles[1:]:
                obj = lib.get_object(lib.get_data(h))
                if obj and any(tok in obj.get_name() for tok in ("HeroProxy", "NovaHero_", "BodyProxy", "VisorProxy")):
                    try:
                        sub_sys.delete_subobject(root_handle, h, bp)
                    except Exception:
                        pass

            def add_part(label, mesh_obj, loc, scale, mat, rot=(0.0, 0.0, 0.0)):
                params = unreal.AddNewSubobjectParams(
                    parent_handle=root_handle,
                    new_class=unreal.StaticMeshComponent,
                    blueprint_context=bp,
                )
                nh, reason = sub_sys.add_new_subobject(params)
                if not lib.is_handle_valid(nh):
                    unreal.log_warning(f"[NovaPulse] Hero part {label} skipped: {reason}")
                    return
                sub_sys.rename_subobject(nh, unreal.Text(label))
                comp = lib.get_object(lib.get_data(nh))
                if comp:
                    if mesh_obj:
                        comp.set_static_mesh(mesh_obj)
                    if mat:
                        comp.set_material(0, mat)
                    comp.set_relative_location(unreal.Vector(loc[0], loc[1], loc[2]), False, False)
                    comp.set_relative_rotation(unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2]), False, False)
                    comp.set_relative_scale3d(unreal.Vector(scale[0], scale[1], scale[2]))
                    comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)

            # 17-part stylized Ananta x GTA IV protagonist (aligned cleanly to capsule base Z=-92)
            add_part("NovaHero_Torso", m_hero_torso, (0, 0, 22), (0.28, 0.44, 0.56), mats["hero_jacket"])
            add_part("NovaHero_Belt", cube, (0, 0, -4), (0.25, 0.38, 0.07), mats["iron"])
            add_part("NovaHero_Buckle", cube, (13, 0, -4), (0.04, 0.09, 0.06), mats["rim"])
            add_part("NovaHero_Scarf", m_hero_torso, (2, 0, 52), (0.26, 0.32, 0.14), mats["hero_scarf"])
            add_part("NovaHero_Neck", m_hero_limb, (0, 0, 59), (0.11, 0.11, 0.12), mats["skin"])
            add_part("NovaHero_Head", m_hero_head, (0, 0, 74), (0.22, 0.21, 0.26), mats["skin"])
            add_part("NovaHero_Hair", m_hero_hair, (-2, 0, 82), (0.26, 0.24, 0.22), mats["hero_hair"])
            add_part("NovaHero_Visor", cube, (11.5, 0, 75), (0.04, 0.18, 0.055), mats["hero_visor"])
            add_part("NovaHero_Pack", cube, (-17, 0, 26), (0.16, 0.28, 0.36), mats["iron"])
            add_part("NovaHero_PackCore", cube, (-25.5, 0, 28), (0.03, 0.11, 0.20), mats["hero_visor"])
            for side, tag in ((-1, "L"), (1, "R")):
                add_part(f"NovaHero_Leg{tag}", m_hero_limb, (0, side * 11, -44), (0.17, 0.17, 0.72), mats["hero_pants"])
                add_part(f"NovaHero_Boot{tag}", cube, (5, side * 11, -83), (0.27, 0.15, 0.13), mats["iron"])
                add_part(f"NovaHero_Arm{tag}", m_hero_limb, (0, side * 26, 22), (0.12, 0.12, 0.56), mats["hero_jacket"], rot=(side * 7.0, 0.0, 0.0))
                add_part(f"NovaHero_Glove{tag}", m_hero_head, (0, side * 29, -10), (0.095, 0.095, 0.11), mats["iron"])

            unreal.BlueprintEditorLibrary.compile_blueprint(bp)
            eal.save_asset(HERO_BP_PATH)
            unreal.log("[NovaPulse] Upgraded BP_NovaHeroCharacter to 17-part sculpted stylized hero!")
        except Exception as exc:
            unreal.log_warning(f"[NovaPulse] Hero BP upgrade partial: {exc}")

    upgrade_hero_character()

    # ------------------------------------------------------------------
    # Load & Clear Persistent Level
    # ------------------------------------------------------------------
    unreal.log(f"[NovaPulse] Rebuilding Ultra-Detail Avenue at {LEVEL_PATH}...")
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

    def part(label, loc, scale, mat, folder, mesh=cube, rot=(0.0, 0.0, 0.0), collide=True):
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
    # Atmosphere & Post-Process Volume (MOVABLE — zero rebuild warnings!)
    # ------------------------------------------------------------------
    sun = actor_sub.spawn_actor_from_class(
        unreal.DirectionalLight,
        unreal.Vector(0, 0, 14000),
        unreal.Rotator(roll=0.0, pitch=-24.0, yaw=-56.0),
    )
    if sun:
        sun.set_actor_label("Sun_CoastalDay")
        sun.set_folder_path("Ultra/Lighting")
        lc = sun.light_component
        lc.set_mobility(unreal.ComponentMobility.MOVABLE)
        lc.set_editor_property("intensity", 8.0)
        lc.set_editor_property("light_color", unreal.Color(255, 240, 214, 255))
        lc.set_editor_property("atmosphere_sun_light", True)

    for cls, lbl in (
        (unreal.SkyAtmosphere, "SkyAtmosphere_Liberty"),
        (unreal.VolumetricCloud, "VolumetricCloud_Overcast"),
    ):
        a = actor_sub.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        if a:
            a.set_actor_label(lbl)
            a.set_folder_path("Ultra/Lighting")

    sl = actor_sub.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 5000), unreal.Rotator(0, 0, 0))
    if sl:
        sl.set_actor_label("SkyLight_Liberty")
        sl.set_folder_path("Ultra/Lighting")
        slc = sl.light_component
        slc.set_mobility(unreal.ComponentMobility.MOVABLE)
        slc.set_editor_property("real_time_capture", True)
        slc.set_editor_property("intensity", 1.25)

    fog = actor_sub.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 220), unreal.Rotator(0, 0, 0))
    if fog:
        fog.set_actor_label("HeightFog_MistySkyline")
        fog.set_folder_path("Ultra/Lighting")
        fog.component.set_editor_property("fog_density", 0.0110)
        fog.component.set_editor_property("fog_height_falloff", 0.14)
        fog.component.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(0.68, 0.74, 0.76, 1.0))

    ppv = actor_sub.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    if ppv:
        ppv.set_actor_label("PostProcess_UltraLook")
        ppv.set_folder_path("Ultra/Lighting")
        ppv.set_editor_property("unbound", True)
        st = ppv.get_editor_property("settings")
        try:
            st.set_editor_property("override_bloom_intensity", True)
            st.set_editor_property("bloom_intensity", 0.34)
            st.set_editor_property("override_ambient_occlusion_intensity", True)
            st.set_editor_property("ambient_occlusion_intensity", 0.90)
            st.set_editor_property("override_vignette_intensity", True)
            st.set_editor_property("vignette_intensity", 0.28)
            ppv.set_editor_property("settings", st)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Avenue, Sidewalks, Cobblestone Plaza, Wet Puddles & Crosswalks
    # ------------------------------------------------------------------
    road_len = 66000.0
    part("GrandAvenue_Asphalt", (6000.0, 0.0, -50.0), (road_len / 100.0, 26.0, 1.0), mats["road"], "Ultra/Roads")
    part("CrossAvenue_Asphalt", (4000.0, 0.0, -51.0), (22.0, 480.0, 1.0), mats["road"], "Ultra/Roads")
    part("RightSide_Sidewalk", (6000.0, 2400.0, -32.0), (road_len / 100.0, 22.0, 0.85), mats["sidewalk"], "Ultra/Sidewalks")
    part("LeftSide_Sidewalk", (6000.0, -1620.0, -32.0), (road_len / 100.0, 6.4, 0.85), mats["sidewalk"], "Ultra/Sidewalks")
    part("Cobble_Plaza", (4000.0, 2650.0, -30.5), (36.0, 14.0, 0.85), mats["cobble"], "Ultra/Sidewalks")
    part("Park_Ground", (6000.0, -10800.0, -45.0), (road_len / 100.0, 180.0, 0.90), mats["grass"], "Ultra/Park")
    part("Harbor_Bay", (46000.0, 0.0, -160.0), (600.0, 1200.0, 1.0), mats["ocean"], "Ultra/Water", collide=False)

    # Subtle reflective rain puddles along the gutter catching sky & traffic signal glow
    for pi, (px, py, sx, sy) in enumerate([
        (-3400, 1080, 4.6, 1.9), (-1100, -1060, 5.2, 2.0), (2100, 1110, 4.8, 1.7),
        (5600, -1090, 6.0, 2.2), (10400, 1070, 5.0, 1.8),
    ]):
        part(f"RainPuddle_{pi}", (px, py, 0.8), (sx, sy, 0.01), mats["puddle"], "Ultra/Roads", mesh=sph, collide=False)

    for cx_bar in (-1400.0, 1600.0, 6400.0, 16400.0):
        part(f"StopBar_{int(cx_bar)}", (cx_bar - 190.0, 0.0, 1.5), (0.55, 24.5, 0.02), mats["paint_white"], "Ultra/RoadMarkings", collide=False)
        for sy in range(-1050, 1150, 210):
            part(f"Zebra_{int(cx_bar)}_{sy}", (cx_bar, float(sy), 1.5), (3.6, 1.05, 0.02), mats["paint_white"], "Ultra/RoadMarkings", collide=False)

    for ax in (-4600.0, -2800.0, 9200.0, 19500.0):
        for ay in (-620.0, 620.0):
            dir_s = 1.0 if ay > 0 else -1.0
            part(f"ArrowStem_{int(ax)}_{int(ay)}", (ax, ay, 1.6), (2.4, 0.32, 0.02), mats["paint_white"], "Ultra/RoadMarkings", collide=False)
            part(f"ArrowHeadL_{int(ax)}_{int(ay)}", (ax + dir_s * 125.0, ay + 24.0, 1.6), (0.95, 0.24, 0.02),
                 mats["paint_white"], "Ultra/RoadMarkings", rot=(0, 0, -35 * dir_s), collide=False)
            part(f"ArrowHeadR_{int(ax)}_{int(ay)}", (ax + dir_s * 125.0, ay - 24.0, 1.6), (0.95, 0.24, 0.02),
                 mats["paint_white"], "Ultra/RoadMarkings", rot=(0, 0, 35 * dir_s), collide=False)

    # Low stone park wall + capped pillars
    part("ParkWall_Main", (6000.0, -1930.0, 72.0), (road_len / 100.0, 0.72, 1.35), mats["stonewall"], "Ultra/Park")
    part("ParkWall_Coping", (6000.0, -1930.0, 146.0), (road_len / 100.0, 0.90, 0.22), mats["stone_trim"], "Ultra/Park", collide=False)
    for wx in range(-18000, 32000, 3200):
        part(f"ParkPillar_{wx}", (float(wx), -1930.0, 95.0), (0.98, 0.98, 1.9), mats["stonewall"], "Ultra/Park")
        part(f"ParkPillarCap_{wx}", (float(wx), -1930.0, 198.0), (1.18, 1.18, 0.24), mats["stone_trim"], "Ultra/Park", collide=False)

    # ------------------------------------------------------------------
    # Hero Helpers: Fire Escapes, Bus Shelters, Signals, Utility Poles, Trees, Cars
    # ------------------------------------------------------------------
    def build_fire_escape(tag, x_base, y_wall, normal_y, num_floors=4):
        f = "Ultra/FireEscapes"
        depth, width = 135.0, 380.0
        py = y_wall + normal_y * (depth * 0.5 + 8.0)
        for fl in range(num_floors):
            fz = 470.0 + fl * 370.0
            part(f"FE_{tag}_Plat_{fl}", (x_base, py, fz), (width / 100.0, depth / 100.0, 0.12), mats["iron"], f, collide=False)
            fy = py + normal_y * (depth * 0.48)
            part(f"FE_{tag}_RailTop_{fl}", (x_base, fy, fz + 102.0), (width / 100.0, 0.08, 0.08), mats["iron"], f, collide=False)
            part(f"FE_{tag}_RailMid_{fl}", (x_base, fy, fz + 56.0), (width / 100.0, 0.06, 0.06), mats["iron"], f, collide=False)
            for px_off in (-width * 0.46, 0.0, width * 0.46):
                part(f"FE_{tag}_Post_{fl}_{int(px_off)}", (x_base + px_off, fy, fz + 52.0), (0.07, 0.07, 1.05), mats["iron"], f, collide=False)
            if fl < num_floors - 1:
                for side_x in (-24.0, 24.0):
                    part(f"FE_{tag}_Ladder_{fl}_{int(side_x)}", (x_base + side_x, fy + normal_y * 12.0, fz + 195.0),
                         (0.06, 0.06, 4.15), mats["iron"], f, rot=(18.0 * normal_y, 0.0, 0.0), collide=False)
                for ri in range(6):
                    frac = (ri + 0.5) / 6.0
                    rz = fz + 20.0 + frac * 350.0
                    ry = fy + normal_y * (12.0 + (frac - 0.5) * 125.0)
                    part(f"FE_{tag}_Rung_{fl}_{ri}", (x_base, ry, rz), (0.50, 0.05, 0.05), mats["iron"], f, collide=False)

    def build_bus_shelter(tag, x, y):
        f = "Ultra/StreetProps"
        for ox in (-210.0, 210.0):
            for oy in (-78.0, 78.0):
                part(f"Bus_{tag}_Post_{int(ox)}_{int(oy)}", (x + ox, y + oy, 130.0), (0.11, 0.11, 2.6), mats["iron"], f)
        part(f"Bus_{tag}_BackGlass", (x, y + 76.0, 128.0), (4.2, 0.06, 2.05), mats["bus_glass"], f)
        part(f"Bus_{tag}_SideGlass", (x - 208.0, y, 128.0), (0.06, 1.56, 2.05), mats["bus_glass"], f)
        part(f"Bus_{tag}_RoofMid", (x, y, 272.0), (4.45, 0.92, 0.08), mats["bus_roof"], f, collide=False)
        part(f"Bus_{tag}_RoofFront", (x, y - 62.0, 258.0), (4.45, 0.65, 0.08), mats["bus_roof"], f, rot=(22.0, 0.0, 0.0), collide=False)
        part(f"Bus_{tag}_RoofBack", (x, y + 62.0, 258.0), (4.45, 0.65, 0.08), mats["bus_roof"], f, rot=(-22.0, 0.0, 0.0), collide=False)
        for rx in (-210.0, -70.0, 70.0, 210.0):
            part(f"Bus_{tag}_Rib_{int(rx)}", (x + rx, y, 266.0), (0.08, 1.78, 0.16), mats["iron"], f, collide=False)
        part(f"Bus_{tag}_BenchSeat", (x, y + 40.0, 52.0), (2.7, 0.48, 0.09), mats["bench_wood"], f)
        for bx in (-110.0, 110.0):
            part(f"Bus_{tag}_BenchLeg_{int(bx)}", (x + bx, y + 40.0, 26.0), (0.10, 0.42, 0.50), mats["iron"], f)

    def build_sculpted_car(tag, x, y, yaw, body_mat, is_taxi=False):
        """20-part sculpted sedan/taxi using smooth SM_SedanBody + SM_SedanCabin + clearcoat paint + plates + chrome bumpers."""
        f = "Ultra/Vehicles"
        rad = math.radians(yaw)
        fx, fy = math.cos(rad), math.sin(rad)
        rx, ry = -fy, fx

        def local(lx, ly, lz):
            return (x + fx * lx + rx * ly, y + fy * lx + ry * ly, lz)

        if has_custom_car:
            part(f"Car_{tag}_Body", local(0, 0, 0), (1.0, 1.0, 1.0), body_mat, f, mesh=m_sedan_body, rot=(0, 0, yaw))
            part(f"Car_{tag}_Cabin", local(0, 0, 0), (1.0, 1.0, 1.0), mats["car_glass"], f, mesh=m_sedan_cabin, rot=(0, 0, yaw), collide=False)
        else:
            part(f"Car_{tag}_Body", local(0, 0, 58), (4.55, 1.92, 0.72), body_mat, f, rot=(0, 0, yaw))
            part(f"Car_{tag}_Cabin", local(-28, 0, 112), (2.25, 1.66, 0.62), mats["car_glass"], f, rot=(0, 0, yaw), collide=False)
            part(f"Car_{tag}_Roof", local(-28, 0, 144), (2.10, 1.60, 0.09), body_mat, f, rot=(0, 0, yaw), collide=False)
        part(f"Car_{tag}_Grille", local(229, 0, 54), (0.08, 1.05, 0.30), mats["iron"], f, rot=(0, 0, yaw), collide=False)
        part(f"Car_{tag}_BumperF", local(234, 0, 34), (0.16, 1.94, 0.18), mats["rim"], f, rot=(0, 0, yaw), collide=False)
        part(f"Car_{tag}_BumperR", local(-234, 0, 36), (0.16, 1.94, 0.18), mats["rim"], f, rot=(0, 0, yaw), collide=False)
        part(f"Car_{tag}_PlateR", local(-238, 0, 54), (0.05, 0.46, 0.18), mats["plate"], f, rot=(0, 0, yaw), collide=False)
        for sy in (-66, 66):
            part(f"Car_{tag}_HL_{sy}", local(228, sy, 66), (0.10, 0.36, 0.18), mats["headlight"], f, rot=(0, 0, yaw), collide=False)
            part(f"Car_{tag}_TL_{sy}", local(-228, sy, 68), (0.10, 0.42, 0.18), mats["taillight"], f, rot=(0, 0, yaw), collide=False)
            part(f"Car_{tag}_Mir_{sy}", local(72, sy * 1.56, 98), (0.16, 0.22, 0.14), body_mat, f, rot=(0, 0, yaw), collide=False)
        for wx in (-142, 142):
            for wy in (-94, 94):
                part(f"Car_{tag}_Tire_{wx}_{wy}", local(wx, wy, 36), (0.72, 0.72, 0.28), mats["tire"], f, mesh=cyl, rot=(90.0, 0.0, yaw), collide=False)
                part(f"Car_{tag}_Rim_{wx}_{wy}", local(wx, wy * 1.03, 36), (0.42, 0.42, 0.30), mats["rim"], f, mesh=cyl, rot=(90.0, 0.0, yaw), collide=False)
        if is_taxi:
            part(f"Car_{tag}_TaxiSign", local(-15, 0, 160), (0.34, 0.68, 0.22), mats["headlight"], f, rot=(0, 0, yaw), collide=False)

    def build_traffic_gantry(tag, x_pos, road_y_min, road_y_max):
        f = "Ultra/TrafficSignals"
        span = road_y_max - road_y_min
        mid_y = (road_y_min + road_y_max) * 0.5
        for side_y in (road_y_min, road_y_max):
            part(f"SigPole_{tag}_{int(side_y)}", (x_pos, side_y, 380), (0.26, 0.26, 7.6), mats["iron"], f, mesh=cyl)
        part(f"SigWireTop_{tag}", (x_pos, mid_y, 680), (0.06, span / 100.0, 0.06), mats["wire"], f, collide=False)
        part(f"SigWireBot_{tag}", (x_pos, mid_y, 610), (0.06, span / 100.0, 0.06), mats["wire"], f, collide=False)
        for idx, hy in enumerate((mid_y - 420.0, mid_y + 420.0)):
            part(f"SigBox_{tag}_{idx}", (x_pos, hy, 560), (0.38, 0.44, 1.32), mats["iron"], f, collide=False)
            part(f"SigGreen_{tag}_{idx}", (x_pos - 21.0, hy, 518), (0.12, 0.24, 0.24), mats["sig_green"], f, mesh=sph, collide=False)
            part(f"SigAmber_{tag}_{idx}", (x_pos - 21.0, hy, 560), (0.12, 0.22, 0.22), mats["sig_amber"], f, mesh=sph, collide=False)
            part(f"SigRed_{tag}_{idx}", (x_pos - 21.0, hy, 602), (0.12, 0.22, 0.22), mats["sig_red"], f, mesh=sph, collide=False)

    def build_utility_pole_run(xs, y_pos):
        f = "Ultra/UtilityPoles"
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
                    part(f"CableA_{i}_{int(wy)}", (px + seg_len * 0.25, wy, mid_z), (half / 100.0, 0.05, 0.05),
                         mats["wire"], f, rot=(0.0, -sag_deg, 0.0), collide=False)
                    part(f"CableB_{i}_{int(wy)}", (px + seg_len * 0.75, wy, mid_z), (half / 100.0, 0.05, 0.05),
                         mats["wire"], f, rot=(0.0, sag_deg, 0.0), collide=False)

    def build_street_lamp(tag, x, y, arm_dir_y=-1.0):
        f = "Ultra/StreetProps"
        part(f"LampBase_{tag}", (x, y, 42), (0.42, 0.42, 0.84), mats["stone_trim"], f, mesh=cyl)
        part(f"LampPole_{tag}", (x, y, 420), (0.18, 0.18, 7.6), mats["iron"], f, mesh=cyl)
        part(f"LampArm_{tag}", (x, y + arm_dir_y * 95.0, 770), (0.12, 2.1, 0.12), mats["iron"], f, rot=(arm_dir_y * -14.0, 0, 0), collide=False)
        part(f"LampHead_{tag}", (x, y + arm_dir_y * 195.0, 785), (0.36, 0.68, 0.18), mats["headlight"], f, collide=False)

    def build_park_tree(tag, x, y, scale=1.0, palette_idx=0):
        f = "Ultra/ParkTrees"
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
            (0, 0, 760, 5.8, 5.4, 4.9, m_a),
            (180, 120, 680, 4.7, 4.4, 4.1, m_b),
            (-170, 90, 700, 4.6, 4.7, 3.9, m_a),
            (90, -170, 690, 4.3, 4.5, 3.7, m_b),
            (-110, -130, 810, 4.2, 4.1, 3.9, m_a),
            (210, -60, 840, 3.9, 3.9, 3.5, m_a),
            (0, 180, 900, 3.7, 3.7, 3.3, m_b),
        ]
        for ci, (ox, oy, oz, sx, sy, sz, cm) in enumerate(clusters):
            part(f"TreeLeaf_{tag}_{ci}", (x + ox * scale, y + oy * scale, oz * scale),
                 (sx * scale, sy * scale, sz * scale), cm, f, mesh=m_canopy, rot=(0, 0, ci * 47.0), collide=False)

    # ------------------------------------------------------------------
    # RIGHT-SIDE HERO APARTMENTS + GLOWING STOREFRONTS + ROOF GRAVEL + BILLBOARDS
    # ------------------------------------------------------------------
    rng = random.Random(2027)
    anchor_cls = unreal.load_class(None, "/Script/NovaPulse.NovaGrappleAnchor")
    prop_cls = unreal.load_class(None, "/Script/NovaPulse.NovaDestructibleProp")
    car_cls = unreal.load_class(None, "/Script/NovaPulse.NovaTrafficCar")
    ped_cls = unreal.load_class(None, "/Script/NovaPulse.NovaPedestrian")
    hism_cls = unreal.load_class(None, "/Script/NovaPulse.NovaInstancedDetailCluster")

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
        # Ground-floor glowing Liberty City storefront + awning!
        part(f"Apt_{i}_Storefront", (bx, by, 300), ((bw + 80) / 100.0, (bd + 80) / 100.0, 6.0), mats["storefront"], "Ultra/Buildings")
        part(f"Apt_{i}_Cornice1", (bx, by, 615), ((bw + 180) / 100.0, (bd + 180) / 100.0, 0.45), mats["stone_trim"], "Ultra/Buildings", collide=False)
        part(f"Apt_{i}_Shaft", (bx, by, 600 + bh * 0.5), (bw / 100.0, bd / 100.0, bh / 100.0), mats[mkey], "Ultra/Buildings")
        top_z = 600 + bh
        for fz in range(1800, int(top_z), 1800):
            part(f"Apt_{i}_Ledge_{fz}", (bx, by - bd * 0.51, float(fz)), ((bw + 40) / 100.0, 0.35, 0.25), mats["stone_trim"], "Ultra/Buildings", collide=False)
        part(f"Apt_{i}_RoofPad", (bx, by, top_z + 4), ((bw + 10) / 100.0, (bd + 10) / 100.0, 0.12), mats["roofgravel"], "Ultra/Buildings", collide=False)
        part(f"Apt_{i}_Parapet", (bx, by, top_z + 50), ((bw + 130) / 100.0, (bd + 130) / 100.0, 1.0), mats["stone_trim"], "Ultra/Buildings", collide=False)
        part(f"Apt_{i}_HVAC", (bx + bw * 0.16, by, top_z + 180), (5.5, 4.5, 2.8), mats["iron"], "Ultra/Buildings")
        if mkey in ("limestone", "brick"):
            wx, wy = bx - bw * 0.18, by - bd * 0.12
            part(f"WT_Tank_{i}", (wx, wy, top_z + 360), (2.4, 2.4, 2.8), mats["wood_pole"], "Ultra/Buildings", mesh=cyl, collide=False)
            for lx_o in (-75, 75):
                for ly_o in (-75, 75):
                    part(f"WT_Leg_{i}_{lx_o}_{ly_o}", (wx + lx_o, wy + ly_o, top_z + 140), (0.14, 0.14, 2.8), mats["iron"], "Ultra/Buildings", collide=False)
        if has_fe:
            build_fire_escape(f"B{i}", bx - bw * 0.18, by - bd * 0.50, -1.0, num_floors=min(4, max(2, int(bh // 1300))))
        if anchor_cls:
            a = actor_sub.spawn_actor_from_class(anchor_cls, unreal.Vector(bx, by - bd * 0.54, min(top_z * 0.72, 4800.0)), unreal.Rotator(0, 0, 0))
            if a:
                a.set_actor_label(f"Anchor_Apt{i}")
                a.set_folder_path("Ultra/GrappleAnchors")

    # 2 Giant glowing Ananta x Liberty City billboards above the avenue
    for bi, (bx, by, bz) in enumerate([(1600, 2480, 1850), (15800, 2320, 2100)]):
        part(f"BillboardFrame_{bi}", (bx, by, bz), (0.28, 12.6, 5.4), mats["iron"], "Ultra/Billboards", collide=False)
        part(f"BillboardFace_{bi}", (bx - 16, by, bz), (0.08, 12.0, 4.9), mats["billboard"], "Ultra/Billboards", collide=False)

    # Secondary city row + distant Art-Deco skyline spires
    for i, bx in enumerate(range(-12000, 32000, 5200)):
        bh = rng.uniform(5500, 13500)
        mk = rng.choice(["glass", "limestone", "brick"])
        part(f"BackRowR_{i}", (float(bx), 9800.0, bh * 0.5), (42.0, 40.0, bh / 100.0), mats[mk], "Ultra/BackRow")
        part(f"BackRowL_{i}", (float(bx), -19500.0, bh * 0.55), (46.0, 44.0, (bh * 1.1) / 100.0), mats["skyline_haze"], "Ultra/BackRow", collide=False)

    skyline = [
        (36000, -10500, 4800, 4800, 17000, False),
        (37500, -5200, 3800, 3800, 22500, True),
        (38500, 800, 4400, 4400, 26500, True),
        (36500, 6200, 4200, 4200, 19800, False),
        (41000, -2400, 3600, 3600, 31000, True),
        (35000, -15500, 4200, 4200, 14500, False),
        (40500, 9500, 4600, 4600, 21500, True),
    ]
    for si, (sx, sy, sw, sd, sh, spire) in enumerate(skyline):
        part(f"Skyline_{si}_T1", (sx, sy, sh * 0.30), (sw / 100.0, sd / 100.0, (sh * 0.60) / 100.0), mats["skyline_haze"], "Ultra/Skyline", collide=False)
        part(f"Skyline_{si}_T2", (sx, sy, sh * 0.72), ((sw * 0.72) / 100.0, (sd * 0.72) / 100.0, (sh * 0.28) / 100.0), mats["skyline_haze"], "Ultra/Skyline", collide=False)
        part(f"Skyline_{si}_T3", (sx, sy, sh * 0.92), ((sw * 0.44) / 100.0, (sd * 0.44) / 100.0, (sh * 0.14) / 100.0), mats["skyline_haze"], "Ultra/Skyline", collide=False)
        if spire:
            part(f"Skyline_{si}_Spire", (sx, sy, sh * 1.12), (2.2, 2.2, (sh * 0.28) / 100.0), mats["skyline_haze"], "Ultra/Skyline", mesh=cyl, collide=False)
            part(f"Skyline_{si}_Beacon", (sx, sy, sh * 1.26), (1.8, 1.8, 1.8), mats["sig_red"], "Ultra/Skyline", mesh=sph, collide=False)

    # ------------------------------------------------------------------
    # Street Furniture, Signals, Utility Poles & Park Trees
    # ------------------------------------------------------------------
    build_bus_shelter("Main_East", -1550.0, 1780.0)
    build_bus_shelter("Mid_East", 9800.0, 1780.0)
    build_traffic_gantry("MainInt", 1200.0, -1420.0, 1420.0)
    build_traffic_gantry("EastInt", 16000.0, -1420.0, 1420.0)
    build_utility_pole_run([-4200, -100, 4200, 8800, 13400, 18000, 22600], 1520.0)

    for li, lx in enumerate(range(-6000, 26000, 4200)):
        build_street_lamp(f"L_{li}", float(lx), -1460.0, arm_dir_y=1.0)
        build_street_lamp(f"R_{li}", float(lx + 1800), 1520.0, arm_dir_y=-1.0)

    for hi, hx in enumerate((-3200.0, 5200.0, 13200.0)):
        part(f"Hydrant_{hi}", (hx, 1420.0, 45.0), (0.34, 0.34, 0.90), mats["hydrant"], "Ultra/StreetProps", mesh=cyl)
        part(f"Mailbox_{hi}", (hx + 450.0, 1480.0, 62.0), (0.58, 0.58, 1.24), mats["mailbox"], "Ultra/StreetProps")
        part(f"ParkBench_{hi}", (hx - 600.0, -1720.0, 42.0), (2.2, 0.58, 0.14), mats["bench_wood"], "Ultra/Park")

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
    # Sculpted 20-Part Parked Cars + Moving Spinning-Wheel ANovaTrafficCar!
    # ------------------------------------------------------------------
    build_sculpted_car("Parked_HeroFG", -2950.0, 960.0, 0.0, mats["sedan_silver"], is_taxi=False)
    build_sculpted_car("Parked_Ahead", -2250.0, 960.0, 0.0, mats["sedan_burgundy"], is_taxi=False)
    build_sculpted_car("Taxi_Lane_01", -600.0, 560.0, 0.0, mats["taxi_yellow"], is_taxi=True)
    build_sculpted_car("Taxi_Lane_02", 2600.0, 560.0, 0.0, mats["taxi_yellow"], is_taxi=True)
    build_sculpted_car("Taxi_Lane_03", 5400.0, -560.0, 180.0, mats["taxi_yellow"], is_taxi=True)
    build_sculpted_car("Sedan_Lane_04", 1800.0, -560.0, 180.0, mats["sedan_navy"], is_taxi=False)
    build_sculpted_car("Sedan_Lane_05", 3200.0, -960.0, 180.0, mats["sedan_dark"], is_taxi=False)
    build_sculpted_car("Taxi_Lane_06", 8800.0, 560.0, 0.0, mats["taxi_yellow"], is_taxi=True)

    if car_cls:
        car_lanes = [
            ((-16000, -240, 0), (30000, -240, 0), 1150.0, 0.12, mats["taxi_yellow"], True),
            ((30000, 240, 0), (-16000, 240, 0), 1280.0, 0.34, mats["taxi_yellow"], True),
            ((-16000, -240, 0), (30000, -240, 0), 1040.0, 0.56, mats["sedan_silver"], False),
            ((30000, 240, 0), (-16000, 240, 0), 1190.0, 0.72, mats["sedan_burgundy"], False),
            ((-16000, -240, 0), (30000, -240, 0), 1320.0, 0.85, mats["sedan_navy"], False),
            ((30000, 240, 0), (-16000, 240, 0), 1100.0, 0.94, mats["sedan_dark"], False),
        ]
        for ci, (s, e, spd, prog, cmat, is_tx) in enumerate(car_lanes):
            car = actor_sub.spawn_actor_from_class(car_cls, unreal.Vector(s[0], s[1], s[2]), unreal.Rotator(0, 0, 0))
            if car:
                car.set_actor_label(f"MovingTraffic_{ci:02d}")
                car.set_folder_path("Ultra/MovingTraffic")
                car.set_editor_property("start_location", unreal.Vector(s[0], s[1], s[2]))
                car.set_editor_property("end_location", unreal.Vector(e[0], e[1], e[2]))
                car.set_editor_property("speed", spd)
                car.set_editor_property("start_progress", prog)
                try:
                    car.setup_detailed_vehicle(
                        m_sedan_body if has_custom_car else None,
                        m_sedan_cabin if has_custom_car else None,
                        cube, cyl,
                        cmat, mats["car_glass"], mats["tire"], mats["rim"], mats["iron"],
                        mats["headlight"], mats["taillight"], mats["plate"],
                        is_tx, has_custom_car,
                    )
                except Exception as exc:
                    unreal.log_warning(f"[NovaPulse] Moving car detail setup fallback (rebuild C++ in VS 2026): {exc}")

    # ------------------------------------------------------------------
    # 18 Articulated Walking Sidewalk Pedestrians (ANovaPedestrian!)
    # ------------------------------------------------------------------
    if ped_cls:
        for pi in range(18):
            side_y = 1860.0 + (pi % 3) * 180.0 if pi % 2 == 0 else -1540.0 - (pi % 2) * 140.0
            xa = -5200.0 + (pi * 1350.0) % 18000.0
            xb = xa + (4200.0 if pi % 2 == 0 else -4200.0)
            ped = actor_sub.spawn_actor_from_class(ped_cls, unreal.Vector(xa, side_y, 11.0), unreal.Rotator(0, 0, 0))
            if ped:
                ped.set_actor_label(f"Pedestrian_{pi:02d}")
                ped.set_folder_path("Ultra/Pedestrians")
                ped.set_editor_property("point_a", unreal.Vector(xa, side_y, 11.0))
                ped.set_editor_property("point_b", unreal.Vector(xb, side_y, 11.0))
                ped.set_editor_property("walk_speed", rng.uniform(125.0, 178.0))
                ped.set_editor_property("start_progress", rng.uniform(0.05, 0.95))
                ped.set_editor_property("phase_offset", rng.uniform(0.0, 6.28))
                ped.setup_pedestrian_appearance(
                    m_hero_torso, m_hero_head, m_hero_hair, m_hero_limb, cube,
                    rng.choice(mats["ped_jackets"]),
                    rng.choice(mats["ped_pants"]),
                    mats["skin"],
                    rng.choice(mats["ped_hair"]),
                    mats["iron"],
                    mats["bench_wood"],
                    (pi % 3 == 0),
                )
    else:
        unreal.log_warning("[NovaPulse] ANovaPedestrian class missing — rebuild NovaPulseEditor in VS 2026 to enable walking pedestrians!")

    # ------------------------------------------------------------------
    # GPU-Instanced Micro-Details (100k -> 1,000,000 inside ~8 HISM Actors!)
    # ------------------------------------------------------------------
    def spawn_hism(label, mesh, mat, count, bmin, bmax, smin, smax, yaw=True, tilt=False, cull_end=18000, seed=101):
        if not hism_cls:
            return 0
        actor = actor_sub.spawn_actor_from_class(hism_cls, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        if not actor:
            return 0
        actor.set_actor_label(label)
        actor.set_folder_path("Ultra/MicroDetailHISM")
        actor.configure_cluster(mesh, mat, int(cull_end * 0.65), int(cull_end), False)
        actor.populate_box_scatter(
            int(count),
            unreal.Vector(bmin[0], bmin[1], bmin[2]),
            unreal.Vector(bmax[0], bmax[1], bmax[2]),
            unreal.Vector(smin[0], smin[1], smin[2]),
            unreal.Vector(smax[0], smax[1], smax[2]),
            yaw, tilt, int(seed),
        )
        return int(actor.get_instance_count())

    if hism_cls:
        unreal.log(f"[NovaPulse] Generating {total_instances:,} GPU-instanced micro-details natively in C++...")
        spawned_total = 0
        spawned_total += spawn_hism("HISM_FallenLeaves_Park", m_tile, mats["leaf_autumn"], counts["leaves_park"],
                                    (-9000, -10500, 1.5), (26000, -1950, 2.8), (0.08, 0.06, 1.0), (0.20, 0.16, 1.0),
                                    yaw=True, tilt=False, cull_end=15000, seed=11)
        spawned_total += spawn_hism("HISM_FallenLeaves_Curb", m_tile, mats["leaf_rust"], counts["leaves_curb"],
                                    (-9000, -1280, 1.4), (26000, -960, 2.4), (0.07, 0.05, 1.0), (0.18, 0.14, 1.0),
                                    yaw=True, tilt=False, cull_end=12000, seed=22)
        spawned_total += spawn_hism("HISM_GrassTufts_Park", m_micro, mats["leaf_olive"], counts["grass_tufts"],
                                    (-9000, -10500, 5.0), (26000, -1980, 8.0), (0.04, 0.04, 0.14), (0.09, 0.09, 0.34),
                                    yaw=True, tilt=True, cull_end=11000, seed=33)
        spawned_total += spawn_hism("HISM_SidewalkLitter", m_tile, mats["litter_paper"], counts["sidewalk_litter"],
                                    (-8000, 1340, 11.4), (25000, 2450, 11.9), (0.04, 0.03, 1.0), (0.14, 0.10, 1.0),
                                    yaw=True, tilt=False, cull_end=10000, seed=44)
        spawned_total += spawn_hism("HISM_RoadGrit", m_tile, mats["stone_trim"], counts["road_grit"],
                                    (-8000, -1240, 0.8), (25000, 1240, 1.2), (0.02, 0.02, 1.0), (0.06, 0.05, 1.0),
                                    yaw=True, tilt=False, cull_end=7500, seed=55)
        # Scatter roof gravel directly onto each hero apartment's exact rooftop elevation inside ONE HISM actor
        roof_actor = actor_sub.spawn_actor_from_class(hism_cls, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        if roof_actor:
            roof_actor.set_actor_label("HISM_RoofGravel")
            roof_actor.set_folder_path("Ultra/MicroDetailHISM")
            roof_actor.configure_cluster(m_micro, mats["roofgravel"], 12000, 22000, False)
            per_roof = max(1, counts["roof_gravel"] // len(hero_buildings))
            for ri, (bx, by, bw, bd, bh, _mk, _fe) in enumerate(hero_buildings):
                top_z = 600.0 + bh + 12.0
                roof_actor.populate_box_scatter(
                    int(per_roof),
                    unreal.Vector(bx - bw * 0.44, by - bd * 0.44, top_z),
                    unreal.Vector(bx + bw * 0.44, by + bd * 0.44, top_z + 6.0),
                    unreal.Vector(0.12, 0.12, 0.04),
                    unreal.Vector(0.35, 0.35, 0.12),
                    True, False, 660 + ri,
                )
            spawned_total += int(roof_actor.get_instance_count())
        spawned_total += spawn_hism("HISM_CobbleAccents", m_tile, mats["cobble"], counts["cobble_accents"],
                                    (2200, 1980, 12.6), (5800, 3300, 13.0), (0.18, 0.18, 1.0), (0.42, 0.36, 1.0),
                                    yaw=True, tilt=False, cull_end=12000, seed=77)
        spawned_total += spawn_hism("HISM_WallChips", m_micro, mats["stonewall"], counts["wall_chips"],
                                    (-10000, -1965, 15.0), (26000, -1895, 135.0), (0.06, 0.05, 0.04), (0.18, 0.10, 0.10),
                                    yaw=True, tilt=True, cull_end=9000, seed=88)
        unreal.log(f"[NovaPulse] HISM complete! {spawned_total:,} micro-detail instances packed into just 8 Actors.")
    else:
        unreal.log_warning("[NovaPulse] ANovaInstancedDetailCluster missing — rebuild NovaPulseEditor in VS 2026 for 100k-1M HISM micro-details!")

    # Destructible street props
    if prop_cls:
        for pi, px in enumerate((-1900.0, 400.0, 3200.0, 6200.0, 9200.0, 12200.0)):
            p = actor_sub.spawn_actor_from_class(prop_cls, unreal.Vector(px, 1980.0, 95.0), unreal.Rotator(0, 0, 0))
            if p:
                p.set_actor_label(f"StreetCrate_{pi:02d}")
                p.set_folder_path("Ultra/Props")
                comps = p.get_components_by_class(unreal.StaticMeshComponent)
                if comps:
                    comps[0].set_static_mesh(cube)
                    comps[0].set_world_scale3d(unreal.Vector(0.95, 0.95, 1.55))
                    comps[0].set_material(0, mats["hydrant"] if pi % 2 == 0 else mats["taxi_yellow"])

    # PlayerStart looking right down the avenue
    ps = actor_sub.spawn_actor_from_class(
        unreal.PlayerStart,
        unreal.Vector(-4300.0, 420.0, 115.0),
        unreal.Rotator(roll=0.0, pitch=0.0, yaw=-4.0),
    )
    if ps:
        ps.set_actor_label("PlayerStart_UltraVantage")
        ps.set_folder_path("Ultra/Spawns")

    gm_bp = unreal.load_asset(GM_PATH)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if gm_bp and world:
        world.get_world_settings().set_editor_property("default_game_mode", gm_bp.generated_class())

    level_sub.save_current_level()
    unreal.log("[NovaPulse] ULTRA-DETAIL METROPOLIS READY! Hit Play (or press F for Golden Hour / Neon Night)!")


if __name__ == "__main__":
    build_in_unreal()
