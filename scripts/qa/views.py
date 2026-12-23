# One sheet to compare a model with its reference pictures. Row 1: the references. Row 2: front, three-quarter, profile, back, top. Row 3: the same in clay.
# Blender: -- model.glb sheet.png [reference.png ...] [turn=0]      turn = degrees to add when the model does not face -Y. Look at it yourself, then send it to agy.
import bpy, sys, os, math, shutil, tempfile, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]; opt = dict(x.split('=') for x in a if x.startswith('turn=')); model, out, *refs = [x for x in a if not x.startswith('turn=')]; S = 480; turn = math.radians(float(opt.get('turn', 0)))
VIEWS = ((0, 5), (-40, 12), (-90, 5), (180, 5), (0, 89)); assert len(refs) <= len(VIEWS), 'five reference pictures at most'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=model, disable_bone_shape=True); sc = bpy.context.scene; ms = [o for o in sc.objects if o.type == 'MESH' and not o.hide_render]; assert ms, 'no mesh in '+model
P = np.array([(o.matrix_world @ Vector(c))[:] for o in ms for c in o.bound_box]); mid = Vector((P.min(0)+P.max(0))/2); dx, dy, dz = np.ptp(P, axis=0).tolist(); size = max(math.hypot(dx, dy), dz)      # seen from the corner a model is wider than its box
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = S; sc.view_settings.view_transform = 'Standard'; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.6, .6, .62, 1)
sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sun.data.energy = 2; sun.data.use_shadow = False; sc.collection.objects.link(sun); cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = size*1.06; cam.data.clip_start = size*.01; cam.data.clip_end = size*10; sc.collection.objects.link(cam); sc.camera = cam
def pixels(path): i = bpy.data.images.load(path); k = S/max(i.size); i.scale(max(1, round(i.size[0]*k)), max(1, round(i.size[1]*k))); p = np.empty(i.size[0]*i.size[1]*4, np.float32); i.pixels.foreach_get(p); return p.reshape(i.size[1], i.size[0], 4)
rows = (1 if refs else 0)+2; sheet = np.ones((rows*S, len(VIEWS)*S, 4), np.float32)*np.array([.8, .8, .8, 1], np.float32)
def put(p, row, col): h, w_ = p.shape[:2]; y, x = (rows-1-row)*S+(S-h)//2, col*S+(S-w_)//2; k = p[..., 3:]; sheet[y:y+h, x:x+w_, :3] = p[..., :3]*k+sheet[y:y+h, x:x+w_, :3]*(1-k)
for i, r in enumerate(refs): put(pixels(os.path.abspath(r)), 0, i)
clay = bpy.data.materials.new('clay'); clay.use_nodes = True; clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.55, .55, .55, 1); tmp = tempfile.mkdtemp()
for row in (rows-2, rows-1):
    if row == rows-1:
        for o in ms: o.data.materials.clear(); o.data.materials.append(clay)
        w.node_tree.nodes['Background'].inputs[0].default_value = (.09, .09, .1, 1); sun.data.energy = 3      # light from the side on a dark ground: shows the relief
    for col, (az, el) in enumerate(VIEWS):
        r, e = math.radians(az)+turn, math.radians(el); d = Vector((math.sin(r)*math.cos(e), -math.cos(r)*math.cos(e), math.sin(e))); cam.location = mid+d*size*3; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); q = (-d).to_track_quat('-Z', 'Y'); l = d if row < rows-1 else d+q @ Vector((-.9, .7, 0)); sun.rotation_euler = l.to_track_quat('Z', 'Y').to_euler()
        sc.render.filepath = f'{tmp}/{row}{col}.png'; bpy.ops.render.render(write_still=True); put(pixels(sc.render.filepath), row, col)
i = bpy.data.images.new('sheet', len(VIEWS)*S, rows*S); i.pixels.foreach_set(sheet.ravel()); i.filepath_raw = os.path.abspath(out); i.file_format = 'PNG'; i.save(); shutil.rmtree(tmp); print('VIEWS', len(VIEWS), 'sides of', os.path.basename(model), 'size', [round(x, 3) for x in (dx, dy, dz)])
