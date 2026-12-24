# Blender: -- model.glb skin_dir out.glb profile.json [head.glb]     puts the skin of color/animal_skin.py on the animal, lengthens the neck, changes the head, adds the claws (references/animal.md)
# Without head.glb the generated head stays. head.glb looks at +X, about 2 units long. Result: +X forward, ground 0. model.glb = the file given to animal_skin.py.
import bpy, bmesh, json, math, os, sys, numpy as np; from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--')+1:]; src, skin, dst, prof = [os.path.abspath(x) for x in a[:4]]; C = json.load(open(prof, encoding='utf8')); head = os.path.abspath(a[4]) if len(a) > 4 else None; bpy.ops.wm.read_factory_settings(use_empty=True)
def load(f):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); new = [x for x in bpy.data.objects if x not in old and x.type == 'MESH']; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in new]; bpy.context.view_layer.objects.active = new[0]; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.make_single_user(type='SELECTED_OBJECTS', object=True, obdata=True); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); return new
def material(name, rough, color=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = 0
    if color: b.inputs['Base Color'].default_value = (*color, 1)
    return m, m.node_tree, b
step = lambda x, a, b: (lambda t: t*t*(3-2*t))(min(1, max(0, (x-a)/(b-a))))
B = load(src)[0]; B.name = 'Body'; B.data.transform(Matrix.Rotation(math.radians(-C['front']), 4, 'Z')); z = [v.co.z for v in B.data.vertices]; B.data.transform(Matrix.Scale(1/(max(z)-min(z)), 4) @ Matrix.Translation((0, 0, -min(z))))
if 'neck' in C:
    for v in B.data.vertices: w = step(v.co.z, *C['neck']['z'])*step(v.co.x, *C['neck']['x']); v.co.z += C['neck']['raise']*w; v.co.x += C['neck']['forward']*w
if head:
    k = C['cut']; bm = bmesh.new(); bm.from_mesh(B.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); total = len(bm.verts)
    for at, no in ((k['at'], k['normal']), ((0, 0, k['top']), (0, 0, 1))): bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=at, plane_no=no, clear_outer=True)      # second cut: spikes that would come out of the new skull
    seen, body = set(), []
    for v in bm.verts:      # horns of the old head are loose now: only the biggest piece stays
        if v in seen: continue
        part = [v]; seen.add(v)
        for x in part:
            for e in x.link_edges:
                y = e.other_vert(x)
                if y not in seen: seen.add(y); part.append(y)
        body = max(body, part, key=len)
    if not .5*total < len(body) < total: sys.exit(f'REFUSED: the cut leaves {len(body)} points of {total}: check "cut" and "front"')
    keep = set(body); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in keep], context='VERTS'); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); bm.to_mesh(B.data); bm.free(); print('HEAD cut off,', total-len(body), 'points')
for p in B.data.polygons: p.use_smooth = True
m, nt, b = material('Skin', .62)
for f, cs in (('color.png', 'sRGB'), ('normal.png', 'Non-Color')):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(skin, f)); t.image.colorspace_settings.name = cs
    if cs == 'sRGB': nt.links.new(t.outputs[0], b.inputs['Base Color'])
    else: q = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], q.inputs['Color']); nt.links.new(q.outputs[0], b.inputs['Normal'])
B.data.materials.clear(); B.data.materials.append(m)
if head:
    h = C['head']; M = Matrix.Translation(h['at']) @ Matrix.Rotation(math.radians(h['pitch']), 4, 'Y') @ Matrix.Scale(h['size'], 4) @ Matrix.Translation(-Vector(h['neck_in_head']))
    for o in load(head):
        o.data.transform(M)
        for s in o.data.materials:
            for x in s.node_tree.nodes:
                if x.type == 'BSDF_PRINCIPLED':
                    for i, val in (('Metallic', 0), ('Roughness', .62)): [s.node_tree.links.remove(l) for l in list(x.inputs[i].links)]; x.inputs[i].default_value = val
c = C['claw']; L, R = c['length'], c['radius']; cm = material('Claw', .5, c['color'])[0]; K, J = 7, 10
for i, t in enumerate(np.load(os.path.join(skin, 'claws.npy'))):      # one curved cone per toe, its foot hidden inside the toe
    f = Vector(t[3:6]); side = Vector((-f.y, f.x, 0)); p0 = Vector(t[:3])-f*.17*L; mid = lambda s: p0+f*L*s+Vector((0, 0, L*(.14*math.sin(s*2.2)-.23*s*s))); vs = [mid(r/K)+(side*math.cos(j*2*math.pi/J)+Vector((0, 0, 1))*math.sin(j*2*math.pi/J))*R*(1-r/K)**.75 for r in range(K) for j in range(J)]+[mid(1)]; low = min(v.z for v in vs); vs = [v+Vector((0, 0, max(0, .001-low))) for v in vs]
    fs = [(r*J+j, r*J+(j+1) % J, (r+1)*J+(j+1) % J, (r+1)*J+j) for r in range(K-1) for j in range(J)]+[((K-1)*J+j, (K-1)*J+(j+1) % J, K*J) for j in range(J)]+[tuple(range(J))[::-1]]; me = bpy.data.meshes.new('Claw'); me.from_pydata(vs, [], fs); q = bmesh.new(); q.from_mesh(me); bmesh.ops.recalc_face_normals(q, faces=q.faces); q.to_mesh(me); q.free(); me.materials.append(cm); [setattr(x, 'use_smooth', True) for x in me.polygons]; bpy.context.scene.collection.objects.link(bpy.data.objects.new(f'Claw_{i+1}', me))
print('ANIMAL done', sum(len(p.vertices)-2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons), 'triangles'); bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB')
