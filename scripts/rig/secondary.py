"""Bones that FOLLOW the others: skirt panels pushed out by the thighs, and half bones (pauldron, pouch) that take part of a rotation.
Shared by rig_humanoid.py (baked in every frame) and stretch_test.py (test poses), so the test measures what the rig really does.
D = {bone: world matrix of the pose @ inverse of its rest matrix}. No cloth simulation: only bones, so it exports to glTF and Roblox."""
import numpy as np
from mathutils import Matrix, Quaternion, Vector
SKIRT = ['SkirtFront', 'RightSkirtFront', 'RightSkirtSide', 'RightSkirtBack', 'SkirtBack', 'LeftSkirtBack', 'LeftSkirtSide', 'LeftSkirtFront']   # every 45 degrees, from the front
N = len(SKIRT); STEP = 6; LINES = STEP*N; ANGLES = np.radians(np.arange(-50, 101, 2.5)); ALONG = np.linspace(.3, 1, 12); GRAVITY = .85

def azimuth(x, y, center): return np.degrees(np.arctan2(-(np.asarray(x)-center[0]), -(np.asarray(y)-center[1]))) % 360     # 0 = front (-Y), 90 = right side (x<0)
def fit(verts, rule, joints):
    """Reads the ring (at rule['top']) and the hem of the skirt on the mesh. Returns plain lists: stored in the GLB as extras."""
    v = np.asarray(verts, float); c = rule['center']; az = azimuth(v[:, 0], v[:, 1], c); rad = np.hypot(v[:, 0]-c[0], v[:, 1]-c[1]); rings = []
    for z in (rule['top'], rule['hem']+.02):
        r = np.full(LINES, np.nan)
        for i in range(LINES):
            k = (abs(v[:, 2]-z) < .025) & (abs((az-i*360/LINES+180) % 360-180) < 12)
            if k.any(): r[i] = rad[k].max()
        ok = np.where(~np.isnan(r))[0]; assert len(ok) >= LINES/2, f'skirt: no cloth found around z={z}'
        rings.append(np.interp(np.arange(LINES), np.concatenate((ok-LINES, ok, ok+LINES)), np.tile(r[ok], 3)))
    a = np.radians(np.arange(LINES)*360/LINES); out = np.stack((-np.sin(a), -np.cos(a), 0*a), 1); base = np.array([c[0], c[1], 0])
    top, hem = (base+out*r[:, None]+[0, 0, z] for r, z in zip(rings, (rule['top'], rule['hem'])))
    legs = [[s+a_, s+a_, s+b, *rule[k]] for s in ('Left', 'Right') for a_, b, k in (('Leg', 'Shin', 'thigh'), ('Shin', 'Foot', 'shin'))]
    return {'top': top.tolist(), 'hem': hem.tolist(), 'out': out.tolist(), 'part': rule['part'], 'reach': rule.get('reach', 9), 'max': rule.get('max', 100), 'legs_part': rule.get('legs_part'), 'gravity': rule.get('gravity', GRAVITY), 'margin': rule.get('margin', .012),
            'legs': [[b, list(joints[p]), list(joints[q]), r0, r1] for b, p, q, r0, r1 in legs]}
def weights(co, rule):
    """Hips above the ring, then the two nearest panels."""
    t = min(1, max(0, (rule['top']+.02-co[2])/.05)); t = t*t*(3-2*t); a = float(azimuth(co[0], co[1], rule['center']))/360*N; i = int(a) % N; f = a-int(a); f = f*f*(3-2*f)
    return {'Hips': 1-t, SKIRT[i]: t*(1-f), SKIRT[(i+1) % N]: t*f}
def _clear(p, q0, q1, r0, r1):      # distance from points to a cone-shaped capsule
    d = q1-q0; t = np.clip(((p-q0) @ d)/(d @ d), 0, 1); return np.linalg.norm(p-(q0+t[..., None]*d), axis=-1)-(r0+t*(r1-r0))
def angles(s, D):
    """Swing of each of the 8 panels (radians, + = outward): it hangs with gravity, and lifts only as much as needed to clear both legs."""
    top, hem, out = (np.array(s[k]) for k in ('top', 'hem', 'out')); inv = D['Hips'].inverted(); down = hem-top; L = np.linalg.norm(down, axis=1); d = down/L[:, None]
    e = out-(out*d).sum(1)[:, None]*d; e /= np.linalg.norm(e, axis=1)[:, None]           # swing direction, square to the panel
    P = top[:, None, None]+(np.cos(ANGLES)[None, :, None, None]*d[:, None, None]+np.sin(ANGLES)[None, :, None, None]*e[:, None, None])*(ALONG[None, None, :, None]*L[:, None, None, None])
    ok = np.ones(P.shape[:2], bool)
    for b, q0, q1, r0, r1 in s['legs']:
        m = inv @ D[b]; now = _clear(P, np.array(m @ Vector(q0)), np.array(m @ Vector(q1)), r0, r1); rest = _clear(top[:, None]+d[:, None]*(ALONG[None, :, None]*L[:, None, None]), np.array(q0), np.array(q1), r0, r1)
        ok &= (now >= np.minimum(rest, s['margin'])[:, None]-1e-6).all(2)
    g = inv.to_quaternion() @ Vector((0, 0, -1)); q = Vector((0, 0, -1)).rotation_difference(g).to_matrix(); hang = (np.array(q) @ d.T).T      # the rest shape, turned to hang straight down
    th0 = np.clip(np.arctan2((hang*e).sum(1), (hang*d).sum(1)), ANGLES[0], np.radians(60))*s.get('gravity', GRAVITY)
    ok &= ANGLES[None] >= th0[:, None]-1e-6; need = np.where(ok.any(1), ANGLES[ok.argmax(1)], ANGLES[-1])
    # cloth between two panels moves by the mix of both: raise the two panels just enough for every line (Kaczmarz steps), not to the worst line
    i = np.arange(LINES)//STEP; f = (np.arange(LINES) % STEP)/STEP; f = f*f*(3-2*f); j = (i+1) % N; th = need[::STEP].copy()
    for _ in range(60):
        for l in range(LINES):
            miss = need[l]-(1-f[l])*th[i[l]]-f[l]*th[j[l]]
            if miss > 1e-3: k = miss/((1-f[l])**2+f[l]**2); th[i[l]] += (1-f[l])*k; th[j[l]] += f[l]*k
    return np.minimum(th, np.radians(s.get('max', 100)))      # max: heavy cloth sags between the thighs instead of standing out like a board
def smooth(T, loop):
    """Over time: hold the maximum of 3 frames, then a soft blur, so that panels never snap."""
    k = np.exp(-.5*(np.arange(-4, 5)/1.6)**2); k /= k.sum(); mode = 'wrap' if loop else 'edge'
    if loop: T = T[:-1]          # the last frame of a loop repeats the first
    Q = np.pad(T, ((1, 1), (0, 0)), mode); Q = np.maximum(np.maximum(Q[:-2], Q[1:-1]), Q[2:]); Q = np.pad(Q, ((4, 4), (0, 0)), mode); R = sum(w*Q[i:i+len(T)] for i, w in enumerate(k))
    return np.concatenate((R, R[:1])) if loop else R
def add(D, heads, skirt=None, th=None, half=None):
    """Completes D with the skirt panels, then the half bones. heads = rest head of each bone."""
    if skirt:
        th = angles(skirt, D) if th is None else th
        for i, n in enumerate(SKIRT):
            h = Vector(skirt['top'][STEP*i]); axis = (Vector(skirt['hem'][STEP*i])-h).cross(Vector(skirt['out'][STEP*i])); D[n] = D['Hips'] @ Matrix.Translation(h) @ Quaternion(axis, th[i]).to_matrix().to_4x4() @ Matrix.Translation(-h)
    for n, (a, c, k, *lim) in (half or {}).items():      # lim = [tip joint, max degrees, slide]: ignore the twist around the limb, stop at the limit, slide up and inwards as the limb goes above it
        h = Vector(heads[c]); qa = D[a].to_quaternion(); q = qa.inverted() @ D[c].to_quaternion()
        if lim: d = Vector(heads[lim[0]])-h; q = d.rotation_difference(q @ d)
        if q.w < 0: q.negate()
        ang = q.angle*k; over = max(0, ang-np.radians(lim[1])) if lim else 0; ang -= over; s = lim[2]*np.sin(min(q.angle, np.pi/2))**2 if len(lim) > 2 else 0; up = Vector((-s*.35 if h.x > 0 else s*.35, 0, s))
        D[n] = Matrix.Translation(D[a] @ (h+up)) @ (qa @ (Quaternion(q.axis, ang) if q.angle > 1e-6 else Quaternion())).to_matrix().to_4x4() @ Matrix.Translation(-h)
    return D
