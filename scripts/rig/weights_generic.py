"""Generic skin weights for insects (numpy). Raw mesh frame: head -X, up +Z.
profile = {
 'body':   [[bone, upper_x], ...]   ordered head->tail, last upper_x may be 99; ramp half-width 'ramp'
 'limbs':  [{'name','bones':[b1..bn],'joints':[n+1 points],'parent','seed_r','seed_s','blend'}]
 'regions':[{'bone','side','a','b','x0','x1','ramp'}]  plate-like parts (folded wings): z > a + b*x, sign(y)==side
}"""
import numpy as np, heapq

def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def seg_dist(P, a, b):
    ab = b - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1), t

def polyline_coord(P, J):
    seglen = np.linalg.norm(np.diff(J, axis=0), axis=1); starts = np.r_[0, np.cumsum(seglen)]
    best = np.full(len(P), np.inf); s = np.zeros(len(P))
    for i in range(len(J) - 1):
        d, t = seg_dist(P, J[i], J[i + 1]); m = d < best
        best[m] = d[m]; s[m] = starts[i] + t[m] * seglen[i]
    return best, s, starts

def weld_vertices(V, h=2e-4):
    """UV-split vertices share a position: merge them (two half-cell-shifted grids + label propagation so a rounding
    boundary cannot keep two coincident vertices apart)."""
    g = []
    for off in (0.0, 0.5):
        key = np.floor(V / h + off).astype(np.int64)
        g.append(np.unique(key, axis=0, return_inverse=True)[1].ravel())
    label = np.arange(len(V))
    for _ in range(8):
        old = label.copy()
        for gi in g:
            gm = np.full(gi.max() + 1, len(V)); np.minimum.at(gm, gi, label); label = gm[gi]
        if (label == old).all(): break
    _, node = np.unique(label, return_inverse=True)
    return node.ravel()

def weld_graph(V, F, h=2e-4):
    """UV-split vertices share a position: merge them so the surface is one connected mesh."""
    node = weld_vertices(V, h=h)
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    E = np.unique(np.sort(node[E], axis=1), axis=0); E = E[E[:, 0] != E[:, 1]]
    P = np.zeros((node.max() + 1, 3)); P[node] = V
    adj = [[] for _ in range(len(P))]
    for a_, b_ in E:
        w = float(np.linalg.norm(P[a_] - P[b_])); adj[a_].append((b_, w)); adj[b_].append((a_, w))
    return node, adj

def transfer_and_clean_labels(V, F, ids_path, shape_path, cfg=None):
    """Lazy wrapper around p3sam_transfer.transfer_and_clean_labels (keeps numpy-only import when unused)."""
    from p3sam_transfer import transfer_and_clean_labels as _transfer
    return _transfer(V, F, ids_path, shape_path, cfg)

def compute_weights(V, F, prof, far_r=0.11, body_bias=0.025, cut=None):
    ramp = prof.get('ramp', 0.05); nV = len(V); x, y, z = V[:, 0], V[:, 1], V[:, 2]
    limbs = prof['limbs']; nL = len(limbs)
    names = [b for b, _ in prof['body']]
    for l in limbs: names += l['bones']
    for r in prof.get('regions', []):
        if r['bone'] not in names: names.append(r['bone'])
    idx = {n: i for i, n in enumerate(names)}
    LD = np.full((nV, nL), np.inf); LS = np.zeros((nV, nL)); ST = []
    for i, l in enumerate(limbs):
        J = np.array(l['joints']); LD[:, i], LS[:, i], st = polyline_coord(V, J); ST.append(st)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); vn = np.zeros_like(V)
    for k in range(3): np.add.at(vn, F[:, k], fn)
    vnz = np.abs(vn[:, 2]) / (np.linalg.norm(vn, axis=1) + 1e-12)          # |normal.z|: ~1 on a horizontal membrane, ~0 on a vertical wall
    # plate regions (folded wings): fixed labels, never geodesic
    reg = np.full(nV, -1); regw = np.zeros(nV)
    for ri, r in enumerate(prof.get('regions', [])):
        if 'box' in r:   # axis-aligned plate (wings): weight ramps from 0 at |y| = root to 1 at root + ramp
            x0, x1, y0, y1, z0, z1 = r['box']; ay = np.abs(y)
            m = (x > x0) & (x < x1) & (ay > y0) & (ay < y1) & (z > z0) & (z < z1) & (np.sign(y) == r['side'])
            w = smooth((ay - r['root']) / r.get('ramp', 0.08))
            if 'nz' in r: w = w * smooth((vnz - r['nz'][0]) / r['nz'][1])   # thorax flanks (vertical walls) are not wing
        else:            # folded wing above a sloping plane
            edge = r['a'] + r['b'] * x
            m = (z > edge) & (np.sign(y) == r['side']) & (x > r['x0']) & (x < r['x1'])
            w = smooth((z - edge) / r.get('ramp', 0.06)) * smooth((x - r['x0']) / 0.08)
            if 'tail' in r: w = w * (1 - smooth((x - r['tail'][0]) / r['tail'][1]))   # wing tip rests on the abdomen: it follows it
            if 'yramp' in r: w = w * smooth((np.abs(y) - r.get('ymin', 0.0)) / r['yramp'])   # no L/R discontinuity on the midline
        m &= w > 0.02          # a vertex only counts as plate if the plate weight is non-negligible (else limbs near it lose their weights)
        reg[m] = ri; regw[m] = w[m]
    # geodesic labels for limbs vs body. Pass 1 finds "contact bridges" (triangles joining two parts away from a real
    # junction, e.g. a knee touching the abdomen: they stretch into sheets), pass 2 relabels without them.
    nearest = LD.argmin(1)
    ym = np.full(nV, 9.0)
    for xu, yv in sorted(prof.get('body_ymax', []), reverse=True): ym[x < xu] = yv
    def geodesic(Fu):
        node, adj = weld_graph(V, Fu)
        nN = len(adj); dist = np.full(nN, np.inf); lab = np.full(nN, -1); heap = []
        def seed(n, l, d0=0.0):
            if d0 < dist[n]: dist[n] = d0; lab[n] = l; heapq.heappush(heap, (d0, n))
        for i, l in enumerate(limbs):
            ok = (LD[:, i] < l.get('seed_r', 0.045)) & (LS[:, i] > l.get('seed_s', 0.35) * ST[i][-1]) & (nearest == i) & (reg < 0)
            for v in np.where(ok)[0]: seed(node[v], i)
        # body seeds: far from every limb AND inside the body envelope (a curved scythe can be > far_r from my polyline)
        for v in np.where((LD.min(1) > far_r) & (reg < 0) & (np.abs(y) < ym))[0]: seed(node[v], nL, body_bias)
        while heap:
            d, n = heapq.heappop(heap)
            if d > dist[n]: continue
            for m, w in adj[n]:
                if d + w < dist[m]: dist[m] = d + w; lab[m] = lab[n]; heapq.heappush(heap, (d + w, m))
        L_ = lab[node]
        un = np.where(L_ < 0)[0]      # shells not connected to any seed (claws, thin tips): nearest limb if close, else body
        if len(un):
            near = LD[un].argmin(1); L_[un] = np.where(LD[un, near] < 0.12, near, nL)
        return L_, nN, len(un)
    L_, nN, nun = geodesic(F)
    keep = np.ones(len(F), bool)
    if (prof.get('cut_bridges', True) if cut is None else cut):
        fl = L_[F]; diff = (fl[:, 0] != fl[:, 1]) | (fl[:, 1] != fl[:, 2])
        for fi in np.where(diff & (regw[F].max(1) < 0.02))[0]:   # wing-plate vertices keep their soft ramps
            ok = True
            for lb in set(fl[fi].tolist()):
                if lb == nL: continue
                vs_ = F[fi][fl[fi] == lb]; l = limbs[lb]
                if LS[vs_, lb].max() <= l.get('cut_s', max(0.20, 0.30 * ST[lb][-1])): ok = False   # real junction near the root
            if ok: keep[fi] = False
        print('bridge triangles cut:', int((~keep).sum()))
        if (~keep).any(): L_, nN, nun = geodesic(F[keep])
    print('geodesic: welded nodes', nN, 'unreached verts', nun)
    strip = (L_ < nL) & (reg >= 0)      # a limb surface under a plate (knee under the folded wing) belongs to the limb
    reg[strip] = -1; regw[strip] = 0
    W = np.zeros((nV, len(names)))
    # body spine: x ramps between consecutive body bones
    bb = [b for b, _ in prof['body']]; up = [u for _, u in prof['body']]
    body_idx = np.where(L_ == nL)[0]
    cum = np.zeros((len(body_idx), len(bb)))
    for k in range(len(bb) - 1):                    # r_k = 0 before boundary k, 1 after
        r = smooth((x[body_idx] - (up[k] - ramp)) / (2 * ramp))
        cum[:, k] = r
    prev = np.ones(len(body_idx))
    for k, b in enumerate(bb):
        cur = cum[:, k] if k < len(bb) - 1 else np.zeros(len(body_idx))
        W[body_idx, idx[b]] += prev * (1 - cur); prev = prev * cur
    # plate regions: weight on the region bone, remainder stays on the body weights computed above
    ri_all = np.where(reg >= 0)[0]
    for v in ri_all:
        r = prof['regions'][reg[v]]; k = regw[v]
        row = np.zeros(len(names))
        xb = x[v]; pv = 1.0
        for kk, b in enumerate(bb):
            cur = smooth((xb - (up[kk] - ramp)) / (2 * ramp)) if kk < len(bb) - 1 else 0.0
            row[idx[b]] += pv * (1 - cur); pv *= cur
        W[v] = row * (1 - k); W[v, idx[r['bone']]] += k
    # limbs: weights along the bone chain by arclength
    for i, l in enumerate(limbs):
        vi = np.where((L_ == i) & (reg < 0))[0]
        st = ST[i]; B_ = l['bones']; blend = l.get('blend', 0.035)
        for v in vi:
            sv = LS[v, i]; k = min(max(int(np.searchsorted(st, sv, 'right') - 1), 0), len(B_) - 1)
            w = {B_[k]: 1.0}
            for j, edge in ((k - 1, st[k]), (k + 1, st[k + 1])):
                if 0 <= j < len(B_) and abs(sv - edge) < blend:
                    a = 0.5 * (1 - abs(sv - edge) / blend); w[B_[j]] = a; w[B_[k]] -= a
            root = l.get('root_blend', blend)
            if sv < root:
                a = 0.5 + 0.5 * sv / root; w = {n: v_ * a for n, v_ in w.items()}
                # fade into the parent bone (the body ramps of the parent region)
                pb = l['parent']; w[pb] = w.get(pb, 0) + (1 - a)
            for n, v_ in w.items(): W[v, idx[n]] += v_
    top = np.argsort(-W, axis=1)[:, 4:]; np.put_along_axis(W, top, 0, axis=1)
    sums = W.sum(1); assert (sums > 0).all(), f'{(sums == 0).sum()} unweighted vertices'
    W /= sums[:, None]
    aux = dict(LS=LS, ST=ST, L_=L_, reg=reg, regw=regw, nL=nL, limbs=limbs)
    p3 = prof.get('p3sam')
    if p3 and p3.get('labels_npy'):
        aux['p3sam_face_ids'] = np.load(p3['labels_npy'])
    elif p3 and p3.get('ids_path') and p3.get('shape_path'):
        p3_cfg = dict(p3.get('cfg') or {})
        if 'pre_rot_z' not in p3_cfg and prof.get('pre_rot_z') is not None:
            p3_cfg['pre_rot_z'] = prof['pre_rot_z']
        aux['p3sam_face_ids'] = transfer_and_clean_labels(V, F, p3['ids_path'], p3['shape_path'], p3_cfg)
    return names, W, L_, keep, aux

