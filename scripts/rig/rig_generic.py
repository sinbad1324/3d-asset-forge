# blender -b --factory-startup --python rig_generic.py -- in.glb profile.json out_prefix
# Generic insect rig from a species profile (raw frame: head -X, up +Z). Output frame: head toward glTF -Z, feet on Y=0.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from weights_generic import compute_weights
import bmesh

src, prof_path, pre = sys.argv[sys.argv.index('--') + 1:][:3]
prof = json.load(open(prof_path))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in bpy.context.scene.objects: o.select_set(o.type == 'MESH')
bpy.context.view_layer.objects.active = ms[0]
if len(ms) > 1: bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active; obj.parent = None
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
    if o.type == 'EMPTY': bpy.data.objects.remove(o)
obj.name = 'Body'
if prof.get('pre_rot_z'):   # bring the raw mesh to the common frame (head -X) before landmarks/weights
    obj.data.transform(Matrix.Rotation(math.radians(prof['pre_rot_z']), 4, 'Z')); obj.data.update()
V = np.array([v.co[:] for v in obj.data.vertices])
F = np.array([p.vertices[:] for p in obj.data.polygons if len(p.vertices) == 3])
if prof.get('p3sam', {}).get('dump'):   # step 1 of the P3-SAM flow: Blender has no scipy, so labels are computed outside (p3_prepare.py)
    np.savez(prof['p3sam']['dump'], V=V, F=F); sys.exit(0)
RIGID = prof.get('rigid', False)
names, W, _, keep, aux = compute_weights(V, F, prof, cut=False if RIGID else None)
assert len(F) == len(obj.data.polygons), 'mesh must be all triangles'
part_range = {}
if RIGID:   # separate the model into one closed piece per bone (joints overlap a little); each piece follows its bone 100 %
    from rigid_split import build_rigid
    dst, part_range, ncap = build_rigid(obj, V, F, prof, aux)
    bmesh.ops.triangulate(dst, faces=dst.faces[:])
    obj.data.clear_geometry(); dst.to_mesh(obj.data); dst.free(); obj.data.update()
    print('RIGID pieces', len(part_range), 'verts', len(obj.data.vertices), 'faces', len(obj.data.polygons), 'caps', ncap)
S = prof['scale']; zmin = prof['zmin']
M = Matrix.Translation((0, 0, -S * zmin)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z') @ Matrix.Scale(S, 4)
obj.data.transform(M); obj.data.update()
T = lambda p: M @ Vector(p)

arm_data = bpy.data.armatures.new('InsectRig'); arm = bpy.data.objects.new('InsectRig', arm_data)
bpy.context.scene.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT'); eb = arm_data.edit_bones
for b in prof['bones']:
    e = eb.new(b['name']); e.head = T(b['head']); e.tail = T(b['tail']); e.use_deform = b.get('deform', True)
    if (e.tail - e.head).length < 0.03: e.tail = e.head + Vector((0, 0, 0.03))
    if b['parent']:
        e.parent = eb[b['parent']]; e.use_connect = bool(b.get('connect', False))
bpy.ops.object.mode_set(mode='OBJECT')
deform = {b['name'] for b in prof['bones'] if b.get('deform', True)}
assert set(names) <= deform, set(names) - deform
if RIGID:
    for b, (a, c) in part_range.items(): obj.vertex_groups.new(name=b).add(list(range(a, c)), 1.0, 'REPLACE')
else:
    for j, n in enumerate(names):
        idx = np.where(W[:, j] > 1e-4)[0]
        if len(idx) == 0: continue
        vg = obj.vertex_groups.new(name=n)
        for vi in idx: vg.add([int(vi)], float(W[vi, j]), 'REPLACE')
    if (~keep).any():   # remove contact-bridge triangles (vertex groups follow the surviving vertices)
        import bmesh
        bm = bmesh.new(); bm.from_mesh(obj.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.where(~keep)[0]], context='FACES')
        bm.to_mesh(obj.data); bm.free(); obj.data.update()
obj.parent = arm; obj.modifiers.new('Armature', 'ARMATURE').object = arm
bpy.context.view_layer.update()
print('RIG bones', len(arm_data.bones), 'deform', sum(b.use_deform for b in arm_data.bones), 'verts', len(V),
      'bbox', [round(x, 2) for x in obj.dimensions], 'maxinfl', 1 if RIGID else int((W > 0).sum(1).max()))
bpy.ops.wm.save_as_mainfile(filepath=pre + '.blend')
bpy.ops.export_scene.gltf(filepath=pre + '.glb', export_format='GLB', export_skins=True, export_animations=False, export_yup=True)
print('RIG done', pre)
