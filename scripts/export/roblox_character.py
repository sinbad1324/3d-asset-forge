# Roblox copy of a character made of many skinned parts: ONE skinned mesh under 20,000 triangles, ONE atlas (4 maps), one FBX per clip.
# Blender: -- rigged.glb high.glb out_dir Name [tris=19000] [size=2048] [height=5.5]      CPU only, about 1-2 min.
# high.glb = the full model with the same part names (build_*.py output). Each part is baked from its own high part only, so armour never prints onto cloth.
import bpy, sys, os, math, time, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import clips
a = sys.argv[sys.argv.index('--')+1:]; src, high, out, name = a[:4]; opt = dict(x.split('=') for x in a[4:]); T, SIZE, HEIGHT = int(opt.get('tris', 19000)), int(opt.get('size', 2048)), float(opt.get('height', 5.5)); os.makedirs(out, exist_ok=True)
DENSE = {'Head': 1.7, 'Body': 1.3, 'Coat': 1.3, 'Arm_': 1.3, 'Legs': 1.6, 'Forearm': 1.3}; TEXEL = {'Head': 1.6}         # shares of triangles and of texture
MARGIN = max(2, SIZE//256); t0 = time.time(); sc = None
def sel(obs):
    for o in bpy.data.objects: o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]
tri = lambda o: sum(len(p.vertices)-2 for p in o.data.polygons); share = lambda d, n: next((v for k, v in d.items() if n.startswith(k)), 1)
rig, low = clips.load(src); sc = bpy.context.scene; rig.data.pose_position = 'REST'; low.sort(key=lambda o: o.name); keep = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=high); hi = {}
for o in [o for o in bpy.data.objects if o not in keep and o.type == 'MESH']: m = o.matrix_world.copy(); o.parent = None; o.data.transform(m); o.matrix_world = Matrix(); hi[o.name.rsplit('.', 1)[0] if o.name[-4:-3] == '.' else o.name] = o
for o in low: assert o.name in hi, f'{o.name} is not in {high}'
# 1. triangles
for o in low: clips.sew(o)
w = {o: tri(o)*share(DENSE, o.name) for o in low}; k = T/sum(w.values())
for _ in range(20): tot = sum(min(tri(o), max(40, w[o]*k)) for o in low); k *= T*.985/tot
for o in low:
    r = min(1, max(40, w[o]*k)/tri(o)); sel([o])
    if r < 1: m = o.modifiers.new('d', 'DECIMATE'); m.ratio = r; bpy.ops.object.modifier_move_to_index(modifier='d', index=0); bpy.ops.object.modifier_apply(modifier='d')
    m = o.modifiers.new('t', 'TRIANGULATE'); bpy.ops.object.modifier_move_to_index(modifier='t', index=0); bpy.ops.object.modifier_apply(modifier='t')
    for p in o.data.polygons: p.use_smooth = True
# 2. one new UV for everybody
for o in low:
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name='UVMap')
sel(low); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(75), island_margin=0); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
for o in low:
    f = share(TEXEL, o.name)
    if f != 1: uv = o.data.uv_layers[0].data; c = np.empty(len(uv)*2, np.float32); uv.foreach_get('uv', c); uv.foreach_set('uv', c*f)
sel(low); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, margin_method='ADD', margin=MARGIN/2/SIZE); bpy.ops.object.mode_set(mode='OBJECT')
fill = 0
for o in low: u = np.empty(len(o.data.loops)*2, np.float32); o.data.uv_layers[0].data.foreach_get('uv', u); u = u.reshape(-1, 3, 2); e, f = u[:, 1]-u[:, 0], u[:, 2]-u[:, 0]; fill += abs(e[:, 0]*f[:, 1]-e[:, 1]*f[:, 0]).sum()/2
assert fill > .4, 'atlas only %.0f %% full: too many small islands?' % (100*fill)
print('ROBLOX', 'atlas %.0f %% full,' % (100*fill), len(low), 'parts', sum(map(tri, low)), 'triangles, unwrapped in %.0f s' % (time.time()-t0))
# 3. bake part by part, margin 0, then dilate once: a margin per part would overwrite the neighbours
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1; sc.render.bake.use_selected_to_active = True; sc.render.bake.margin = 0; sc.render.bake.use_clear = False
def px(im): p = np.empty(SIZE*SIZE*4, np.float32); im.pixels.foreach_get(p); return p.reshape(SIZE, SIZE, 4)
IM = {}
for n, c in (('color', 'sRGB'), ('normal', 'Non-Color'), ('rm', 'Non-Color')): IM[n] = bpy.data.images.new(n, SIZE, SIZE, alpha=True); IM[n].colorspace_settings.name = c; IM[n].generated_color = (0, 0, 0, 0)
mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; node = nt.nodes.new('ShaderNodeTexImage'); nt.nodes.active = node
for o in low: o.data.materials.clear(); o.data.materials.append(mat); o.data.polygons.foreach_set('material_index', [0]*len(o.data.polygons)); [setattr(m, 'show_render', False) for m in o.modifiers]
def emit(m, what):         # show a channel of the material as light: the DIFFUSE bake is black on metal, and there is no metalness bake
    t = m.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); e = t.nodes.new('ShaderNodeEmission'); o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
    def wire(i, dst):
        if i.links: t.links.new(i.links[0].from_socket, dst)
        else: dst.default_value = i.default_value
    if what == 'color': wire(b.inputs['Base Color'], e.inputs['Color'])
    else: c = t.nodes.new('ShaderNodeCombineColor'); wire(b.inputs['Roughness'], c.inputs[0]); wire(b.inputs['Metallic'], c.inputs[1]); t.links.new(c.outputs[0], e.inputs['Color'])
    t.links.new(e.outputs[0], o.inputs['Surface'])
everyone = low+list(hi.values())
for n, kind in (('normal', 'NORMAL'), ('color', 'EMIT'), ('rm', 'EMIT')):
    node.image = IM[n]
    if kind == 'EMIT': [emit(m, n) for m in {m for o in hi.values() for m in o.data.materials if m}]
    for o in low:
        for x in everyone: x.hide_render = x not in (o, hi[o.name])
        d = max(o.dimensions); sc.render.bake.cage_extrusion = max(.004, d*.012); sc.render.bake.max_ray_distance = max(.012, d*.035); sel([o, hi[o.name]]); bpy.ops.object.bake(type=kind)
    print('ROBLOX baked', n, '%.0f s' % (time.time()-t0))
P = {n: px(im) for n, im in IM.items()}; done = P['color'][..., 3] > .5; print('ROBLOX atlas used %.0f %%' % (100*done.mean())); assert done.mean() > .3
z = P['normal'][..., 2]*2-1; bad = done & (z < .2); P['normal'][bad, :3] = (.5, .5, 1); print('ROBLOX normal texels that hit a wrong surface: %.2f %%' % (100*bad.sum()/done.sum()))
for _ in range(MARGIN*2):
    new = ~done
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        g = new & np.roll(done, (dy, dx), (0, 1))
        for p in P.values(): p[g] = np.roll(p, (dy, dx), (0, 1))[g]
        new &= ~g
    done = P['color'][..., 3] > .5
P['normal'][~done, :3] = (.5, .5, 1)
def save(fname, arr, cs):
    im = bpy.data.images.new(fname, SIZE, SIZE, alpha=False); im.colorspace_settings.name = cs; q = np.ones((SIZE, SIZE, 4), np.float32); q[..., :3] = arr; im.pixels.foreach_set(q.ravel()); im.filepath_raw = os.path.join(out, fname+'.png'); im.file_format = 'PNG'; im.save(); return im
R = {'color': save(name+'_color', P['color'][..., :3], 'sRGB'), 'normal': save(name+'_normal', P['normal'][..., :3], 'Non-Color'), 'roughness': save(name+'_roughness', P['rm'][..., :1], 'Non-Color'), 'metalness': save(name+'_metalness', P['rm'][..., 1:2], 'Non-Color')}
b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); nt.nodes.remove(node)
for n, s in (('color', 'Base Color'), ('roughness', 'Roughness'), ('metalness', 'Metallic'), ('normal', None)):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = R[n]
    if s: nt.links.new(t.outputs[0], b.inputs[s])
    else: q = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], q.inputs['Color']); nt.links.new(q.outputs[0], b.inputs['Normal'])
# 4. one mesh, clean weights, a Root bone at the ground that moves nothing (Roblox rule)
for o in hi.values(): bpy.data.objects.remove(o)
sel(low); bpy.ops.object.join(); body = bpy.context.view_layer.objects.active; body.name = body.data.name = name
bpy.ops.object.mode_set(mode='WEIGHT_PAINT'); bpy.ops.object.vertex_group_clean(group_select_mode='ALL', limit=.01); bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4); bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False); bpy.ops.object.mode_set(mode='OBJECT')
sel([rig]); bpy.ops.object.mode_set(mode='EDIT'); eb = rig.data.edit_bones; e = eb.new('Root'); e.head, e.tail = (0, 0, -1), (0, .1, -1); eb['Hips'].parent = e; bpy.ops.object.mode_set(mode='OBJECT'); rig.name = name+'_Rig'; rig.data.pose_position = 'POSE'
W = [[g.weight for g in v.groups] for v in body.data.vertices]; assert tri(body) < 20000 and all(0 < len(x) <= 4 and abs(sum(x)-1) < 1e-3 for x in W), 'Roblox limits: 20,000 triangles, 4 bones per vertex'
print('ROBLOX', tri(body), 'triangles', len(body.data.vertices), 'vertices', len(rig.data.bones), 'bones')
fbx = lambda path, anim: bpy.ops.export_scene.fbx(filepath=path, use_selection=True, add_leaf_bones=False, bake_anim=anim, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False, bake_anim_simplify_factor=0, path_mode='COPY', embed_textures=not anim, global_scale=.01*HEIGHT/2, apply_scale_options='FBX_SCALE_UNITS')
last = {x.name: clips.play(rig, x) for x in list(bpy.data.actions)}
rig.animation_data.action = None; [b.matrix_basis.identity() for b in rig.pose.bones]; sel([rig, body]); fbx(os.path.join(out, name+'.fbx'), False)
for n, f in last.items(): clips.play(rig, n); sc.frame_start, sc.frame_end = 0, f; sel([rig]); fbx(os.path.join(out, f'{name}@{n}.fbx'), True)
sel([rig, body]); bpy.ops.export_scene.gltf(filepath=os.path.join(out, name+'.glb'), export_format='GLB', use_selection=True, export_animation_mode='ACTIONS', export_force_sampling=True, export_extras=True)
# 5. read the files back
def back(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30; bpy.ops.import_scene.fbx(filepath=path); r = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); return r, [o for o in bpy.data.objects if o.type == 'MESH']
nb = len(rig.data.bones); r, m = back(os.path.join(out, name+'.fbx')); assert len(m) == 1 and len(r.data.bones) == nb and tri(m[0]) < 20000; print('ROBLOX check: mesh FBX read back,', tri(m[0]), 'triangles,', nb, 'bones, size', [round(x*100, 2) for x in m[0].dimensions], 'studs if 1 FBX unit = 1 stud')
for n, f in last.items(): r, m = back(os.path.join(out, f'{name}@{n}.fbx')); g = round(max(x.frame_range[1]-x.frame_range[0] for x in bpy.data.actions)); assert not m and abs(g-f) <= 1, (n, g, f); print('ROBLOX check: clip', n, g, 'frames')
print('ROBLOX done in %.0f s' % (time.time()-t0), out)
