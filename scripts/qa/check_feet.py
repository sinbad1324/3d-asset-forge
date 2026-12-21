import bpy
arm = bpy.data.objects['SpiderRig']; sc = bpy.context.scene
for t in arm.animation_data.nla_tracks: t.mute = (t.name != 'walk')
zs = {}
for f in range(1, 34):
    sc.frame_set(f)
    for b in arm.pose.bones:
        if b.name.endswith('_4'):
            zs.setdefault(b.name, []).append((arm.matrix_world @ b.tail).z)
for n, z in sorted(zs.items()):
    print('FOOT', n, 'z min %.3f max %.3f' % (min(z), max(z)), 'ground frames', sum(abs(x - min(z)) < 0.003 for x in z))
