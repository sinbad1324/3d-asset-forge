"""Automated QA gate for rigged insect GLBs (Blender 5.2+ headless).

Usage:
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup \\
        --python qa_gate.py -- <rigged.glb> <spec.json> <out_dir>

Outputs into <out_dir>:
    <stem>_qa_report.json  -- structured static + dynamic QA metrics and failures
    <stem>_qa_sheet.png    -- textured multi-pose contact sheet (3/4, side, top, closeup)

Exit code:
    0 on PASS, 1 on FAIL.
"""

from __future__ import annotations

import json
import math
import os
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree


# ---------------------------------------------------------------------------
# Thresholds
# ---------------------------------------------------------------------------
MAX_TRIS = int(os.environ.get('MAX_TRIS', 100000))   # viewer budget; set MAX_TRIS=20000 to check one Roblox MeshPart
MAX_INFLUENCES = 1
MAX_JOINT_GAP_RATIO = 0.015          # 1.5% of body length (vs rest)
MAX_BVH_OVERLAP_PCT = 3.5            # calibrated on 2026-12-22: the three rigs the user accepted reach 0.2 to 2.9 % (thick legs, folded wings)
MAX_INTRA_STRETCH_RATIO = 0.005      # 0.5% of body length (rigid pieces should be ~0)
MAX_CENTROID_DIST_BODY_RATIO = 0.20  # 20% of body length for body/leg/head pieces
MAX_CENTROID_DIST_WING_RATIO = 0.35  # 35% of body length for wing plates (short root bone)
STRAY_ISLAND_MAX_TRIS = 50
STRAY_ISLAND_MAX_FRAC = 0.05
WELD_DIST = 1e-5
TILE_W = 320
TILE_H = 240


# ---------------------------------------------------------------------------
# Tiny built-in 5x7 bitmap font for contact-sheet labels (zero external deps)
# ---------------------------------------------------------------------------
FONT_5X7 = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "11110", "10001", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
}


def draw_label_top_down(img_td: np.ndarray, text: str, x: int, y: int,
                        fg=(1.0, 1.0, 1.0, 1.0), bg=(0.08, 0.09, 0.11, 0.78), scale: int = 1) -> None:
    """Draw readable text onto a top-down float32 RGBA image (in-place)."""
    text = text.upper()
    h, w, _ = img_td.shape
    char_w = 6 * scale
    char_h = 7 * scale
    pad = 3
    box_w = len(text) * char_w + pad * 2
    box_h = char_h + pad * 2
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(w, x + box_w), min(h, y + box_h)
    if x0 >= x1 or y0 >= y1:
        return
    alpha = bg[3]
    img_td[y0:y1, x0:x1, :3] = img_td[y0:y1, x0:x1, :3] * (1.0 - alpha) + np.array(bg[:3]) * alpha
    img_td[y0:y1, x0:x1, 3] = 1.0
    cx = x + pad
    cy = y + pad
    for ch in text:
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == "1":
                    py0 = cy + ry * scale
                    px0 = cx + rx * scale
                    py1 = min(h, py0 + scale)
                    px1 = min(w, px0 + scale)
                    if 0 <= py0 < h and 0 <= px0 < w:
                        img_td[py0:py1, px0:px1] = fg
        cx += char_w


# ---------------------------------------------------------------------------
# Spec parsing & bone limits
# ---------------------------------------------------------------------------
def is_wing_bone(name: str) -> bool:
    return "wing" in name.lower()


def parse_spec(spec: dict) -> tuple[list[str], dict[str, str | None], dict[str, dict[str, tuple[float, float]]]]:
    """Return (expected_bone_names, spec_parent_map, bone_limits_deg).

    Handles both specs where legs are already listed in bones[] (mante, libellule)
    and specs where legs are expanded from legs.sides/indices/segments (fourmi).
    """
    expected: list[str] = []
    seen: set[str] = set()
    parent_map: dict[str, str | None] = {}
    limits: dict[str, dict[str, tuple[float, float]]] = {}

    for b in spec.get("bones", []):
        name = b["name"]
        if name not in seen:
            expected.append(name)
            seen.add(name)
        parent_map[name] = b.get("parent")
        if "limits" in b and isinstance(b["limits"], dict):
            limits[name] = {k: (float(v[0]), float(v[1])) for k, v in b["limits"].items() if len(v) == 2}

    legs_cfg = spec.get("legs") or {}
    seg_limits: dict[str, dict[str, tuple[float, float]]] = {}
    seg_parent_name: dict[str, str] = {}
    for seg in legs_cfg.get("segments", []):
        sname = seg["name"]
        seg_parent_name[sname] = seg.get("parent", "Thorax")
        if "limits" in seg and isinstance(seg["limits"], dict):
            seg_limits[sname] = {k: (float(v[0]), float(v[1])) for k, v in seg["limits"].items() if len(v) == 2}

    for side in legs_cfg.get("sides", []):
        for idx in legs_cfg.get("indices", []):
            prev_bone = None
            for seg in legs_cfg.get("segments", []):
                sname = seg["name"]
                bname = f"Leg_{side}{idx}_{sname}"
                if bname not in seen:
                    expected.append(bname)
                    seen.add(bname)
                if bname not in parent_map:
                    p_raw = seg_parent_name[sname]
                    if prev_bone is not None and p_raw in seg_parent_name:
                        parent_map[bname] = prev_bone
                    else:
                        parent_map[bname] = p_raw
                if bname not in limits and sname in seg_limits:
                    limits[bname] = dict(seg_limits[sname])
                prev_bone = bname

    # Derive wing flap limits from spec["flight"] when wing bones omit explicit limits (e.g. mantis)
    flight = spec.get("flight") or {}
    if flight:
        amp = float(flight.get("flapAmplitudeDeg", 30.0))
        off = float(flight.get("flapOffsetDeg", 0.0))
        max_flap = amp + abs(off)
        max_bank = float(flight.get("maxBankDeg", 25.0))
        for name in expected:
            if is_wing_bone(name) and name not in limits:
                limits[name] = {
                    "flap": (-max_flap, max_flap),
                    "sweep": (-min(25.0, max_bank), min(25.0, max_bank)),
                    "pitch": (-20.0, 20.0),
                }

    return expected, parent_map, limits


def clamp_deg(bone_name: str, axis: str, deg: float,
              limits: dict[str, dict[str, tuple[float, float]]]) -> float:
    """Strictly clamp requested degrees into spec limits (0.0 if axis/bone has no spec limit)."""
    blim = limits.get(bone_name)
    if not blim or axis not in blim:
        return 0.0
    lo, hi = blim[axis]
    return max(lo, min(hi, float(deg)))


def make_pose_quat(bone_name: str, req: dict[str, float],
                   limits: dict[str, dict[str, tuple[float, float]]]) -> tuple[Quaternion, dict[str, float]]:
    """Build local-space Quaternion strictly within spec limits.

    In Blender bone local coordinates (Y along bone, X transverse pitch, Z dorsal yaw):
      - Non-wing bones: pitch -> X, roll -> Y, yaw -> Z
      - Wing bones:     flap  -> X, pitch (feathering) -> Y, sweep -> Z
    """
    applied: dict[str, float] = {}
    rx = ry = rz = 0.0
    if is_wing_bone(bone_name):
        for axis, target in req.items():
            val = clamp_deg(bone_name, axis, target, limits)
            if abs(val) > 1e-6:
                applied[axis] = round(val, 2)
            if axis == "flap":
                rx = math.radians(val)
            elif axis == "pitch":
                ry = math.radians(val)
            elif axis == "sweep":
                rz = math.radians(val)
    else:
        for axis, target in req.items():
            val = clamp_deg(bone_name, axis, target, limits)
            if abs(val) > 1e-6:
                applied[axis] = round(val, 2)
            if axis == "pitch":
                rx = math.radians(val)
            elif axis == "roll":
                ry = math.radians(val)
            elif axis == "yaw":
                rz = math.radians(val)
    q = Euler((rx, ry, rz), "XYZ").to_quaternion()
    return q, applied


def build_poses(arm: bpy.types.Object, spec: dict,
                limits: dict[str, dict[str, tuple[float, float]]]) -> list[tuple[str, dict[str, dict[str, float]]]]:
    """Generate ~6 anatomically sensible test poses strictly within spec limits."""
    bones = set(arm.data.bones.keys())
    caps = spec.get("capabilities") or {}
    raptorial = set(caps.get("raptorialLegs") or [])
    gait = spec.get("gait") or {}
    groups = gait.get("groups") or []
    wing_bones = sorted(b for b in bones if is_wing_bone(b))
    abdomen_bones = sorted(b for b in bones if b.startswith("Abdomen_"))

    # Determine walking leg groups (fallback to alternating tripod if gait.groups empty)
    if len(groups) >= 2:
        grp_a, grp_b = list(groups[0]), list(groups[1])
    else:
        grp_a = [p for p in ("Leg_L1", "Leg_R2", "Leg_L3") if f"{p}_Coxa" in bones and p not in raptorial]
        grp_b = [p for p in ("Leg_R1", "Leg_L2", "Leg_R3") if f"{p}_Coxa" in bones and p not in raptorial]

    def leg_side_sign(prefix: str) -> float:
        return 1.0 if "_L" in prefix else -1.0

    walking_legs = caps.get("walkingLegs", caps.get("legCount", 6))
    is_non_walker = (gait.get("type") == "none") or (walking_legs == 0)

    def walk_pose(forward_grp: list[str], back_grp: list[str], body_yaw: float) -> dict[str, dict[str, float]]:
        p: dict[str, dict[str, float]] = {}
        if "Thorax" in bones:
            p["Thorax"] = {"yaw": body_yaw, "roll": body_yaw * 0.45}
        if "Head" in bones:
            p["Head"] = {"yaw": -body_yaw}
        scale = 0.45 if is_non_walker else 1.0
        for pref in forward_grp:
            s = leg_side_sign(pref)
            p[f"{pref}_Coxa"] = {"yaw": 22.0 * scale * s, "pitch": 12.0 * scale}
            p[f"{pref}_Femur"] = {"pitch": 18.0 * scale}
            p[f"{pref}_Tibia"] = {"pitch": 15.0 * scale}
            p[f"{pref}_Tarsus"] = {"pitch": -10.0 * scale}
        for pref in back_grp:
            s = leg_side_sign(pref)
            p[f"{pref}_Coxa"] = {"yaw": -22.0 * scale * s, "pitch": -8.0 * scale}
            p[f"{pref}_Femur"] = {"pitch": -12.0 * scale}
            p[f"{pref}_Tibia"] = {"pitch": 8.0 * scale}
            p[f"{pref}_Tarsus"] = {"pitch": 10.0 * scale}
        # Raptorial legs (if any) stay gently poised during walk
        for pref in raptorial:
            p[f"{pref}_Femur"] = {"pitch": 15.0}
            p[f"{pref}_Tibia"] = {"pitch": 25.0}
        return p

    # Pose 1: Rest
    poses: list[tuple[str, dict[str, dict[str, float]]]] = [("rest", {})]

    # Pose 2 & 3: Walking leg swing A / B
    poses.append(("walk_swing_A", walk_pose(grp_a, grp_b, 8.0)))
    poses.append(("walk_swing_B", walk_pose(grp_b, grp_a, -8.0)))

    # Pose 4: Head turn + raptorial arm extreme (or front legs + mandibles/antennae)
    p_head: dict[str, dict[str, float]] = {}
    if "Thorax" in bones:
        p_head["Thorax"] = {"pitch": -10.0, "yaw": 8.0}
    if "Prothorax" in bones:
        p_head["Prothorax"] = {"pitch": -10.0, "yaw": 10.0}
    if "Head" in bones:
        hl = limits.get("Head", {})
        p_head["Head"] = {
            "yaw": hl.get("yaw", (-35.0, 35.0))[1] * 0.85,
            "pitch": hl.get("pitch", (-20.0, 25.0))[0] * 0.75,
            "roll": hl.get("roll", (-15.0, 15.0))[1] * 0.65,
        }
    for bn in ("Antenna_L_1", "Antenna_R_1"):
        if bn in bones:
            s = 1.0 if "_L_" in bn else -1.0
            p_head[bn] = {"pitch": 35.0, "yaw": 28.0 * s}
    for bn in ("Antenna_L_2", "Antenna_R_2"):
        if bn in bones:
            p_head[bn] = {"pitch": 40.0}
    if "Mandible_L" in bones:
        p_head["Mandible_L"] = {"yaw": 48.0}
    if "Mandible_R" in bones:
        p_head["Mandible_R"] = {"yaw": -48.0}
    if raptorial:
        for pref in sorted(raptorial):
            s = leg_side_sign(pref)
            p_head[f"{pref}_Coxa"] = {"yaw": 22.0 * s, "pitch": 20.0}
            p_head[f"{pref}_Femur"] = {"pitch": 45.0}
            p_head[f"{pref}_Tibia"] = {"pitch": 55.0}
            p_head[f"{pref}_Tarsus"] = {"pitch": 25.0}
    elif not is_non_walker:
        for pref in [p for p in ("Leg_L1", "Leg_R1") if f"{p}_Coxa" in bones]:
            s = leg_side_sign(pref)
            p_head[f"{pref}_Coxa"] = {"yaw": 22.0 * s, "pitch": 12.0}
            p_head[f"{pref}_Femur"] = {"pitch": 22.0}
            p_head[f"{pref}_Tibia"] = {"pitch": 20.0}
            p_head[f"{pref}_Tarsus"] = {"pitch": -15.0}
    poses.append(("head_arm_extreme", p_head))

    # Pose 5 (& 6 if winged): Wings up / down (or crouch/attack brace if wingless)
    if wing_bones:
        # Detect folded wings (local Z pointing down) vs spread wings (local Z pointing up)
        folded = False
        b0 = arm.data.bones[wing_bones[0]]
        if b0.matrix_local.to_3x3().col[2].z < -0.3:
            folded = True

        p_wup: dict[str, dict[str, float]] = {}
        p_wdown: dict[str, dict[str, float]] = {}
        for wb in wing_bones:
            s = 1.0 if "_L_" in wb else -1.0
            is_hind = wb.endswith("_2")
            wlim = limits.get(wb, {})
            fl_lo, fl_hi = wlim.get("flap", (-60.0, 60.0))
            sw_lo, sw_hi = wlim.get("sweep", (-20.0, 20.0))
            pt_lo, pt_hi = wlim.get("pitch", (-20.0, 20.0))
            if folded:
                # Folded wing: negative X lifts dorsally off abdomen, negative Z*s splays outward
                p_wup[wb] = {"flap": max(fl_lo, -50.0), "sweep": -25.0 * s, "pitch": -15.0 * s}
                p_wdown[wb] = {"flap": max(fl_lo, -15.0), "sweep": -12.0 * s, "pitch": -6.0 * s}
            else:
                # Spread wing (dragonfly): +X flaps up, -X flaps down; antiphase on fore/hind in downstroke
                p_wup[wb] = {
                    "flap": fl_hi * (0.8 if not is_hind else 0.55),
                    "sweep": (sw_hi * 0.5 if not is_hind else sw_lo * 0.5) * s,
                    "pitch": pt_hi * 0.5,
                }
                p_wdown[wb] = {
                    "flap": (fl_lo * 0.8 if not is_hind else fl_hi * 0.45),
                    "sweep": (sw_lo * 0.6 if not is_hind else sw_hi * 0.6) * s,
                    "pitch": pt_lo * 0.5,
                }
        poses.append(("wings_up", p_wup))
        poses.append(("wings_down", p_wdown))
    else:
        # Wingless insect: defensive brace with legs slightly flexed & mandibles open
        p_brace: dict[str, dict[str, float]] = {}
        if "Thorax" in bones:
            p_brace["Thorax"] = {"pitch": -12.0}
        if "Head" in bones:
            p_brace["Head"] = {"pitch": 20.0}
        if "Mandible_L" in bones:
            p_brace["Mandible_L"] = {"yaw": 48.0}
        if "Mandible_R" in bones:
            p_brace["Mandible_R"] = {"yaw": -48.0}
        for side in ("L", "R"):
            for idx in (1, 2, 3):
                pref = f"Leg_{side}{idx}"
                if f"{pref}_Femur" in bones:
                    p_brace[f"{pref}_Femur"] = {"pitch": 20.0}
                    p_brace[f"{pref}_Tibia"] = {"pitch": 22.0}
                    p_brace[f"{pref}_Tarsus"] = {"pitch": -15.0}
        poses.append(("crouch_brace", p_brace))

    # Last pose: Abdomen curl
    p_abd: dict[str, dict[str, float]] = {}
    if "Thorax" in bones:
        p_abd["Thorax"] = {"pitch": 12.0}
    for i, ab in enumerate(abdomen_bones):
        al = limits.get(ab, {})
        p_lo, p_hi = al.get("pitch", (-25.0, 25.0))
        y_lo, y_hi = al.get("yaw", (-15.0, 15.0))
        # Curl strongly within spec limits (blend pitch + slight yaw)
        p_abd[ab] = {
            "pitch": p_hi * 0.85,
            "yaw": y_hi * (0.45 if i % 2 == 0 else 0.35),
        }
    poses.append(("abdomen_curl", p_abd))

    return poses


# ---------------------------------------------------------------------------
# Geometry & topology helpers
# ---------------------------------------------------------------------------
def seg_point_dist(p: Vector, a: Vector, b: Vector) -> float:
    ab = b - a
    l2 = ab.length_squared
    if l2 < 1e-12:
        return (p - a).length
    t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
    return (p - (a + ab * t)).length


def connected_component_tri_counts(bm: bmesh.types.BMesh) -> list[int]:
    """Return triangle counts of connected components sorted descending."""
    n = len(bm.verts)
    if n == 0 or len(bm.faces) == 0:
        return []
    bm.verts.index_update()
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for e in bm.edges:
        a, b = find(e.verts[0].index), find(e.verts[1].index)
        if a != b:
            parent[a] = b

    counts: dict[int, int] = defaultdict(int)
    for f in bm.faces:
        counts[find(f.verts[0].index)] += 1
    return sorted(counts.values(), reverse=True)


def check_texture_present(mesh_objs: list[bpy.types.Object]) -> tuple[bool, list[dict], list[str]]:
    """Verify at least one valid textured material with non-zero image and UV layer."""
    textures: list[dict] = []
    issues: list[str] = []
    has_uv = False
    for ob in mesh_objs:
        if ob.data.uv_layers:
            has_uv = True
        else:
            issues.append(f"{ob.name}: missing UV layer")
        for sl in ob.material_slots:
            mat = sl.material
            if not mat or not mat.node_tree:
                continue
            for n in mat.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image is not None:
                    img = n.image
                    w, h = int(img.size[0]), int(img.size[1])
                    valid = w > 0 and h > 0 and (
                        img.packed_file is not None
                        or img.source != "FILE"
                        or os.path.isfile(bpy.path.abspath(img.filepath, library=img.library))
                    )
                    textures.append({
                        "material": mat.name,
                        "image": img.name,
                        "size": [w, h],
                        "packed": img.packed_file is not None,
                        "valid": valid,
                    })
    has_valid_tex = any(t["valid"] for t in textures)
    if not has_valid_tex:
        issues.append("no valid non-empty image texture found on skinned mesh materials")
    return (has_uv and has_valid_tex), textures, issues


def extract_mesh_data(body: bpy.types.Object, arm: bpy.types.Object) -> dict:
    """Extract vertex weights, piece partitioning, triangulated faces, and intra-piece edges."""
    me = body.data
    bone_names = set(arm.data.bones.keys())
    gmap = {g.index: g.name for g in body.vertex_groups}

    n_verts = len(me.vertices)
    v_bone: list[str | None] = [None] * n_verts
    unweighted = 0
    max_infl = 0
    over1 = 0

    for v in me.vertices:
        ws = [(gmap[g.group], g.weight) for g in v.groups if g.weight > 1e-4 and gmap.get(g.group) in bone_names]
        k = len(ws)
        if k == 0:
            unweighted += 1
        else:
            if k > max_infl:
                max_infl = k
            if k > 1:
                over1 += 1
            v_bone[v.index] = max(ws, key=lambda x: x[1])[0]

    # Triangulate polygons (fan) and assign each triangle to its piece
    piece_tris: dict[str, list[tuple[int, int, int]]] = defaultdict(list)
    piece_vset: dict[str, set[int]] = defaultdict(set)
    cross_bone_tris = 0
    total_tris = 0

    for p in me.polygons:
        vs = list(p.vertices)
        if len(vs) < 3:
            continue
        for i in range(1, len(vs) - 1):
            tri = (vs[0], vs[i], vs[i + 1])
            total_tris += 1
            bs = [v_bone[vi] for vi in tri]
            valid_bs = [b for b in bs if b is not None]
            if not valid_bs:
                bn = "_unweighted"
            else:
                if len(set(valid_bs)) > 1:
                    cross_bone_tris += 1
                # majority vote
                bn = max(set(valid_bs), key=valid_bs.count)
            piece_tris[bn].append(tri)
            piece_vset[bn].update(tri)

    # Build intra-piece unique edge array for stretch check
    intra_edges_list = []
    cross_edges = 0
    for bn, tris in piece_tris.items():
        if not tris:
            continue
        arr = np.asarray(tris, dtype=np.int32)
        e = np.vstack([arr[:, [0, 1]], arr[:, [1, 2]], arr[:, [2, 0]]])
        e = np.sort(e, axis=1)
        e = np.unique(e, axis=0)
        # Check if endpoints have same bone
        same = np.array([v_bone[a] == v_bone[b] for a, b in e], dtype=bool)
        cross_edges += int((~same).sum())
        if same.any():
            intra_edges_list.append(e[same])
    intra_edges = np.vstack(intra_edges_list) if intra_edges_list else np.zeros((0, 2), dtype=np.int32)

    return {
        "n_verts": n_verts,
        "total_tris": total_tris,
        "unweighted_verts": unweighted,
        "max_influences": max_infl,
        "verts_over_1_influence": over1,
        "cross_bone_tris": cross_bone_tris,
        "cross_bone_edges": cross_edges,
        "piece_tris": dict(piece_tris),
        "piece_vlists": {bn: sorted(vs) for bn, vs in piece_vset.items()},
        "intra_edges": intra_edges,
    }


def eval_world_verts(body: bpy.types.Object) -> np.ndarray:
    """Return Nx3 float64 world-space vertex positions of the evaluated mesh."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    me = ev.to_mesh()
    n = len(me.vertices)
    buf = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get("co", buf)
    ev.to_mesh_clear()
    pts = buf.reshape(n, 3).astype(np.float64)
    mw = np.asarray(body.matrix_world, dtype=np.float64)
    return pts @ mw[:3, :3].T + mw[:3, 3]


def build_parent_child_pairs(arm: bpy.types.Object, pieces: set[str]) -> tuple[list[tuple[str, str]], set[tuple[str, str]]]:
    """Return list of (parent_piece, child_piece) and unordered adjacent-pair set."""
    pc_pairs: list[tuple[str, str]] = []
    adj: set[tuple[str, str]] = set()
    for bn in sorted(pieces):
        b = arm.data.bones.get(bn)
        if not b:
            continue
        p = b.parent
        while p is not None and p.name not in pieces:
            p = p.parent
        if p is not None:
            pc_pairs.append((p.name, bn))
            adj.add((min(p.name, bn), max(p.name, bn)))
    return pc_pairs, adj


def analyze_pieces_static(body: bpy.types.Object, arm: bpy.types.Object,
                          mesh_info: dict, rest_verts: np.ndarray,
                          body_length: float) -> tuple[dict[str, dict], list[str], list[str]]:
    """Per-piece welded topology, stray islands, and centroid-to-bone distance."""
    per_piece: dict[str, dict] = {}
    errors: list[str] = []
    warnings: list[str] = []

    open_edge_fail_pieces = []
    stray_island_fail_pieces = []
    centroid_fail_pieces = []
    total_nm_edges = 0

    for bn in sorted(mesh_info["piece_tris"].keys()):
        tris = mesh_info["piece_tris"][bn]
        bm = bmesh.new()
        vmap: dict[int, bmesh.types.BMVert] = {}
        for tri in tris:
            vs = []
            for vi in tri:
                if vi not in vmap:
                    vmap[vi] = bm.verts.new(Vector(rest_verts[vi]))
                vs.append(vmap[vi])
            try:
                bm.faces.new(vs)
            except ValueError:
                pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=WELD_DIST)
        bm.verts.index_update()

        open_e = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        nm_e = sum(1 for e in bm.edges if len(e.link_faces) > 2)
        wire_e = sum(1 for e in bm.edges if len(e.link_faces) == 0)
        total_nm_edges += nm_e

        ic = connected_component_tri_counts(bm)
        n_faces = len(bm.faces)
        wing = is_wing_bone(bn)

        # Stray tiny islands:
        # Non-wing: any non-largest island with tris < 50 or < 5% of piece tris.
        # Wing: allow up to 2 main shells (two-sided copied wings); any island < 50 tris or 3rd+ small island is stray.
        stray_counts: list[int] = []
        for idx, cnt in enumerate(ic):
            if idx == 0:
                continue
            if wing and idx == 1 and cnt >= STRAY_ISLAND_MAX_TRIS and cnt >= STRAY_ISLAND_MAX_FRAC * max(n_faces, 1):
                continue
            if cnt < STRAY_ISLAND_MAX_TRIS or cnt < STRAY_ISLAND_MAX_FRAC * max(n_faces, 1):
                stray_counts.append(cnt)

        # Area-weighted centroid
        wsum = 0.0
        csum = Vector((0.0, 0.0, 0.0))
        for fa in bm.faces:
            ar = fa.calc_area()
            csum += fa.calc_center_median() * ar
            wsum += ar
        if wsum > 1e-12:
            centroid = csum / wsum
        elif bm.verts:
            centroid = sum((v.co for v in bm.verts), Vector((0.0, 0.0, 0.0))) / len(bm.verts)
        else:
            centroid = Vector((0.0, 0.0, 0.0))

        b = arm.data.bones.get(bn)
        if b is not None:
            bh = arm.matrix_world @ b.head_local
            bt = arm.matrix_world @ b.tail_local
            cdist = seg_point_dist(centroid, bh, bt)
            blen = (bt - bh).length
        else:
            cdist = -1.0
            blen = 0.0

        bm.free()

        cratio = cdist / max(body_length, 1e-6) if cdist >= 0 else -1.0
        cthresh = MAX_CENTROID_DIST_WING_RATIO if wing else MAX_CENTROID_DIST_BODY_RATIO

        rec = {
            "tris": len(tris),
            "welded_tris": n_faces,
            "open_edges": open_e,
            "non_manifold_edges": nm_e,
            "wire_edges": wire_e,
            "wing_exempt_open_edges": wing,
            "islands": len(ic),
            "island_tri_counts_top6": ic[:6],
            "stray_tiny_islands": len(stray_counts),
            "stray_tiny_island_tris": stray_counts[:10],
            "centroid_to_bone_dist": round(cdist, 4),
            "centroid_to_bone_ratio_bl": round(cratio, 4),
            "bone_length": round(blen, 4),
        }
        per_piece[bn] = rec

        if not wing and open_e > 0:
            open_edge_fail_pieces.append(f"{bn}({open_e})")
        if stray_counts:
            stray_island_fail_pieces.append(f"{bn}({len(stray_counts)}:{stray_counts[:3]})")
        if cdist >= 0 and cratio > cthresh:
            centroid_fail_pieces.append(f"{bn}({cratio:.3f}*BL>{cthresh:.2f})")

    if open_edge_fail_pieces:
        warnings.append(   # normal for textured pieces: the accepted rigs all have them
            f"open edges > 0 on {len(open_edge_fail_pieces)} non-wing piece(s): "
            + ", ".join(open_edge_fail_pieces[:12])
            + (" ..." if len(open_edge_fail_pieces) > 12 else "")
        )
    if stray_island_fail_pieces:
        warnings.append(
            f"stray tiny islands on {len(stray_island_fail_pieces)} piece(s): "
            + ", ".join(stray_island_fail_pieces[:10])
            + (" ..." if len(stray_island_fail_pieces) > 10 else "")
        )
    if centroid_fail_pieces:
        errors.append(
            f"piece centroid far from bone on {len(centroid_fail_pieces)} piece(s): "
            + ", ".join(centroid_fail_pieces[:10])
        )
    if total_nm_edges > 0:
        warnings.append(f"non-manifold edges detected across pieces: total={total_nm_edges}")

    return per_piece, errors, warnings


# ---------------------------------------------------------------------------
# Dynamic pose metrics (stretch, joint gap, non-adjacent BVH overlap)
# ---------------------------------------------------------------------------
def compute_pc_gaps(verts: np.ndarray, piece_vlists: dict[str, list[int]],
                    pc_pairs: list[tuple[str, str]]) -> dict[str, float]:
    """Compute nearest-vertex distance between each parent and child piece."""
    # Cache KDTree per parent piece
    parent_kds: dict[str, KDTree] = {}
    for p, _ in pc_pairs:
        if p not in parent_kds:
            pvs = piece_vlists[p]
            kd = KDTree(len(pvs))
            for idx, vi in enumerate(pvs):
                kd.insert(Vector(verts[vi]), idx)
            kd.balance()
            parent_kds[p] = kd

    gaps: dict[str, float] = {}
    for p, c in pc_pairs:
        kd = parent_kds[p]
        cvs = piece_vlists[c]
        dmin = min((kd.find(Vector(verts[vi]))[2] for vi in cvs), default=0.0)
        gaps[f"{p}->{c}"] = float(dmin)
    return gaps


def compute_bvh_overlaps(verts: np.ndarray, piece_tris: dict[str, list[tuple[int, int, int]]],
                         piece_vlists: dict[str, list[int]], adj_pairs: set[tuple[str, str]],
                         total_tris: int) -> dict:
    """Compute BVH triangle-pair overlaps between all NON-adjacent pieces."""
    pieces = sorted(bn for bn in piece_tris.keys() if bn != "_unweighted" and piece_tris[bn])
    bvhs: dict[str, BVHTree] = {}
    bbs: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    ntris: dict[str, int] = {}

    for bn in pieces:
        vlist = piece_vlists[bn]
        vmap = {vi: i for i, vi in enumerate(vlist)}
        pts = [Vector(verts[vi]) for vi in vlist]
        tris = [tuple(vmap[vi] for vi in tri) for tri in piece_tris[bn]]
        bvhs[bn] = BVHTree.FromPolygons(pts, tris, epsilon=0.0)
        arr = verts[vlist]
        bbs[bn] = (arr.min(axis=0), arr.max(axis=0))
        ntris[bn] = len(tris)

    pair_hits = []
    tot_pairs = 0
    for i in range(len(pieces)):
        a = pieces[i]
        lo1, hi1 = bbs[a]
        for j in range(i + 1, len(pieces)):
            b = pieces[j]
            if (a, b) in adj_pairs:
                continue
            lo2, hi2 = bbs[b]
            if (hi1 < lo2).any() or (hi2 < lo1).any():
                continue
            ov = bvhs[a].overlap(bvhs[b])
            if ov:
                cnt = len(ov)
                tot_pairs += cnt
                ua = len({x for x, _ in ov})
                ub = len({y for _, y in ov})
                pair_hits.append({
                    "pair": [a, b],
                    "intersecting_tri_pairs": cnt,
                    "pct_of_total_tris": round(100.0 * cnt / max(total_tris, 1), 4),
                    "unique_tris_a": ua,
                    "unique_tris_b": ub,
                    "tris_a": ntris[a],
                    "tris_b": ntris[b],
                })

    pair_hits.sort(key=lambda d: d["intersecting_tri_pairs"], reverse=True)
    tot_pct = 100.0 * tot_pairs / max(total_tris, 1)
    return {
        "total_intersecting_tri_pairs": tot_pairs,
        "overlap_pct": round(tot_pct, 4),
        "colliding_pair_count": len(pair_hits),
        "pairs": pair_hits,
    }


def apply_pose(arm: bpy.types.Object, pose_spec: dict[str, dict[str, float]],
               limits: dict[str, dict[str, tuple[float, float]]]) -> dict[str, dict[str, float]]:
    """Reset armature and apply pose_spec via rotation_quaternion strictly within spec limits."""
    applied_all: dict[str, dict[str, float]] = {}
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))

    for bn, req in pose_spec.items():
        pb = arm.pose.bones.get(bn)
        if pb is None:
            continue
        q, applied = make_pose_quat(bn, req, limits)
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = q
        if applied:
            applied_all[bn] = applied

    bpy.context.view_layer.update()
    return applied_all


# ---------------------------------------------------------------------------
# Rendering & contact sheet
# ---------------------------------------------------------------------------
def setup_renderer(scene: bpy.types.Scene, has_texture: bool) -> str:
    """Configure Blender 5.2 renderer: try BLENDER_EEVEE first, fallback to BLENDER_WORKBENCH."""
    r = scene.render
    r.resolution_x = TILE_W
    r.resolution_y = TILE_H
    r.resolution_percentage = 100
    r.film_transparent = False
    r.use_compositing = False
    r.use_sequencer = False
    r.use_border = False
    r.pixel_aspect_x = 1.0
    r.pixel_aspect_y = 1.0
    if hasattr(r.image_settings, "media_type"):
        r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"

    # Neutral dark-slate world so light green, blue, and brown insects read cleanly
    world = bpy.data.worlds.new("QA_World")
    world.color = (0.20, 0.22, 0.25)
    scene.world = world

    # Two-point studio directional lighting for Eevee
    for name, loc, energy in (
        ("QA_SunKey", (3.0, 4.0, 5.0), 3.2),
        ("QA_SunFill", (-4.0, -2.5, 2.5), 1.6),
    ):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy = energy
        lo = bpy.data.objects.new(name, ld)
        lo.rotation_euler = (Vector((0.0, 0.0, 0.0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)

    try:
        r.engine = "BLENDER_EEVEE"
        ee = getattr(scene, "eevee", None)
        if ee is not None:
            if hasattr(ee, "taa_render_samples"):
                ee.taa_render_samples = 8
            if hasattr(ee, "use_raytracing"):
                ee.use_raytracing = False
            if hasattr(ee, "use_shadows"):
                ee.use_shadows = False
        return "BLENDER_EEVEE"
    except Exception:
        return configure_workbench(scene, has_texture)


def configure_workbench(scene: bpy.types.Scene, has_texture: bool) -> str:
    scene.render.engine = "BLENDER_WORKBENCH"
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.color_type = "TEXTURE" if has_texture else "MATERIAL"
    sh.show_cavity = False
    sh.show_object_outline = False
    return "BLENDER_WORKBENCH"


def compute_view_targets(arm: bpy.types.Object, rest_verts: np.ndarray) -> tuple[Vector, float, Vector, float]:
    """Compute full-body framing (center, radius) and head/thorax closeup (center, radius)."""
    lo = Vector(rest_verts.min(axis=0))
    hi = Vector(rest_verts.max(axis=0))
    center = (lo + hi) * 0.5
    radius = max((hi - lo).length * 0.5, 0.1)

    # Head/Thorax closeup center from rest bones
    ht_pts = []
    for bn in ("Head", "Prothorax", "Thorax"):
        b = arm.data.bones.get(bn)
        if b is not None:
            ht_pts.append(arm.matrix_world @ b.head_local)
            ht_pts.append(arm.matrix_world @ b.tail_local)
    if ht_pts:
        hlo = Vector((min(p.x for p in ht_pts), min(p.y for p in ht_pts), min(p.z for p in ht_pts)))
        hhi = Vector((max(p.x for p in ht_pts), max(p.y for p in ht_pts), max(p.z for p in ht_pts)))
        ht_center = (hlo + hhi) * 0.5
        ht_radius = max((hhi - hlo).length * 0.65, radius * 0.32)
    else:
        ht_center = center
        ht_radius = radius * 0.45

    return center, radius, ht_center, ht_radius


def render_pose_views(scene: bpy.types.Scene, cam: bpy.types.Object,
                      center: Vector, radius: float,
                      ht_center: Vector, ht_radius: float,
                      tmp_dir: str, pose_name: str,
                      engine: str, has_texture: bool) -> tuple[list[np.ndarray], str]:
    """Render 4 views (three_quarter, side, top, closeup) and return top-down float32 RGBA arrays."""
    cam_data = cam.data
    fov_h = 2.0 * math.atan(cam_data.sensor_width / (2.0 * cam_data.lens))
    fov_v = 2.0 * math.atan((cam_data.sensor_width * (TILE_H / TILE_W)) / (2.0 * cam_data.lens))
    fov = min(fov_h, fov_v)

    dist_full = (radius / math.sin(fov * 0.5)) * 1.05
    dist_close = (ht_radius / math.sin(fov * 0.5)) * 1.05
    cam_data.clip_start = max(1e-3, min(dist_full, dist_close) / 500.0)
    cam_data.clip_end = max(dist_full, dist_close) * 6.0

    # Insect faces +Y, up +Z, left +X
    views = [
        ("3/4", center, Vector((0.85, 0.95, 0.55)).normalized(), dist_full, False),
        ("side", center, Vector((1.0, 0.0, 0.08)).normalized(), dist_full, False),
        ("top", center, Vector((0.0, 0.0, 1.0)), dist_full, True),
        ("closeup", ht_center, Vector((0.75, 0.85, 0.42)).normalized(), dist_close, False),
    ]

    tiles: list[np.ndarray] = []
    for vname, tgt, direction, dist, is_top in views:
        cam.location = tgt + direction * dist
        if is_top:
            cam.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        else:
            cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()

        fpath = os.path.join(tmp_dir, f"{pose_name}_{vname.replace('/', '_')}.png")
        scene.render.filepath = fpath
        try:
            res = bpy.ops.render.render(write_still=True)
            if res != {"FINISHED"} or not os.path.isfile(fpath):
                raise RuntimeError(f"render did not produce {fpath}")
        except Exception:
            if engine != "BLENDER_WORKBENCH":
                engine = configure_workbench(scene, has_texture)
                bpy.ops.render.render(write_still=True)
            else:
                raise

        im = bpy.data.images.load(fpath, check_existing=False)
        try:
            buf = np.empty(TILE_W * TILE_H * 4, dtype=np.float32)
            im.pixels.foreach_get(buf)
            # Flip vertically from Blender bottom-up to top-down for clean tiling/labeling
            arr_td = buf.reshape(TILE_H, TILE_W, 4)[::-1].copy()
        finally:
            bpy.data.images.remove(im)
        tiles.append((vname, arr_td))

    return tiles, engine


def stitch_contact_sheet(rows_data: list[tuple[str, bool, str, list[tuple[str, np.ndarray]]]],
                         out_png: str) -> None:
    """Stitch (pose_name, pose_ok, badge, [(view_name, tile_td), ...]) into one PNG."""
    n_rows = len(rows_data)
    n_cols = 4
    sheet_h = n_rows * TILE_H
    sheet_w = n_cols * TILE_W
    sheet_td = np.zeros((sheet_h, sheet_w, 4), dtype=np.float32)
    sheet_td[:, :, 3] = 1.0

    for r_idx, (pose_name, pose_ok, badge, tiles) in enumerate(rows_data):
        y0 = r_idx * TILE_H
        for c_idx, (vname, tile_td) in enumerate(tiles):
            x0 = c_idx * TILE_W
            tile = tile_td.copy()
            label = f"{pose_name} | {vname}" if c_idx == 0 else vname
            draw_label_top_down(tile, label, 4, 4, fg=(1.0, 1.0, 1.0, 1.0))
            if c_idx == 0 and badge:
                col = (0.25, 0.95, 0.35, 1.0) if pose_ok else (1.0, 0.32, 0.28, 1.0)
                draw_label_top_down(tile, badge, 4, TILE_H - 17, fg=col)
            # 1px grid border
            tile[0, :, :3] = 0.08
            tile[:, 0, :3] = 0.08
            sheet_td[y0:y0 + TILE_H, x0:x0 + TILE_W] = tile

    # Convert back to bottom-up for Blender image saving
    sheet_bu = sheet_td[::-1].ravel()
    im = bpy.data.images.new("QA_ContactSheet", sheet_w, sheet_h, alpha=True)
    try:
        im.pixels.foreach_set(sheet_bu)
        im.filepath_raw = out_png
        im.file_format = "PNG"
        im.save()
    finally:
        bpy.data.images.remove(im)


# ---------------------------------------------------------------------------
# Main QA runner
# ---------------------------------------------------------------------------
def run_qa(glb_path: str, spec_path: str, out_dir: str) -> tuple[bool, dict]:
    t_start = time.perf_counter()
    glb_path = os.path.abspath(glb_path)
    spec_path = os.path.abspath(spec_path)
    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    stem = Path(glb_path).stem

    with open(spec_path, "r", encoding="utf-8") as fh:
        spec = json.load(fh)

    # Clear default scene without read_factory_settings (safe under sandboxed --factory-startup)
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for datablock_coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.cameras,
                           bpy.data.lights, bpy.data.materials, bpy.data.images, bpy.data.worlds):
        for db in list(datablock_coll):
            if db.users == 0:
                datablock_coll.remove(db)

    bpy.ops.import_scene.gltf(filepath=glb_path)
    bpy.context.view_layer.update()

    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    if not arms:
        raise RuntimeError(f"No ARMATURE object found in {glb_path}")
    arm = arms[0]

    skinned_meshes = [
        o for o in bpy.data.objects
        if o.type == "MESH" and (
            any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers)
            or o.parent == arm
        )
    ]
    if not skinned_meshes:
        raise RuntimeError(f"No skinned MESH object found for armature '{arm.name}' in {glb_path}")

    # Hide/remove non-skinned helper meshes (e.g. glTF importer's Icosphere bone shape)
    for o in list(bpy.data.objects):
        if o.type == "MESH" and o not in skinned_meshes:
            bpy.data.objects.remove(o, do_unlink=True)

    # If multiple skinned meshes exist, join a working copy into one mesh for unified checks
    if len(skinned_meshes) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for m in skinned_meshes:
            m.select_set(True)
        bpy.context.view_layer.objects.active = skinned_meshes[0]
        bpy.ops.object.join()
        body = bpy.context.view_layer.objects.active
    else:
        body = skinned_meshes[0]

    # Ensure rest pose before static evaluation
    expected_bones, _spec_parents, limits = parse_spec(spec)
    apply_pose(arm, {}, limits)

    # ---- (1) STATIC CHECKS -------------------------------------------------
    errors: list[str] = []
    warnings: list[str] = []

    mesh_info = extract_mesh_data(body, arm)
    total_tris = mesh_info["total_tris"]
    if total_tris >= MAX_TRIS:
        errors.append(f"tris={total_tris} >= {MAX_TRIS} budget")

    present_bones = set(arm.data.bones.keys())
    missing_bones = [b for b in expected_bones if b not in present_bones]
    extra_bones = sorted(present_bones - set(expected_bones))
    if missing_bones:
        errors.append(f"missing {len(missing_bones)} spec bone(s): {missing_bones[:12]}")

    if mesh_info["unweighted_verts"] > 0:
        errors.append(f"unweighted_verts={mesh_info['unweighted_verts']} (must be 0)")
    if mesh_info["max_influences"] > MAX_INFLUENCES:
        errors.append(
            f"max_influences={mesh_info['max_influences']} > {MAX_INFLUENCES} "
            f"({mesh_info['verts_over_1_influence']} verts with >1 bone)"
        )
    if mesh_info["cross_bone_tris"] > 0:
        warnings.append(f"cross_bone_tris={mesh_info['cross_bone_tris']} (triangles spanning >1 bone)")

    has_texture, textures, tex_issues = check_texture_present([body])
    if not has_texture:
        errors.extend(tex_issues)

    rest_verts = eval_world_verts(body)
    bbox_min = rest_verts.min(axis=0)
    bbox_max = rest_verts.max(axis=0)
    bbox_size = bbox_max - bbox_min
    # Insect forward axis in Blender after glTF import is +Y; fall back to max horizontal span if smaller
    body_length = float(bbox_size[1]) if bbox_size[1] > 1e-4 else float(bbox_size.max())

    per_piece_static, piece_errs, piece_warns = analyze_pieces_static(
        body, arm, mesh_info, rest_verts, body_length
    )
    errors.extend(piece_errs)
    warnings.extend(piece_warns)

    pieces_set = {bn for bn in mesh_info["piece_tris"].keys() if bn != "_unweighted"}
    pc_pairs, adj_pairs = build_parent_child_pairs(arm, pieces_set)

    # Rest edge lengths for intra-piece stretch check
    intra_edges = mesh_info["intra_edges"]
    if len(intra_edges) > 0:
        rest_edge_len = np.linalg.norm(
            rest_verts[intra_edges[:, 0]] - rest_verts[intra_edges[:, 1]], axis=1
        )
    else:
        rest_edge_len = np.zeros(0, dtype=np.float64)

    # Rest parent-child gaps
    rest_gaps = compute_pc_gaps(rest_verts, mesh_info["piece_vlists"], pc_pairs)
    rest_detached = {
        k: round(v, 4) for k, v in rest_gaps.items() if v > MAX_JOINT_GAP_RATIO * body_length
    }
    if rest_detached:
        warnings.append(
            f"rest-pose parent-child gap > {MAX_JOINT_GAP_RATIO}*BL on {len(rest_detached)} joint(s): "
            + ", ".join(f"{k}={v}" for k, v in list(rest_detached.items())[:6])
        )

    # ---- (2) DYNAMIC POSES + (3) CONTACT SHEET RENDERING -------------------
    scene = bpy.context.scene
    engine = setup_renderer(scene, has_texture)
    cam_data = bpy.data.cameras.new("QA_Cam")
    cam_data.lens = 50.0
    cam = bpy.data.objects.new("QA_Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    center, radius, ht_center, ht_radius = compute_view_targets(arm, rest_verts)

    poses = build_poses(arm, spec, limits)
    pose_reports: list[dict] = []
    sheet_rows: list[tuple[str, bool, str, list[tuple[str, np.ndarray]]]] = []

    gap_limit = MAX_JOINT_GAP_RATIO * body_length
    stretch_limit = MAX_INTRA_STRETCH_RATIO * body_length

    worst_gap_delta = 0.0
    worst_gap_info = None
    worst_overlap_pct = 0.0
    worst_overlap_pose = None
    worst_stretch = 0.0

    with tempfile.TemporaryDirectory(prefix="qa_gate_") as tmp_dir:
        for pose_name, pose_spec in poses:
            applied = apply_pose(arm, pose_spec, limits)
            verts = eval_world_verts(body)

            # Intra-piece edge stretch
            if len(intra_edges) > 0:
                cur_len = np.linalg.norm(
                    verts[intra_edges[:, 0]] - verts[intra_edges[:, 1]], axis=1
                )
                abs_diff = np.abs(cur_len - rest_edge_len)
                max_stretch = float(abs_diff.max())
                max_rel_stretch = float((abs_diff / np.maximum(rest_edge_len, 1e-8)).max())
            else:
                max_stretch = 0.0
                max_rel_stretch = 0.0
            worst_stretch = max(worst_stretch, max_stretch)

            # Parent-child joint gaps vs rest
            pose_gaps = compute_pc_gaps(verts, mesh_info["piece_vlists"], pc_pairs)
            gap_deltas = []
            gap_fails = []
            for k, g_pose in pose_gaps.items():
                g_rest = rest_gaps[k]
                delta = max(0.0, g_pose - g_rest)
                rec = {
                    "joint": k,
                    "rest_gap": round(g_rest, 5),
                    "pose_gap": round(g_pose, 5),
                    "delta_gap": round(delta, 5),
                    "delta_ratio_bl": round(delta / max(body_length, 1e-6), 5),
                }
                gap_deltas.append(rec)
                if delta > worst_gap_delta:
                    worst_gap_delta = delta
                    worst_gap_info = {"pose": pose_name, **rec}
                if delta > gap_limit:
                    gap_fails.append(rec)
            gap_deltas.sort(key=lambda d: d["delta_gap"], reverse=True)

            # Non-adjacent BVH overlap
            ov = compute_bvh_overlaps(
                verts, mesh_info["piece_tris"], mesh_info["piece_vlists"], adj_pairs, total_tris
            )
            if ov["overlap_pct"] > worst_overlap_pct:
                worst_overlap_pct = ov["overlap_pct"]
                worst_overlap_pose = pose_name

            pose_errors: list[str] = []
            if max_stretch > stretch_limit:
                pose_errors.append(
                    f"pose '{pose_name}': intra-piece edge stretch={max_stretch:.5f} > {stretch_limit:.5f}"
                )
            if gap_fails:
                top_g = gap_fails[0]
                pose_errors.append(
                    f"pose '{pose_name}': {len(gap_fails)} joint gap(s) > {MAX_JOINT_GAP_RATIO}*BL "
                    f"(worst {top_g['joint']} delta={top_g['delta_gap']:.4f} = {top_g['delta_ratio_bl']:.4f}*BL)"
                )
            if ov["overlap_pct"] > MAX_BVH_OVERLAP_PCT:
                top_pairs = ", ".join(
                    f"{p['pair'][0]}<->{p['pair'][1]}({p['intersecting_tri_pairs']})"
                    for p in ov["pairs"][:4]
                )
                pose_errors.append(
                    f"pose '{pose_name}': BVH overlap={ov['overlap_pct']:.3f}% > {MAX_BVH_OVERLAP_PCT}% "
                    f"({ov['total_intersecting_tri_pairs']} tri pairs: {top_pairs})"
                )
            errors.extend(pose_errors)

            pose_ok = len(pose_errors) == 0
            badge = (
                f"{'OK' if pose_ok else 'FAIL'} OV:{ov['overlap_pct']:.2f}% "
                f"GAP:{gap_deltas[0]['delta_ratio_bl'] if gap_deltas else 0.0:.3f}BL"
            )

            tiles, engine = render_pose_views(
                scene, cam, center, radius, ht_center, ht_radius,
                tmp_dir, pose_name, engine, has_texture
            )
            sheet_rows.append((pose_name, pose_ok, badge, tiles))

            pose_reports.append({
                "pose": pose_name,
                "pass": pose_ok,
                "bones_posed": applied,
                "intra_piece_max_abs_stretch": round(max_stretch, 6),
                "intra_piece_max_rel_stretch": round(max_rel_stretch, 6),
                "max_joint_gap_delta": gap_deltas[0] if gap_deltas else None,
                "joint_gap_failures": gap_fails,
                "bvh_overlap": ov,
                "errors": pose_errors,
            })

    # Reset back to rest and stitch contact sheet
    apply_pose(arm, {}, limits)
    out_sheet = os.path.join(out_dir, f"{stem}_qa_sheet.png")
    stitch_contact_sheet(sheet_rows, out_sheet)

    elapsed = round(time.perf_counter() - t_start, 2)
    passed = len(errors) == 0

    total_open_non_wing = sum(
        p["open_edges"] for p in per_piece_static.values() if not p["wing_exempt_open_edges"]
    )
    total_open_wings = sum(
        p["open_edges"] for p in per_piece_static.values() if p["wing_exempt_open_edges"]
    )
    total_nm = sum(p["non_manifold_edges"] for p in per_piece_static.values())
    total_stray = sum(p["stray_tiny_islands"] for p in per_piece_static.values())

    report = {
        "pass": passed,
        "species": spec.get("species", stem),
        "glb": glb_path,
        "spec": spec_path,
        "sheet": out_sheet,
        "render_engine": engine,
        "elapsed_seconds": elapsed,
        "thresholds": {
            "max_tris": MAX_TRIS,
            "max_influences": MAX_INFLUENCES,
            "max_joint_gap_ratio_bl": MAX_JOINT_GAP_RATIO,
            "max_bvh_overlap_pct": MAX_BVH_OVERLAP_PCT,
            "max_intra_stretch_ratio_bl": MAX_INTRA_STRETCH_RATIO,
            "max_centroid_dist_body_ratio_bl": MAX_CENTROID_DIST_BODY_RATIO,
            "max_centroid_dist_wing_ratio_bl": MAX_CENTROID_DIST_WING_RATIO,
        },
        "summary": {
            "pass": passed,
            "error_count": len(errors),
            "warning_count": len(warnings),
            "tris": total_tris,
            "verts": mesh_info["n_verts"],
            "body_length": round(body_length, 4),
            "bbox_size": [round(float(x), 4) for x in bbox_size],
            "spec_bones_expected": len(expected_bones),
            "spec_bones_missing": missing_bones,
            "extra_bones": extra_bones,
            "unweighted_verts": mesh_info["unweighted_verts"],
            "max_influences": mesh_info["max_influences"],
            "texture_present": has_texture,
            "piece_count": len(per_piece_static),
            "open_edges_non_wing": total_open_non_wing,
            "open_edges_wings": total_open_wings,
            "non_manifold_edges": total_nm,
            "stray_tiny_islands": total_stray,
            "worst_intra_piece_stretch": round(worst_stretch, 6),
            "worst_joint_gap_delta": worst_gap_info,
            "rest_detached_joints": rest_detached,
            "worst_bvh_overlap_pct": round(worst_overlap_pct, 4),
            "worst_bvh_overlap_pose": worst_overlap_pose,
        },
        "errors": errors,
        "warnings": warnings,
        "static": {
            "textures": textures,
            "cross_bone_tris": mesh_info["cross_bone_tris"],
            "cross_bone_edges": mesh_info["cross_bone_edges"],
            "pieces": per_piece_static,
        },
        "poses": pose_reports,
    }

    out_json = os.path.join(out_dir, f"{stem}_qa_report.json")
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)

    print(
        f"QA_GATE {'PASS' if passed else 'FAIL'} | {stem} | "
        f"tris={total_tris} | missing_bones={len(missing_bones)} | "
        f"unweighted={mesh_info['unweighted_verts']} | max_infl={mesh_info['max_influences']} | "
        f"tex={has_texture} | open_non_wing={total_open_non_wing} | nm={total_nm} | "
        f"stray_islands={total_stray} | worst_gap_delta={(worst_gap_info['delta_ratio_bl'] if worst_gap_info else 0.0):.4f}*BL | "
        f"worst_bvh_ov={worst_overlap_pct:.3f}% ({worst_overlap_pose}) | "
        f"engine={engine} | {elapsed:.2f}s"
    )
    if errors:
        print(f"QA_GATE ERRORS ({len(errors)}):")
        for e in errors:
            print(f"  - {e}")
    if warnings:
        print(f"QA_GATE WARNINGS ({len(warnings)}):")
        for w in warnings:
            print(f"  - {w}")
    print(f"QA_GATE REPORT: {out_json}")
    print(f"QA_GATE SHEET : {out_sheet}")
    return passed, report


def main() -> None:
    if "--" not in sys.argv:
        print("Usage: blender -b --factory-startup --python qa_gate.py -- <rigged.glb> <spec.json> <out_dir>", file=sys.stderr)
        sys.exit(1)
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) < 3:
        print("Usage: blender -b --factory-startup --python qa_gate.py -- <rigged.glb> <spec.json> <out_dir>", file=sys.stderr)
        sys.exit(1)
    glb_path, spec_path, out_dir = args[0], args[1], args[2]
    try:
        passed, _ = run_qa(glb_path, spec_path, out_dir)
    except Exception as exc:
        import traceback
        traceback.print_exc()
        print(f"QA_GATE FATAL: {exc}", file=sys.stderr)
        sys.exit(1)
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
