import os
# blender -b file.blend --python render_anim.py -- out_prefix action frame1 frame2 ...
import bpy, sys, mathutils
a = sys.argv[sys.argv.index('--') + 1:]; out, act, frames = a[0], a[1], [int(x) for x in a[2:]]
sc = bpy.context.scene; arm = bpy.data.objects['SpiderRig']
for t in arm.animation_data.nla_tracks: t.mute = (t.name != act)
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x = sc.render.resolution_y = 512
w = bpy.data.worlds.new('w'); sc.world = w; w.color = (0.5, 0.5, 0.52)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (2.2 * (-1 if os.environ.get('MIRROR') else 1), -2.6, 1.9); cam.rotation_euler = (mathutils.Vector((0, 0, -0.1)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
l = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); l.data.energy = 4; l.rotation_euler = (0.6, 0.3, 0.4); sc.collection.objects.link(l)
for f in frames:
    sc.frame_set(f); sc.render.filepath = f'{out}_{f:03d}.png'; bpy.ops.render.render(write_still=True)
