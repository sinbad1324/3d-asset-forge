# Blender CLI: OBJ (with MTL/PBR maps) -> GLB.  blender -b --python obj2glb.py -- in.obj out.glb
import bpy, sys, os
src, dst = map(os.path.abspath, sys.argv[sys.argv.index('--') + 1:][:2])      # with a relative path Blender loses the textures and writes a WHITE model
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=src)
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.shade_smooth()
lost = [i.name for i in bpy.data.images if not i.size[0]]; assert bpy.data.images and not lost, f'the model would be white, textures not found: {lost or "none in the OBJ"}'
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_image_format='AUTO')
