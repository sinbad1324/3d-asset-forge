# Called by finish.py. Blender: -- in.glb light.glb heavy_out.glb triangles lean pedestal(0|1)
# lean = degrees the object leans towards the viewer (Pixal3D keeps the slant of the camera): both files come out straight. pedestal 1 = its widest ring is its sole: what hangs under it is cut, nobody looks from below.
# What cannot be seen from outside is removed before the triangles are counted: a hollow pedestal spent most of them inside and came out in shreds.
import bpy, bmesh, sys, math, numpy as np; from mathutils import Matrix, Vector; from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--')+1:]; T = int(a[3]); lean, pedestal = float(a[4]), a[5] == '1'; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); o = [x for x in bpy.data.objects if x.type == 'MESH'][0]; bpy.context.view_layer.objects.active = o; o.select_set(True); m = o.matrix_world.copy(); o.parent = None; o.matrix_world = Matrix(); o.data.transform(m)
if o.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()
def edit(f): bm = bmesh.new(); bm.from_mesh(o.data); r = f(bm); bm.to_mesh(o.data); bm.free(); return r
edit(lambda bm: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6))
o.data.transform(Matrix.Rotation(-math.radians(lean), 4, 'X'))
v = np.array([x.co[:] for x in o.data.vertices]); e = np.linspace(v[:, 1].min(), v[:, 1].max(), 9); q = [v[(v[:, 1] >= i) & (v[:, 1] <= j), 2] for i, j in zip(e, e[1:])]; q = np.array([x.min() if len(x) else np.nan for x in q])
print('SOLE still leans %.0f degrees, if its underside is flat (else ignore this)' % math.degrees(math.atan(np.nanmedian(np.diff(q))/(e[1]-e[0]))))
if pedestal:
    v = np.array([x.co[:] for x in o.data.vertices]); c = (v.max(0)+v.min(0))/2; r = np.hypot(v[:, 0]-c[0], v[:, 1]-c[1]); w = v[abs(v[:, 0]-c[0]) > .97*abs(v[:, 0]-c[0]).max()]; z = w[:, 2].min(); print('SOLE cut at', round(z, 3), 'lowest was', v[:, 2].min().round(3))
    edit(lambda bm: bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, 0, z-.004), plane_no=(0, 0, 1), clear_inner=True))
for p in o.data.polygons: p.use_smooth = True
bpy.ops.export_scene.gltf(filepath=a[2], export_format='GLB', use_selection=True)
def light(n): k = o.modifiers.new('d', 'DECIMATE'); k.ratio = min(1, n/len(o.data.polygons)); bpy.ops.object.modifier_apply(modifier='d')
light(T*5); g = math.pi*(3-5**.5); D = [Vector((math.cos(i*g)*math.sqrt(1-(1-2*(i+.5)/48)**2), math.sin(i*g)*math.sqrt(1-(1-2*(i+.5)/48)**2), 1-2*(i+.5)/48)) for i in range(48)]
if pedestal: D = [d for d in D if d.z > -.05]
def hidden(bm):
    t = BVHTree.FromBMesh(bm); keep = {f for f in bm.faces if any(d.dot(f.normal) > .15 and t.ray_cast(f.calc_center_median()+f.normal*2e-4, d)[0] is None for d in D)}
    for _ in range(1): keep |= {g for f in keep for v in f.verts for g in v.link_faces}      # and their neighbours: a face can be half in a crevice
    bad = [f for f in bm.faces if f not in keep]; n = len(bm.faces); bmesh.ops.delete(bm, geom=bad, context='FACES'); return len(bad), n
print('HIDDEN removed %d of %d' % edit(hidden)); light(T); print('LOW', len(o.data.polygons))
# New UV, and the colour painted again from the heavy model: lightening drags the old UV over the empty white of the picture, white triangles all over the petals.
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT'); bpy.ops.import_scene.gltf(filepath=a[2]); hi = [x for x in bpy.context.selected_objects if x.type == 'MESH'][0]; sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1
P = lambda m: next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); hm = hi.data.materials[0]; ht = hm.node_tree; em = ht.nodes.new('ShaderNodeEmission'); ht.links.new(em.outputs[0], next(n for n in ht.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
m = bpy.data.materials.new('part'); m.use_nodes = True; o.data.materials.clear(); o.data.materials.append(m); t = m.node_tree; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); hi.select_set(True); bpy.context.view_layer.objects.active = o; diag = o.dimensions.length
def bake(name, sock, size, color):
    k = P(hm).inputs[sock]; [ht.links.remove(l) for l in list(em.inputs['Color'].links)]
    if k.links: ht.links.new(k.links[0].from_socket, em.inputs['Color'])
    else: v = k.default_value; em.inputs['Color'].default_value = v if color else (v, v, v, 1)
    i = bpy.data.images.new(name, size, size); i.colorspace_settings.name = 'sRGB' if color else 'Non-Color'; n = t.nodes.new('ShaderNodeTexImage'); n.image = i; t.nodes.active = n
    bpy.ops.object.bake(type='EMIT', use_selected_to_active=True, cage_extrusion=.008*diag, max_ray_distance=.03*diag, margin=16); i.pack(); t.links.new(n.outputs[0], P(m).inputs[sock])
bake('colour', 'Base Color', 4096, True); bake('rough', 'Roughness', 2048, False); bake('metal', 'Metallic', 2048, False); bpy.data.objects.remove(hi); o.select_set(True); bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', use_selection=True)
