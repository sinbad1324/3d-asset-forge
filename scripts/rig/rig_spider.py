# Blender: auto-rig an 8-legged spider GLB, IK walk cycle baked to FK (+ idle), export GLB + .blend.
# blender -b --factory-startup --python rig_spider.py -- in.glb out.glb
import bpy, sys, math
import numpy as np
from mathutils import Vector, Quaternion

argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in bpy.context.scene.objects:
    o.select_set(o.type == 'MESH')
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
obj.parent = None
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
    if o.type == 'EMPTY':
        bpy.data.objects.remove(o)
obj.name = 'Spider'

V = np.array([v.co[:] for v in obj.data.vertices])
zmin = V[:, 2].min()
xy = V[:, :2]

# ---------- 1. leg tips: far vertices clustered by angle into 8 legs
bc = (V.min(0) + V.max(0)) / 2
r0 = np.linalg.norm(xy - bc[:2], axis=1)
far = r0 > np.percentile(r0, 85)
ang = np.arctan2(*(xy[far] - bc[:2]).T[::-1])
cent = np.linspace(-math.pi, math.pi, 8, endpoint=False) + math.pi / 8
for _ in range(50):
    d = np.abs((ang[:, None] - cent[None] + math.pi) % (2 * math.pi) - math.pi)
    lab = d.argmin(1)
    cent = np.array([math.atan2(np.sin(ang[lab == k]).mean(), np.cos(ang[lab == k]).mean())
                     if (lab == k).any() else cent[k] for k in range(8)])
FV = V[far]
tips = np.array([FV[lab == k][np.linalg.norm(FV[lab == k][:, :2] - bc[:2], axis=1).argmax()] for k in range(8)])

# ---------- 2. body centre: least-squares intersection of the 8 leg axes (top view)
A, b = np.zeros((2, 2)), np.zeros(2)
for k in range(8):
    P = FV[lab == k][:, :2]
    m = P.mean(0); u = np.linalg.svd(P - m)[2][0]
    Nm = np.eye(2) - np.outer(u, u); A += Nm; b += Nm @ m
C2 = np.linalg.solve(A, b)

# ---------- 3. trace each leg from its tip along the tube axis; stop where it enters the body
R_NB = 0.05
def trace(tip):
    p = tip.copy(); path, counts = [p.copy()], []
    for _ in range(150):
        toC = np.array([C2[0] - p[0], C2[1] - p[1], 0.0])
        dist = np.linalg.norm(toC)
        if dist < 0.06:
            break
        dprev = path[-1] - path[-2] if len(path) > 1 else toC
        dprev = dprev / (np.linalg.norm(dprev) + 1e-9)
        dirv = 0.65 * dprev + 0.35 * toC / dist
        q = p + 0.025 * dirv / np.linalg.norm(dirv)
        nb = V[np.linalg.norm(V - q, axis=1) < R_NB]
        counts.append(len(nb))
        p = nb.mean(0) if len(nb) > 3 else q
        path.append(p.copy())
        # entering the body: the neighbourhood suddenly holds far more surface than a leg tube
        if len(counts) > 8 and len(nb) > 2.6 * np.median(counts[:max(8, len(counts) // 2)]):
            break
    return np.array(path[::-1])  # base -> tip

def resample(path, s_targets):
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1); s = np.concatenate([[0], np.cumsum(seg)])
    return np.array([[np.interp(t, s, path[:, i]) for i in range(3)] for t in s_targets]), s

HIP_R = 0.065 * np.ptp(V[:, 0])  # cephalothorax half-width (~0.13 on a 2-unit spider)
_core = np.linalg.norm(xy - C2, axis=1) < 0.08
C3 = np.array([C2[0], C2[1], np.median(V[_core, 2])])
legs = []
for k in range(8):
    path = trace(tips[k])
    _, s = resample(path, [0])
    L = s[-1]
    ik = int(path[: int(len(path) * 0.75), 2].argmax())          # knee = highest point on the inner 3/4
    sk = s[max(ik, 1)]
    # hip: on the straight femur line knee -> body centre, at the cephalothorax rim (the traced path
    # is unreliable inside the body, where neighbouring legs and the body surface pull it around)
    knee = path[max(ik, 1)]
    u = knee - C3; u2 = np.linalg.norm(u[:2])
    hip = C3 + u * (HIP_R / u2)
    tail, _ = resample(path, [sk, sk + 0.40 * (L - sk), sk + 0.75 * (L - sk), L])  # knee, tibia, metatarsus, tip
    J = np.vstack([hip, tail])
    legs.append((J, path))

# name legs 1..4 front to back per side (front = -Y, where glTF +Z lands)
named = []
for side, sign in (('L', 1), ('R', -1)):
    S_ = sorted([l for l in legs if np.sign(l[0][-1][0] - C2[0]) == sign], key=lambda l: l[0][-1][1])
    named += [(f'leg_{side}{i + 1}', J, path) for i, (J, path) in enumerate(S_)]
assert len(named) == 8 and sum(n[0][4] == 'L' for n in named) == 4, [n[0] for n in named]

hips = np.array([J[0] for _, J, _ in named])
C = np.array([C2[0], hips[:, 1].mean(), hips[:, 2].mean()])        # cephalothorax centre between the hips
def _segd(P, a, b_):
    ab = b_ - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)
leg_min = np.min([[_segd(V, J[i], J[i + 1]) for i in range(4)] for _, J, _ in named], axis=(0, 1))
behind = V[(V[:, 1] > hips[:, 1].max()) & (leg_min > 0.07)]
abd_c = behind.mean(0); abd_end = np.array([C[0], behind[:, 1].max(), abd_c[2]])
abd_base = np.array([C[0], hips[:, 1].max(), C[2] + 0.02])
front = V[(V[:, 1] < hips[:, 1].min()) & (np.abs(V[:, 0] - C[0]) < 0.25)]
front_pt = np.array([C[0], front[:, 1].min() if len(front) else C[1] - 0.2, C[2]])

# ---------- 4. armature
arm_data = bpy.data.armatures.new('SpiderRig'); arm = bpy.data.objects.new('SpiderRig', arm_data)
bpy.context.scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
eb = arm_data.edit_bones
def bone(name, h, t, parent=None, connect=False, deform=True):
    b_ = eb.new(name); b_.head = Vector(h); b_.tail = Vector(t); b_.roll = 0; b_.use_deform = deform
    if parent:
        b_.parent = eb[parent]; b_.use_connect = connect
    return b_
bone('root', (C[0], C[1], zmin), (C[0], C[1] - 0.25, zmin))
bone('body', C, front_pt, 'root')
bone('abdomen', abd_base, abd_end, 'body')
for name, J, _ in named:
    prev = 'body'
    for i in range(4):
        bone(f'{name}_{i + 1}', J[i], J[i + 1], prev, connect=i > 0); prev = f'{name}_{i + 1}'
bpy.ops.object.mode_set(mode='OBJECT')

# ---------- 5. skin weights: pick the limb first, then blend along that limb only
def seg_proj(P, a, b_):
    ab = b_ - a; t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1), t
LEG_R = 0.045
limb_d = []
for name, J, _ in named:
    limb_d.append(np.min([seg_proj(V, J[i], J[i + 1])[0] for i in range(4)], axis=0) / LEG_R)
body_d = seg_proj(V, C + (front_pt - C) * -0.3, front_pt)[0] / 0.16
abd_d = np.linalg.norm((V - abd_c) / (np.ptp(behind, 0) / 2 + 1e-6), axis=1)          # ellipsoid, ~1 on surface
LD = np.stack(limb_d, 1)
is_leg = (LD.min(1) < 1.5) | ((LD.min(1) < 3.2) & (abd_d > 1.0) & (body_d > 1.0))  # curved femurs sit far from the straight bone
limb = np.where(is_leg, LD.argmin(1), np.where(body_d < abd_d, 8, 9))  # leg tubes win over body masses

groups = {}
def vg(n):
    if n not in groups:
        groups[n] = obj.vertex_groups.new(name=n)
    return groups[n]
BLEND = 0.03
for li, (name, J, _) in enumerate(named):
    idx = np.where(limb == li)[0]
    P = V[idx]
    seglen = np.linalg.norm(np.diff(J, axis=0), axis=1); starts = np.concatenate([[0], np.cumsum(seglen)])
    # arclength coordinate of each vertex along this leg
    best = np.full(len(P), np.inf); sc = np.zeros(len(P))
    for i in range(4):
        dd, t = seg_proj(P, J[i], J[i + 1])
        m = dd < best; best[m] = dd[m]; sc[m] = starts[i] + t[m] * seglen[i]
    for vi, s_ in zip(idx, sc):
        ws = {}
        if s_ < BLEND:  # hip: blend into the body
            a_ = 0.5 + 0.5 * s_ / BLEND; ws['body'] = 1 - a_; ws[f'{name}_1'] = a_
        else:
            i = min(int(np.searchsorted(starts, s_, 'right') - 1), 3)
            ws[f'{name}_{i + 1}'] = 1.0
            for j, edge in ((i - 1, starts[i]), (i + 1, starts[i + 1])):
                if 0 <= j < 4 and abs(s_ - edge) < BLEND:
                    a_ = 0.5 * (1 - abs(s_ - edge) / BLEND)
                    ws[f'{name}_{j + 1}'] = a_; ws[f'{name}_{i + 1}'] -= a_
        for n, w_ in ws.items():
            vg(n).add([int(vi)], float(w_), 'REPLACE')
vg('body').add([int(i) for i in np.where(limb == 8)[0]], 1.0, 'REPLACE')
# abdomen: soft join with the body at its base
for vi in np.where(limb == 9)[0]:
    t = np.clip((V[vi, 1] - abd_base[1]) / 0.08, 0, 1)
    vg('abdomen').add([int(vi)], float(0.5 + 0.5 * t), 'REPLACE')
    if t < 1:
        vg('body').add([int(vi)], float(0.5 - 0.5 * t), 'REPLACE')
assert all(len(v.groups) for v in obj.data.vertices), 'unweighted vertex'
obj.parent = arm
obj.modifiers.new('Armature', 'ARMATURE').object = arm

# ---------- 6. animation: analytic 2-link leg IK (hip pitch + yaw, knee bend) keyed directly as FK
pb = arm.pose.bones
for b_ in pb:
    b_.rotation_mode = 'QUATERNION'

def local_rot(bn, axis, rad):
    """rotation about an armature-space axis, expressed in the bone's rest frame"""
    M = arm_data.bones[bn].matrix_local.to_3x3()
    return (M.inverted() @ Quaternion(Vector(axis).normalized(), rad).to_matrix() @ M).to_quaternion()

LEGINFO = {}
for name, J, _ in named:
    H, K, T = J[0], J[1], J[4]
    d = (T - H)[:2]; d = d / np.linalg.norm(d)
    def plane(P):  # (horizontal reach along the leg, height) relative to the hip
        return np.array([(P - H)[:2] @ d, P[2] - H[2]])
    k2, t2 = plane(K), plane(T)
    a, bl = np.linalg.norm(k2), np.linalg.norm(t2 - k2)
    perp = Vector((d[0], d[1], 0)).cross(Vector((0, 0, 1)))   # + rotation about it lifts the leg
    LEGINFO[name] = dict(H=H, T=T, d=d, a=a, b=bl, psi0=math.atan2(k2[1], k2[0]),
                         beta0=math.atan2(*(t2 - k2)[::-1]), perp=perp)

def pose_leg(name, foot_world):
    L_ = LEGINFO[name]; H = L_['H']
    v = foot_world - H
    yaw = math.atan2(v[1], v[0]) - math.atan2(L_['d'][1], L_['d'][0])
    rho, h = math.hypot(v[0], v[1]), v[2]
    dist = min(math.hypot(rho, h), L_['a'] + L_['b'] - 1e-4)
    phi = math.atan2(h, rho)
    ca = (L_['a'] ** 2 + dist ** 2 - L_['b'] ** 2) / (2 * L_['a'] * dist)
    psi = phi + math.acos(max(-1, min(1, ca)))                          # knee-up solution
    kx, kz = L_['a'] * math.cos(psi), L_['a'] * math.sin(psi)
    beta = math.atan2(h - kz, rho - kx)
    dpsi, dbeta = psi - L_['psi0'], beta - L_['beta0']
    pb[f'{name}_1'].rotation_quaternion = local_rot(f'{name}_1', (0, 0, 1), yaw) @ local_rot(f'{name}_1', L_['perp'], dpsi)
    pb[f'{name}_2'].rotation_quaternion = local_rot(f'{name}_2', L_['perp'], dbeta - dpsi)

group_a = {'leg_L1', 'leg_R2', 'leg_L3', 'leg_R4'}
STRIDE, LIFT, DUTY = 0.14, 0.06, 0.6   # stance > half the cycle: at least 4 feet always on the ground

def foot_offset(p):
    if p < DUTY:   # stance: foot glides back under the body (= body moves forward)
        u = p / DUTY; return STRIDE / 2 - STRIDE * u, 0.0
    u = (p - DUTY) / (1 - DUTY)   # swing: lift and bring forward
    return -STRIDE / 2 + STRIDE * (0.5 - 0.5 * math.cos(math.pi * u)), LIFT * math.sin(math.pi * u)

def walk(ph):
    bob = 0.006 * math.cos(4 * math.pi * ph)
    for name, J, _ in named:
        y, z = foot_offset((ph + (0.0 if name in group_a else 0.5)) % 1)
        T = LEGINFO[name]['T']
        pose_leg(name, np.array([T[0], T[1] - y, T[2] + z - bob]))   # front is -Y; feet stay put while body bobs
    pb['body'].location = tuple(arm_data.bones['body'].matrix_local.to_3x3().inverted() @ Vector((0, 0, bob)))
    pb['abdomen'].rotation_quaternion = local_rot('abdomen', (0, 0, 1), math.radians(4) * math.sin(2 * math.pi * ph)) \
        @ local_rot('abdomen', (1, 0, 0), math.radians(2) * math.cos(4 * math.pi * ph))

def idle(ph):
    s_ = math.sin(2 * math.pi * ph)
    pb['abdomen'].rotation_quaternion = local_rot('abdomen', (1, 0, 0), math.radians(3) * s_)
    pb['body'].location = tuple(arm_data.bones['body'].matrix_local.to_3x3().inverted() @ Vector((0, 0, 0.004 * s_)))
    for name, J, _ in named:
        T = LEGINFO[name]['T']; z = 0.0
        if name[5] == '1':  # front legs feel the air, out of phase
            z = 0.03 + 0.03 * math.sin(2 * math.pi * ph + (0 if name[4] == 'L' else math.pi))
        pose_leg(name, np.array([T[0], T[1], T[2] + z - 0.004 * s_]))

def _ease(x):
    return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, x)))

JUMP_H, CROUCH = 0.32, 0.07
def jump_height(p):
    """body height offset: crouch, launch, parabolic flight, landing absorb"""
    if p < 0.25: return -CROUCH * _ease(p / 0.25)                              # crouch
    if p < 0.35: return -CROUCH * (1 - _ease((p - 0.25) / 0.10))               # push off (back to 0)
    if p < 0.80:
        u = (p - 0.35) / 0.45; return JUMP_H * 4 * u * (1 - u)                 # flight
    if p < 0.90: return -0.05 * _ease((p - 0.80) / 0.10)                       # landing absorbs
    return -0.05 * (1 - _ease((p - 0.90) / 0.10))                              # recover

def jump(ph):
    h = jump_height(ph)
    airborne = 0.35 < ph < 0.80
    ext = _ease((ph - 0.25) / 0.10) * (1 - _ease((ph - 0.78) / 0.04))          # 0..1 legs extended while pushing/flying
    for name, J, _ in named:
        T = LEGINFO[name]['T']
        fz = (0.8 * h if airborne else 0.0)                                    # feet trail the body in the air
        tuck = 0.10 * math.sin(math.pi * max(0.0, min(1.0, (ph - 0.35) / 0.45))) if airborne else 0.0
        d = LEGINFO[name]['d']
        pose_leg(name, np.array([T[0] - d[0] * tuck, T[1] - d[1] * tuck, T[2] + fz - h]))   # legs pull in toward the body
    pb['body'].location = tuple(arm_data.bones['body'].matrix_local.to_3x3().inverted() @ Vector((0, 0, h)))
    pb['abdomen'].rotation_quaternion = local_rot('abdomen', (1, 0, 0), math.radians(-14 * _ease(ph / 0.25) + 26 * ext * (1 if ph < 0.8 else 0.0)))

scene = bpy.context.scene
def make_action(act_name, frames, pose_fn):
    arm.animation_data_create()
    act = bpy.data.actions.new(act_name); arm.animation_data.action = act
    for f in range(frames + 1):
        for b_ in pb:
            b_.rotation_quaternion = (1, 0, 0, 0); b_.location = (0, 0, 0)
        pose_fn(f / frames)
        for b_ in pb:
            if b_.bone.use_deform:
                b_.keyframe_insert('rotation_quaternion', frame=f + 1); b_.keyframe_insert('location', frame=f + 1)
    trk = arm.animation_data.nla_tracks.new(); trk.name = act_name
    trk.strips.new(act_name, 1, act); arm.animation_data.action = None

# sanity: the solver must reproduce the rest pose exactly
for name in LEGINFO:
    pose_leg(name, LEGINFO[name]['T'])
    q = pb[f'{name}_1'].rotation_quaternion
    assert abs(q.w) > 0.9999, (name, q)
make_action('walk', 32, walk)
make_action('idle', 60, idle)
make_action('jump', 40, jump)
scene.frame_start, scene.frame_end = 1, 33

print('LEGS', [(n, np.round(J, 2).tolist()) for n, J, _ in named])
print('CENTER', np.round(C, 3), 'limbs', np.bincount(limb, minlength=10).tolist())
for o in bpy.context.scene.objects:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_animations=True, export_nla_strips=True,
                          export_skins=True, export_def_bones=True)
bpy.ops.wm.save_as_mainfile(filepath=dst.rsplit('.', 1)[0] + '.blend')
print('EXPORTED', dst)
