# Pictures of an ANIMATED model. Blender: -- model.glb out_prefix angles(e.g. -35,-90,180) frames(0 = all) [bone=Head] [scale=2.5]
# bone=Head scale=0.39 gives face close-ups that follow the head: always do it, next to the reference.
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]; opt = dict(x.split('=') for x in a[4:]); bone = opt.get('bone'); scale = float(opt.get('scale', 2.5))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30; bpy.ops.import_scene.gltf(filepath=a[0]); sc = bpy.context.scene; rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
sc.render.engine = 'BLENDER_EEVEE'; sc.render.resolution_x = sc.render.resolution_y = 480; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .62, .64, 1)
s = bpy.data.lights.new('s', 'SUN'); s.energy = 2; so = bpy.data.objects.new('s', s); so.rotation_euler = (.8, .1, -.5); sc.collection.objects.link(so)
if not bone: bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -1.003))
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = scale; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
n = round(max(x.frame_range[1] for x in bpy.data.actions)); k = int(a[3]); frames = range(n) if k == 0 else [round(i*n/k) for i in range(k)]
for v in a[2].split(','):
    r = math.radians(float(v)); d = Vector((math.sin(r), -math.cos(r), 0 if bone else .12))
    for i, f in enumerate(frames):
        sc.frame_set(f); c = rig.matrix_world @ rig.pose.bones[bone].head + Vector((0, 0, scale*.08)) if bone else Vector()
        co.location = c+d*8; co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'{a[1]}_{v}_{i:03d}.png'; bpy.ops.render.render(write_still=True)
print('SHOTS', len(frames), 'frames per angle')
