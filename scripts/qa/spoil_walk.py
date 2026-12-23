# For the smoke test only: spoils a good walk in one way, to prove that check_creature_walk.py sees it.   Blender: -- walk.glb out.glb float|skate|splay [first bone of the leg that stays in the air, or that opens sideways]
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import clips
from mathutils import Matrix, Vector
src, out, kind, *leg = sys.argv[sys.argv.index('--')+1:]; rig, obs = clips.load(src); sc = bpy.context.scene; n = clips.play(rig); W = rig.matrix_world; PB = rig.pose.bones
if kind == 'float':
    chain = [PB[leg[0]], *PB[leg[0]].children_recursive]; low = []
    for f in range(n+1): sc.frame_set(f); low.append(min((W @ b.head).z for b in chain))
    sc.frame_set(low.index(max(low))); keep = [(b, b.location.copy(), b.rotation_quaternion.copy()) for b in chain]
    for f in range(1, n):
        for b, l, q in keep: b.location = l; b.rotation_quaternion = q; b.keyframe_insert('location', frame=f); b.keyframe_insert('rotation_quaternion', frame=f)
elif kind == 'splay':
    b = PB[leg[0]]
    for f in range(n+1): sc.frame_set(f); m = (W @ b.matrix).copy(); h = Matrix.Translation(m.translation); b.matrix = W.inverted() @ h @ Matrix.Rotation(.35*math.sin(2*math.pi*f/n), 4, 'Y') @ h.inverted() @ m; b.keyframe_insert('rotation_quaternion', frame=f); b.keyframe_insert('location', frame=f)
else:
    root = next(b for b in PB if not b.parent); M = []; size = max(max(o.dimensions) for o in obs)
    for f in range(n+1): sc.frame_set(f); M.append((W @ root.matrix).copy())
    for f, m in enumerate(M): root.matrix = W.inverted() @ Matrix.Translation(Vector((.03*size*math.sin(2*math.pi*f/n), 0, 0))) @ m; root.keyframe_insert('location', frame=f)
sc.frame_start, sc.frame_end = 0, n; bpy.ops.export_scene.gltf(filepath=out, export_animation_mode='ACTIONS', export_force_sampling=True); print('SPOILT', kind)
