# Blender: make a Roblox-ready copy of a rigged model.
#  1. export the rest-pose mesh, 2. texture-aware QEM decimation in MeshLab (keeps UV seams intact),
#  3. re-import, transfer skin weights from the full mesh, 4. export FBX + GLB + SurfaceAppearance maps (1024 px).
# blender -b rigged.blend --python roblox_export.py -- out_dir name [max_tris]
import bpy, sys, os, subprocess, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
out, name = a[0], a[1]
max_tris = int(a[2]) if len(a) > 2 else 19000          # Roblox MeshPart limit is 20,000 triangles
os.makedirs(out, exist_ok=True)
PY_DEFAULT = os.environ.get('HUNYUAN_DIR', os.path.expanduser('~/Documents/hunyuan3d'))+'/.venv/Scripts/python.exe'   # has pymeshlab
VENV_PY = os.environ.get('PYVENV', PY_DEFAULT)

src = [o for o in bpy.data.objects if o.type == 'MESH'][0]
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
mat = src.data.materials[0]

# 1. rest-pose mesh out (armature modifier off so we get the bind pose)
for m in src.modifiers:
    m.show_viewport = False
for o in bpy.context.scene.objects:
    o.select_set(o == src)
bpy.context.view_layer.objects.active = src
import shutil, tempfile
plain = next(d for d in (tempfile.gettempdir(), os.environ.get('PUBLIC', 'C:/Users/Public'), os.environ.get('PROGRAMDATA', 'C:/ProgramData')) if d.isascii())      # pymeshlab and OpenCV refuse every path with an accent, even a relative one
tmp = tempfile.mkdtemp(prefix='roblox_', dir=plain); full_obj = os.path.join(tmp, '_full.obj'); low_obj = os.path.join(tmp, '_low.obj')
bpy.ops.wm.obj_export(filepath=full_obj, export_selected_objects=True, export_uv=True, export_normals=False,
                      export_materials=False, apply_modifiers=False, forward_axis='Y', up_axis='Z')
for m in src.modifiers:
    m.show_viewport = True

# 2. texture-preserving decimation (pymeshlab in the project venv)
code = f'''
import pymeshlab
ms = pymeshlab.MeshSet(); ms.load_new_mesh(r"{full_obj}")
ms.meshing_decimation_quadric_edge_collapse_with_texture(targetfacenum={max_tris}, qualitythr=0.5,
    preserveboundary=True, optimalplacement=True, preservenormal=True, planarquadric=True)
ms.save_current_mesh(r"{low_obj}", save_wedge_texcoord=True, save_vertex_normal=False)
print("FACES", ms.current_mesh().face_number())
'''
r = subprocess.run([VENV_PY, '-c', code], capture_output=True, text=True)
print(r.stdout.strip(), r.stderr[-500:])
assert r.returncode == 0

# 3. import, weights from the full mesh, rig it
bpy.ops.wm.obj_import(filepath=low_obj, forward_axis='Y', up_axis='Z')
low = bpy.context.selected_objects[0]; src.name = name+'_full'; low.name = name      # free the name first, or Blender adds .001
low.data.materials.clear(); low.data.materials.append(mat)
for g in src.vertex_groups:
    low.vertex_groups.new(name=g.name)
dt = low.modifiers.new('DT', 'DATA_TRANSFER')
dt.object = src; dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}
dt.vert_mapping = 'POLYINTERP_NEAREST'; dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
for m in src.modifiers:
    m.show_viewport = False    # transfer from the bind pose
bpy.context.view_layer.objects.active = low
bpy.ops.object.modifier_apply(modifier='DT')
bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)   # Roblox: max 4 influences
bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
bpy.ops.object.mode_set(mode='OBJECT')
low.parent = arm; low.matrix_parent_inverse = arm.matrix_world.inverted()      # a moved or turned skeleton must not move the mesh twice
low.modifiers.new('Armature', 'ARMATURE').object = arm
bpy.ops.object.shade_smooth()
bpy.data.objects.remove(src)
low.data.calc_loop_triangles()
tris = len(low.data.loop_triangles)
assert tris <= 20000, tris
assert all(len(v.groups) for v in low.data.vertices), 'unweighted vertex'
print('TRIS', tris)
shutil.rmtree(tmp)

# 4. SurfaceAppearance maps
def save(arr, fname, colorspace):
    im = bpy.data.images.new(fname, 1024, 1024, alpha=False)
    im.colorspace_settings.name = colorspace
    im.pixels[:] = arr.ravel(); im.filepath_raw = os.path.join(out, fname); im.file_format = 'PNG'; im.save()
    print('MAP', fname)
def feeds(n): return set().union(*({l.to_socket.name} if l.to_node.type == 'BSDF_PRINCIPLED' else feeds(l.to_node) for o in n.outputs for l in o.links))      # inputs of the material reached by a texture, also through a mix or a tint
for n in mat.node_tree.nodes:
    if n.type != 'TEX_IMAGE' or not n.image:
        continue
    to = feeds(n)
    if not to & {'Base Color', 'Roughness', 'Metallic'}: print('MAP ignored (normal, occlusion...):', n.image.name); continue
    img = n.image.copy(); img.scale(1024, 1024)
    px = np.array(img.pixels[:], dtype=np.float32).reshape(1024, 1024, 4)
    if 'Base Color' in to:
        save(px, f'{name}_color.png', 'sRGB')
    else:  # glTF packed: G = roughness, B = metallic -> two greyscale maps
        for ch, socket, fname in ((1, 'Roughness', f'{name}_roughness.png'), (2, 'Metallic', f'{name}_metalness.png')):
            if socket not in to: continue      # a separate grey picture has the same value in every channel
            g = np.repeat(px[..., ch:ch + 1], 3, axis=2); g = np.concatenate([g, np.ones_like(g[..., :1])], 2)
            save(g, fname, 'Non-Color')

for o in bpy.context.scene.objects:
    o.select_set(o in (low, arm))
bpy.ops.export_scene.fbx(filepath=os.path.join(out, f'{name}.fbx'), use_selection=True, add_leaf_bones=False,
                         bake_anim=True, bake_anim_use_nla_strips=True, bake_anim_use_all_actions=False,
                         path_mode='COPY', embed_textures=True, apply_scale_options='FBX_SCALE_ALL')
bpy.ops.export_scene.gltf(filepath=os.path.join(out, f'{name}.glb'), export_format='GLB', export_animations=True,
                          export_nla_strips=True, export_skins=True, export_def_bones=True, use_selection=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f'{name}.blend'))
print('EXPORTED', out)
