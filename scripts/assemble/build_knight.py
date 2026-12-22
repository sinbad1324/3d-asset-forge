# Assemble the knight from its parts. Blender: -- <compare dir> <out.glb>. Everything faces -Y, Z up, body height 2.
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
D, OUT = sys.argv[sys.argv.index('--')+1:][:2]; PARTS = D + '/knight_parts/'
bpy.ops.wm.read_factory_settings(use_empty=True); col = bpy.context.scene.collection
def load(p, name):       # <part>_n.glb (made by color/bake_normal.py) wins over <part>.glb
    n = p[:-4]+'_n.glb'; p = n if os.path.exists(n) else p
    old = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p)
    o = [x for x in bpy.data.objects if x not in old and x.type == 'MESH']
    for i, x in enumerate(o):
        m = x.matrix_world.copy(); x.parent = None; x.data.transform(m); x.matrix_world.identity(); x.name = name if len(o) == 1 else x.name
    return o if len(o) > 1 else o[0]
def cut(o, keep):  # keep(face centre) -> bool
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f.calc_center_median())], context='FACES'); bm.to_mesh(o.data); bm.free()
def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
def const(m, **kw):
    n = bsdf(m)
    for k, v in kw.items():
        for l in list(n.inputs[k].links): m.node_tree.links.remove(l)
        n.inputs[k].default_value = v
def mirror(o, name):
    c = o.copy(); c.data = o.data.copy(); c.name = name; col.objects.link(c); c.data.transform(Matrix.Scale(-1, 4, (1, 0, 0))); c.data.flip_normals(); return c
def bounds(o):
    P = np.array([v.co for v in o.data.vertices]); return P.min(0), P.max(0)
def bvh(*obs):
    bm = bmesh.new()
    for o in obs: bm.from_mesh(o.data)
    t = BVHTree.FromBMesh(bm); bm.free(); return t

def tint(o, sat, mul, only=None):  # base colour texture: saturation and per-channel gain
    for m in o.data.materials:
        n = bsdf(m).inputs['Base Color'].links[0].from_node; im = n.image; px = np.empty(im.size[0]*im.size[1]*4, np.float32); im.pixels.foreach_get(px)
        q = px.reshape(-1, 4); w = only(q) if only else slice(None); c = q[w, :3]; g = c.mean(1, keepdims=True); q[w, :3] = np.clip((g+(c-g)*sat)*np.array(mul, np.float32), 0, 1); im.pixels.foreach_set(px); im.update(); im.pack()
# --- kept from the first model: legs and boots, head
old = load(D+'/humanoid/knight_assembled.glb', 'old')
head = next(o for o in old if o.name.startswith('Head')); legs = next(o for o in old if o.name.startswith('Body')); legs.name = 'Legs'
def skin_texels(o, inside):   # texture pixels used by the faces whose centre satisfies inside()
    im = bsdf(o.data.materials[0]).inputs['Base Color'].links[0].from_node.image; W, H = im.size; m = np.zeros(W*H, bool); uv = o.data.uv_layers.active.data
    t = np.array([(i/12, j/12, 1-(i+j)/12) for i in range(13) for j in range(13-i)])
    U = np.array([[uv[l].uv[:] for l in f.loop_indices[:3]] for f in o.data.polygons if inside(f.center)]); q = (t @ U).reshape(-1, 2)
    x, y = (q[:, 0]*W).astype(int) % W, (q[:, 1]*H).astype(int) % H
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1): m[((y+dy) % H)*W+(x+dx) % W] = True
    return m
face_px = skin_texels(head, lambda c: c.y < .03 and c.z < .865)   # keep eyes, brows and jaw out of the hair tint
tint(head, .9, (.62, .60, .60), only=lambda q: (q[:, :3].max(1) < .55) & (q[:, 0]-q[:, 2] < .16) & ~face_px)   # hair only: dark and grey-brown
for v in head.data.vertices: v.co = Vector((v.co.x*.96, v.co.y*.94, .665+(v.co.z-.665)*.92))   # head was 15.6 % of the height, reference 14.4 %; scaled from the collar
def relief(o, p):        # these two parts were cut before the bake existed: same UV, so only the normal map is borrowed
    if not os.path.exists(p): return
    d = load(p, 'donor'); im = next(n.image for m in d.data.materials for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and any(l.to_node.type == 'NORMAL_MAP' for l in n.outputs[0].links)); bpy.data.objects.remove(d)
    nt = o.data.materials[0].node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; k = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], k.inputs['Color']); nt.links.new(k.outputs[0], bsdf(o.data.materials[0]).inputs['Normal'])
relief(head, D+'/knight_head/hunyuan_n.glb'); relief(legs, D+'/humanoid/hunyuan_n.glb')
CUT = -0.215   # just under the old skirt hem
cut(legs, lambda c: c.z < CUT and (abs(c.x) < 0.30 or c.z < -0.5))
# extend the open thighs up under the new skirt (hidden part, plain trouser colour)
trouser = bpy.data.materials.new('Trouser'); trouser.use_nodes = True; bsdf(trouser).inputs['Base Color'].default_value = (.055, .052, .046, 1); bsdf(trouser).inputs['Roughness'].default_value = .85
legs.data.materials.append(trouser); mi = len(legs.data.materials)-1
bm = bmesh.new(); bm.from_mesh(legs.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
edge = [e for e in bm.edges if e.is_boundary and min(v.co.z for v in e.verts) > CUT-.03]
for z, k in ((-.14, .93), (.02, .62)):
    r = bmesh.ops.extrude_edge_only(bm, edges=edge)['geom']; edge = [g for g in r if isinstance(g, bmesh.types.BMEdge) and g.is_boundary]
    for v in {v for e in edge for v in e.verts}: cx = .115*(1 if v.co.x > 0 else -1); v.co = (cx+(v.co.x-cx)*k, .01+(v.co.y-.01)*k, z)
    for g in r:
        if isinstance(g, bmesh.types.BMFace): g.material_index = mi
    for f in {f for e in edge for f in e.link_faces}: f.material_index = mi
bm.to_mesh(legs.data); bm.free()

# --- tunic
tunic = load(PARTS+'tunic.glb', 'Tunic'); raw = tunic.data.copy()
T = Matrix.Translation((0, -.04, .2550)) @ Matrix.Diagonal((.44, .44, .4835, 1)); tunic.data.transform(T)
for v in tunic.data.vertices:              # flare the skirt over the thighs
    f = 1+.16*max(0, min(1, (.16-v.co.z)/.36)); v.co.x *= f; v.co.y = -.03+(v.co.y+.03)*f
    g = 1-.09*max(0, min(1, (v.co.z-.30)/.07))*max(0, min(1, (.66-v.co.z)/.06)); v.co.x *= g; v.co.y = -.03+(v.co.y+.03)*g   # stay under the breastplate
    if v.co.z > .665: v.co.z = .665+(v.co.z-.665)*1.55   # taller collar
tint(tunic, .9, (.80, .79, .74))
const(tunic.data.materials[0], Metallic=0.0, Roughness=0.85)
# sleeves: the quilted back panel of the tunic rolled into a tube, same diamond size
def sleeve(a, b, r0, r1, name):
    me = raw.copy(); o = bpy.data.objects.new(name, me); col.objects.link(o)
    half, z0, z1 = math.radians(78), -.50, .22
    bm = bmesh.new(); bm.from_mesh(me)
    def ang(c): return math.atan2(c.x, c.y+.03)
    outer = lambda f: f.normal.dot(Vector((f.calc_center_median().x, f.calc_center_median().y+.03, 0))) > 0
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(ang(f.calc_center_median())) > half or not z0 < f.calc_center_median().z < z1 or not outer(f)], context='FACES')
    a, b = Vector(a), Vector(b); w = (b-a).normalized(); a -= w*.06; DOME = r0/(b-a).length; u = w.cross(Vector((0, 1, 0))).normalized(); v = w.cross(u)
    # local mean radius per (angle, z) cell, so that only the quilting relief remains
    cells = {}
    for q in bm.verts: cells.setdefault((round(ang(q.co)*6), round(q.co.z*8)), []).append(math.hypot(q.co.x, q.co.y+.03))
    for q in bm.verts:
        k = (round(ang(q.co)*6), round(q.co.z*8)); rel = max(-.02, min(.02, math.hypot(q.co.x, q.co.y+.03)-sum(cells[k])/len(cells[k])))
        t = max(0, min(1, (z1-q.co.z)/(z1-z0))); th = max(-1.06, min(1.06, ang(q.co)/half*1.06))*math.pi; r = r0+(r1-r0)*t+rel*.12-(.003 if th > math.pi*.97 else 0)   # the two edges overlap, or the seam opens when the arm twists
        if t < DOME: r *= math.sqrt(max(.002, 1-((DOME-t)/DOME)**2))      # closed like a shoulder: an open tube shows a torn edge when the arm goes up
        s = -1 if a.x < 0 else 1
        q.co = a+(b-a)*t+(u*math.cos(th)*s+v*math.sin(th))*r
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return o
sr = sleeve((-.165, .0, .555), (-.395, .045, .315), .115, .064, 'Sleeve_R'); sl = mirror(sr, 'Sleeve_L')

# --- cuirass: fitted on the old breastplate box
have = os.path.exists(PARTS+'cuirass.glb')
if have:
    cu = load(PARTS+'cuirass.glb', 'Cuirass'); tint(cu, .35, (.95, .95, .95)); lo, hi = bounds(cu); tl, th = np.array((-.222, -.222, .285)), np.array((.222, .150, .715))
    cu.data.transform(Matrix.Translation(Vector(tl)) @ Matrix.Diagonal((*((th-tl)/(hi-lo)), 1)) @ Matrix.Translation(-Vector(lo)))

# --- pauldron: seen from three quarters, so turned back by -45 degrees
pa = load(PARTS+'pauldron.glb', 'Pauldron_R'); tint(pa, .45, (.95, .95, .95)); s = .165
pa.data.transform(Matrix.Translation((-.245, .02, .595)) @ Matrix.Scale(s, 4) @ Matrix.Rotation(math.radians(-45), 4, 'Z')); mirror(pa, 'Pauldron_L')

# --- forearm: generated leaning towards the viewer; stand it up (hand down), then along the old arm
fo = load(PARTS+'forearm.glb', 'Forearm_R')
for im in bpy.data.images:                 # stray yellow patch on the hand plate -> steel grey
    if im.size[0] and any(n.type == 'TEX_IMAGE' and n.image == im and any(l.to_socket.name == 'Base Color' for l in n.outputs[0].links) for m in fo.data.materials for n in m.node_tree.nodes):
        px = np.empty(im.size[0]*im.size[1]*4, np.float32); im.pixels.foreach_get(px); q = px.reshape(-1, 4)
        bad = (q[:, 0] > .35) & (q[:, 1] > q[:, 0]*.78) & (q[:, 2] < q[:, 1]*.55); q[bad, :3] = q[bad, :3].mean(1, keepdims=True)*.9
        print('PARTS yellow texels', int(bad.sum())); im.pixels.foreach_set(px); im.update(); im.pack()
P = np.array([v.co for v in fo.data.vertices]); c = P.mean(0)
ax = np.linalg.svd(P-c, full_matrices=False)[2][0]; ax = Vector(ax*(1 if ax[1] < 0 else -1))      # towards the fingers (-Y)
up = ax.rotation_difference(Vector((0, 0, -1))).to_matrix().to_4x4()
elbow, tip = Vector((-.372, .055, .375)), Vector((-.628, -.105, -.03))
fo.data.transform(up @ Matrix.Translation(-Vector(c))); lo, hi = bounds(fo); L = hi[2]-lo[2]; k = (tip-elbow).length/L*1.03
aim = Vector((0, 0, -1)).rotation_difference((tip-elbow).normalized()).to_matrix().to_4x4()
mid = Vector(((lo[0]+hi[0])/2, (lo[1]+hi[1])/2, hi[2]))
fo.data.transform(Matrix.Translation(elbow) @ aim @ Matrix.Scale(k, 4) @ Matrix.Rotation(math.radians(float(os.environ.get('ROLL', 0))), 4, 'Z') @ Matrix.Translation(-mid)); mirror(fo, 'Forearm_L')

# --- modelled accessories
def mat(name, rgb, rough, metal):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = bsdf(m); n.inputs['Base Color'].default_value = (*rgb, 1); n.inputs['Roughness'].default_value = rough; n.inputs['Metallic'].default_value = metal; return m
LEATHER, EDGE, STEEL = mat('Leather', (.115, .048, .022), .6, 0), mat('LeatherDark', (.05, .022, .012), .7, 0), mat('Steel', (.45, .45, .44), .35, 1)
def mesh(name, verts, faces, m, bevel=0):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); o = bpy.data.objects.new(name, me); col.objects.link(o); me.materials.append(m)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect='EDGES', clamp_overlap=True)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = bool(bevel)
    return o
def strap(name, pts, nrm, w, th, m=None, closed=False):
    """Flat band along pts, lying on the surface with normals nrm."""
    n = len(pts); V, F = [], []
    for i in range(n):
        t = (pts[(i+1) % n] if closed or i < n-1 else pts[i])-(pts[i-1] if closed or i else pts[i]); s = t.cross(nrm[i]).normalized()*w/2; N = nrm[i]*th
        e = s*.86; V += [pts[i]-s, pts[i]-s+N*.6, pts[i]-e+N, pts[i]+e+N, pts[i]+s+N*.6, pts[i]+s]
    for i in range(n if closed else n-1):
        j = (i+1) % n
        for a in range(6): b = (a+1) % 6; F.append((i*6+a, i*6+b, j*6+b, j*6+a))
    if not closed: F += [tuple(range(6)), tuple(range((n-1)*6, n*6))]
    return mesh(name, V, F, m or LEATHER)
def frame_at(p, nrm, along):
    x = (along-nrm*along.dot(nrm)).normalized(); return Matrix((( x.x, nrm.cross(x).x, nrm.x, p.x), (x.y, nrm.cross(x).y, nrm.y, p.y), (x.z, nrm.cross(x).z, nrm.z, p.z), (0, 0, 0, 1)))
def box(sx, sy, sz, c=(0, 0, 0)):
    return [Vector((c[0]+x*sx/2, c[1]+y*sy/2, c[2]+z*sz/2)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
def buckle(name, p, nrm, along, w, h, t=.0055):
    M = frame_at(p+nrm*.004, nrm, along); V, F = [], []
    for sx, sy, c in ((w, t, (0, h/2, 0)), (w, t, (0, -h/2, 0)), (t, h+t, (w/2, 0, 0)), (t, h+t, (-w/2, 0, 0)), (w, t*.7, (0, 0, t*.6))):
        v, f = box(sx, sy, t, c); F += [tuple(i+len(V) for i in q) for q in f]; V += v
    return mesh(name, [M @ v for v in V], F, STEEL, bevel=.0012)
def rivet(name, p, nrm, r=.006):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=r); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.transform(frame_at(p, nrm, Vector((.3, .2, 1))) @ Matrix.Diagonal((1, 1, .55, 1))); o = bpy.data.objects.new(name, me); col.objects.link(o); me.materials.append(STEEL)
    for q in me.polygons: q.use_smooth = True
def shoot(tree, x, z, side=-1):  # hit the front (-1) or back (+1) surface
    h, n, _, _ = tree.ray_cast(Vector((x, side*1.0, z)), Vector((0, -side, 0))); return h, (n if n.y*side > 0 else -n)
def ring(tree, zf, off, n=96):
    P, N = [], []
    for i in range(n):
        a = 2*math.pi*i/n; d = Vector((math.sin(a), -math.cos(a), 0)); z = zf(a); h = tree.ray_cast(Vector((0, -.05, z))+d, -d)[0]
        P.append(math.hypot(h.x, h.y+.05)); N.append((d, z))
    P = [max(P[(i+j) % n] for j in range(-2, 3)) for i in range(n)]; P = [sum(P[(i+j) % n] for j in range(-3, 4))/7 for i in range(n)]
    return [Vector((0, -.05, z))+d*(r+off) for r, (d, z) in zip(P, N)], [d for d, _ in N]
tt = bvh(tunic)
P1, N1 = ring(tt, lambda a: .225, .001); strap('Belt', P1, N1, .052, .010, closed=True)
belt = lambda a: (P1[round(a/(2*math.pi)*96) % 96]+N1[round(a/(2*math.pi)*96) % 96]*.010, N1[round(a/(2*math.pi)*96) % 96])
p, n = belt(0.0); buckle('Buckle_Belt', p, n, Vector((1, 0, 0)), .055, .066, .007)
P2, N2 = ring(tt, lambda a: .165-.055*math.sin(a-.25), .003); strap('Belt_Cross', P2, N2, .036, .009, closed=True)
for i, z in enumerate((.335, .272)):      # belly closures
    q = [shoot(tt, x, z) for x in np.linspace(-.055, .055, 9)]; F_ = Vector((0, -1, 0)); y0 = min(h.y for h, _ in q); strap(f'Closure_{i}', [Vector((h.x, y0-.002, h.z)) for h, _ in q], [F_]*9, .024, .006)
    buckle(f'Buckle_Closure_{i}', Vector((0, y0-.008, z)), F_, Vector((1, 0, 0)), .026, .030, .004)
def hang(name, x, z0, z1, w=.026):        # strap end hanging over the skirt, with a steel tip
    q = [shoot(tt, x, z) for z in np.linspace(z0, z1, 10)]; nn = Vector((0, -1, 0)); lin = np.polyfit([h.z for h, _ in q], [h.y for h, _ in q], 1); off = min(h.y-np.polyval(lin, h.z) for h, _ in q)
    pts = [Vector((x, np.polyval(lin, z)+off-(.018*(1-i/9)+.004), z)) for i, z in enumerate(np.linspace(z0, z1, 10))]; strap(name, pts, [nn]*10, w, .006)
    e = pts[-1]+Vector((0, -.003, 0)); t = .011; prof = [(-w*.54, .012), (w*.54, .012), (w*.54, -.012), (0, -.032), (-w*.54, -.012)]
    V = [e+Vector((a, s*t/2, b)) for s in (-1, 1) for a, b in prof]; mesh(name+'_Tip', V, [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)]+[(i, (i+1) % 5, (i+1) % 5+5, i+5) for i in range(5)], STEEL, bevel=.001)
hang('Strap_End', -.085, .215, .035)
# dagger on the knight's left hip, worn vertically
dx, q = .115, None; y = min(shoot(tt, dx, z)[0].y for z in (.2, .1, .0, -.05))-.022
def prism(name, prof, th, m, z0): return mesh(name, [Vector((dx+a, y+s*th/2, z0+b)) for s in (-1, 1) for a, b in prof], [tuple(range(len(prof))), tuple(range(2*len(prof)-1, len(prof)-1, -1))]+[(i, (i+1) % len(prof), (i+1) % len(prof)+len(prof), i+len(prof)) for i in range(len(prof))], m, bevel=.002)
prism('Dagger_Sheath', [(-.016, .17), (.016, .17), (.013, .03), (0, 0), (-.013, .03)], .017, EDGE, .005); prism('Dagger_Tip', [(-.0155, .05), (.0155, .05), (.0135, .025), (0, -.006), (-.0135, .025)], .020, STEEL, .005)
prism('Dagger_Guard', [(-.030, 0), (.030, 0), (.030, .011), (-.030, .011)], .020, STEEL, .176); prism('Dagger_Grip', [(-.009, 0), (.009, 0), (.010, .062), (-.010, .062)], .017, LEATHER, .187); prism('Dagger_Pommel', [(-.014, 0), (.014, 0), (.014, .016), (-.014, .016)], .022, STEEL, .249)
hz = np.linspace(-.02, .17, 8); hy = [shoot(tt, dx, z)[0].y for z in hz]; lin = np.polyfit(hz, hy, 1); off = min(b-np.polyval(lin, a) for a, b in zip(hz, hy))
for o in bpy.data.objects:                 # lean the dagger along the skirt
    if o.name.startswith('Dagger'):
        for v in o.data.vertices: v.co.y += min(np.polyval(lin, min(v.co.z, .17))+off-.012, P1[4].y-.022 if v.co.z > .15 else 9)-y
if os.path.exists(PARTS+'pouch.glb'):
    po = load(PARTS+'pouch.glb', 'Pouch_R'); tint(po, .8, (.62, .60, .58)); lo, hi = bounds(po); k = .165/(hi[2]-lo[2]); a = math.radians(-62); p, n = belt(a % (2*math.pi)); const(po.data.materials[0], Metallic=0.0)
    yb = hi[1]; po.data.transform(Matrix.Translation(Vector((p.x, p.y, .135))+n*.004) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Scale(k, 4) @ Matrix.Translation((-(lo[0]+hi[0])/2, -yb, -(lo[2]+hi[2])/2))); mirror(po, 'Pouch_L')
if have:                                   # shoulder straps over the breastplate
    ct = bvh(cu, tunic)
    for s in (-1, 1):
        q = [shoot(ct, s*(.120-.012*t), .690-.155*t) for t in np.linspace(0, 1, 14)]; nm = [sum((q[max(0, min(13, i+j))][1] for j in (-2, -1, 0, 1, 2)), Vector()).normalized() for i in range(14)]
        side = 'R' if s < 0 else 'L'; strap(f'Shoulder_Strap_{side}', [h+m*.003 for (h, _), m in zip(q, nm)], nm, .034, .008)
        buckle(f'Buckle_Shoulder_{side}', q[9][0]+nm[9]*.010, nm[9], Vector((0, 0, 1)), .032, .042, .005)
obs = [o for o in bpy.data.objects if o.type == 'MESH']; print('PARTS', len(obs), 'FACES', sum(len(o.data.polygons) for o in obs))
for o in obs: print('  ', o.name, len(o.data.polygons))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB')
