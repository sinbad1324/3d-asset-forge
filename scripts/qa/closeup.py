import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=a[0], disable_bone_shape=True)      # a rigged file otherwise brings a hidden sphere that spoils every measure
ms = [o for o in sc.objects if o.type == 'MESH']
pts = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
top = max(p.z for p in pts); h = top - min(p.z for p in pts)
hd = [p for p in pts if p.z > top - 0.14*h]
c = sum(hd, Vector()) / len(hd)
print('HEAD verts', len(hd), 'of', len(pts), 'height', round(h, 3))
if a[2] == 'clay':
    m = bpy.data.materials.new('c'); m.use_nodes = True
    for o in ms: o.data.materials.clear(); o.data.materials.append(m)
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.6,.6,.6,1); sc.world = w
sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sun.data.energy = 2; sc.collection.objects.link(sun)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); cam.data.type = 'ORTHO'; cam.data.clip_start = h*.01; cam.data.ortho_scale = 0.24*h; sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 8
sc.render.resolution_x = sc.render.resolution_y = 640
off = float(a[3]) if len(a) > 3 else 0
full = len(a) > 4
if full: c = sum((Vector(p) for p in (max(pts, key=lambda p: p.z), min(pts, key=lambda p: p.z))), Vector())/2; cam.data.ortho_scale = 1.1*h
if full and ',' in a[4]:  # 'z,size' = any zone, as fractions of the height (torso: 0.72,0.36)
    zf, sf = map(float, a[4].split(',')); c.z = top - h + zf*h; cam.data.ortho_scale = sf*h
for i, ang in enumerate((off-45, off, off+45)):
    t0=0
    d = Vector((math.sin(math.radians(ang)), -math.cos(math.radians(ang)), 0.05)).normalized()
    cam.location = c + d*3; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sun.rotation_euler = cam.rotation_euler
    sc.render.filepath = f'{a[1]}_{i}.png'; bpy.ops.render.render(write_still=True)
