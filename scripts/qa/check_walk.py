# Feet of a clip made by rig_humanoid.py: ground, sliding, loop seam. Blender: -- model.glb [clip] [ground=-1]. Units: model height = 2.
import bpy, sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import clips
a = sys.argv[sys.argv.index('--')+1:]; G = float(next((x[7:] for x in a if x.startswith('ground=')), -1)); clip = next((x for x in a[1:] if '=' not in x), None)
rig, obs = clips.load(a[0]); n = clips.play(rig, clip); sc = bpy.context.scene
def feet(o, s): ids = {g.index for g in o.vertex_groups if g.name in (s+'Foot', s+'ToeBase')}; return [v.index for v in o.data.vertices if v.co.z < G+.03 and sum(g.weight for g in v.groups if g.group in ids) > .5]
legs = max(obs, key=lambda o: len(feet(o, 'Left'))); idx = {s[0]: feet(legs, s) for s in ('Left', 'Right')}; assert min(map(len, idx.values())) > 5, 'no sole found at the ground height'; Z = []; Y = []; pose = []
for f in range(n+1):
    sc.frame_set(f); e = legs.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); m = np.array(e.matrix_world); co = co@m[:3, :3].T+m[:3, 3]
    Z.append([co[idx[s], 2].min() for s in 'LR']); Y.append([co[idx[s], 1] for s in 'LR']); z = [co[idx[s], 2] for s in 'LR']; pose.append((co, z)); e.to_mesh_clear()
Z = np.array(Z); print('WALK lowest sole: min %.3f max %.3f (ground %.2f)' % (Z.min(1).min(), Z.min(1).max(), G))
sp = []
for f in range(n):
    for s in (0, 1):
        k = (pose[f][1][s] < G+.02) & (pose[f+1][1][s] < G+.02)
        if k.sum() > 3: sp.append(float((Y[f+1][s]-Y[f][s])[k].mean()))
sp = np.array(sp); print('WALK all contact speeds', np.sort(sp).round(3).tolist()); print('WALK ground contact speed %.4f per frame, spread %.4f (sliding if spread is large)' % (np.median(sp), sp.std()), len(sp), 'samples')
g = np.linalg.norm(pose[0][0]-pose[n][0], axis=1); print('WALK first to last frame (only a loop must be near 0), legs: vertex gap mean %.4f max %.4f' % (g.mean(), g.max()))
