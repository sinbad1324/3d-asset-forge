# Does the skin stretch? Measures edge length (posed / rest) per part, over the animation and over hard test poses.
# Blender: -- rigged.glb out_prefix [render] [chin=<rest height of the chin>]      Validated: fails on the knight's stretched face, passes on the fixed one.
# Bones must have the SOMA names used by rig_humanoid.py. Faces -Y, Z up.
import bpy, sys, math, numpy as np
from mathutils import Vector, Quaternion, Matrix
a = sys.argv[sys.argv.index('--')+1:]; src, out = a[:2]; render = 'render' in a[2:]; chin = next((float(x[5:]) for x in a[2:] if x.startswith('chin=')), None)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30; bpy.ops.import_scene.gltf(filepath=src); sc = bpy.context.scene
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); obs = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]; PB = rig.pose.bones
CHILD = {'Arm': 'ForeArm', 'ForeArm': 'Hand', 'Leg': 'Shin', 'Shin': 'Foot'}
POSES = {   # bone: direction to point at (RIGHT side, x<0); 'both' mirrors it
    'arms_up': {'both': {'Arm': (-.4, 0, 1), 'ForeArm': (-.1, 0, 1)}},
    'sword': {'Right': {'Arm': (-.3, -.9, .5), 'ForeArm': (.3, -1, .3)}, 'Left': {'Arm': (.5, -.7, -.6), 'ForeArm': (-.4, -1, 0)}, 'twist': 25},
    'crouch': {'both': {'Leg': (-.35, -1, -.2), 'Shin': (-.05, .35, -1)}},
    'run': {'Right': {'Leg': (-.05, -.85, -.6), 'Shin': (0, .4, -1), 'Arm': (-.3, .7, -.7), 'ForeArm': (-.1, -.7, -.5)}, 'Left': {'Leg': (.05, .5, -.85), 'Shin': (0, 1, -.35), 'Arm': (.3, -.6, -.75), 'ForeArm': (0, -.8, .4)}},
    'look': {'yaw': 60}}
def world(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); c = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', c); e.to_mesh_clear(); return c.reshape(-1, 3)
def turn(b, q):            # rotate a bone (and its children) by q in world axes, about its head
    m = PB[b].matrix.copy(); h = m.translation.copy(); PB[b].matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ m; bpy.context.view_layer.update()
def reset():
    for b in PB: b.matrix_basis.identity()
    bpy.context.view_layer.update()
rig.data.pose_position = 'REST'; bpy.context.view_layer.update(); E, L0 = {}, {}
for o in obs:
    e = np.array([x.vertices[:] for x in o.data.edges]); c = world(o); l = np.linalg.norm(c[e[:, 0]]-c[e[:, 1]], axis=1); k = l > np.percentile(l, 10); E[o], L0[o] = e[k], l[k]
    if o.name == 'Head' and chin is not None: FACE = (c[E[o][:, 0], 2] > chin) & (c[E[o][:, 1], 2] > chin); assert FACE.sum() > 100, 'chin height is above the head'
rig.data.pose_position = 'POSE'
def stretch():
    r = {}
    for o in obs:
        c = world(o); q = np.linalg.norm(c[E[o][:, 0]]-c[E[o][:, 1]], axis=1)/L0[o]; r[o.name] = (float((q > 1.25).mean()*100), float(np.percentile(q, 99)))
        if o.name == 'Head' and chin is not None: q = q[FACE]; r['Face'] = (float((abs(q-1) > .1).mean()*100), float(np.percentile(q, 99)))
    return r
worst = {}
def note(label, r):
    for n, (pct, p99) in r.items():
        if pct > worst.get(n, (0,))[0]: worst[n] = (pct, p99, label)
    top = sorted(r.items(), key=lambda x: -x[1][0])[:4]; print('STRETCH %-9s' % label, ', '.join('%s %.1f%% (p99 x%.2f)' % (n, *v) for n, v in top))
if bpy.data.actions:
    n = round(max(x.frame_range[1] for x in bpy.data.actions)); best = {}
    for f in range(0, n+1, max(1, n//10)):
        sc.frame_set(f)
        for k, v in stretch().items(): best[k] = max(best.get(k, (0, 0)), v)
    note('animation', best); rig.animation_data_clear()
if render:
    sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = 480; sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.6, .6, .62, 1)
    s = bpy.data.lights.new('s', 'SUN'); s.energy = 2; so = bpy.data.objects.new('s', s); so.rotation_euler = (.8, 0, -.5); sc.collection.objects.link(so)
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 2.7; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
for name, P in POSES.items():
    reset(); half = {}
    if 'yaw' in P: turn('Head', Quaternion((0, 0, 1), math.radians(P['yaw'])))
    if 'twist' in P: turn('Spine1', Quaternion((0, 0, 1), math.radians(P['twist'])))
    for side in ('Right', 'Left'):
        D = P.get(side) or {k: ((-v[0] if side == 'Left' else v[0]), v[1], v[2]) for k, v in P.get('both', {}).items()}
        for b, d in D.items():
            cur = PB[side+CHILD[b]].head-PB[side+b].head; q = cur.rotation_difference(Vector(d)); turn(side+b, q)
            if b == 'Arm' and side+'Pauldron' in PB: turn(side+'Pauldron', Quaternion().slerp(q, .5))
    note(name, stretch())
    if render:
        for i, ang in enumerate((-35, 145)):
            r = math.radians(ang); d = Vector((math.sin(r), -math.cos(r), .1)); co.location = d*8; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'{out}_{name}_{i}.png'; bpy.ops.render.render(write_still=True)
print('STRETCH worst per part (% of edges longer than 1.25x; Face: changed by 10%):', ', '.join('%s %.1f%% in %s' % (n, v[0], v[2]) for n, v in sorted(worst.items(), key=lambda x: -x[1][0])[:8]))
if chin is not None: f = worst.get('Face', (0, 0, '-')); print('STRETCH face', 'FAIL' if f[0] > .5 else 'PASS', '%.1f%% of face edges changed by more than 10%%' % f[0], f[2])
