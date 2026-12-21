import bpy, sys, numpy as np
out = sys.argv[sys.argv.index('--') + 1]
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]; arm = bpy.data.objects['SpiderRig']
V = np.array([v.co[:] for v in o.data.vertices]); names = [g.name for g in o.vertex_groups]
dom = np.full(len(V), -1); best = np.zeros(len(V))
for v in o.data.vertices:
    for g in v.groups:
        if g.weight > best[v.index]: best[v.index] = g.weight; dom[v.index] = g.group
B = [(b.name, b.head_local[:], b.tail_local[:]) for b in arm.data.bones]
np.savez(out, V=V, dom=dom, names=np.array(names), bn=np.array([b[0] for b in B]), bh=np.array([b[1] for b in B]), bt=np.array([b[2] for b in B]))
