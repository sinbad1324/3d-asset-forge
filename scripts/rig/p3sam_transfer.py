"""P3-SAM part-label transfer & cleaning onto decimated textured target meshes (headless numpy/scipy, no bpy).

Pipeline:
  1. Load P3-SAM high-res shape mesh + per-face ids (.npy) and target mesh (textured GLB as Blender sees it:
     glTF Y-up -> Blender Z-up, plus optional per-profile pre_rot_z), or accept pure-numpy (Vt, Ft).
  2. Align shape mesh to target mesh (check bbox/centre, test SO(3) rotations / pre_rot_z / similarity fit,
     assert exact mean centroid-to-surface residual < 0.002 * bbox diagonal).
  3. Transfer labels via k=8 nearest shape face centroids weighted by distance and normal agreement (cKDTree).
  4. Clean on the welded face-adjacency graph (UV seams merged):
       - Disconnected shells assigned whole to the nearest part on the main shell.
       - Absorb face islands under max(25 faces, 0.4% of part area) into the neighbour sharing the longest boundary.
       - Smooth boundaries with dihedral-weighted majority flips (+ final island sweep).
  5. Optional --inspect CLI printing per-cluster counts, centroids, bboxes, Y-symmetry pairs and suggested roles
     (with optional species map JSON override).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import struct
import sys
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

try:
    from weights_generic import weld_vertices
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from weights_generic import weld_vertices


# ---------------------------------------------------------------------------
# Coordinate transforms & mesh loading (trimesh + pure-numpy GLB fallback)
# ---------------------------------------------------------------------------

def gltf_yup_to_blender_zup(V: np.ndarray) -> np.ndarray:
    """Blender glTF import maps Y-up (x, y, z) -> Z-up (x, -z, y) (Rx(+90 deg))."""
    V = np.asarray(V, dtype=np.float64)
    return np.column_stack([V[:, 0], -V[:, 2], V[:, 1]])


def rot_z_matrix(deg: float) -> np.ndarray:
    rad = math.radians(float(deg))
    c, s = math.cos(rad), math.sin(rad)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)


def _quat_xyzw_to_mat(q: List[float]) -> np.ndarray:
    x, y, z, w = [float(v) for v in q]
    n = math.sqrt(x * x + y * y + z * z + w * w)
    if n < 1e-12:
        return np.eye(3, dtype=np.float64)
    x, y, z, w = x / n, y / n, z / n, w / n
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ], dtype=np.float64)


def _load_glb_numpy(path: str) -> Tuple[np.ndarray, np.ndarray]:
    """Minimal pure-numpy glTF 2.0 binary (.glb) mesh loader (fallback when trimesh is unavailable)."""
    with open(path, 'rb') as f:
        data = f.read()
    magic, version, _ = struct.unpack_from('<4sII', data, 0)
    if magic != b'glTF' or version != 2:
        raise ValueError(f'Not a glTF 2.0 GLB file: {path}')
    off = 12
    gltf = None
    bin_blob = b''
    while off + 8 <= len(data):
        clen, ctype = struct.unpack_from('<II', data, off)
        chunk = data[off + 8: off + 8 + clen]
        off += 8 + clen
        if ctype == 0x4E4F534A:  # JSON
            gltf = json.loads(chunk.decode('utf-8'))
        elif ctype == 0x004E4942:  # BIN
            bin_blob = chunk
    if gltf is None:
        raise ValueError(f'Missing JSON chunk in GLB: {path}')

    comp_dtype = {
        5120: np.int8, 5121: np.uint8, 5122: np.int16,
        5123: np.uint16, 5125: np.uint32, 5126: np.float32,
    }
    type_cnt = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

    def read_accessor(acc_idx: int) -> np.ndarray:
        acc = gltf['accessors'][acc_idx]
        bv = gltf['bufferViews'][acc['bufferView']]
        dt = np.dtype(comp_dtype[acc['componentType']])
        nc = type_cnt[acc['type']]
        start = bv.get('byteOffset', 0) + acc.get('byteOffset', 0)
        count = acc['count']
        stride = bv.get('byteStride', 0)
        elem_bytes = dt.itemsize * nc
        if stride and stride != elem_bytes:
            arr = np.empty((count, nc), dtype=dt)
            for i in range(count):
                s0 = start + i * stride
                arr[i] = np.frombuffer(bin_blob, dtype=dt, count=nc, offset=s0)
            return arr
        raw = np.frombuffer(bin_blob, dtype=dt, count=count * nc, offset=start)
        return raw.reshape((count, nc)) if nc > 1 else raw.copy()

    nodes = gltf.get('nodes', [])
    scenes = gltf.get('scenes', [])
    scene_idx = gltf.get('scene', 0)
    roots = scenes[scene_idx].get('nodes', []) if scenes else list(range(len(nodes)))

    def node_mat(nd: Dict[str, Any]) -> np.ndarray:
        if 'matrix' in nd:
            return np.array(nd['matrix'], dtype=np.float64).reshape(4, 4).T
        M = np.eye(4, dtype=np.float64)
        if 'scale' in nd:
            M[:3, :3] = np.diag([float(s) for s in nd['scale']])
        if 'rotation' in nd:
            M[:3, :3] = _quat_xyzw_to_mat(nd['rotation']) @ M[:3, :3]
        if 'translation' in nd:
            M[:3, 3] = [float(t) for t in nd['translation']]
        return M

    verts_list: List[np.ndarray] = []
    faces_list: List[np.ndarray] = []
    v_offset = 0

    def visit(nidx: int, parent_M: np.ndarray) -> None:
        nonlocal v_offset
        nd = nodes[nidx]
        M = parent_M @ node_mat(nd)
        if 'mesh' in nd:
            mesh = gltf['meshes'][nd['mesh']]
            for prim in mesh.get('primitives', []):
                pos = read_accessor(prim['attributes']['POSITION']).astype(np.float64)
                pos_w = (pos @ M[:3, :3].T) + M[:3, 3]
                if 'indices' in prim:
                    idx = read_accessor(prim['indices']).astype(np.int64).reshape(-1, 3)
                else:
                    idx = np.arange(len(pos), dtype=np.int64).reshape(-1, 3)
                verts_list.append(pos_w)
                faces_list.append(idx + v_offset)
                v_offset += len(pos_w)
        for ch in nd.get('children', []):
            visit(ch, M)

    for r in roots:
        visit(r, np.eye(4, dtype=np.float64))

    if not verts_list:
        raise ValueError(f'No mesh primitives found in GLB: {path}')
    return np.vstack(verts_list), np.vstack(faces_list)


def load_target_mesh(
    mesh_path: str,
    blender_z_up: bool = True,
    pre_rot_z: float = 0.0,
) -> Tuple[np.ndarray, np.ndarray]:
    """Load target mesh as Blender sees it (glTF Y-up -> Z-up + optional pre_rot_z degrees).

    Supports .glb/.gltf/.obj/.ply (via trimesh if installed, else pure-numpy GLB loader) and .npz (V, F).
    """
    ext = os.path.splitext(mesh_path)[1].lower()
    if ext == '.npz':
        d = np.load(mesh_path)
        V = np.asarray(d['V'], dtype=np.float64)
        F = np.asarray(d['F'], dtype=np.int64)
        # .npz exported from Blender is already Z-up; only apply pre_rot_z if requested.
        if pre_rot_z:
            V = V @ rot_z_matrix(pre_rot_z).T
        return V, F

    try:
        import trimesh
        m = trimesh.load(mesh_path, force='mesh', process=False)
        V = np.asarray(m.vertices, dtype=np.float64)
        F = np.asarray(m.faces, dtype=np.int64)
    except ImportError:
        if ext != '.glb':
            raise
        V, F = _load_glb_numpy(mesh_path)

    if blender_z_up and ext in ('.glb', '.gltf'):
        V = gltf_yup_to_blender_zup(V)
    if pre_rot_z:
        V = V @ rot_z_matrix(pre_rot_z).T
    return V, F


def load_shape_mesh_and_ids(
    shape_mesh_path: str,
    ids_path: str,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Load P3-SAM high-res shape mesh and per-face integer IDs, matching P3-SAM face ordering."""
    ids = np.asarray(np.load(ids_path), dtype=np.int64).ravel()
    ext = os.path.splitext(shape_mesh_path)[1].lower()

    if ext == '.npz':
        d = np.load(shape_mesh_path)
        Vs = np.asarray(d['V'], dtype=np.float64)
        Fs = np.asarray(d['F'], dtype=np.int64)
    else:
        try:
            import trimesh
            m = trimesh.load(shape_mesh_path, force='mesh')
            if len(m.faces) != len(ids):
                # P3-SAM auto_mask.py runs clean_mesh(): merge_vertices() + process(True)
                m.merge_vertices()
                m.process(True)
            Vs = np.asarray(m.vertices, dtype=np.float64)
            Fs = np.asarray(m.faces, dtype=np.int64)
        except ImportError:
            if ext != '.glb':
                raise
            Vs, Fs = _load_glb_numpy(shape_mesh_path)

    if len(Fs) != len(ids):
        # Fallback: drop degenerate / duplicate-vertex faces (preserves original face order)
        valid = (Fs[:, 0] != Fs[:, 1]) & (Fs[:, 1] != Fs[:, 2]) & (Fs[:, 2] != Fs[:, 0])
        if int(valid.sum()) == len(ids):
            Fs = Fs[valid]
        else:
            cr = np.cross(Vs[Fs[:, 1]] - Vs[Fs[:, 0]], Vs[Fs[:, 2]] - Vs[Fs[:, 0]])
            nz = np.linalg.norm(cr, axis=1) > 0.0
            if int(nz.sum()) == len(ids):
                Fs = Fs[nz]

    if len(Fs) != len(ids):
        raise ValueError(
            f'Face count mismatch between shape mesh ({len(Fs)}) and ids ({len(ids)}): '
            f'{shape_mesh_path} vs {ids_path}'
        )
    return Vs, Fs, ids


# ---------------------------------------------------------------------------
# Geometry helpers & exact centroid-to-triangle distance
# ---------------------------------------------------------------------------

def face_geometry(V: np.ndarray, F: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (centroids (N,3), unit_normals (N,3), areas (N,))."""
    v0 = V[F[:, 0]]
    v1 = V[F[:, 1]]
    v2 = V[F[:, 2]]
    C = (v0 + v1 + v2) / 3.0
    cr = np.cross(v1 - v0, v2 - v0)
    norm = np.linalg.norm(cr, axis=1)
    A = 0.5 * norm
    N = cr / np.maximum(norm[:, None], 1e-12)
    return C, N, A


def point_to_triangles_dist(
    P: np.ndarray,
    A: np.ndarray,
    B: np.ndarray,
    C: np.ndarray,
) -> np.ndarray:
    """Exact Euclidean distance from points P to triangles (A, B, C) (Ericson, RTCD 5.1.5).

    Supports broadcastable shapes (..., 3); returns array of shape (...).
    """
    ab = B - A
    ac = C - A
    ap = P - A

    d1 = np.einsum('...i,...i->...', ab, ap)
    d2 = np.einsum('...i,...i->...', ac, ap)

    bp = P - B
    d3 = np.einsum('...i,...i->...', ab, bp)
    d4 = np.einsum('...i,...i->...', ac, bp)

    cp = P - C
    d5 = np.einsum('...i,...i->...', ab, cp)
    d6 = np.einsum('...i,...i->...', ac, cp)

    vc = d1 * d4 - d3 * d2
    vb = d5 * d2 - d1 * d6
    va = d3 * d6 - d5 * d4

    # Default: interior projection
    denom = va + vb + vc
    safe_denom = np.where(np.abs(denom) > 1e-20, denom, 1.0)
    v_int = vb / safe_denom
    w_int = vc / safe_denom
    closest = A + ab * v_int[..., None] + ac * w_int[..., None]

    # Edge BC
    m_bc = (va <= 0.0) & ((d4 - d3) >= 0.0) & ((d5 - d6) >= 0.0)
    denom_bc = (d4 - d3) + (d5 - d6)
    w_bc = np.clip((d4 - d3) / np.where(np.abs(denom_bc) > 1e-20, denom_bc, 1.0), 0.0, 1.0)
    closest = np.where(m_bc[..., None], B + (C - B) * w_bc[..., None], closest)

    # Edge AC
    m_ac = (vb <= 0.0) & (d2 >= 0.0) & (d6 <= 0.0)
    denom_ac = d2 - d6
    w_ac = np.clip(d2 / np.where(np.abs(denom_ac) > 1e-20, denom_ac, 1.0), 0.0, 1.0)
    closest = np.where(m_ac[..., None], A + ac * w_ac[..., None], closest)

    # Edge AB
    m_ab = (vc <= 0.0) & (d1 >= 0.0) & (d3 <= 0.0)
    denom_ab = d1 - d3
    v_ab = np.clip(d1 / np.where(np.abs(denom_ab) > 1e-20, denom_ab, 1.0), 0.0, 1.0)
    closest = np.where(m_ab[..., None], A + ab * v_ab[..., None], closest)

    # Vertex C
    m_c = (d6 >= 0.0) & (d5 <= d6)
    closest = np.where(m_c[..., None], C, closest)

    # Vertex B
    m_b = (d3 >= 0.0) & (d4 <= d3)
    closest = np.where(m_b[..., None], B, closest)

    # Vertex A
    m_a = (d1 <= 0.0) & (d2 <= 0.0)
    closest = np.where(m_a[..., None], A, closest)

    return np.linalg.norm(P - closest, axis=-1)


# ---------------------------------------------------------------------------
# Alignment (pure numpy / scipy)
# ---------------------------------------------------------------------------

def _cube_rotations_so3() -> List[np.ndarray]:
    """All 24 proper 3D axis-permutation rotation matrices (det = +1)."""
    mats: List[np.ndarray] = []
    perms = [
        (0, 1, 2), (0, 2, 1), (1, 0, 2),
        (1, 2, 0), (2, 0, 1), (2, 1, 0),
    ]
    for p in perms:
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    M = np.zeros((3, 3), dtype=np.float64)
                    M[0, p[0]] = sx
                    M[1, p[1]] = sy
                    M[2, p[2]] = sz
                    if np.linalg.det(M) > 0.5:
                        mats.append(M)
    return mats


def _umeyama_similarity(src: np.ndarray, dst: np.ndarray) -> Tuple[float, np.ndarray, np.ndarray]:
    """Fit similarity transform dst ~= s * (src @ R.T) + t with det(R) = +1 (Umeyama 1991)."""
    mu_s = src.mean(axis=0)
    mu_d = dst.mean(axis=0)
    X = src - mu_s
    Y = dst - mu_d
    var_s = float(np.mean(np.sum(X * X, axis=1)))
    if var_s < 1e-18:
        return 1.0, np.eye(3, dtype=np.float64), mu_d - mu_s
    cov = (Y.T @ X) / len(src)
    U, D, Vt = np.linalg.svd(cov)
    S = np.eye(3, dtype=np.float64)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0:
        S[2, 2] = -1.0
    R = U @ S @ Vt
    scale = float(np.trace(np.diag(D) @ S) / var_s)
    t = mu_d - scale * (R @ mu_s)
    return scale, R, t


def align_shape_to_target(
    Vs: np.ndarray,
    Fs: np.ndarray,
    Vt: np.ndarray,
    Ft: np.ndarray,
    max_residual_frac: float = 0.002,
    pre_rot_z: Optional[float] = None,
    k: int = 8,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, Dict[str, Any]]:
    """Align shape mesh (Vs, Fs) onto target mesh (Vt, Ft) and assert centroid-to-surface residual.

    Returns:
      (Vs_aligned, Cs_aligned, Ns_aligned, dists_k, idx_k, align_info)
    """
    Vs = np.asarray(Vs, dtype=np.float64)
    Vt = np.asarray(Vt, dtype=np.float64)
    Cs_raw, _, _ = face_geometry(Vs, Fs)
    Ct, _, _ = face_geometry(Vt, Ft)

    bmin_s, bmax_s = Vs.min(axis=0), Vs.max(axis=0)
    bmin_t, bmax_t = Vt.min(axis=0), Vt.max(axis=0)
    ctr_s = 0.5 * (bmin_s + bmax_s)
    ctr_t = 0.5 * (bmin_t + bmax_t)
    diag_s = float(np.linalg.norm(bmax_s - bmin_s))
    diag_t = float(np.linalg.norm(bmax_t - bmin_t))
    if diag_s <= 1e-12 or diag_t <= 1e-12:
        raise ValueError(f'Degenerate mesh bbox diagonal: shape={diag_s}, target={diag_t}')

    # Deterministic subsamples for fast coarse rotation search
    stride_s = max(1, len(Cs_raw) // 25000)
    stride_t = max(1, len(Ct) // 3000)
    Cs_sub = Cs_raw[::stride_s]
    Ct_sub = Ct[::stride_t]
    tree_s_sub = cKDTree(Cs_sub)

    # Rotation-invariant scale & centroid estimates (AABB diagonal/centre vary under non-90 deg rotations)
    mu_s = Cs_sub.mean(axis=0)
    mu_t = Ct_sub.mean(axis=0)
    rms_s = float(np.sqrt(np.mean(np.sum((Cs_sub - mu_s) ** 2, axis=1))))
    rms_t = float(np.sqrt(np.mean(np.sum((Ct_sub - mu_t) ** 2, axis=1))))
    s_ratio = rms_t / max(rms_s, 1e-12)
    rx90 = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]], dtype=np.float64)

    def eval_candidate(s: float, R: np.ndarray, t: np.ndarray) -> float:
        # Map target sample back into shape frame: p_s = ((p_t - t) @ R) / s
        q = ((Ct_sub - t) @ R) / s
        d, _ = tree_s_sub.query(q, k=1)
        return float(d.mean() * s)

    # Stage 1: identity, Rx(+90), pre_rot_z, and all 24 proper cube rotations
    cand_R: List[np.ndarray] = [np.eye(3, dtype=np.float64), rx90]
    if pre_rot_z is not None:
        rz = rot_z_matrix(pre_rot_z)
        cand_R.extend([rz @ rx90, rz])
    cand_R.extend(_cube_rotations_so3())

    best_err = float('inf')
    best_xform: Tuple[float, np.ndarray, np.ndarray] = (1.0, np.eye(3, dtype=np.float64), np.zeros(3))

    def try_rotations(rots: List[np.ndarray]) -> None:
        nonlocal best_err, best_xform
        for R in rots:
            # First test exact Hunyuan normalization (s=1, t=0) when scale & centre match closely
            e0 = float('inf')
            if abs(diag_t / diag_s - 1.0) < 0.02 and float(np.linalg.norm(ctr_t - R @ ctr_s)) < 0.02 * diag_t:
                e0 = eval_candidate(1.0, R, np.zeros(3, dtype=np.float64))
                if e0 < best_err:
                    best_err = e0
                    best_xform = (1.0, R.copy(), np.zeros(3, dtype=np.float64))
            # Also test rotation-invariant RMS-scale + centroid-matched similarity (only override exact match if clearly better)
            t_mu = mu_t - s_ratio * (R @ mu_s)
            e1 = eval_candidate(s_ratio, R, t_mu)
            if e1 < best_err and (e0 == float('inf') or e1 < 0.90 * e0):
                best_err = e1
                best_xform = (s_ratio, R.copy(), t_mu)

    try_rotations(cand_R)

    # Stage 2: if coarse residual is still high (e.g. arbitrary non-90 pre_rot_z or general rotation),
    # sweep Z rotations (with & without glTF->Blender Rx90) and PCA frames.
    if best_err > 0.005 * diag_t:
        extra_R: List[np.ndarray] = []
        for deg in range(0, 360, 5):
            rz = rot_z_matrix(deg)
            extra_R.append(rz @ rx90)
            extra_R.append(rz)
        # PCA frame alignments (4 proper sign combinations)
        _, _, Vt_s = np.linalg.svd(Cs_sub - mu_s, full_matrices=False)
        _, _, Vt_t = np.linalg.svd(Ct_sub - mu_t, full_matrices=False)
        if np.linalg.det(Vt_s) < 0:
            Vt_s[2] *= -1.0
        if np.linalg.det(Vt_t) < 0:
            Vt_t[2] *= -1.0
        for signs in ((1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)):
            S = np.diag(np.array(signs, dtype=np.float64))
            extra_R.append(Vt_t.T @ S @ Vt_s)
        try_rotations(extra_R)

    s_best, R_best, t_best = best_xform
    refined = False

    # Stage 3: trimmed Umeyama similarity ICP only when coarse alignment still has noticeable residual
    # (subsample spacing is ~4-5x coarser than full mesh, so exact Hunyuan meshes have best_err ~0.001*diag)
    if best_err > 0.003 * diag_t:
        s_cur, R_cur, t_cur = s_best, R_best.copy(), t_best.copy()
        err_cur = best_err
        for _ in range(30):
            q = ((Ct_sub - t_cur) @ R_cur) / s_cur
            d, nn = tree_s_sub.query(q, k=1)
            keep_thr = np.percentile(d, 95.0)
            m = d <= max(keep_thr, 1e-12)
            if int(m.sum()) < 12:
                break
            s_new, R_new, t_new = _umeyama_similarity(Cs_sub[nn[m]], Ct_sub[m])
            e_new = eval_candidate(s_new, R_new, t_new)
            if e_new < err_cur - 1e-7 * diag_t:
                s_cur, R_cur, t_cur, err_cur = s_new, R_new, t_new, e_new
                refined = True
            else:
                break
        if err_cur < best_err:
            s_best, R_best, t_best, best_err = s_cur, R_cur, t_cur, err_cur

    # Apply final similarity to full shape mesh and measure exact centroid-to-surface residual
    Vs_aligned = s_best * (Vs @ R_best.T) + t_best
    Cs_aligned, Ns_aligned, _ = face_geometry(Vs_aligned, Fs)

    tree_full = cKDTree(Cs_aligned)
    dists_k, idx_k = tree_full.query(Ct, k=k)
    if k == 1:
        dists_k = dists_k[:, None]
        idx_k = idx_k[:, None]

    # Exact centroid-to-surface distance across the k nearest candidate triangles
    tri_idx = Fs[idx_k]  # (Nt, k, 3)
    A_tri = Vs_aligned[tri_idx[:, :, 0]]
    B_tri = Vs_aligned[tri_idx[:, :, 1]]
    C_tri = Vs_aligned[tri_idx[:, :, 2]]
    surf_dists_k = point_to_triangles_dist(Ct[:, None, :], A_tri, B_tri, C_tri)
    surf_dists = surf_dists_k.min(axis=1)

    mean_nn = float(dists_k[:, 0].mean())
    mean_surf = float(surf_dists.mean())
    p95_surf = float(np.percentile(surf_dists, 95.0))
    max_surf = float(surf_dists.max())
    surf_frac = mean_surf / diag_t
    nn_frac = mean_nn / diag_t

    info: Dict[str, Any] = {
        'bbox_diag': diag_t,
        'shape_bbox_diag': diag_s,
        'scale': float(s_best),
        'rotation': R_best.tolist(),
        'translation': t_best.tolist(),
        'similarity_refined': refined,
        'mean_surface_residual': mean_surf,
        'mean_surface_residual_frac': surf_frac,
        'p95_surface_residual': p95_surf,
        'max_surface_residual': max_surf,
        'mean_nn_residual': mean_nn,
        'mean_nn_residual_frac': nn_frac,
        'max_allowed_frac': float(max_residual_frac),
    }

    if surf_frac > max_residual_frac:
        raise AssertionError(
            f'Alignment residual too large: mean centroid-to-surface = {mean_surf:.6f} '
            f'({surf_frac:.6f} * diag > {max_residual_frac:.6f} * diag; diag={diag_t:.4f})'
        )
    return Vs_aligned, Cs_aligned, Ns_aligned, dists_k, idx_k, info


# ---------------------------------------------------------------------------
# Label transfer (k=8 distance + normal-agreement weighted)
# ---------------------------------------------------------------------------

def transfer(
    Vt: np.ndarray,
    Ft: np.ndarray,
    shape_mesh_path: str,
    ids_path: str,
    k: int = 8,
    max_residual_frac: float = 0.002,
    pre_rot_z: Optional[float] = None,
    return_info: bool = False,
):
    """Pure-numpy/scipy P3-SAM label transfer onto target mesh (Vt, Ft).

    1. Loads shape mesh + face_ids.npy and aligns shape mesh to (Vt, Ft) (asserting residual).
    2. Transfers labels by k=8 nearest shape face centroids weighted by distance and normal agreement.

    Returns per-face int64 array of shape (len(Ft),), or (face_ids, info) if return_info=True.
    """
    Vt = np.asarray(Vt, dtype=np.float64)
    Ft = np.asarray(Ft, dtype=np.int64)
    Vs, Fs, ids_s = load_shape_mesh_and_ids(shape_mesh_path, ids_path)

    _, _, Ns_aligned, dists_k, idx_k, align_info = align_shape_to_target(
        Vs, Fs, Vt, Ft,
        max_residual_frac=max_residual_frac,
        pre_rot_z=pre_rot_z,
        k=k,
    )
    _, Nt, _ = face_geometry(Vt, Ft)
    diag_t = align_info['bbox_diag']

    # Distance weight: adaptive Gaussian centered on nearest centroid distance
    sigma = np.maximum(dists_k[:, 0:1], 1e-4 * diag_t)
    w_dist = np.exp(-0.5 * (dists_k / sigma) ** 2)

    # Normal agreement weight: strongly prefer aligned orientation (protects thin wings/legs)
    cos_sim = np.einsum('ij,ikj->ik', Nt, Ns_aligned[idx_k])
    w_norm = np.maximum(0.0, cos_sim) ** 2 + 0.01

    w = w_dist * w_norm  # (Nt, k), strictly > 0
    cand = ids_s[idx_k]  # (Nt, k)

    # Vectorized per-label weight sum; deterministic tie-break by smallest label ID
    same_cand = cand[:, :, None] == cand[:, None, :]  # (Nt, k, k)
    scores = (same_cand * w[:, None, :]).sum(axis=2)  # (Nt, k)
    best_slot = np.lexsort((cand, -scores), axis=1)[:, 0]
    face_ids = cand[np.arange(len(Ft)), best_slot].astype(np.int64)

    if return_info:
        info = dict(align_info)
        info['k'] = int(k)
        info['raw_unique_parts'] = int(len(np.unique(face_ids)))
        info['source_unique_parts'] = int(len(np.unique(ids_s)))
        info['normal_cos_median'] = float(np.median(cos_sim[:, 0]))
        return face_ids, info
    return face_ids


# ---------------------------------------------------------------------------
# Welded face-adjacency graph & label cleaning
# ---------------------------------------------------------------------------

def build_face_adjacency(
    V: np.ndarray,
    F: np.ndarray,
    weld_h: float = 2e-4,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Build undirected face adjacency across UV-welded edges.

    Returns (fa, fb, edge_len, dihedral_w, face_areas) where each undirected pair (fa[e], fb[e])
    has fa[e] < fb[e].
    """
    nF = len(F)
    node = weld_vertices(V, h=weld_h)
    Fw = node[F]
    nV_w = int(node.max()) + 1
    P = np.zeros((nV_w, 3), dtype=np.float64)
    P[node] = V

    _, Nt, face_areas = face_geometry(V, F)

    e0 = np.sort(Fw[:, [0, 1]], axis=1)
    e1 = np.sort(Fw[:, [1, 2]], axis=1)
    e2 = np.sort(Fw[:, [2, 0]], axis=1)
    e_all = np.vstack([e0, e1, e2])
    f_all = np.tile(np.arange(nF, dtype=np.int64), 3)

    # Exclude degenerate zero-length welded edges (u == v)
    valid_e = e_all[:, 0] != e_all[:, 1]
    e_all = e_all[valid_e]
    f_all = f_all[valid_e]

    key = e_all[:, 0].astype(np.int64) * nV_w + e_all[:, 1].astype(np.int64)
    order = np.argsort(key, kind='mergesort')
    ks = key[order]
    fs = f_all[order]
    es = e_all[order]

    # Identify contiguous runs of identical edges
    change = np.empty(len(ks) + 1, dtype=bool)
    change[0] = True
    change[-1] = True
    change[1:-1] = ks[1:] != ks[:-1]
    starts = np.where(change[:-1])[0]
    ends = np.where(change[1:])[0] + 1
    counts = ends - starts

    # Fast vectorized path for manifold edges (count == 2)
    m2 = counts == 2
    s2 = starts[m2]
    fa_2 = fs[s2]
    fb_2 = fs[s2 + 1]
    u2 = es[s2, 0]
    v2 = es[s2, 1]

    fa_list = [fa_2]
    fb_list = [fb_2]
    u_list = [u2]
    v_list = [v2]

    # Handle rare non-manifold edges (count > 2): connect all pairs deterministically
    nm_idx = np.where(counts > 2)[0]
    if len(nm_idx) > 0:
        nm_fa: List[int] = []
        nm_fb: List[int] = []
        nm_u: List[int] = []
        nm_v: List[int] = []
        for idx in nm_idx:
            s0, e0_ = int(starts[idx]), int(ends[idx])
            fgrp = fs[s0:e0_]
            eu, ev = int(es[s0, 0]), int(es[s0, 1])
            for i in range(len(fgrp)):
                for j in range(i + 1, len(fgrp)):
                    if fgrp[i] != fgrp[j]:
                        nm_fa.append(int(fgrp[i]))
                        nm_fb.append(int(fgrp[j]))
                        nm_u.append(eu)
                        nm_v.append(ev)
        if nm_fa:
            fa_list.append(np.array(nm_fa, dtype=np.int64))
            fb_list.append(np.array(nm_fb, dtype=np.int64))
            u_list.append(np.array(nm_u, dtype=np.int64))
            v_list.append(np.array(nm_v, dtype=np.int64))

    fa = np.concatenate(fa_list)
    fb = np.concatenate(fb_list)
    eu_arr = np.concatenate(u_list)
    ev_arr = np.concatenate(v_list)

    # Canonical orientation fa < fb and drop self-pairs
    keep = fa != fb
    fa, fb, eu_arr, ev_arr = fa[keep], fb[keep], eu_arr[keep], ev_arr[keep]
    swap = fa > fb
    fa_c = np.where(swap, fb, fa)
    fb_c = np.where(swap, fa, fb)

    edge_len = np.linalg.norm(P[eu_arr] - P[ev_arr], axis=1)
    cos_dih = np.clip(np.einsum('ij,ij->i', Nt[fa_c], Nt[fb_c]), -1.0, 1.0)
    # High weight on smooth/coplanar edges, very low weight across sharp creases (preserves joint valleys)
    dihedral_w = edge_len * (np.maximum(0.0, cos_dih) ** 2 + 0.02)
    return fa_c, fb_c, edge_len, dihedral_w, face_areas


def _count_same_label_islands(
    labels: np.ndarray,
    fa: np.ndarray,
    fb: np.ndarray,
) -> Tuple[int, np.ndarray, np.ndarray]:
    """Return (n_islands, island_id_per_face, island_sizes)."""
    nF = len(labels)
    same = labels[fa] == labels[fb]
    if same.any():
        r = np.concatenate([fa[same], fb[same]])
        c = np.concatenate([fb[same], fa[same]])
        adj = csr_matrix((np.ones(len(r), dtype=np.int8), (r, c)), shape=(nF, nF))
    else:
        adj = csr_matrix((nF, nF), dtype=np.int8)
    n_isl, isl_id = connected_components(adj, directed=False)
    sizes = np.bincount(isl_id, minlength=n_isl)
    return n_isl, isl_id, sizes


def _absorb_small_islands(
    labels: np.ndarray,
    fa: np.ndarray,
    fb: np.ndarray,
    edge_len: np.ndarray,
    face_areas: np.ndarray,
    min_island_faces: int = 25,
    min_island_area_frac: float = 0.004,
    max_passes: int = 50,
) -> Tuple[np.ndarray, int]:
    """Absorb face islands under max(min_island_faces, min_island_area_frac * part_area)
    into the adjacent neighbour sharing the longest boundary edge length.
    """
    L = labels.copy()
    total_absorbed = 0

    for _ in range(max_passes):
        n_isl, isl_id, isl_sizes = _count_same_label_islands(L, fa, fb)

        # Total area per label ID
        uniq_lbls, inv_lbls = np.unique(L, return_inverse=True)
        part_areas_arr = np.bincount(inv_lbls, weights=face_areas)
        part_area = {int(u): float(a) for u, a in zip(uniq_lbls, part_areas_arr)}

        # Per-island area and label
        isl_areas = np.bincount(isl_id, weights=face_areas, minlength=n_isl)
        # First face of each island (deterministic)
        isl_first = np.full(n_isl, len(L), dtype=np.int64)
        np.minimum.at(isl_first, isl_id, np.arange(len(L), dtype=np.int64))
        isl_lbl = L[isl_first]

        # Find candidate small islands
        small_ids: List[int] = []
        for cid in range(n_isl):
            lbl = int(isl_lbl[cid])
            if isl_sizes[cid] < min_island_faces or isl_areas[cid] < min_island_area_frac * part_area[lbl]:
                small_ids.append(cid)
        if not small_ids:
            break

        # Cross-label boundary edges grouped by island
        diff = L[fa] != L[fb]
        if not diff.any():
            break
        dfa = fa[diff]
        dfb = fb[diff]
        dlen = edge_len[diff]
        ia = isl_id[dfa]
        ib = isl_id[dfb]
        la = L[dfa]
        lb = L[dfb]

        small_set = set(small_ids)
        bnd_by_isl: Dict[int, Dict[int, float]] = {}
        for a_i, b_i, a_l, b_l, el in zip(ia.tolist(), ib.tolist(), la.tolist(), lb.tolist(), dlen.tolist()):
            if a_i in small_set:
                d_nb = bnd_by_isl.setdefault(a_i, {})
                d_nb[b_l] = d_nb.get(b_l, 0.0) + el
            if b_i in small_set:
                d_nb = bnd_by_isl.setdefault(b_i, {})
                d_nb[a_l] = d_nb.get(a_l, 0.0) + el

        # Sort deterministically: smallest face count, then smallest area, then smallest first face index
        absorbable = [cid for cid in small_ids if cid in bnd_by_isl]
        if not absorbable:
            break
        absorbable.sort(key=lambda cid: (int(isl_sizes[cid]), float(isl_areas[cid]), int(isl_first[cid])))

        # Build face lists per absorbable island in one linear scan
        abs_set = set(absorbable)
        faces_by_isl: Dict[int, List[int]] = {cid: [] for cid in absorbable}
        for fi, cid in enumerate(isl_id.tolist()):
            if cid in abs_set:
                faces_by_isl[cid].append(fi)

        changed_this_pass = 0
        for cid in absorbable:
            nb_lengths = bnd_by_isl[cid]
            # Pick neighbour with longest shared boundary; tie-break by smallest label ID
            best_nb = min(nb_lengths.items(), key=lambda kv: (-kv[1], kv[0]))[0]
            flist = faces_by_isl[cid]
            L[flist] = best_nb
            changed_this_pass += len(flist)
            total_absorbed += 1

        if changed_this_pass == 0:
            break

    return L, total_absorbed


def _smooth_boundaries_dihedral(
    labels: np.ndarray,
    fa: np.ndarray,
    fb: np.ndarray,
    dihedral_w: np.ndarray,
    rounds: int = 3,
    self_bias: float = 0.10,
) -> Tuple[np.ndarray, int]:
    """Synchronous dihedral-weighted majority boundary smoothing (deterministic)."""
    L = labels.copy()
    nF = len(L)
    if rounds <= 0 or len(fa) == 0:
        return L, 0

    # Precompute symmetric CSR neighbour lists for fast boundary-only iteration
    src = np.concatenate([fa, fb])
    dst = np.concatenate([fb, fa])
    wts = np.concatenate([dihedral_w, dihedral_w])
    order = np.argsort(src, kind='mergesort')
    src = src[order]
    dst = dst[order]
    wts = wts[order]
    offsets = np.zeros(nF + 1, dtype=np.int64)
    np.add.at(offsets[1:], src, 1)
    np.cumsum(offsets, out=offsets)

    total_flips = 0
    for _ in range(rounds):
        diff = L[fa] != L[fb]
        if not diff.any():
            break
        bnd_faces = np.unique(np.concatenate([fa[diff], fb[diff]]))
        L_new = L.copy()
        flips = 0
        for fi in bnd_faces.tolist():
            s0 = int(offsets[fi])
            s1 = int(offsets[fi + 1])
            if s0 == s1:
                continue
            cur = int(L[fi])
            votes: Dict[int, float] = {}
            tot_w = 0.0
            for k in range(s0, s1):
                nb_l = int(L[dst[k]])
                wk = float(wts[k])
                votes[nb_l] = votes.get(nb_l, 0.0) + wk
                tot_w += wk
            if self_bias > 0.0:
                votes[cur] = votes.get(cur, 0.0) + self_bias * tot_w
            # Prefer highest weight; on exact tie keep cur, else smallest label ID
            best_l = min(votes.items(), key=lambda kv: (-kv[1], 0 if kv[0] == cur else 1, kv[0]))[0]
            if best_l != cur:
                L_new[fi] = best_l
                flips += 1
        L = L_new
        total_flips += flips
        if flips == 0:
            break

    return L, total_flips


def clean_labels(
    Vt: np.ndarray,
    Ft: np.ndarray,
    face_ids: np.ndarray,
    min_island_faces: int = 25,
    min_island_area_frac: float = 0.004,
    smooth_rounds: int = 3,
    weld_h: float = 2e-4,
    return_info: bool = False,
):
    """Clean transferred per-face labels on welded target mesh topology.

    Steps:
      1. Build UV-welded face-adjacency graph and find topological shells.
      2. Assign any secondary disconnected shells whole to the nearest part on the main shell.
      3. Absorb face islands under max(min_island_faces, min_island_area_frac * part_area)
         into the adjacent neighbour sharing the longest boundary.
      4. Smooth boundaries with dihedral-weighted majority flips.
      5. Final island absorption sweep so smoothing cannot leave any island below threshold.
    """
    Vt = np.asarray(Vt, dtype=np.float64)
    Ft = np.asarray(Ft, dtype=np.int64)
    L = np.asarray(face_ids, dtype=np.int64).copy()
    nF = len(Ft)

    Ct, _, _ = face_geometry(Vt, Ft)
    fa, fb, edge_len, dihedral_w, face_areas = build_face_adjacency(Vt, Ft, weld_h=weld_h)

    # Topological shells on welded mesh
    if len(fa) > 0:
        r = np.concatenate([fa, fb])
        c = np.concatenate([fb, fa])
        adj_all = csr_matrix((np.ones(len(r), dtype=np.int8), (r, c)), shape=(nF, nF))
    else:
        adj_all = csr_matrix((nF, nF), dtype=np.int8)
    n_shells, shell_id = connected_components(adj_all, directed=False)
    shell_sizes = np.bincount(shell_id, minlength=n_shells)
    main_shell = int(np.argmax(shell_sizes))

    # Raw island stats before cleaning
    n_isl_raw, _, raw_isl_sizes = _count_same_label_islands(L, fa, fb)
    raw_small = int((raw_isl_sizes < min_island_faces).sum())

    # 1) Absorb islands on the main shell first so secondary shells match clean main-shell parts
    L, absorbed_pre = _absorb_small_islands(
        L, fa, fb, edge_len, face_areas,
        min_island_faces=min_island_faces,
        min_island_area_frac=min_island_area_frac,
    )

    # 2) Disconnected shells assigned whole to the nearest part on the main shell
    disconnected_reassigned: List[Dict[str, Any]] = []
    if n_shells > 1:
        main_mask = shell_id == main_shell
        main_faces = np.where(main_mask)[0]
        tree_main = cKDTree(Ct[main_faces])
        for sid in range(n_shells):
            if sid == main_shell:
                continue
            s_faces = np.where(shell_id == sid)[0]
            _, nn = tree_main.query(Ct[s_faces], k=1)
            nn_lbls = L[main_faces[nn]]
            w_sh = face_areas[s_faces] + 1e-12
            uniq_l, inv_l = np.unique(nn_lbls, return_inverse=True)
            scores = np.bincount(inv_l, weights=w_sh)
            best_l = int(uniq_l[int(np.argmax(scores))])
            L[s_faces] = best_l
            disconnected_reassigned.append({
                'shell_id': int(sid),
                'face_count': int(len(s_faces)),
                'assigned_part': best_l,
            })

    # 3) Dihedral-weighted majority boundary smoothing
    L, smooth_flips = _smooth_boundaries_dihedral(
        L, fa, fb, dihedral_w, rounds=smooth_rounds,
    )

    # 4) Post-smoothing island absorption pass (guarantees zero in-shell islands < threshold)
    L, absorbed_post = _absorb_small_islands(
        L, fa, fb, edge_len, face_areas,
        min_island_faces=min_island_faces,
        min_island_area_frac=min_island_area_frac,
    )

    # Re-sync disconnected shells in case nearby main-shell boundary flipped during smoothing
    if n_shells > 1:
        main_mask = shell_id == main_shell
        main_faces = np.where(main_mask)[0]
        tree_main = cKDTree(Ct[main_faces])
        for rec in disconnected_reassigned:
            s_faces = np.where(shell_id == rec['shell_id'])[0]
            _, nn = tree_main.query(Ct[s_faces], k=1)
            nn_lbls = L[main_faces[nn]]
            w_sh = face_areas[s_faces] + 1e-12
            uniq_l, inv_l = np.unique(nn_lbls, return_inverse=True)
            scores = np.bincount(inv_l, weights=w_sh)
            best_l = int(uniq_l[int(np.argmax(scores))])
            L[s_faces] = best_l
            rec['assigned_part'] = best_l

    # Final verification metrics
    n_isl_final, isl_id_final, final_isl_sizes = _count_same_label_islands(L, fa, fb)
    # Distinguish in-shell islands (that share a boundary with another label) from whole disconnected shells
    diff_final = L[fa] != L[fb]
    has_bnd = np.zeros(n_isl_final, dtype=bool)
    if diff_final.any():
        has_bnd[isl_id_final[fa[diff_final]]] = True
        has_bnd[isl_id_final[fb[diff_final]]] = True
    in_shell_small = int(((final_isl_sizes < min_island_faces) & has_bnd).sum())
    main_shell_small = 0
    for cid in range(n_isl_final):
        f0 = int(np.argmax(isl_id_final == cid))
        if shell_id[f0] == main_shell and final_isl_sizes[cid] < min_island_faces:
            main_shell_small += 1

    if return_info:
        info = {
            'n_faces': int(nF),
            'n_shells': int(n_shells),
            'main_shell_faces': int(shell_sizes[main_shell]),
            'disconnected_shells': disconnected_reassigned,
            'raw_islands': int(n_isl_raw),
            'raw_islands_under_min': raw_small,
            'islands_absorbed_pre': int(absorbed_pre),
            'smooth_rounds': int(smooth_rounds),
            'smooth_flips': int(smooth_flips),
            'islands_absorbed_post': int(absorbed_post),
            'final_islands': int(n_isl_final),
            'final_in_shell_islands_under_min': in_shell_small,
            'final_main_shell_islands_under_min': main_shell_small,
            'final_unique_parts': int(len(np.unique(L))),
            'coverage_pct': 100.0 * float(np.isfinite(L).sum()) / max(nF, 1),
        }
        return L, info
    return L


# ---------------------------------------------------------------------------
# Public API (5): transfer_and_clean_labels
# ---------------------------------------------------------------------------

def transfer_and_clean_labels(
    V: np.ndarray,
    F: np.ndarray,
    ids_path: str,
    shape_path: str,
    cfg: Optional[Dict[str, Any]] = None,
) -> np.ndarray:
    """Transfer P3-SAM per-face IDs from shape_path onto (V, F) and clean them deterministically.

    Args:
        V: Target mesh vertices (nV, 3), e.g. in Blender Z-up / profile coordinates.
        F: Target mesh triangle indices (nF, 3).
        ids_path: Path to P3-SAM auto_mask_mesh_final_face_ids.npy.
        shape_path: Path to P3-SAM input shape mesh (.glb).
        cfg: Optional config dict with keys:
             k (8), max_residual_frac (0.002), pre_rot_z (None),
             min_island_faces (25), min_island_area_frac (0.004),
             smooth_rounds (3), weld_h (2e-4), return_info (False).

    Returns:
        1D np.ndarray[np.int64] of length len(F) with deterministic per-face part IDs
        (or (face_ids, info_dict) if cfg.get('return_info') is True).
    """
    c = dict(cfg or {})
    ret_info = bool(c.get('return_info', False))

    raw_ids, t_info = transfer(
        V, F, shape_path, ids_path,
        k=int(c.get('k', 8)),
        max_residual_frac=float(c.get('max_residual_frac', 0.002)),
        pre_rot_z=c.get('pre_rot_z', None),
        return_info=True,
    )
    cleaned_ids, c_info = clean_labels(
        V, F, raw_ids,
        min_island_faces=int(c.get('min_island_faces', 25)),
        min_island_area_frac=float(c.get('min_island_area_frac', 0.004)),
        smooth_rounds=int(c.get('smooth_rounds', 3)),
        weld_h=float(c.get('weld_h', 2e-4)),
        return_info=True,
    )

    if ret_info:
        return cleaned_ids, {'transfer': t_info, 'clean': c_info}
    return cleaned_ids


# ---------------------------------------------------------------------------
# Cluster inspection, Y-symmetry pairing & role inference (4)
# ---------------------------------------------------------------------------

def _load_species_map(species_map: Optional[Any]) -> Dict[int, str]:
    """Load optional species map override (dict or path to JSON)."""
    if species_map is None:
        return {}
    if isinstance(species_map, str):
        with open(species_map, 'r', encoding='utf-8') as f:
            raw = json.load(f)
    elif isinstance(species_map, dict):
        raw = species_map
    else:
        raise TypeError(f'Unsupported species_map type: {type(species_map)}')

    # Support either flat {"240": "head", ...} or nested {"roles": {...}} / {"cluster_roles": {...}} / {"map": {...}}
    for key in ('cluster_roles', 'roles', 'map', 'part_roles'):
        if key in raw and isinstance(raw[key], dict):
            raw = raw[key]
            break

    out: Dict[int, str] = {}
    for k, v in raw.items():
        try:
            cid = int(k)
        except (ValueError, TypeError):
            continue
        out[cid] = str(v)
    return out


def inspect_clusters(
    V: np.ndarray,
    F: np.ndarray,
    face_ids: np.ndarray,
    species_map: Optional[Any] = None,
    weld_h: float = 2e-4,
) -> List[Dict[str, Any]]:
    """Compute per-cluster stats, Y-symmetry pairing, and suggested anatomical roles.

    Assumes canonical insect frame: head -X, tail +X, up +Z, left +Y, right -Y.
    """
    V = np.asarray(V, dtype=np.float64)
    F = np.asarray(F, dtype=np.int64)
    L = np.asarray(face_ids, dtype=np.int64)

    Ct, _, face_areas = face_geometry(V, F)
    fa, fb, edge_len, _, _ = build_face_adjacency(V, F, weld_h=weld_h)

    bmin_all = V.min(axis=0)
    bmax_all = V.max(axis=0)
    ext_all = np.maximum(bmax_all - bmin_all, 1e-9)
    diag_all = float(np.linalg.norm(ext_all))
    total_area = float(face_areas.sum()) + 1e-12

    uniq = np.unique(L)
    stats: Dict[int, Dict[str, Any]] = {}
    for cid_np in uniq:
        cid = int(cid_np)
        m = L == cid
        w = face_areas[m]
        area = float(w.sum())
        ctr = np.average(Ct[m], axis=0, weights=w + 1e-12)
        pts = V[F[m]].reshape(-1, 3)
        cmin = pts.min(axis=0)
        cmax = pts.max(axis=0)
        stats[cid] = {
            'id': cid,
            'face_count': int(m.sum()),
            'area': area,
            'area_pct': 100.0 * area / total_area,
            'centroid': ctr,
            'bbox_min': cmin,
            'bbox_max': cmax,
            'mirror_pair': None,
            'suggested_role': 'unknown',
            'override_applied': False,
        }

    # Inter-cluster shared boundary lengths
    diff = L[fa] != L[fb]
    cadj: Dict[int, Dict[int, float]] = {int(c): {} for c in uniq}
    if diff.any():
        for a_l, b_l, el in zip(L[fa[diff]].tolist(), L[fb[diff]].tolist(), edge_len[diff].tolist()):
            cadj[a_l][b_l] = cadj[a_l].get(b_l, 0.0) + el
            cadj[b_l][a_l] = cadj[b_l].get(a_l, 0.0) + el

    # 1) Midline vs lateral split using Y-symmetry
    mid_ids: List[int] = []
    lat_L: List[int] = []
    lat_R: List[int] = []
    for cid in sorted(stats):
        s = stats[cid]
        cy = float(s['centroid'][1])
        y0, y1 = float(s['bbox_min'][1]), float(s['bbox_max'][1])
        yspan = max(y1 - y0, 1e-9)
        straddles = (y0 < 0.0 < y1) and (min(-y0, y1) / yspan > 0.20)
        if abs(cy) < max(0.05 * ext_all[1], 0.03 * diag_all) and straddles:
            s['side'] = 'mid'
            mid_ids.append(cid)
        elif cy >= 0.0:
            s['side'] = 'L'
            lat_L.append(cid)
        else:
            s['side'] = 'R'
            lat_R.append(cid)

    mid_set = set(mid_ids)

    # 2) Classify midline clusters (head, prothorax, thorax, abdomen, folded dorsal wing_L/R)
    mid_sorted = sorted(mid_ids, key=lambda c: float(stats[c]['centroid'][0]))
    head_cids: List[int] = []
    if mid_sorted:
        # Primary head: frontmost substantial midline cluster (>= 2% area), else frontmost
        major_mid = [c for c in mid_sorted if stats[c]['area_pct'] >= 2.0]
        head_main = major_mid[0] if major_mid else mid_sorted[0]
        head_main_cx = float(stats[head_main]['centroid'][0])
        for cid in mid_sorted:
            if cid == head_main or float(stats[cid]['centroid'][0]) <= head_main_cx:
                stats[cid]['suggested_role'] = 'head'
                head_cids.append(cid)

    head_xmin = min(float(stats[c]['bbox_min'][0]) for c in head_cids) if head_cids else float(bmin_all[0])
    head_zmax = max(float(stats[c]['bbox_max'][2]) for c in head_cids) if head_cids else float(bmax_all[2])
    head_cx = float(np.mean([stats[c]['centroid'][0] for c in head_cids])) if head_cids else float(bmin_all[0] + 0.15 * ext_all[0])
    head_cz = float(np.mean([stats[c]['centroid'][2] for c in head_cids])) if head_cids else float(bmin_all[2] + 0.70 * ext_all[2])

    rem_mid = [c for c in mid_sorted if c not in head_cids]
    # Check for rear dorsal folded-wing cover sitting strictly above an overlapping rear abdomen cluster
    rear_mid = [c for c in rem_mid if (stats[c]['centroid'][0] - bmin_all[0]) / ext_all[0] > 0.55]
    folded_wing_cids: set = set()
    if len(rear_mid) >= 2:
        # Compare pairs with large X-range overlap
        for i in range(len(rear_mid)):
            for j in range(i + 1, len(rear_mid)):
                ci, cj = rear_mid[i], rear_mid[j]
                xi0, xi1 = stats[ci]['bbox_min'][0], stats[ci]['bbox_max'][0]
                xj0, xj1 = stats[cj]['bbox_min'][0], stats[cj]['bbox_max'][0]
                ov = max(0.0, min(xi1, xj1) - max(xi0, xj0))
                min_len = max(min(xi1 - xi0, xj1 - xj0), 1e-9)
                if ov / min_len > 0.65:
                    hi, lo = (ci, cj) if stats[ci]['centroid'][2] > stats[cj]['centroid'][2] else (cj, ci)
                    if stats[hi]['centroid'][2] - stats[lo]['centroid'][2] > 0.05 * ext_all[2]:
                        stats[hi]['suggested_role'] = 'wing_L/R'
                        folded_wing_cids.add(hi)

    for cid in rem_mid:
        if cid in folded_wing_cids:
            continue
        cx = float(stats[cid]['centroid'][0])
        cz = float(stats[cid]['centroid'][2])
        x_norm = (cx - bmin_all[0]) / ext_all[0]
        if x_norm > 0.58:
            stats[cid]['suggested_role'] = 'abdomen'
        else:
            # Distinguish elongated/elevated prothorax (anterior to mid-body, touching head or elevated) vs thorax
            touches_head = any(cadj[cid].get(hc, 0.0) > 0.05 for hc in head_cids)
            is_elevated = cz > bmin_all[2] + 0.50 * ext_all[2]
            if x_norm < 0.42 and (touches_head or is_elevated):
                stats[cid]['suggested_role'] = 'prothorax'
            else:
                stats[cid]['suggested_role'] = 'thorax'

    # 3) Y-symmetry pairing of individual lateral clusters (for reporting mirror_pair)
    if lat_L and lat_R:
        cost = np.full((len(lat_L), len(lat_R)), 1e6, dtype=np.float64)
        for i, cl in enumerate(lat_L):
            c_mir = stats[cl]['centroid'].copy()
            c_mir[1] = -c_mir[1]
            al = stats[cl]['area']
            for j, cr in enumerate(lat_R):
                dist = float(np.linalg.norm(c_mir - stats[cr]['centroid']))
                ar = stats[cr]['area']
                ratio = max(al, ar) / max(min(al, ar), 1e-12)
                if dist < 0.22 * diag_all and ratio < 4.5:
                    cost[i, j] = dist + 0.03 * diag_all * math.log(ratio)
        ri, cj = linear_sum_assignment(cost)
        for i, j in zip(ri.tolist(), cj.tolist()):
            if cost[i, j] < 1e5:
                cl, cr = lat_L[i], lat_R[j]
                stats[cl]['mirror_pair'] = cr
                stats[cr]['mirror_pair'] = cl

    # 4) Group distal-only lateral sub-segments onto their proximal same-side limb root
    #    A lateral cluster that has no direct strong boundary with any midline cluster is a distal
    #    segment of the same-side lateral cluster it shares the longest boundary with.
    def build_lateral_groups(side_ids: List[int]) -> List[List[int]]:
        side_set = set(side_ids)
        parent: Dict[int, int] = {c: c for c in side_ids}

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for cid in sorted(side_ids):
            mid_bnd = sum(w for nb, w in cadj[cid].items() if nb in mid_set)
            same_side_nbs = [(nb, w) for nb, w in cadj[cid].items() if nb in side_set and nb != cid]
            if mid_bnd < 0.05 and same_side_nbs:
                best_nb = max(same_side_nbs, key=lambda kv: (kv[1], -kv[0]))[0]
                ra, rb = find(cid), find(best_nb)
                if ra != rb:
                    parent[ra] = rb

        groups_map: Dict[int, List[int]] = {}
        for cid in sorted(side_ids):
            groups_map.setdefault(find(cid), []).append(cid)
        return list(groups_map.values())

    groups_L = build_lateral_groups(lat_L)
    groups_R = build_lateral_groups(lat_R)

    def group_props(g: List[int]) -> Dict[str, Any]:
        tot_a = sum(stats[c]['area'] for c in g)
        ctr = sum(stats[c]['centroid'] * stats[c]['area'] for c in g) / max(tot_a, 1e-12)
        gmin = np.min([stats[c]['bbox_min'] for c in g], axis=0)
        gmax = np.max([stats[c]['bbox_max'] for c in g], axis=0)
        head_bnd = sum(cadj[c].get(hc, 0.0) for c in g for hc in head_cids)
        pro_bnd = sum(
            cadj[c].get(mc, 0.0) for c in g for mc in mid_ids
            if stats[mc]['suggested_role'] == 'prothorax'
        )
        body_bnd = sum(cadj[c].get(mc, 0.0) for c in g for mc in mid_ids)
        return {
            'cids': g,
            'area': tot_a,
            'centroid': ctr,
            'bbox_min': gmin,
            'bbox_max': gmax,
            'ext': gmax - gmin,
            'head_bnd': head_bnd,
            'pro_bnd': pro_bnd,
            'body_bnd': body_bnd,
        }

    # Classify each side's lateral groups cleanly, then enforce Y-symmetry consistency across matched pairs
    def classify_side(groups: List[List[int]], side: str) -> List[Tuple[Dict[str, Any], str]]:
        glist = [group_props(g) for g in groups]
        labeled: List[Tuple[Dict[str, Any], str]] = []
        arms: List[Dict[str, Any]] = []
        legs: List[Dict[str, Any]] = []

        for gp in glist:
            cx, cy, cz = gp['centroid']
            zmin, zmax = float(gp['bbox_min'][2]), float(gp['bbox_max'][2])
            ext = gp['ext']
            reaches_ground = (zmin - bmin_all[2]) < 0.16 * ext_all[2]
            touches_only_head = gp['head_bnd'] > 0.05 and gp['head_bnd'] >= 0.7 * max(gp['body_bnd'], 1e-9)

            # Antenna: attached to head and protrudes past head front/top
            protrudes_from_head = (
                float(gp['bbox_min'][0]) < head_xmin - 0.05 * ext_all[0]
                or zmax > head_zmax + 0.05 * ext_all[2]
            )
            if touches_only_head and protrudes_from_head and cz > head_cz:
                labeled.append((gp, f'antenna_{side}'))
            # Head-attached compact features (eyes / mandibles): attached only to head, do not reach ground
            elif touches_only_head and not reaches_ground and ext[1] < 0.25 * ext_all[1]:
                labeled.append((gp, 'head'))
            # Spread wing: wide lateral span, flat or high Z, does not reach ground, behind head
            elif (
                not reaches_ground
                and cx > head_cx
                and ext[1] > 0.28 * ext_all[1]
                and (ext[2] < 0.35 * ext[1] or zmin > bmin_all[2] + 0.35 * ext_all[2])
            ):
                labeled.append((gp, f'wing_{side}'))
            # Raptorial arm: attached to prothorax / anterior, raised off ground (zmin well above ground)
            elif (
                not reaches_ground
                and (gp['pro_bnd'] > 0.05 or cx < bmin_all[0] + 0.40 * ext_all[0])
                and abs(cy) > 0.08 * ext_all[1]
            ):
                arms.append(gp)
            else:
                legs.append(gp)

        # Assign arms (if any) and number walking legs front-to-back (starting at 2 if arms are forelegs, else 1)
        for gp in arms:
            labeled.append((gp, f'arm_{side}'))
        legs.sort(key=lambda g: float(g['centroid'][0]))
        leg_start = 2 if arms else 1
        for k_idx, gp in enumerate(legs, start=leg_start):
            labeled.append((gp, f'leg_{side}{k_idx}'))

        for gp, role in labeled:
            for cid in gp['cids']:
                stats[cid]['suggested_role'] = role
        return labeled

    classify_side(groups_L, 'L')
    classify_side(groups_R, 'R')

    # 5) Apply optional species_map JSON override
    overrides = _load_species_map(species_map)
    for cid, role in overrides.items():
        if cid in stats:
            stats[cid]['suggested_role'] = role
            stats[cid]['override_applied'] = True

    # Sort deterministically by cluster ID
    result: List[Dict[str, Any]] = []
    for cid in sorted(stats):
        s = stats[cid]
        result.append({
            'id': s['id'],
            'face_count': s['face_count'],
            'area': round(float(s['area']), 6),
            'area_pct': round(float(s['area_pct']), 3),
            'centroid': [round(float(x), 4) for x in s['centroid']],
            'bbox_min': [round(float(x), 4) for x in s['bbox_min']],
            'bbox_max': [round(float(x), 4) for x in s['bbox_max']],
            'side': s['side'],
            'mirror_pair': s['mirror_pair'],
            'suggested_role': s['suggested_role'],
            'override_applied': s['override_applied'],
        })
    return result


# ---------------------------------------------------------------------------
# CLI (--inspect)
# ---------------------------------------------------------------------------

def _format_inspect_table(
    clusters: List[Dict[str, Any]],
    t_info: Dict[str, Any],
    c_info: Dict[str, Any],
) -> str:
    lines: List[str] = []
    lines.append('=== P3-SAM Transfer & Clean Summary ===')
    lines.append(
        f"Alignment: diag={t_info['bbox_diag']:.4f}  scale={t_info['scale']:.6f}  "
        f"refined={t_info['similarity_refined']}"
    )
    lines.append(
        f"Residual : mean_surface={t_info['mean_surface_residual']:.6f} "
        f"({t_info['mean_surface_residual_frac']:.6f} * diag, limit {t_info['max_allowed_frac']})  "
        f"p95={t_info['p95_surface_residual']:.6f}  max={t_info['max_surface_residual']:.6f}  "
        f"mean_nn={t_info['mean_nn_residual']:.6f}"
    )
    lines.append(
        f"Cleaning : faces={c_info['n_faces']}  coverage={c_info['coverage_pct']:.1f}%  "
        f"parts={c_info['final_unique_parts']} (raw {t_info['raw_unique_parts']}/{t_info['source_unique_parts']})  "
        f"shells={c_info['n_shells']}  raw_small_islands={c_info['raw_islands_under_min']} -> "
        f"in_shell_small={c_info['final_in_shell_islands_under_min']}  "
        f"absorbed={c_info['islands_absorbed_pre']}+{c_info['islands_absorbed_post']}  "
        f"smooth_flips={c_info['smooth_flips']}"
    )
    if c_info['disconnected_shells']:
        ds_str = ', '.join(
            f"shell#{d['shell_id']}({d['face_count']}f->part {d['assigned_part']})"
            for d in c_info['disconnected_shells']
        )
        lines.append(f'Disconnected shells: {ds_str}')
    lines.append('')
    header = (
        f"{'ID':>4}  {'Faces':>6}  {'Area%':>6}  {'Side':>4}  {'Pair':>4}  "
        f"{'Centroid (x, y, z)':>24}  {'BBox X':>13}  {'BBox Y':>13}  {'BBox Z':>13}  {'Role'}"
    )
    lines.append(header)
    lines.append('-' * len(header))
    for cl in clusters:
        c = cl['centroid']
        b0, b1 = cl['bbox_min'], cl['bbox_max']
        pair_s = str(cl['mirror_pair']) if cl['mirror_pair'] is not None else '-'
        role_s = cl['suggested_role'] + (' *' if cl['override_applied'] else '')
        lines.append(
            f"{cl['id']:4d}  {cl['face_count']:6d}  {cl['area_pct']:5.2f}%  {cl['side']:>4}  {pair_s:>4}  "
            f"({c[0]:+.3f},{c[1]:+.3f},{c[2]:+.3f})  "
            f"[{b0[0]:+.2f},{b1[0]:+.2f}]  [{b0[1]:+.2f},{b1[1]:+.2f}]  [{b0[2]:+.2f},{b1[2]:+.2f}]  "
            f"{role_s}"
        )
    return '\n'.join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        description='Transfer & clean P3-SAM part labels onto a textured target mesh.'
    )
    ap.add_argument('--target', required=True, help='Target textured mesh (.glb or .npz)')
    ap.add_argument('--shape', required=True, help='P3-SAM input shape mesh (.glb)')
    ap.add_argument('--ids', required=True, help='P3-SAM per-face IDs (.npy)')
    ap.add_argument('--profile', default=None, help='Optional profile JSON (reads pre_rot_z if set)')
    ap.add_argument('--pre-rot-z', type=float, default=None, help='Optional Z rotation in degrees (overrides profile)')
    ap.add_argument('--no-blender-zup', action='store_true', help='Keep glTF Y-up instead of Blender Z-up')
    ap.add_argument('--species-map', default=None, help='Optional JSON file overriding cluster_id -> role')
    ap.add_argument('--inspect', action='store_true', help='Print per-cluster counts, centroids, bboxes and suggested roles')
    ap.add_argument('--json', dest='as_json', action='store_true', help='Output JSON instead of table when --inspect is set')
    ap.add_argument('--out-ids', default=None, help='Optional path to save cleaned per-face IDs (.npy)')
    ap.add_argument('--k', type=int, default=8, help='Number of nearest shape face centroids (default: 8)')
    ap.add_argument('--min-island-faces', type=int, default=25, help='Min island face count (default: 25)')
    ap.add_argument('--min-island-area-frac', type=float, default=0.004, help='Min island fraction of part area (default: 0.004)')
    ap.add_argument('--smooth-rounds', type=int, default=3, help='Dihedral-weighted smoothing rounds (default: 3)')
    ap.add_argument('--max-residual-frac', type=float, default=0.002, help='Max mean centroid-to-surface / diag (default: 0.002)')
    args = ap.parse_args(argv)

    pre_rot_z = args.pre_rot_z
    if pre_rot_z is None and args.profile:
        with open(args.profile, 'r', encoding='utf-8') as f:
            prof = json.load(f)
        pre_rot_z = float(prof.get('pre_rot_z') or 0.0)
    if pre_rot_z is None:
        pre_rot_z = 0.0

    Vt, Ft = load_target_mesh(
        args.target,
        blender_z_up=not args.no_blender_zup,
        pre_rot_z=pre_rot_z,
    )
    cfg = {
        'k': args.k,
        'max_residual_frac': args.max_residual_frac,
        'pre_rot_z': pre_rot_z if pre_rot_z else None,
        'min_island_faces': args.min_island_faces,
        'min_island_area_frac': args.min_island_area_frac,
        'smooth_rounds': args.smooth_rounds,
        'return_info': True,
    }
    cleaned_ids, info = transfer_and_clean_labels(Vt, Ft, args.ids, args.shape, cfg)

    if args.out_ids:
        np.save(args.out_ids, cleaned_ids)

    if args.inspect or not args.out_ids:
        clusters = inspect_clusters(Vt, Ft, cleaned_ids, species_map=args.species_map)
        if args.as_json:
            print(json.dumps({
                'transfer': info['transfer'],
                'clean': info['clean'],
                'clusters': clusters,
            }, indent=2))
        else:
            print(_format_inspect_table(clusters, info['transfer'], info['clean']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
