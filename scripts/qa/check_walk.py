# Numbers for a looping walk made by rig_humanoid.py. Blender: -- walk.glb [ground]. Units: model height = 2.
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index('--')+1:]; G = float(a[1]) if len(a) > 1 else -1.0
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30; bpy.ops.import_scene.gltf(filepath=a[0]); sc = bpy.context.scene
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); n = round(max(x.frame_range[1] for x in bpy.data.actions)); legs = bpy.data.objects['Legs']
idx = {s: [v.index for v in legs.data.vertices if (v.co.x > 0) == (s == 'L') and v.co.z < G+.03] for s in 'LR'}; Z = []; Y = []; pose = []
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
g = np.linalg.norm(pose[0][0]-pose[n][0], axis=1); print('WALK loop seam, legs only: vertex gap mean %.4f max %.4f' % (g.mean(), g.max()))
