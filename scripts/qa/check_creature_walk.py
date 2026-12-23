# Reads an animated creature back (walk_any.py output) and measures it on the SKIN: ground, planted feet, loop, stretch.   Blender: -- walk.glb [clip=Walk] [front=-y]
import bpy, sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import clips
a = sys.argv[sys.argv.index('--')+1:]; opt = dict(x.split('=') for x in a[1:]); fwd = {'-y': (0, -1, 0), 'y': (0, 1, 0), 'x': (1, 0, 0), '-x': (-1, 0, 0)}[opt.get('front', '-y')]
rig, obs = clips.load(a[0]); sc = bpy.context.scene
def world():
    dg = bpy.context.evaluated_depsgraph_get(); r = []
    for o in obs: e = o.evaluated_get(dg); me = e.to_mesh(); c = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', c); m = np.array(o.matrix_world); r.append(c.reshape(-1, 3) @ m[:3, :3].T+m[:3, 3]); e.to_mesh_clear()
    return np.concatenate(r)
rig.data.pose_position = 'REST'; bpy.context.view_layer.update(); R = world(); rig.data.pose_position = 'POSE'; n = clips.play(rig, opt.get('clip')); C = []; J = []; knees = rig.get('knees', '').split()
for f in range(n+1): sc.frame_set(f); C.append(world()); J.append([(rig.matrix_world @ rig.pose.bones[x].head)[:] for x in knees])
C = np.array(C); size = float(np.ptp(R, axis=0).max()); ground = R[:, 2].min(); off = 0; E = []
for o in obs: e = np.array([x.vertices[:] for x in o.data.edges]); E.append(e+off); off += len(o.data.vertices)
E = np.concatenate(E); L = np.linalg.norm(R[E[:, 0]]-R[E[:, 1]], axis=1); k = L > max(np.percentile(L, 10), size*1e-4); st = max(100*float((np.linalg.norm(c[E[k, 0]]-c[E[k, 1]], axis=1)/L[k] > 1.25).mean()) for c in C[::3])
low = C[:, :, 2].min(1)-ground; loop = float(np.abs(C[0]-C[-1]).max())
# planted = points of the soles within 10 % of their own lift above their place at rest, two frames in a row: in place, they must all slide straight back at ONE speed (a drift to the side counts), and each must be planted part of the time
tall = float(np.ptp(R[:, 2])); tail = set(rig.get('not_feet', '').split()); foot = np.array([not v.groups or o.vertex_groups[max(v.groups, key=lambda x: x.weight).group].name not in tail for o in obs for v in o.data.vertices]) if tail else True; sole = np.where((R[:, 2] < ground+.03*tall) & foot)[0]; up = C[:, sole, 2]-R[sole, 2]; low_ = up < .1*up.max(0)+1e-3*tall; v = C[1:, sole]-C[:-1, sole]; down = low_[1:] & low_[:-1]; w = v[down]; sp = -float(np.median(w @ np.array(fwd))); slip = float(np.percentile(np.linalg.norm(w+sp*np.array(fwd), axis=1), 90)/sp) if sp > 0 else 9; idle = float((down.mean(0) < .15).mean())
side = float(np.ptp(np.array(J) @ np.cross(fwd, (0, 0, 1)), axis=0).max())/tall if knees else 0        # legs under the body fold forward and back: a knee or an elbow that goes sideways looks broken, whatever the feet do
bad = [t for t, b in ((f'ground {low.min()/tall*100:.1f} %', low.min() < -.02*tall), (f'floats {low.max()/tall*100:.1f} %', low.max() > .02*tall), (f'loop {loop:.4f}', loop > 1e-3*size), (f'slip {slip*100:.0f} %', slip > .35), (f'feet that never land {idle*100:.0f} %', idle > .05), (f'stretch {st:.1f} %', st > 12), (f'knees sideways {side*100:.1f} %', side > .06)) if b]
print(f'CREATURE WALK {"FAIL "+", ".join(bad) if bad else "PASS"} | lowest skin point {low.min()/tall*100:.2f}..{low.max()/tall*100:.2f} % of the height, loop gap {loop/size*100:.3f} %, planted skin {down.mean()*100:.0f} % of the time, slip {slip*100:.0f} % of the step speed, never planted {idle*100:.0f} % of the soles, stretched edges {st:.1f} %, knees sideways {side*100:.1f} % of the height'+(', on the ground but not a foot (a tail?): '+' '.join(sorted(tail)) if tail else ''))
sys.exit(1 if bad else 0)
