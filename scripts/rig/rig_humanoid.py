# Rig an assembled humanoid from a JSON profile and retarget raw Kimodo motions (SOMA 30 joints) onto it: one action per clip.
# Blender: -- model.glb profile.json out.glb Walk=<motion_dir>:loop Sword=<motion_dir> ...     ":loop" = cut one clean cycle, in place, eyes level
import bmesh, bpy, sys, os, json, numpy as np
from mathutils import Vector, Quaternion, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import secondary
a = sys.argv[sys.argv.index('--')+1:]; assert len(a) >= 4 and all('=' in x for x in a[3:]), 'usage: model.glb profile.json out.glb Name=motion_dir[:loop] ...'; src, prof, out = a[:3]; FPS = 30
CLIPS = [(n, d.removesuffix(':loop'), d.endswith(':loop')) for n, d in (x.split('=', 1) for x in a[3:])]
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
skirt = None
if 'skirt' in P:
    skirt = secondary.fit([v.co[:] for o in obs if o.name.startswith(P['skirt']['part']) for v in o.data.vertices if abs(v.co.x) < P['skirt'].get('reach', 9)], P['skirt'], J)
    J |= {n+e: Vector(skirt[k][secondary.STEP*i]) for i, n in enumerate(secondary.SKIRT) for e, k in (('', 'top'), ('End', 'hem'))}
arm = bpy.data.armatures.new('Rig'); rig = bpy.data.objects.new('Rig', arm); sc.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
for n, p, t in bones+([[n, 'Hips', n+'End'] for n in secondary.SKIRT] if skirt else []):
    e = arm.edit_bones.new(n); e.head, e.tail = J[n], J[t]
    if p: e.parent = arm.edit_bones[p]
for n, (p, c, *_) in half.items(): e = arm.edit_bones.new(n); e.head = J[c]; e.tail = J[c]+Vector((0, 0, .1)); e.parent = arm.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')

def keyed(x, keys):       # weights between neighbouring keys, smoothstep
    if x <= min(k for k, _ in keys): return {min(keys)[1]: 1}
    ks = sorted(keys)
    for (x0, b0), (x1, b1) in zip(ks, ks[1:]):
        if x <= x1:
            t = (x-x0)/(x1-x0); t = t*t*(3-2*t); return {b0: 1} if b0 == b1 else {b0: 1-t, b1: t}
    return {ks[-1][1]: 1}
def cloth_mask(o, color, tol=.12, soft=6):      # 0..1 per vertex: texture of that hue (brightness ignored), softened over the mesh
    im = next(n for n in o.data.materials[0].node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].links[0].from_node.image; w, h = im.size; px = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[..., :3]
    uv = np.empty(len(o.data.loops)*2, np.float32); o.data.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); _, same = np.unique(np.array([v.co[:] for v in o.data.vertices]).round(5), axis=0, return_inverse=True); same = same.ravel(); K = same.max()+1      # the mesh is cut at every UV seam: twins must get ONE value, or the cloth tears there
    vi = same[np.array([l.vertex_index for l in o.data.loops])]; c = px[(uv[:, 1]*h).astype(int) % h, (uv[:, 0]*w).astype(int) % w]
    hue = lambda x: x/np.maximum(x.sum(-1, keepdims=True), 1e-4); hit = (np.linalg.norm(hue(c)-hue(np.array(color, float)), axis=1) < tol)*1.; M = np.bincount(vi, hit, K)/np.maximum(np.bincount(vi, minlength=K), 1)
    E = np.unique(np.sort(same[np.array([e.vertices[:] for e in o.data.edges])], axis=1), axis=0); n = np.maximum(np.bincount(E.ravel(), minlength=K), 1)
    for _ in range(soft): M = .5*M+.5*(np.bincount(E[:, 0], M[E[:, 1]], len(M))+np.bincount(E[:, 1], M[E[:, 0]], len(M)))/n
    print('RIG   cloth mask covers %.0f %% of' % (100*M.mean()), o.name); return M[same]
def heat(o, rule):        # weights of a body made in one piece: Blender's heat on a watertight copy, read back at the nearest surface, then cleaned
    d = o.data.copy(); c = bpy.data.objects.new('proxy', d); sc.collection.objects.link(c); bpy.context.view_layer.objects.active = c
    b_ = bmesh.new(); b_.from_mesh(d); bmesh.ops.remove_doubles(b_, verts=b_.verts, dist=1e-5); rim = {e for e in b_.edges if e.is_boundary}
    while rim:          # close every hole with a fan: the voxel copy of an OPEN body (old head removed) falls into crumbs, and holes_fill gives up on ragged edges
        st = [rim.pop()]; loop = [st[0]]
        while st:
            for v in st.pop().verts:
                for e in v.link_edges:
                    if e in rim: rim.discard(e); st.append(e); loop.append(e)
        mid = b_.verts.new(sum((v.co for e in loop for v in e.verts), Vector())/(2*len(loop))); [b_.faces.new((*e.verts, mid)) for e in loop]
    bmesh.ops.recalc_face_normals(b_, faces=b_.faces); b_.to_mesh(d); b_.free()
    m = c.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = rule.get('voxel', .011); bpy.ops.object.modifier_apply(modifier='r')
    b_ = bmesh.new(); b_.from_mesh(c.data); left = set(b_.verts); isl = []
    while left:
        st = [left.pop()]; got = [st[0]]
        while st:
            for e in st.pop().link_edges:
                for w in e.verts:
                    if w in left: left.discard(w); st.append(w); got.append(w)
        isl.append(got)
    big = max(map(len, isl)); assert big > .8*sum(map(len, isl)), f'the sealed copy is in {len(isl)} pieces: hole or loose parts in the body'
    bmesh.ops.delete(b_, geom=[v for g in isl if len(g) < big for v in g], context='VERTS'); b_.to_mesh(c.data); b_.free()
    for b in arm.bones: b.use_deform = b.name in {n for n, _, _ in bones if 'only' not in rule or any(k in n for k in rule['only'])}
    for x in bpy.data.objects: x.select_set(x in (c, rig))
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    for b in arm.bones: b.use_deform = True
    names = [g.name for g in c.vertex_groups]; W = np.zeros((len(c.data.vertices), len(names)))
    for v in c.data.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    empty = (W.sum(1) < .01).mean(); assert empty < .02, 'heat weights failed on %.0f %% of the proxy: change voxel (now %s)' % (100*empty, rule.get('voxel', .011))
    E = np.array([e.vertices[:] for e in c.data.edges])
    for _ in range(3): S_ = np.zeros_like(W); n = np.zeros(len(W)); [np.add.at(S_, E[:, i], W[E[:, 1-i]]) for i in (0, 1)]; [np.add.at(n, E[:, i], 1) for i in (0, 1)]; W = .5*W+.5*S_/np.maximum(n, 1)[:, None]
    from mathutils.kdtree import KDTree
    t = KDTree(len(c.data.vertices)); [t.insert(v.co, v.index) for v in c.data.vertices]; t.balance(); chin, crotch = rule['chin'], rule['crotch']; R = []; vest = rule.get('vest'); mask = cloth_mask(o, vest['color'], vest.get('tol', .12), vest.get('soft', 6)) if vest else None
    for v in o.data.vertices:
        w = np.zeros(len(names))
        for _, i, dist in t.find_n(v.co, 4): w += W[i]/(dist+1e-4)
        w = dict(zip(names, w)); side = 'Left' if v.co.x > 0 else 'Right'; other = flip(side) if side == 'Right' else 'Right'
        if v.co.z < crotch+.05 and abs(v.co.x) > .02: w = {k: x for k, x in w.items() if not k.startswith(other)}      # one leg never pulls the other
        if chin > 5:          # the head is a separate part: the collar stays on the chest, only the skin of the neck turns
            m = .9*mask[v.index] if vest else 0; x = w.get('Head', 0)+w.get('Neck1', 0); w['Chest'] = w.get('Chest', 0)+x*m
            for k in ('Head', 'Neck1'): w[k] = w.get(k, 0)*(1-m)
            if 'neck' in rule and abs(v.co.x) < .14: u = min(1, max(0, (v.co.z-rule['neck']+.10)/.10)); u = u*u*(3-2*u)*(1-m); q = sum(w.values()); w = {k: x*(1-u) for k, x in w.items()}; w['Head'] += u*q      # the cut edge moves with the head: no hole when the chin goes up
        if vest and v.co.z > crotch+.3:         # a vest follows the arm only a little, or it opens like wings
            x = w.get(side+'Arm', 0); y = x*mask[v.index]*(1-vest.get('arm', .35)); w[side+'Arm'] = x-y; sh = side+'Shoulder' if side+'Shoulder' in w else 'Chest'; w[sh] = w.get(sh, 0)+y
        if 'pelvis' in rule:        # the top of the trousers, hidden by the coat, stays with the hips: it must not swell with the thighs and come through the cloth
            m = min(1, max(0, (v.co.z-rule['pelvis']+.05)/.1)); m = rule.get('pelvis_k', .8)*m*m*(3-2*m); s = sum(w.values()); w = {k: x*(1-m) for k, x in w.items()}; w['Hips'] = w.get('Hips', 0)+m*s
        if 'belt' in rule and v.co.z < rule['belt']+rule.get('belt_fade', .07):     # a belt is stiff: up to its top edge it only follows the hips; the back bends above it
            s = sum(w.values()); m = min(1, max(0, (rule['belt']+rule.get('belt_fade', .07)-v.co.z)/rule.get('belt_fade', .07))); m = m*m*(3-2*m)*(1-min(1, 2*sum(w.get(side+k, 0) for k in ('Arm', 'ForeArm', 'Hand'))/s)); w = {k: x*(1-m) for k, x in w.items()}; w['Hips'] = w.get('Hips', 0)+m*s
        if skirt and o.name.startswith(P['skirt']['part']):     # the coat cut out by split_coat.py: its lower half has its own bones; never the hands
            s = sum(w.values()); m = 1-min(1, 2*sum(w.get(side+k, 0) for k in ('Arm', 'ForeArm', 'Hand'))/s); m *= abs(v.co.x) < P['skirt'].get('reach', 9)
            if v.co.z < P['skirt']['top']+.02 and m > 0:
                w = {k: x/s*(1-m) for k, x in w.items()}
                for k, x in secondary.weights(v.co, P['skirt']).items(): w[k] = w.get(k, 0)+m*x
        if side+'ArmTwist' in half and w.get(side+'Arm', 0) > 0:      # the twist grows along the arm: none at the shoulder, or the shoulder wrings like a cloth
            p, q = J[side+'Arm'], J[side+'ForeArm']; x = w.pop(side+'Arm')
            for k, y in keyed((v.co-p).dot(q-p)/(q-p).length_squared, [(.1, side+'ArmSwing'), (.55, side+'ArmTwist'), (1, side+'Arm')]).items(): w[k] = w.get(k, 0)+x*y
        s = sum(w.values()); w = {k: x/s for k, x in w.items()}; h = min(1, max(0, (v.co.z-(chin-.05))/.045)); h = h*h*(3-2*h)       # the whole face, from just under the chin, on Head
        w = {k: x*(1-h) for k, x in w.items()}; w['Head'] = w.get('Head', 0)+h; w = dict(sorted(((k, x) for k, x in w.items() if x > .01), key=lambda x: -x[1])[:4]); s = sum(w.values()); R.append({k: x/s for k, x in w.items()})
    bpy.data.objects.remove(c); return R
for o in obs:
    keys = [k for k in P['parts'] if o.name.startswith(k)]; assert keys, 'no rule in the profile for part '+o.name
    rule = P['parts'][max(keys, key=len)]
    G = {}; auto = heat(o, rule) if rule.get('auto') else None
    for v in o.data.vertices:
        c = v.co; side = ('Left' if o.name.endswith('_L') else 'Right') if o.name[-2:] in ('_L', '_R') else ('Left' if c.x > 0 else 'Right'); f = lambda s: s.replace('{S}', side)
        if auto: w = auto[v.index]
        elif 'on_skirt' in rule: w = secondary.weights(c, P['skirt'])       # a strap lying on the cloth
        elif 'rigid' in rule: w = {f(k): x for k, x in rule['rigid'].items()}
        elif 'line' in rule: p, q = (J[f(s)] for s in rule['line']); w = keyed((c-p).dot(q-p)/(q-p).length_squared, [(k, f(b)) for k, b in rule['keys']])
        else: w = keyed(c.z, [(k, f(b)) for k, b in rule['z']])
        if 'toe_y' in rule and c.z < rule['toe_below']: t = max(0, min(1, (rule['toe_y']+.03-c.y)/.06)); w = {side+'Foot': 1-t, side+'ToeBase': t}   # sole: split front/back, not by height
        if skirt and not auto and o.name.startswith(P['skirt']['part']) and c.z < P['skirt']['top']+.02: w = secondary.weights(c, P['skirt'])
        for b, x in w.items():
            if x > 1e-4: G.setdefault(b, []).append((v.index, x))
    for b, l in G.items():
        g = o.vertex_groups.new(name=b)
        for i, x in l: g.add([i], x, 'REPLACE')
    o.parent = rig; o.modifiers.new('Rig', 'ARMATURE').object = rig
for o in obs:
    for v in o.data.vertices: s = sum(g.weight for g in v.groups); assert abs(s-1) < 1e-3 and len(v.groups) <= 4, (o.name, v.index, s)

# --- motion: global rotations in Blender axes
C = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))).to_quaternion(); Ci = C.inverted()
align = {n: ((J[t]-J[n]).rotation_difference(Vector(SOMA_DIR[n])) if n in SOMA_DIR else Quaternion()) for n, _, t in bones}
scale = ((J['RightLeg']-J['RightShin']).length+(J['RightShin']-J['RightFoot']).length)/.8546   # .8546 = thigh + shin of the SOMA skeleton
rest = {b.name: b.matrix_local.copy() for b in arm.bones}; order = [n for n, _, _ in bones]; par = {n: p for n, p, _ in bones}; parent = {b.name: b.parent and b.parent.name for b in arm.bones}
def read(motion, loop):
    rot = np.fromfile(motion+'/local_rotations_xyzw.f32', np.float32).reshape(-1, 30, 4); root = np.fromfile(motion+'/root_positions.f32', np.float32).reshape(-1, 3); N = len(rot); glob = []
    for fr in rot:
        g = []
        for j, (x, y, z, w) in enumerate(fr): q = Quaternion((w, x, y, z)); g.append(q if PAR[j] < 0 else g[PAR[j]] @ q)
        glob.append({n: C @ q @ Ci for n, q in zip(NAMES, g)})
    R = [{n: g[n] @ align[n] for n in order} for g in glob]; pos = [C @ Vector(p)*scale for p in root.tolist()]; pos = [p-Vector((pos[0].x, pos[0].y, 0)) for p in pos]
    if not loop: return R, pos
    if N < 40: raise SystemExit('RIG clip too short to cut a loop: %d frames, at least 40 needed (120 recommended)' % N)
    # best matching pair of poses, then spread the leftover difference over the cycle. A run cycle lasts about 20 frames, a walk about 34.
    V = np.array([[c for n in order for c in (r[n] @ Vector((0, 0, 1)))[:]+(r[n] @ Vector((1, 0, 0)))[:]] for r in R]); vel = np.gradient(V, axis=0)*4
    _, i, j = min((np.linalg.norm(V[i]-V[j])+np.linalg.norm(vel[i]-vel[j]), i, j) for i in range(10, N-16) for j in range(i+16, min(N-3, i+46)))
    L = j-i; drift = (pos[j]-pos[i])/L; fix = {n: R[i][n] @ R[j][n].inverted() for n in R[0]}
    R = [{n: Quaternion().slerp(fix[n], k/L) @ R[i+k][n] for n in fix} for k in range(L+1)]; pos = [pos[i+k]-drift*k for k in range(L+1)]; pos = [p-Vector((pos[0].x, pos[0].y, 0)) for p in pos]
    fw = sum(((r['Head'] @ Vector((0, -1, 0))) for r in R), Vector()); tilt = Quaternion((1, 0, 0), np.arctan2(fw.z, -fw.y))   # look straight ahead on average
    for r in R: r['Head'] = tilt @ r['Head']
    assert abs(sum((r['Head'] @ Vector((0, -1, 0))).z for r in R)/len(R)) < .02
    print('RIG   loop frames', i, j, 'speed', round((drift*FPS).length, 3), 'units/s, head levelled by', round(float(np.degrees(np.arctan2(fw.z, -fw.y))), 1), 'deg'); return R, pos
def open_arms(R, Ds, rule, loop):       # a body wider than the SOMA skeleton gets its hands inside its hips: open each arm, frame by frame, by the smallest angle that clears trunk and thighs
    caps = [['Spine1', J['Hips'], J['Chest'], rule['body'], rule['body']]]+[[s+'Leg', J[s+'Leg'], J[s+'Shin'], *rule['thigh']] for s in ('Left', 'Right')]; T = np.zeros((len(R), 2))
    for i, (s, k) in enumerate((('Right', 1), ('Left', -1))):
        P0 = [('ForeArm', J[s+'ForeArm'].lerp(J[s+'Hand'], .6)), ('Hand', J[s+'Hand']), ('Hand', J[s+'Hand'].lerp(J[s+'HandEnd'], .5)), ('Hand', J[s+'HandEnd'])]
        gap = lambda D, q: np.array([secondary._clear(np.array(D[s+'Arm'] @ J[s+'Arm']+q @ (D[s+b] @ p-D[s+'Arm'] @ J[s+'Arm'])), np.array(D[c] @ a_), np.array(D[c] @ b_), r0, r1) for b, p in P0 for c, a_, b_, r0, r1 in caps])
        for f, D in enumerate(Ds): ax = R[f]['Chest'] @ Vector((0, 1, 0)); T[f, i] = next((g for g in range(0, 46, 3) if gap(D, Quaternion(ax, np.radians(k*g))).min() >= rule['hand']), 0)      # nothing works (hand on the knee): leave it
    T = secondary.smooth(T, loop); print('RIG   arms opened by up to %.0f deg (right), %.0f deg (left)' % tuple(T.max(0)))
    for f, r in enumerate(R):
        for i, (s, k) in enumerate((('Right', 1), ('Left', -1))): q = Quaternion(r['Chest'] @ Vector((0, 1, 0)), np.radians(k*T[f, i])); r.update({s+b: q @ r[s+b] for b in ('Arm', 'ForeArm', 'Hand')})
def deltas(r, p):       # {bone: pose @ rest^-1} from global rotations
    D = {}
    for n in order: D[n] = Matrix.Translation(p if par[n] is None else D[par[n]] @ J[n]) @ r[n].to_matrix().to_4x4() @ Matrix.Translation(-J[n])
    return D
for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'
for name, motion, loop in CLIPS:
    print('RIG clip', name); R, pos = read(motion, loop); Ds = [deltas(r, p) for r, p in zip(R, pos)]
    if 'arms_clear' in P: open_arms(R, Ds, P['arms_clear'], loop); Ds = [deltas(r, p) for r, p in zip(R, pos)]
    if skirt:
        T = secondary.smooth(np.array([secondary.angles(skirt, D) for D in Ds]), loop); print('RIG   skirt swing up to', round(float(np.degrees(T.max()))), 'deg, fastest', round(float(np.degrees(abs(np.diff(T, axis=0)).max())), 1), 'deg/frame')
    for f, D in enumerate(Ds): secondary.add(D, J, skirt, T[f] if skirt else None, half)
    low = [min((D[s+b] @ Vector((J[s+e].x, J[s+e].y+y, P['ground']))).z for s in ('Left', 'Right') for b, e, y in (('Foot', 'Foot', .05), ('ToeBase', 'ToeEnd', 0))) for D in Ds]
    dz = P['ground']-float(np.percentile(low, 20)); print('RIG   ground shift', round(dz, 3), 'lowest sole range', round(min(low)+dz, 3), round(max(low)+dz, 3))
    act = bpy.data.actions.new(name); rig.animation_data_create(); rig.animation_data.action = act; prev = {}
    for f, D in enumerate(Ds):
        for n, p in parent.items():
            b = rig.pose.bones[n]; m = D[n] @ rest[n]; l, q, _ = (rest[n].inverted() @ (m if p is None else rest[p] @ (D[p] @ rest[p]).inverted() @ m)).decompose()
            if n in prev and prev[n].dot(q) < 0: q.negate()
            prev[n] = q.copy(); b.rotation_quaternion = q; b.keyframe_insert('rotation_quaternion', frame=f)
            if p is None: b.location = l+rest[n].to_3x3().inverted() @ Vector((0, 0, dz)); b.keyframe_insert('location', frame=f)
    act.use_fake_user = True; act.use_frame_range = True; act.frame_start, act.frame_end = 0, len(Ds)-1; print('RIG  ', len(Ds), 'frames')
rig.animation_data.action = bpy.data.actions[CLIPS[0][0]]; sc.frame_start, sc.frame_end = 0, round(rig.animation_data.action.frame_range[1])
rig['secondary'] = json.dumps({'skirt': skirt, 'half': half})        # read back by stretch_test.py
print('RIG', len(obs), 'parts', len(arm.bones), 'bones', len(CLIPS), 'clips')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='AUTO', export_force_sampling=True, export_animation_mode='ACTIONS', export_extras=True)
