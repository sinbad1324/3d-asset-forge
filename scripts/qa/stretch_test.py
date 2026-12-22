# Does the skin stretch? Measures edge length (posed / rest) per part, over the animation and over hard test poses.
# Blender: -- rigged.glb out_prefix [render] [chin=<rest height of the chin>]      Validated: fails on the knight's stretched face, passes on the fixed one.
# With a skirt (see rig/secondary.py) it also counts the skirt points that are inside the legs: the thigh showing through the cloth.
# Bones must have the SOMA names used by rig_humanoid.py. Faces -Y, Z up.
import bpy, sys, os, json, math, numpy as np
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'rig')); import secondary
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import clips
a = sys.argv[sys.argv.index('--')+1:]; src, out = a[:2]; render = 'render' in a[2:]; chin = next((float(x[5:]) for x in a[2:] if x.startswith('chin=')), None)
rig, obs = clips.load(src); sc = bpy.context.scene; PB = rig.pose.bones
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
SEC = json.loads(rig.get('secondary', '{}')); skirt = SEC.get('skirt'); PK = bool(skirt and skirt.get('legs_part')); HALF = SEC.get('half') or {s+'Pauldron': ['Chest', s+'Arm', .5] for s in ('Left', 'Right') if s+'Pauldron' in PB}
REST = {b.name: b.matrix_local.copy() for b in rig.data.bones}; HEADS = {n: m.translation.copy() for n, m in REST.items()}
def follow():              # skirt panels and half bones, exactly as the rig bakes them
    D = {b.name: b.matrix @ REST[b.name].inverted() for b in PB}; secondary.add(D, HEADS, skirt, None, HALF)
    for n in (secondary.SKIRT if skirt else [])+list(HALF): PB[n].matrix = D[n] @ REST[n]; bpy.context.view_layer.update()
RAYS = [Vector(v).normalized() for v in ((1, .1, -.1), (-1, .1, -.1), (.1, 1, -.1), (.1, -1, -.1), (.1, .1, -1))]     # none goes up: trousers are open at the waist
def inside(t, p):          # odd number of walls crossed, for most rays. (The sign of the nearest normal is wrong near edges.)
    n = 0
    for d in RAYS:
        q, k = p, 0
        while k < 40:
            h = t.ray_cast(q, d)[0]
            if h is None: break
            q, k = h+d*1e-5, k+1
        n += k % 2
    return n >= 4
def poke():                # % of the OUTER skirt points deeper than 0.004 inside the legs; the lining cannot be seen
    if not PK: return 0      # a coat welded to the trousers has no separate legs to count in
    t = [BVHTree.FromPolygons([Vector(p) for p in world(o).tolist()], [p.vertices[:] for p in o.data.polygons]) for o in obs if o.name.startswith(skirt['legs_part'])]; n = b = 0
    for o in LOW:
        for p in world(o)[LOW[o]].tolist():
            n += 1; p = Vector(p); b += any((x.find_nearest(p, .15)[3] or 0) > .004 and inside(x, p) for x in t)
    return 100*b/n
def outer(o):              # skirt points below the ring whose rest normal looks outward
    c = world(o); n = np.empty(len(c)*3, np.float32); o.data.vertices.foreach_get('normal', n); r = c-np.mean(skirt['top'], axis=0); r[:, 2] = 0; return (c[:, 2] < skirt['top'][0][2]-.03) & (abs(c[:, 0]) < skirt.get('reach', 9)) & ((n.reshape(-1, 3)*r).sum(1) > .2*np.linalg.norm(r, axis=1))
def hands():               # % of the hand points (outside the reach of the skirt) deeper than 0.02 inside the legs: arms too close to a wide body
    if not HAND: return 0
    t = [BVHTree.FromPolygons([Vector(p) for p in world(o).tolist()], [p.vertices[:] for p in o.data.polygons]) for o in obs if o.name.startswith(skirt['legs_part'])]; b = n = 0
    for o, k in HAND.items():
        for p in world(o)[k].tolist(): n += 1; p = Vector(p); b += any((x.find_nearest(p, .15)[3] or 0) > .02 and inside(x, p) for x in t)
    return 100*b/n
def reset():
    for b in PB: b.matrix_basis.identity()
    bpy.context.view_layer.update()
rig.data.pose_position = 'REST'; bpy.context.view_layer.update(); E, L0 = {}, {}
for o in obs:
    e = np.array([x.vertices[:] for x in o.data.edges]); c = world(o); l = np.linalg.norm(c[e[:, 0]]-c[e[:, 1]], axis=1); k = l > np.percentile(l, 10); E[o], L0[o] = e[k], l[k]
    if o.name == 'Head' and chin is not None: FACE = (c[E[o][:, 0], 2] > chin) & (c[E[o][:, 1], 2] > chin); assert FACE.sum() > 100, 'chin height is above the head'
if PK: LOW = {o: outer(o) for o in obs if o.name.startswith(skirt['part'])}; HAND = {o: k for o in obs if not o.name.startswith((skirt['legs_part'], 'Head')) for k in [abs(world(o)[:, 0]) > skirt.get('reach', 9)] if k.any()}; WH = [0, '-']; POKE0 = poke(); print('STRETCH skirt inside the legs at rest: %.1f%%' % POKE0)
rig.data.pose_position = 'POSE'
def stretch():
    r = {}
    for o in obs:
        c = world(o); q = np.linalg.norm(c[E[o][:, 0]]-c[E[o][:, 1]], axis=1)/L0[o]; r[o.name] = (float((q > 1.25).mean()*100), float(np.percentile(q, 99)))
        if o.name == 'Head' and chin is not None: q = q[FACE]; r['Face'] = (float((abs(q-1) > .1).mean()*100), float(np.percentile(q, 99)))
    return r
worst = {}; worst_poke = [0, '-']
def note(label, r, pk):
    if PK and pk-POKE0 > worst_poke[0]: worst_poke[:] = [pk-POKE0, label]
    for n, (pct, p99) in r.items():
        if pct > worst.get(n, (0,))[0]: worst[n] = (pct, p99, label)
    top = sorted(r.items(), key=lambda x: -x[1][0])[:4]; print('STRETCH %-9s' % label, ', '.join('%s %.1f%% (p99 x%.2f)' % (n, *v) for n, v in top), '| skirt in legs %.1f%%' % pk if PK else '')
for act in list(bpy.data.actions):
    n = clips.play(rig, act); best = {}; pk = (0, 0)
    for f in range(0, n+1, max(1, n//10)):
        sc.frame_set(f); pk = max(pk, (poke(), f)); h = hands() if PK else 0
        if h > (WH[0] if PK else 0): WH[:] = h, f'{act.name}@{f}'
        for k, v in stretch().items(): best[k] = max(best.get(k, (0, 0)), v)
    note(f'{act.name}@{pk[1]}', best, pk[0])
rig.animation_data_clear()
if render:
    sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = 480; sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.6, .6, .62, 1)
    s = bpy.data.lights.new('s', 'SUN'); s.energy = 2; so = bpy.data.objects.new('s', s); so.rotation_euler = (.8, 0, -.5); sc.collection.objects.link(so)
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 2.7; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
for name, P in POSES.items():
    reset()
    if 'yaw' in P: turn('Head', Quaternion((0, 0, 1), math.radians(P['yaw'])))
    if 'twist' in P: turn('Spine1', Quaternion((0, 0, 1), math.radians(P['twist'])))
    for side in ('Right', 'Left'):
        D = P.get(side) or {k: ((-v[0] if side == 'Left' else v[0]), v[1], v[2]) for k, v in P.get('both', {}).items()}
        for b, d in D.items():
            cur = PB[side+CHILD[b]].head-PB[side+b].head; q = cur.rotation_difference(Vector(d)); turn(side+b, q)
    follow(); note(name, stretch(), poke())
    if render:
        for i, ang in enumerate((-35, 145)):
            r = math.radians(ang); d = Vector((math.sin(r), -math.cos(r), .1)); co.location = d*8; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'{out}_{name}_{i}.png'; bpy.ops.render.render(write_still=True)
print('STRETCH worst per part (% of edges longer than 1.25x; Face: changed by 10%):', ', '.join('%s %.1f%% in %s' % (n, v[0], v[2]) for n, v in sorted(worst.items(), key=lambda x: -x[1][0])[:8]))
if chin is not None: f = worst.get('Face', (0, 0, '-')); print('STRETCH face', 'FAIL' if f[0] > .5 else 'PASS', '%.1f%% of face edges changed by more than 10%%' % f[0], f[2])
if skirt: print('STRETCH skirt', 'FAIL' if worst_poke[0] > 2 else 'PASS', '%.1f%% more skirt points inside the legs than at rest,' % worst_poke[0], worst_poke[1])
if PK and HAND: print('STRETCH hands', 'FAIL' if WH[0] > 2 else 'PASS', '%.1f%% of the arm points inside the legs,' % WH[0], WH[1], '(open the arms with arms_clear)')
