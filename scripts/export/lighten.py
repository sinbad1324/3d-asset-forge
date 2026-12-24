# Light copy of an assembled model. Blender: -- in.glb out.glb max_tris texture_px
import bpy, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import clips
a, b, T, px = sys.argv[sys.argv.index('--')+1:]; T, px = int(T), int(px)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a)
obs = [o for o in bpy.data.objects if o.type == 'MESH']; tri = lambda o: sum(len(p.vertices)-2 for p in o.data.polygons)
twins = {}
for o in obs: twins.setdefault(o.data.name, []).append(o)      # copied parts (24 arms, feathers) share one mesh: work once on it, then give it back to all
for g in twins.values(): g[0].data = g[0].data.copy(); clips.sew(g[0])
def share():
    for g in twins.values():
        for o in g[1:]: o.data = g[0].data
share(); first = {g[0] for g in twins.values()}
heavy = [o for o in obs if tri(o) > 5000]; rest = sum(tri(o) for o in obs if o not in heavy)
w = {o: tri(o)*(2 if o.name in ('Head', 'Legs') else 1) for o in heavy}; tot = sum(w.values())
assert T > rest+500*len(heavy), 'budget too small: %d triangles are in small parts that are never reduced' % rest
for o in heavy:                                        # face and legs (bending) keep twice the density
    if o not in first: continue
    r = min(1, (T-rest)*w[o]/tot/tri(o)); o.data = o.data.copy(); bpy.context.view_layer.objects.active = o; m = o.modifiers.new('d', 'DECIMATE'); m.ratio = r; bpy.ops.object.modifier_apply(modifier='d')
share()
for im in bpy.data.images:
    if im.size[0] > px: im.scale(px, px); im.pack()
print('LIGHT', sum(tri(o) for o in obs), 'triangles'); assert sum(tri(o) for o in obs) <= T*1.05
bpy.ops.export_scene.gltf(filepath=b, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=88)
