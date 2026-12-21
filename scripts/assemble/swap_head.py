# Swap the head: body.glb head.glb out.glb. Both models face -Y, Z up.
import bpy, sys, bmesh
import numpy as np
from mathutils import Vector
body_p, head_p, out = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
def load(p, name):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p)
    o = [x for x in bpy.data.objects if x not in before and x.type == 'MESH']; assert len(o) == 1, len(o)
    o = o[0]; mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    o.data.transform(mw); o.matrix_world.identity(); o.name = name; return o
body, head = load(body_p, 'Body'), load(head_p, 'Head')
co = lambda o: np.array([v.co for v in o.data.vertices])
def nose(P, dz):  # frontmost vertex at nose height
    band = P[abs(P[:,2] - (P[:,2].max() - dz)) < 0.03 * dz]; return band[band[:,1].argmin()]
SCALE, CHIN = 0.21, 0.313           # measured on the close-up renders
B, H = co(body), co(head)
nb, nh = nose(B, 0.227), nose(H, 1.10); top = B[:,2].max()
off = Vector((nb[0]-nh[0]*SCALE, nb[1]-nh[1]*SCALE, top-H[:,2].max()*SCALE))
for v in head.data.vertices: v.co = v.co*SCALE + off
H = co(head); neck = H[abs(H[:,2]-(top-CHIN-0.012)) < 0.006]
ax = (neck[:,:2].max(0)+neck[:,:2].min(0))/2
print('nose body', nb.round(3), 'neck axis', ax.round(3), 'neck half size', ((neck[:,:2].max(0)-neck[:,:2].min(0))/2).round(3))
# new head: drop the bust, squeeze the flared neck inside the collar
bm = bmesh.new(); bm.from_mesh(head.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < top-0.375], context='VERTS')
for v in bm.verts:
    if v.co.z < top-CHIN-0.012:
        d = Vector((v.co.x-ax[0], v.co.y-ax[1]))
        if d.length > 0.066: d *= 0.066/d.length; v.co.x, v.co.y = ax[0]+d.x, ax[1]+d.y
bm.to_mesh(head.data); bm.free()
# old head: everything above the collar, plus skin-coloured vertices inside it
def base_img(o):
    n = next(n for n in o.data.materials[0].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    im = n.inputs['Base Color'].links[0].from_node.image; w, h = im.size
    return np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
from mathutils.bvhtree import BVHTree
hb = bmesh.new(); hb.from_mesh(head.data); tree = BVHTree.FromBMesh(hb)
def depth(p):  # >0 = inside the new head
    q, nrm, _, _ = tree.find_nearest(p); return (q-p).dot(nrm)
px = base_img(body); h, w = px.shape[:2]
bm = bmesh.new(); bm.from_mesh(body.data); uv = bm.loops.layers.uv.active; kill = []
for f in bm.faces:
    c = f.calc_center_median(); r = ((c.x-ax[0])**2+(c.y-ax[1])**2)**.5
    if c.z > top-0.25: kill.append(f)
    elif c.z > top-0.335 and (r < 0.105 or (c.y < ax[1]-0.06 and abs(c.x-ax[0]) < 0.08)) and depth(c) > (-0.010 if c.y < ax[1]-0.06 else -0.006 if c.y < ax[1]+0.03 and c.z > top-0.29 else 0.004): kill.append(f)
    elif c.z > top-0.36 and abs(c.x-ax[0]) < 0.045 and r < 0.11 and c.y < ax[1]:
        u = sum((l[uv].uv for l in f.loops), Vector((0,0)))/len(f.loops)
        p = px[int(u.y*h) % h, int(u.x*w) % w]
        if p[0] > 0.5 and p[0]-p[2] > 0.17: kill.append(f)
print('removed old-head faces', len(kill), 'of', len(bm.faces))
bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(body.data); bm.free()
# matte skin: the generated roughness map gives plastic highlights
nt = head.data.materials[0].node_tree; n = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
for k, val in (('Roughness', 0.7), ('Metallic', 0.0)):
    for l in list(n.inputs[k].links): nt.links.remove(l)
    n.inputs[k].default_value = val
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB')
print('faces body', len(body.data.polygons), 'head', len(head.data.polygons))
