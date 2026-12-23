# Is an automatic rig usable? Any skeleton, any bone names (UniRig output, downloaded model...).
# Blender: -- rigged.glb out_prefix       Prints bones / unweighted points / worst stretch per bone; writes out_prefix_rest.png, _side.png and _bent.png
import bpy, sys, os, json, math, numpy as np
from mathutils import Vector, Quaternion, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import clips
src, out = sys.argv[sys.argv.index('--')+1:][:2]; rig, obs = clips.load(src); sc = bpy.context.scene; PB = rig.pose.bones; BEND = 40
if rig.animation_data: rig.animation_data_clear()
def upd(): bpy.context.view_layer.update()
def reset():
    for b in PB: b.matrix_basis.identity()
    upd()
def world(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); c = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', c); e.to_mesh_clear(); m = np.array(o.matrix_world); return c.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
reset(); R = {o: world(o) for o in obs}; P = np.concatenate(list(R.values())); lo, hi = P.min(0), P.max(0); H = float((hi-lo).max()); mid = Vector((lo+hi)/2)
E = {o: np.array([e.vertices[:] for e in o.data.edges]) for o in obs}; L = {o: np.linalg.norm(R[o][E[o][:, 0]]-R[o][E[o][:, 1]], axis=1) for o in obs}
K = {o: L[o] > max(np.percentile(L[o], 10), H*1e-4) for o in obs}             # tiny edges give huge meaningless ratios
none = sum(sum(g.weight for g in v.groups) < .5 for o in obs for v in o.data.vertices); used = {o.vertex_groups[g.group].name for o in obs for v in o.data.vertices for g in v.groups if g.weight > .05}
W = rig.matrix_world; bones = [b for b in PB if b.name in used]
def bend(b, deg):              # sideways to the bone, about its own head
    ch = [W.to_3x3() @ (c.head-b.head) for c in b.children if (W.to_3x3() @ (c.head-b.head)).length > 1e-4]; d = (ch[0] if ch else W.to_3x3() @ (b.tail-b.head)).normalized()
    ax = d.cross(Vector((0, 1, 0)) if abs(d.y) < .8 else Vector((1, 0, 0))).normalized(); wm = W @ b.matrix; h = wm.translation.copy()
    b.matrix = W.inverted() @ Matrix.Translation(h) @ Quaternion(ax, math.radians(deg)).to_matrix().to_4x4() @ Matrix.Translation(-h) @ wm
res = {}
for b in bones:
    reset(); bend(b, BEND); upd(); n = t = 0
    for o in obs: c = world(o); r = np.linalg.norm(c[E[o][:, 0]]-c[E[o][:, 1]], axis=1)[K[o]]/L[o][K[o]]; moved = np.abs(c-R[o]).max(1) > H*1e-3; m = moved[E[o]].any(1)[K[o]]; n += ((r > 1.6) & m).sum(); t += m.sum()
    res[b.name] = round(100*n/max(t, 1), 2)
worst = sorted(res.items(), key=lambda x: -x[1])[:6]
print('RIGCHECK', json.dumps({'bones': len(PB), 'with_weights': len(bones), 'points': len(P), 'unweighted_points': int(none), 'mean_stretch_%': round(float(np.mean(list(res.values()))), 2), 'worst_%': worst}))
# pictures: transparent body, skeleton as sticks
def sticks():
    vs, fs = [], []
    def seg(a, b, r):
        d = b-a
        if d.length < 1e-5: return
        q = d.to_track_quat('Z', 'Y'); i = len(vs); vs.extend([a+q @ Vector((r*math.cos(k*math.pi/2), r*math.sin(k*math.pi/2), 0)) for k in range(4)]+[b]); fs.extend([(i+k, i+(k+1) % 4, i+4) for k in range(4)])
    for b in PB:
        h = W @ b.head; [seg(h, W @ c.head, H*.009) for c in b.children]; seg(h-Vector((0, 0, H*.008)), h+Vector((0, 0, H*.012)), H*.011)
    me = bpy.data.meshes.new('sticks'); me.from_pydata(vs, [], fs); o = bpy.data.objects.new('sticks', me); o.color = (1, .1, .05, 1); sc.collection.objects.link(o); return o
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.show_xray = True; sh.xray_alpha = .35; sh.color_type = 'OBJECT'; sc.render.resolution_x = sc.render.resolution_y = 900; sc.render.film_transparent = False
sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.color = (.7, .7, .73); sc.view_settings.view_transform = 'Standard'; cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = H*1.25; cam.data.clip_start = H*.01; cam.data.clip_end = H*10
def shot(name, v): cam.location = mid+Vector(v).normalized()*H*3; cam.rotation_euler = (mid-cam.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'{out}_{name}.png'; bpy.ops.render.render(write_still=True)
for o in obs: o.color = (.6, .7, .85, 1)
reset(); s = sticks(); shot('rest', (0, -1, .1)); shot('side', (1, -.35, .15)); bpy.data.objects.remove(s)
for i, b in enumerate(sorted((b for b in bones if b.children and len(b.parent_recursive) > 1), key=lambda b: len(b.parent_recursive))): bend(b, 22 if i % 2 else -22); upd()
sh.show_xray = False; sh.color_type = 'TEXTURE'; shot('bent', (.5, -1, .2))
