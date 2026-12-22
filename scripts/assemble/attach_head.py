# Puts a head generated apart on a body prepared by find_joints.py (height 2, ground z=-1, facing -Y). Two objects in the result: Body, Head (rule "Head": {"rigid": {"Head": 1}}).
# Blender: -- body_ok.glb head.glb out.glb chin=<z of the chin on the body> headchin=<chin of head.glb, fraction of its height from the top> [collar=<z: old head removed whole above>] [neck=.03] [front=.02]
# The neck of the BODY is kept (the one of a head image is torn): both parts are cut on a slope from under the chin to the nape (z = collar). neck = overlap below the slope. front = old skin this close outside the new face is removed too. Check close-ups: front, both sides, back.
import bpy, sys, os, numpy as np, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import clips
a = sys.argv[sys.argv.index('--')+1:]; body_p, head_p, out = a[:3]; opt = {k: float(v) for k, v in (x.split('=') for x in a[3:])}
chin, hchin = opt['chin'], opt['headchin']; collar, neck, front = opt.get('collar', chin+.09), opt.get('neck', .03), opt.get('front', .02)
bpy.ops.wm.read_factory_settings(use_empty=True)
def load(p, name):
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); o = [x for x in bpy.data.objects if x not in old and x.type == 'MESH']; assert len(o) == 1, (p, len(o))
    o = o[0]; m = o.matrix_world.copy(); o.parent = None; o.data.transform(m); o.matrix_world.identity(); o.name = o.data.name = name; clips.sew(o); return o
body, head = load(body_p, 'Body'), load(head_p, 'Head'); co = lambda o: np.array([v.co for v in o.data.vertices]); P, H = co(body), co(head)
top = P[:, 2].max(); ht = np.ptp(H[:, 2]); s = (top-chin)/(hchin*ht); face = P[P[:, 2] > chin+.02]; hf = H[H[:, 2] > H[:, 2].max()-hchin*ht]      # same head height, then same centre (x) and same nose (y)
off = Vector(((face[:, 0].min()+face[:, 0].max())/2-(hf[:, 0].min()+hf[:, 0].max())/2*s, face[:, 1].min()-hf[:, 1].min()*s, top-H[:, 2].max()*s))
for v in head.data.vertices: v.co = v.co*s+off
H = H*s+np.array(off); H = H[H[:, 2] > chin]; y0, y1, cx = H[:, 1].min(), H[:, 1].max(), (H[:, 0].min()+H[:, 0].max())/2; cy = (y0+y1)/2
slope = lambda c: chin-.01+(collar-chin+.01)*min(1, max(0, (c.y-y0-.05)/(y1-y0-.09)))
bm = bmesh.new(); bm.from_mesh(head.data); tree = BVHTree.FromBMesh(bm); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < slope(v.co)-neck], context='VERTS')
for v in bm.verts:
    t = min(1, max(0, (slope(v.co)+.01-v.co.z)/neck)); v.co.x += (cx-v.co.x)*.12*t; v.co.y += (cy-v.co.y)*.12*t      # goes inside the old neck
bm.to_mesh(head.data); bm.free()
bm = bmesh.new(); bm.from_mesh(body.data); kill = []
for f in bm.faces:
    c = f.calc_center_median()
    if c.z < slope(c) or abs(c.x-cx) > .2: continue
    q, n, _, d = tree.find_nearest(c); inside = (q-c).dot(n) > 0
    if c.z > collar or inside or (c.y < cy and d < front): kill.append(f)
assert 0 < len(kill) < len(bm.faces)*.3, f'{len(kill)} faces to remove: wrong chin or collar?'
print('HEAD scale', round(s, 3), 'height', round((top-chin)/2*100, 1), '% of the body, old faces removed', len(kill)); gone = set(kill); ring = {v for f in kill for v in f.verts if any(g not in gone for g in v.link_faces)}
bmesh.ops.delete(bm, geom=kill, context='FACES')
near = {w for v in ring for e in v.link_edges for w in (e.other_vert(v),)}-ring
for vs, k in ((ring, 1), (near, .6)):        # the cut edge is tucked under the new skin, or it shows as flakes
    for v in vs:
        q, n, _, d = tree.find_nearest(v.co)
        if d < .03 and (v.co-q).dot(n) > -.005: v.co = v.co.lerp(q-n*.005, k)
bm.to_mesh(body.data); bm.free()
nt = head.data.materials[0].node_tree; n = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')      # matte skin: the generated one shines like plastic
for k, x in (('Roughness', .7), ('Metallic', 0)):
    for l in list(n.inputs[k].links): nt.links.remove(l)
    n.inputs[k].default_value = x
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB')
