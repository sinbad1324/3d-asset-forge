# Blender CLI: OBJ (with MTL/PBR maps) -> GLB.  blender -b --python obj2glb.py -- in.obj out.glb
import bpy, sys
src, dst = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=src)
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.shade_smooth()
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_image_format='AUTO')
