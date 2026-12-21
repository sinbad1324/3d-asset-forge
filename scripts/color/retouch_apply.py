# Blender: put recoloured PBR images on the rigged spider, metallic 0, export GLB + .blend
# blender -b rig.blend --python retouch_apply.py -- dir out.glb
import bpy, sys, os
d, dst = sys.argv[sys.argv.index('--') + 1:][:2]
mat = [x for x in bpy.data.objects if x.type == 'MESH'][0].data.materials[0]
for n in mat.node_tree.nodes:
    if n.type == 'TEX_IMAGE' and n.image:
        role = 'base' if any('Base Color' in l.to_socket.name for l in n.outputs[0].links) else 'mr'
        img = bpy.data.images.load(os.path.join(d, f'{role}_new.png'))
        img.colorspace_settings.name = 'sRGB' if role == 'base' else 'Non-Color'
        img.pack(); n.image = img
    if n.type == 'BSDF_PRINCIPLED':
        n.inputs['Metallic'].default_value = 0.0
for o in bpy.context.scene.objects:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', export_animations=True, export_nla_strips=True,
                          export_skins=True, export_def_bones=True)
bpy.ops.wm.save_as_mainfile(filepath=dst.rsplit('.', 1)[0] + '.blend')
print('EXPORTED', dst)
