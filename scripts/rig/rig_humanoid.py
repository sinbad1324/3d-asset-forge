# Rig an assembled humanoid from a JSON profile and retarget a raw Kimodo motion (SOMA 30 joints) onto it.
# Blender: -- model.glb profile.json motion_dir out.glb [loop]     "loop" = cut one clean cycle, in place
import bpy, sys, json, numpy as np
from mathutils import Vector, Quaternion, Matrix
a = sys.argv[sys.argv.index('--')+1:]; assert len(a) >= 4, 'usage: model.glb profile.json motion_dir out.glb [loop]'; src, prof, motion, out = a[:4]; loop = 'loop' in a[4:]; FPS = 30
NAMES = "Hips Spine1 Spine2 Chest Neck1 Neck2 Head Jaw LeftEye RightEye LeftShoulder LeftArm LeftForeArm LeftHand LeftHandThumbEnd LeftHandMiddleEnd RightShoulder RightArm RightForeArm RightHand RightHandThumbEnd RightHandMiddleEnd LeftLeg LeftShin LeftFoot LeftToeBase RightLeg RightShin RightFoot RightToeBase".split()
PAR = [-1,0,1,2,3,4,5,6,6,6,3,10,11,12,13,13,3,16,17,18,19,19,0,22,23,24,0,26,27,28]
# rest direction of each SOMA bone, already in Blender axes (Z up, facing -Y); trunk and head have the same rest pose as ours
SOMA_DIR = {'LeftArm': (1, 0, 0), 'LeftForeArm': (1, 0, 0), 'LeftHand': (1, 0, 0), 'LeftLeg': (0, .0186, -1), 'LeftShin': (0, .0826, -1), 'LeftFoot': (0, -.934, -.357), 'LeftToeBase': (0, -1, 0)}
SOMA_DIR |= {k.replace('Left', 'Right'): (-v[0], v[1], v[2]) for k, v in SOMA_DIR.items()}
P = json.load(open(prof, encoding='utf8')); J = {k: Vector(v) for k, v in P['joints'].items()}; flip = lambda n: n.replace('Right', 'Left')
J |= {flip(k): Vector((-v.x, v.y, v.z)) for k, v in J.items() if 'Right' in k}
bones = P['bones']+[[flip(n), p and flip(p), flip(t)] for n, p, t in P['bones'] if 'Right' in n]
half = {**P['half_bones'], **{flip(k): [flip(x) if isinstance(x, str) else x for x in v] for k, v in P['half_bones'].items()}}

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src); sc = bpy.context.scene; sc.render.fps = FPS
obs = [o for o in bpy.data.objects if o.type == 'MESH']
for o in obs: m = o.matrix_world.copy(); o.parent = None; o.data.transform(m); o.matrix_world.identity()
for o in [o for o in bpy.data.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
arm = bpy.data.armatures.new('Rig'); rig = bpy.data.objects.new('Rig', arm); sc.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
for n, p, t in bones:
    e = arm.edit_bones.new(n); e.head, e.tail = J[n], J[t]
    if p: e.parent = arm.edit_bones[p]
for n, (p, c, _) in half.items(): e = arm.edit_bones.new(n); e.head = J[c]; e.tail = J[c]+Vector((0, 0, .1)); e.parent = arm.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')

def keyed(x, keys):       # weights between neighbouring keys, smoothstep
    if x <= min(k for k, _ in keys): return {min(keys)[1]: 1}
    ks = sorted(keys)
    for (x0, b0), (x1, b1) in zip(ks, ks[1:]):
        if x <= x1:
            t = (x-x0)/(x1-x0); t = t*t*(3-2*t); return {b0: 1} if b0 == b1 else {b0: 1-t, b1: t}
    return {ks[-1][1]: 1}
for o in obs:
    keys = [k for k in P['parts'] if o.name.startswith(k)]; assert keys, 'no rule in the profile for part '+o.name
    rule = P['parts'][max(keys, key=len)]
    G = {}
    for v in o.data.vertices:
        c = v.co; side = ('Left' if o.name.endswith('_L') else 'Right') if o.name[-2:] in ('_L', '_R') else ('Left' if c.x > 0 else 'Right'); f = lambda s: s.replace('{S}', side)
        if 'rigid' in rule: w = {f(k): x for k, x in rule['rigid'].items()}
        elif 'line' in rule: p, q = (J[f(s)] for s in rule['line']); w = keyed((c-p).dot(q-p)/(q-p).length_squared, [(k, f(b)) for k, b in rule['keys']])
        else: w = keyed(c.z, [(k, f(b)) for k, b in rule['z']])
        if 'toe_y' in rule and c.z < rule['toe_below']: t = max(0, min(1, (rule['toe_y']+.03-c.y)/.06)); w = {side+'Foot': 1-t, side+'ToeBase': t}   # sole: split front/back, not by height
        if 'skirt' in rule and c.z < rule['skirt'][0]:
            z0, z1, k = rule['skirt']; k *= min(1, (z0-c.z)/(z0-z1)); r = max(0, min(1, .5+c.x/.16)); w = {'Hips': 1-k, 'LeftLeg': k*r, 'RightLeg': k*(1-r)}
        for b, x in w.items():
            if x > 1e-4: G.setdefault(b, []).append((v.index, x))
    for b, l in G.items():
        g = o.vertex_groups.new(name=b)
        for i, x in l: g.add([i], x, 'REPLACE')
    o.parent = rig; o.modifiers.new('Rig', 'ARMATURE').object = rig
for o in obs:
    for v in o.data.vertices: s = sum(g.weight for g in v.groups); assert abs(s-1) < 1e-3 and len(v.groups) <= 4, (o.name, v.index, s)

# --- motion: global rotations in Blender axes
rot = np.fromfile(motion+'/local_rotations_xyzw.f32', np.float32).reshape(-1, 30, 4); root = np.fromfile(motion+'/root_positions.f32', np.float32).reshape(-1, 3); N = len(rot)
C = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))).to_quaternion(); Ci = C.inverted()
glob = []
for fr in rot:
    g = []
    for j, (x, y, z, w) in enumerate(fr): q = Quaternion((w, x, y, z)); g.append(q if PAR[j] < 0 else g[PAR[j]] @ q)
    glob.append({n: C @ q @ Ci for n, q in zip(NAMES, g)})
align = {n: ((J[t]-J[n]).rotation_difference(Vector(SOMA_DIR[n])) if n in SOMA_DIR else Quaternion()) for n, _, t in bones}
R = [{n: g[n] @ align[n] for n, _, _ in bones} for g in glob]
scale = ((J['RightLeg']-J['RightShin']).length+(J['RightShin']-J['RightFoot']).length)/.8546   # .8546 = thigh + shin of the SOMA skeleton
pos = [C @ Vector(p)*scale for p in root.tolist()]; pos = [p-Vector((pos[0].x, pos[0].y, 0)) for p in pos]
if loop and N < 40: raise SystemExit('RIG clip too short to cut a loop: %d frames, at least 40 needed (120 recommended)' % N)
if loop:   # best matching pair of poses, then spread the leftover difference over the cycle
    V = np.array([[c for n, _, _ in bones for c in (r[n] @ Vector((0, 0, 1)))[:]+(r[n] @ Vector((1, 0, 0)))[:]] for r in R]); vel = np.gradient(V, axis=0)*4
    _, i, j = min((np.linalg.norm(V[i]-V[j])+np.linalg.norm(vel[i]-vel[j]), i, j) for i in range(10, N-24) for j in range(i+24, min(N-3, i+46)))
    L = j-i; drift = (pos[j]-pos[i])/L; fix = {n: R[i][n] @ R[j][n].inverted() for n in R[0]}
    R = [{n: Quaternion().slerp(fix[n], k/L) @ R[i+k][n] for n in fix} for k in range(L+1)]; pos = [pos[i+k]-drift*k for k in range(L+1)]; pos = [p-Vector((pos[0].x, pos[0].y, 0)) for p in pos]
    print('RIG loop frames', i, j, 'speed', round((drift*FPS).length, 3), 'units/s')

fw = sum(((r['Head'] @ Vector((0, -1, 0))) for r in R), Vector()); tilt = Quaternion((1, 0, 0), np.arctan2(fw.z, -fw.y))   # look straight ahead on average
for r in R: r['Head'] = tilt @ r['Head']
print('RIG head levelled by', round(float(np.degrees(np.arctan2(fw.z, -fw.y))), 1), 'deg'); assert abs(sum((r['Head'] @ Vector((0, -1, 0))).z for r in R)/len(R)) < .02
rest = {b.name: b.matrix_local.copy() for b in arm.bones}; order = [n for n, _, _ in bones]; par = {n: p for n, p, _ in bones}
def pose(r, p):   # world matrices from global rotations
    M = {}
    for n in order:
        h = p if par[n] is None else M[par[n]] @ (rest[par[n]].inverted() @ J[n]); M[n] = Matrix.Translation(h) @ (r[n].to_matrix() @ rest[n].to_3x3()).to_4x4()
    for n, (a_, c, k) in half.items():
        q = r[a_].slerp(r[c], k); M[n] = Matrix.Translation(M[a_] @ (rest[a_].inverted() @ J[c])) @ (q.to_matrix() @ rest[n].to_3x3()).to_4x4()
    return M
Ms = [pose(r, p) for r, p in zip(R, pos)]
low = [min(min((M[s+'Foot'] @ (rest[s+'Foot'].inverted() @ Vector((J[s+'Foot'].x, J[s+'Foot'].y+.05, P['ground'])))).z, (M[s+'ToeBase'] @ (rest[s+'ToeBase'].inverted() @ Vector((J[s+'ToeEnd'].x, J[s+'ToeEnd'].y, P['ground'])))).z) for s in ('Left', 'Right')) for M in Ms]
dz = P['ground']-float(np.percentile(low, 20)); print('RIG ground shift', round(dz, 3), 'lowest sole range', round(min(low)+dz, 3), round(max(low)+dz, 3))
sc.frame_start, sc.frame_end = 0, len(Ms)-1; parent = {**par, **{n: v[0] for n, v in half.items()}}; prev = {}
for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'
for f, M in enumerate(Ms):
    for n, m in M.items():
        p = parent[n]; b = rig.pose.bones[n]; L_ = rest[n].inverted() @ (m if p is None else rest[p] @ M[p].inverted() @ m); l, q, _ = L_.decompose()
        if n in prev and prev[n].dot(q) < 0: q.negate()
        prev[n] = q.copy(); b.rotation_quaternion = q; b.keyframe_insert('rotation_quaternion', frame=f)
        if p is None: b.location = l+rest[n].to_3x3().inverted() @ Vector((0, 0, dz)); b.keyframe_insert('location', frame=f)
rig.animation_data.action.name = 'Walk'
print('RIG', len(obs), 'parts', len(arm.bones), 'bones', len(Ms), 'frames')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='AUTO', export_force_sampling=True)
