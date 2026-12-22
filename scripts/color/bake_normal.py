# Put back the relief lost by the 40,000-face texture stage: bake a normal map from <part>_shape.glb onto <part>.glb.
# Blender: -- part_shape.glb part.glb out.glb [size=2048] [strength=1.0] [smooth=12] [core=2]     (faces: core=3)     CPU, no GPU memory needed.
import bpy, sys, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--')+1:]; hi_p, lo_p, out = a[:3]; opt = dict(x.split('=') for x in a[3:]); size = int(opt.get('size', 2048)); strength = float(opt.get('strength', 1)); smooth = int(opt.get('smooth', 12)); core = float(opt.get('core', 2))
bpy.ops.wm.read_factory_settings(use_empty=True)
def load(p):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); o = [x for x in bpy.data.objects if x not in old and x.type == 'MESH']; assert len(o) == 1, f'{p}: {len(o)} meshes, 1 expected'
    o = o[0]; m = o.matrix_world.copy(); o.parent = None; o.data.transform(m); o.matrix_world = Matrix(); return o
hi, lo = load(hi_p), load(lo_p); C = lambda o: np.array([v.co for v in o.data.vertices]); H, L = C(hi), C(lo)
s = np.ptp(L, axis=0)/np.ptp(H, axis=0); assert np.ptp(s) < .03, f'different proportions, not the same part? {s}'     # same frame up to scale and offset
hi.data.transform(Matrix.Translation(Vector(((L.max(0)+L.min(0))/2).tolist())) @ Matrix.Scale(float(s.mean()), 4) @ Matrix.Translation(Vector((-(H.max(0)+H.min(0))/2).tolist())))
t = BVHTree.FromPolygons([v.co for v in lo.data.vertices], [p.vertices for p in lo.data.polygons]); diag = float(np.linalg.norm(np.ptp(L, axis=0)))
d = np.array([t.find_nearest(Vector(v.tolist()))[3] for v in C(hi)[::max(1, len(H)//20000)]])/diag; print('BAKE gap shape/textured: median %.5f p99 %.5f of the size' % (np.median(d), np.percentile(d, 99))); assert np.percentile(d, 95) < .02, 'the two meshes do not match'
if smooth: m = hi.modifiers.new('s', 'SMOOTH'); m.factor = .5; m.iterations = smooth; bpy.context.view_layer.objects.active = hi; bpy.ops.object.modifier_apply(modifier='s')   # removes the ripples of the generator's voxel grid
for o in (hi, lo):
    for p in o.data.polygons: p.use_smooth = True
mat = lo.data.materials[0]; nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); im = bpy.data.images.new('normal', size, size, alpha=False); im.colorspace_settings.name = 'Non-Color'
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = im; nt.nodes.active = tex
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1; sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = diag*.006; sc.render.bake.max_ray_distance = diag*.015; sc.render.bake.margin = 8
for o in bpy.data.objects: o.select_set(o in (hi, lo))
bpy.context.view_layer.objects.active = lo; bpy.ops.object.bake(type='NORMAL')
px = np.empty(size*size*4, np.float32); im.pixels.foreach_get(px); q = px.reshape(-1, 4)[:, :3]*2-1; used = np.linalg.norm(q, axis=1) > .5; tilt = np.degrees(np.arcsin(np.clip(np.linalg.norm(q[used, :2], axis=1), 0, 1))); bad = (q[used, 2] < .2).mean()*100
print('BAKE relief: median tilt %.1f deg, p95 %.1f, broken texels %.2f %%' % (np.median(tilt), np.percentile(tilt, 95), bad)); assert np.percentile(tilt, 95) > 1, 'flat normal map: nothing was baked'
fix = np.zeros(len(q), bool); fix[np.where(used)[0][q[used, 2] < .2]] = True; r = px.reshape(-1, 4); r[fix | ~used, :3] = (.5, .5, 1)     # rays that hit the wrong surface become flat
if core:                       # slopes under `core` degrees are the generator's ripples, not detail: fade them out, keep everything above 3x
    q = r[:, :3]*2-1; t = np.clip((np.linalg.norm(q[:, :2], axis=1)-np.sin(np.radians(core)))/(np.sin(np.radians(3*core))-np.sin(np.radians(core))), 0, 1); q[:, :2] *= (t*t*(3-2*t))[:, None]; q[:, 2] = np.sqrt(np.clip(1-(q[:, :2]**2).sum(1), 0, 1)); r[:, :3] = q*.5+.5
im.pixels.foreach_set(px); im.update(); im.pack()
nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = strength; nt.links.new(tex.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bsdf.inputs['Normal'])
bpy.data.objects.remove(hi); bpy.ops.export_scene.gltf(filepath=out, export_format='GLB'); print('BAKE done', out)
