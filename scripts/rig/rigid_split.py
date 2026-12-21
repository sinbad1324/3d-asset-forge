"""Split a fused AI mesh into separate rigid pieces, one per bone (Blender bmesh). Clean planar cuts at joints, small
overlap so a bent joint shows no gap, flat caps on the cut rings. Wings: 'cut' = the plate is cut off at its root (dragonfly),
'copy' = a two-sided copy of the folded wing shell lifts off a recoloured abdomen (mantis).
Frame: raw mesh rotated so the head is -X, up +Z (profile coordinates)."""
import bmesh
import numpy as np
from mathutils import Vector, Matrix, kdtree


def _major(a):
    x0, x1, x2 = a[:, 0], a[:, 1], a[:, 2]
    return np.where((x0 == x1) | (x0 == x2), x0, np.where(x1 == x2, x1, x0))


def build_rigid(obj, V, F, prof, aux, d_s=0.04, d_x=0.05, r_j=0.16, eps=0.006, cap_max=9.0):
    nL, limbs, LS, ST, L_ = aux['nL'], aux['limbs'], aux['LS'], aux['ST'], aux['L_']
    reg, regw = aux['reg'], aux['regw']
    bb = [b for b, _ in prof['body']]; up = [u for _, u in prof['body']]
    regs = prof.get('regions', [])
    # vertex group: limb i / body nL / cut-wing nL+1+r ; limb segment by arclength
    vg = L_.copy()
    for ri, r in enumerate(regs):
        if r.get('mode', 'copy') == 'cut': vg[(reg == ri) & (regw > 0.5)] = nL + 1 + ri
    vseg = np.zeros(len(V), int)
    for i in range(nL):
        m = L_ == i
        vseg[m] = np.clip(np.searchsorted(ST[i], LS[m, i], 'right') - 1, 0, len(limbs[i]['bones']) - 1)
    fgrp, fseg = _major(vg[F]), _major(vseg[F])
    pid = aux.get('p3sam_face_ids')
    if pid is not None:
        pid = np.asarray(pid); assert len(pid) == len(F)
        for p in np.unique(pid):             # a P3-SAM part is one object: it takes the majority limb/body group
            m = (pid == p) & (fgrp <= nL)
            if m.any():
                bc = np.bincount(fgrp[m])
                if bc.max() >= 0.85 * m.sum(): fgrp[m] = bc.argmax()   # mixed part (e.g. legs fused into the body): keep the geometric labels
        cen = V[F].mean(1)
        for i, l in enumerate(limbs):         # limb segment = nearest segment of the joint polyline
            m = fgrp == i
            if not m.any(): continue
            J = np.array(l['joints'], float); d = []
            for k in range(len(J) - 1):
                a, b = J[k], J[k + 1]; t = np.clip(((cen[m] - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
                d.append(np.linalg.norm(cen[m] - (a + t[:, None] * (b - a)), axis=1))
            fseg[m] = np.argmin(d, 0)

    bm = bmesh.new(); bm.from_mesh(obj.data); bm.faces.ensure_lookup_table()
    assert len(bm.faces) == len(F)
    G = bm.faces.layers.int.new('grp'); SG = bm.faces.layers.int.new('seg'); P = bm.faces.layers.int.new('pid')
    for f in bm.faces:
        f[G] = int(fgrp[f.index]); f[SG] = int(fseg[f.index]); f[P] = int(pid[f.index]) if pid is not None else -1

    def bisect(faces, co, no):
        faces = [f for f in faces if f.is_valid]
        if not faces: return
        edges = list({e for f in faces for e in f.edges}); verts = list({v for f in faces for v in f.verts})
        bmesh.ops.bisect_plane(bm, geom=faces + edges + verts, plane_co=co, plane_no=no, dist=1e-7)

    # 1) limb joints: cut with the plane bisecting the two segments, only near the joint
    planes = {}
    for i, l in enumerate(limbs):
        J = [Vector(p) for p in l['joints']]
        for k in range(1, len(l['bones'])):
            no = (J[k] - J[k - 1]).normalized() + (J[k + 1] - J[k]).normalized()
            if no.length < 0.5: continue          # folded back on itself: keep the arclength split
            no.normalize(); planes[(i, k)] = (J[k], no)
            near = lambda f: f[G] == i and f[SG] in (k - 1, k) and (f.calc_center_median() - J[k]).length < r_j
            bisect([f for f in bm.faces if near(f)], J[k], no)
            for f in bm.faces:
                if near(f): f[SG] = k if (f.calc_center_median() - J[k]).dot(no) > 0 else k - 1
    # 2) body: planar cuts across the body axis
    for k in range(len(bb) - 1):
        bisect([f for f in bm.faces if f[G] == nL], Vector((up[k], 0, 0)), Vector((1, 0, 0)))
    for f in bm.faces:
        if f[G] == nL: f[SG] = int(sum(f.calc_center_median().x > u for u in up[:-1]))
    # 3) wings
    copies = []
    for ri, r in enumerate(regs):
        side = r['side']
        if r.get('mode', 'copy') == 'cut' and pid is not None and r.get('p3_parts'):   # the whole wing as P3-SAM sees it, root included
            for f in bm.faces:
                if f[P] in r['p3_parts']: f[G] = nL + 1 + ri
            continue
        if r.get('mode', 'copy') == 'cut':      # clean root cut at |y| = root
            yr = r['root'] + r.get('ramp', 0.08) / 2
            cand = [f for f in bm.faces if f[G] in (nL, nL + 1 + ri) and side * f.calc_center_median().y > yr - 0.08]
            bisect(cand, Vector((0, side * yr, 0)), Vector((0, 1, 0)))
            x0, x1, _, _, z0, _ = r['box']
            for f in bm.faces:
                c = f.calc_center_median()
                if f[G] in (nL, nL + 1 + ri) and side * c.y > 0:
                    f[G] = nL + 1 + ri if (side * c.y > yr and x0 < c.x < x1 and c.z > z0) else nL
                    if f[G] == nL: f[SG] = int(sum(c.x > u for u in up[:-1]))
        else:                                    # folded wing shell: copy the dome above the margin plane
            a, b, c0, x0 = r['a'], r['b'], r.get('c', 0.02), r['x0']
            body = lambda: [f for f in bm.faces if f[G] == nL]
            bisect(body(), Vector((0, 0, 0)), Vector((0, 1, 0)))
            bisect(body(), Vector((x0, 0, 0)), Vector((1, 0, 0)))
            bisect(body(), Vector((0, 0, a + c0)), Vector((-b, 0, 1)).normalized())
            sel = []
            for f in body():
                c = f.calc_center_median()
                if c.z > a + c0 + b * c.x and side * c.y > 0 and c.x > x0: sel.append(f)
            if pid is not None:            # the wing is whatever P3-SAM called a wing (>20% of the part is inside the plane test)
                bd = body(); tot, hit = {}, {}
                for f in bd: tot[f[P]] = tot.get(f[P], 0) + 1
                for f in sel: hit[f[P]] = hit.get(f[P], 0) + 1
                wp = {p for p in hit if hit[p] > 0.2 * tot[p]}   # a part holds both wings (one side each), so ~25%
                sel = [f for f in bd if f[P] in wp and side * f.calc_center_median().y > 0]
            copies.append((r['bone'], sel))
    bm.faces.ensure_lookup_table()

    bm.verts.index_update(); bm.faces.index_update(); bm.normal_update()
    uv = bm.loops.layers.uv.active
    # abdomen under a copied wing: take the texture of the nearest abdomen flank vertex (banding along x) instead of a flat colour
    ruv = {}; recol = {f.index for _, sel in copies for f in sel}
    if copies and uv and recol:
        rf = [f for f in bm.faces if f.index in recol]; rvs = {v.index: v for f in rf for v in f.verts}
        cand = [v for f in bm.faces if f[G] == nL and f.index not in recol for v in f.verts if v.index not in rvs and v.link_loops]
        cand = list({v.index: v for v in cand}.values())
        if cand:
            kd = kdtree.KDTree(len(cand))
            for i, v in enumerate(cand): kd.insert(v.co, i)
            kd.balance()
            for vi, v in rvs.items(): ruv[vi] = cand[kd.find(v.co)[1]].link_loops[0][uv].uv.copy()

    # 4) gather faces per piece (+ overlaps)
    pieces = {}
    def add(b, f, mode=0): pieces.setdefault(b, []).append((f, mode))
    for f in bm.faces:
        g, k = f[G], f[SG]; c = f.calc_center_median()
        if g == nL:
            add(bb[k], f)
            if k >= 1 and c.x < up[k - 1] + d_x: add(bb[k - 1], f)
        elif g < nL:
            B = limbs[g]['bones']; add(B[k], f)
            if k >= 1 and (g, k) in planes:
                co, no = planes[(g, k)]
                if (c - co).dot(no) < d_s and (c - co).length < r_j: add(B[k - 1], f)
        else:
            add(regs[g - nL - 1]['bone'], f)
    for bn, sel in copies:
        for f in sel: add(bn, f, 1); add(bn, f, 2)   # 1 = outer layer, 2 = inner (reversed) layer

    # 5) build the separated mesh
    dst = bmesh.new(); uvd = dst.loops.layers.uv.new(uv.name if uv else 'UVMap')
    wing_bones = {r['bone'] for r in regs}
    part_range = {}; ncap = 0
    bone_lk = {bn: (i, k) for i, l in enumerate(limbs) for k, bn in enumerate(l['bones'])}
    for b, fl in pieces.items():
        start = len(dst.verts); maps = ({}, {}, {}); vuv = {}; pf = []
        seen = set()
        for f, mode in fl:
            if (f.index, mode) in seen: continue
            seen.add((f.index, mode)); mp = maps[mode]; vs = []
            for l in f.loops:
                v = l.vert
                if v.index not in mp:
                    off = {0: 0.0, 1: eps, 2: 0.4 * eps}[mode]
                    mp[v.index] = dst.verts.new(v.co + v.normal * off)
                vs.append(mp[v.index])
            loops = list(f.loops)
            if mode == 2: vs.reverse(); loops.reverse()
            try: nf = dst.faces.new(vs)
            except ValueError: continue
            nf.material_index = f.material_index; pf.append(nf)
            for ln, lo in zip(nf.loops, loops):
                if uv:
                    ln[uvd].uv = ruv[lo.vert.index] if (mode == 0 and f.index in recol and lo.vert.index in ruv) else lo[uv].uv
                    if mode == 0: vuv[ln.vert] = lo[uv].uv.copy()
        if b in wing_bones:
            part_range[b] = (start, len(dst.verts)); continue   # wings are thin plates: capping their planar edges paints flat patches on them
        bnd = [e for e in {e for f in pf for e in f.edges} if len(e.link_faces) == 1]
        par = {}
        def root(a):
            while par.get(a, a) is not a: a = par[a]
            return a
        for e in bnd:
            a, c = root(e.verts[0]), root(e.verts[1])
            if a is not c: par[a] = c
        groups = {}
        for e in bnd: groups.setdefault(root(e.verts[0]), []).append(e)
        for le in groups.values():
            P = np.array([v.co[:] for e in le for v in e.verts])
            if len(le) < 3 or (P.max(0) - P.min(0)).max() > cap_max: continue
            sv = np.linalg.svd(P - P.mean(0), compute_uv=False)
            if sv[2] > 1e-3 * max(sv[0], 1e-9) * np.sqrt(len(P)): continue   # only planar loops = our cuts; natural open edges stay as they are
            try: res = bmesh.ops.triangle_fill(dst, edges=le, use_beauty=True)
            except Exception: continue
            uv0 = vuv.get(le[0].verts[0])
            for g in res['geom']:
                if isinstance(g, bmesh.types.BMFace) and g.is_valid:
                    pf.append(g); ncap += 1
                    if uv0 is not None:
                        for l in g.loops: l[uvd].uv = uv0
        if b in bone_lk and pf:            # ball at the joint: a sphere inscribed in the limb, hides the gap when the joint bends
            i, k = bone_lk[b]
            if k >= 1:
                Jk = np.array(limbs[i]['joints'][k], float)
                pv = [v for v in dst.verts[start:] if v.is_valid]
                PV = np.array([v.co[:] for v in pv]) if pv else np.zeros((0, 3))
                near = PV[np.linalg.norm(PV - Jk, axis=1) < 0.05] if len(PV) else PV
                if len(near) >= 6:                  # ball sized on the real limb thickness at the joint, textured like the limb next to it
                    c3 = near.mean(0); r3 = 0.8 * float(np.median(np.linalg.norm(near - c3, axis=1)))
                    if 1e-3 < r3 < 0.06:
                        kd2 = kdtree.KDTree(len(pv))
                        for i2, v in enumerate(pv): kd2.insert(v.co, i2)
                        kd2.balance(); mi = pf[0].material_index
                        res = bmesh.ops.create_icosphere(dst, subdivisions=2, radius=r3, matrix=Matrix.Translation(c3), calc_uvs=False)
                        for g in {f for v in res['verts'] for f in v.link_faces}:
                            g.material_index = mi; pf.append(g); g.smooth = True
                            for l in g.loops:
                                u0 = vuv.get(pv[kd2.find(l.vert.co)[1]])
                                if u0 is not None: l[uvd].uv = u0
        part_range[b] = (start, len(dst.verts))
        bmesh.ops.recalc_face_normals(dst, faces=list({f for f in pf if f.is_valid}))
    return dst, part_range, ncap
