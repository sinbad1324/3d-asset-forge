# Blender: dump UV triangles with a body-part label + the PBR images of a rigged spider .blend
# blender -b rig.blend --python retouch_dump.py -- out_dir
import bpy, sys, os, numpy as np
out = sys.argv[sys.argv.index('--') + 1]
os.makedirs(out, exist_ok=True)
o = [x for x in bpy.data.objects if x.type == 'MESH'][0]
me = o.data
names = [g.name for g in o.vertex_groups]
part_of_group = [0 if n == 'abdomen' else 1 if n == 'body' else 2 for n in names]  # 0 abdomen, 1 cephalothorax, 2 legs
vpart = np.zeros(len(me.vertices), int)
for v in me.vertices:
    if v.groups:
        g = max(v.groups, key=lambda g: g.weight)
        vpart[v.index] = part_of_group[g.group]
        if any(part_of_group[x.group] == 2 and x.weight > 0.1 for x in v.groups):
            vpart[v.index] = 2   # any real leg influence -> leg colours (no abdomen red on femurs)
# geometric guard: vertices within a leg's thickness of a leg bone are leg, whatever the skin weights say
import mathutils
arm = [x for x in bpy.data.objects if x.type == 'ARMATURE'][0]
segs = [(np.array(arm.matrix_world @ b.head_local), np.array(arm.matrix_world @ b.tail_local), 0.17 if b.name.endswith(('_1', '_2')) else 0.10) for b in arm.data.bones if b.name.startswith('leg')]  # thick leg bases touch the abdomen
Vw = np.array([v.co[:] for v in me.vertices])
def _d(a, b, r):
    t = np.clip(((Vw - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(Vw - (a + t[:, None] * (b - a)), axis=1) - r
near_leg = np.min([_d(a, b, r) for a, b, r in segs], axis=0) < 0
vpart[near_leg & (vpart == 0)] = 2
uv = me.uv_layers.active.data
tris, labels = [], []
me.calc_loop_triangles()
for t in me.loop_triangles:
    tris.append([uv[l].uv[:] for l in t.loops])
    lv = vpart[list(t.vertices)]
    labels.append(2 if (lv == 2).any() else np.bincount(lv, minlength=3).argmax())   # any leg vertex -> leg triangle
np.savez(os.path.join(out, 'uv.npz'), tris=np.array(tris), labels=np.array(labels))
mat = me.materials[0]
for n in mat.node_tree.nodes:
    if n.type == 'TEX_IMAGE' and n.image:
        links = [l.to_socket.name for l in n.outputs[0].links] + [l.to_socket.name for l in n.outputs[1].links]
        # follow through separate-colour nodes to know which image is which
        role = 'base' if any('Base Color' in s for s in links) else 'mr'
        n.image.filepath_raw = os.path.join(out, f'{role}.png'); n.image.file_format = 'PNG'; n.image.save()
        print('IMG', role, n.image.name, n.image.size[:])
