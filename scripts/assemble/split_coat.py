# A coat, tunic or robe welded to the trousers can never move well: cuts "Body" in two parts, "Coat" (everything above the hem, arms included) and "Legs", then continues the trousers upwards under the coat.
# Blender: -- model.glb out.glb color=<r,g,b of the coat, 0-1, brightness ignored> top=<z under which trousers may start, above the hem> [tol=.12] [low=-.35 z that is surely trousers] [up=.05 z where the hidden trousers end] [trim=z of the flat cut of the trousers, above the crotch]
#   [arms=.2]  sleeveless coat: also cuts the bare arms out (everything beyond |x| = arms that is not cloth) as Arm_L / Arm_R, closed by a round shoulder that turns under the armhole
import bpy, sys, os, numpy as np, bmesh
from mathutils import Vector
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import clips
a = sys.argv[sys.argv.index('--')+1:]; src, out = a[:2]; opt = dict(x.split('=') for x in a[2:]); color = np.array([float(x) for x in opt['color'].split(',')]); top, tol, low, up = (float(opt.get(k, d)) for k, d in (('top', 0), ('tol', .12), ('low', -.35), ('up', .05)))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src); obs = [o for o in bpy.data.objects if o.type == 'MESH']
for o in obs: m = o.matrix_world.copy(); o.parent = None; o.data.transform(m); o.matrix_world.identity()
body = next(o for o in obs if o.name.startswith('Body')); clips.sew(body)
im = next(n for n in body.data.materials[0].node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].links[0].from_node.image; w, h = im.size; px = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[..., :3]
bm = bmesh.new(); bm.from_mesh(body.data); bm.faces.ensure_lookup_table(); uv = bm.loops.layers.uv.active; hue = lambda c: c/max(c.sum(), 1e-4)
def cloth(f):
    n = 0
    for l in f.loops: q = l[uv].uv*.7+sum((k[uv].uv for k in f.loops), l[uv].uv*0)/len(f.loops)*.3; n += np.linalg.norm(hue(px[int(q.y*h) % h, int(q.x*w) % w])-hue(color)) < tol
    return n*2 > len(f.loops)
free = {f for f in bm.faces if f.calc_center_median().z < top and not cloth(f)}; st = [f for f in free if f.calc_center_median().z < low]; legs = set(st); assert st, 'nothing under low='
while st:            # the trousers = what is reached from the bottom without crossing the colour of the coat
    for e in st.pop().edges:
        for g in e.link_faces:
            if g in free and g not in legs: legs.add(g); st.append(g)
for _ in range(6):   # straighter cut, no lost triangles
    flip = [f for f in bm.faces if low < f.calc_center_median().z < top and sum((g in legs) != (f in legs) for e in f.edges for g in e.link_faces if g is not f) >= 2]
    for f in flip: legs.symmetric_difference_update({f})
assert len(legs) > .1*len(bm.faces), 'almost nothing found: wrong colour?'
zc = [v.co.z for e in bm.edges if len({g in legs for g in e.link_faces}) == 2 for v in e.verts]; print('COAT cut between z %.3f and %.3f, median %.3f' % (min(zc), max(zc), float(np.median(zc))), 'faces', len(bm.faces)-len(legs), 'coat', len(legs), 'legs')
def part(name, keep):
    b = bm.copy(); b.faces.ensure_lookup_table(); ids = {f.index for f in keep}; bmesh.ops.delete(b, geom=[f for f in b.faces if f.index not in ids], context='FACES'); left = set(b.faces); isl = []       # crumbs out
    while left:
        s = [left.pop()]; g = [s[0]]
        while s:
            for e in s.pop().edges:
                for f in e.link_faces:
                    if f in left: left.discard(f); s.append(f); g.append(f)
        isl.append(g)
    n = max(map(len, isl)); bmesh.ops.delete(b, geom=[f for g in isl if len(g) < .05*n for f in g], context='FACES'); me = body.data.copy(); o = bpy.data.objects.new(name, me); me.name = name; bpy.context.scene.collection.objects.link(o); return o, b
AX = float(opt.get('arms', 0)); arm = {}
if AX:
    spot_ = lambda f: px[int(sum(l[uv].uv.y for l in f.loops)/len(f.loops)*h) % h, int(sum(l[uv].uv.x for l in f.loops)/len(f.loops)*w) % w]
    skin = {f for f in bm.faces if f not in legs and abs(f.calc_center_median().x) > AX and not cloth(f) and spot_(f).max() > .13}      # the dark outline of the armhole belongs to the cloth
    for k, sg in (('Arm_R', -1), ('Arm_L', 1)):
        st = [f for f in skin if f.calc_center_median().x*sg > .5]; g = set(st)
        while st:
            for e in st.pop().edges:
                for q in e.link_faces:
                    if q in skin and q not in g: g.add(q); st.append(q)
        far = max(abs(f.calc_center_median().x) for f in bm.faces)
        for f in bm.faces:            # dark lines of the bandages and nails: past the armhole everything is arm
            if f not in legs and f.calc_center_median().x*sg > AX+.4*(far-AX): g.add(f)
        for _ in range(12):
            for f in [f for f in bm.faces if f not in legs and f.calc_center_median().x*sg > AX*.8 and sum((q in g) != (f in g) for e in f.edges for q in e.link_faces if q is not f) >= 2]: g.symmetric_difference_update({f})
        left = set(g); isl = []
        while left:
            st = [left.pop()]; q_ = [st[0]]
            while st:
                for e in st.pop().edges:
                    for q in e.link_faces:
                        if q in left: left.discard(q); st.append(q); q_.append(q)
            isl.append(q_)
        arm[k] = set(max(isl, key=len))
    rest = {f for f in bm.faces if f not in legs and not any(f in g for g in arm.values())}; left = set(rest); n = 0      # holes in the arm labels (dark crumbs) go back to the arm
    while left:
        st = [left.pop()]; q_ = [st[0]]
        while st:
            for e in st.pop().edges:
                for q in e.link_faces:
                    if q in left: left.discard(q); st.append(q); q_.append(q)
        if len(q_) < .05*len(rest):
            for f in q_: arm['Arm_R' if f.calc_center_median().x < 0 else 'Arm_L'].add(f)
    print('COAT arms', {k: len(g) for k, g in arm.items()})
def crumbs(b, U):                   # small spots of bare skin painted on the cloth by mistake: give them the colour of the cloth next to them
    b.faces.ensure_lookup_table(); at = lambda f: px[int(sum(l[U].uv.y for l in f.loops)/len(f.loops)*h) % h, int(sum(l[U].uv.x for l in f.loops)/len(f.loops)*w) % w]; odd = {f for f in b.faces if abs(f.calc_center_median().x) > .15 and np.linalg.norm(hue(at(f))-hue(color)) > tol and at(f).max() > .2}; n = 0
    while odd:
        st = [odd.pop()]; g = [st[0]]; edge = []
        while st:
            for e in st.pop().edges:
                for q in e.link_faces:
                    if q in odd: odd.discard(q); st.append(q); g.append(q)
                    elif q not in g: edge.append(q)
        if len(g) < 60 and edge:
            best = min(edge, key=lambda q: np.linalg.norm(hue(at(q))-hue(color))).loops[0][U].uv.copy(); n += len(g)
            for f in g:
                for l in f.loops: l[U].uv = best
    print('COAT', n, 'stray skin faces repainted')
taken = legs.union(*arm.values()) if arm else legs
def relax(b, keep, times=8):       # straighter cut line
    ed = [e for e in b.edges if e.is_boundary and keep(e)]; nb = {}
    for e in ed: nb.setdefault(e.verts[0], []).append(e.verts[1]); nb.setdefault(e.verts[1], []).append(e.verts[0])
    for _ in range(times):
        for v, c in {v: sum((u.co for u in n), Vector())/len(n) for v, n in nb.items() if len(n) == 2}.items(): v.co = v.co.lerp(c, .5)
    return ed
bm.faces.index_update(); coat, bc = part('Coat', [f for f in bm.faces if f not in taken]); relax(bc, lambda e: abs(e.verts[0].co.x) > AX and e.verts[0].co.z > top) if AX else 0; crumbs(bc, bc.loops.layers.uv.active); bc.to_mesh(coat.data); trousers, bl = part('Legs', legs); L = bl.loops.layers.uv.active
trim = float(opt.get('trim', min(zc)-.02)); bmesh.ops.bisect_plane(bl, geom=bl.verts[:]+bl.edges[:]+bl.faces[:], plane_co=(0, 0, trim), plane_no=(0, 0, 1), clear_outer=True)      # clean flat rim, just under the hem
rim = [e for e in bl.edges if e.is_boundary and e.verts[0].co.z > low]; P = np.array([v.co[:] for e in rim for v in e.verts]); cx, cy = (P[:, 0].min()+P[:, 0].max())/2, (P[:, 1].min()+P[:, 1].max())/2; assert abs(P[:, 2]-trim).max() < .001, 'hole in the trousers'
spots = [f.loops[0][L].uv.copy() for f in bl.faces if trim-.05 < f.calc_center_median().z]; tint = np.array([px[int(q.y*h) % h, int(q.x*w) % w] for q in spots]); plain = spots[int(np.linalg.norm(tint-np.median(tint, axis=0), axis=1).argmin())]; cur = rim; H = 5      # one spot of the trousers colours the hidden part
for i in range(1, H+1):
    r = bmesh.ops.extrude_edge_only(bl, edges=cur); cur = [e for e in r['geom'] if isinstance(e, bmesh.types.BMEdge)]
    for v in r['geom']:
        if isinstance(v, bmesh.types.BMVert): k = {1: .88, 2: .93}.get(i, .985); v.co.x = cx+(v.co.x-cx)*k; v.co.y = cy+(v.co.y-cy)*k; v.co.z += (up-trim)/H
    for f in r['geom']:
        if isinstance(f, bmesh.types.BMFace):
            for l in f.loops: l[L].uv = plain
bmesh.ops.recalc_face_normals(bl, faces=bl.faces); bl.to_mesh(trousers.data)
dish = {}
for k, g in arm.items():         # round shoulder: the rim is drawn inwards along a half ball
    o, b = part(k, g); U = b.loops.layers.uv.active; left = {e for e in b.edges if e.is_boundary}; loops = []
    while left:
        st = [left.pop()]; g = [st[0]]
        while st:
            for v in st.pop().verts:
                for e in v.link_edges:
                    if e in left: left.discard(e); st.append(e); g.append(e)
        loops.append(g)
    rim_ = max(loops, key=len); bmesh.ops.holes_fill(b, edges=[e for g in loops if g is not rim_ for e in g], sides=0); cur = relax(b, lambda e: True); P = np.array([v.co[:] for e in cur for v in e.verts]); c = Vector(P.mean(0)); far = Vector(np.mean([v.co[:] for v in b.verts], axis=0)); ax = (c-far).normalized(); rad = float(np.linalg.norm(P-P.mean(0), axis=1).mean()); base = {}; ROWS = 7
    tone = lambda f: px[int(f.loops[0][U].uv.y*h) % h, int(f.loops[0][U].uv.x*w) % w]; near = [{f for e in cur for v in e.verts for f in v.link_faces}]
    for _ in range(9): near.append({f for q in near[-1] for v in q.verts for f in v.link_faces})
    q = list(near[9]-near[3]); tint = np.array([tone(f) for f in q]); good = np.median(tint, axis=0); plain = q[int(np.linalg.norm(tint-good, axis=1).argmin())].loops[0][U].uv.copy()       # skin colour, read a little away from the cut
    ok = [f for f, t in zip(q, tint) if np.linalg.norm(t-good) < .1]; at = np.array([f.calc_center_median()[:] for f in ok]); spots = [f.loops[0][U].uv.copy() for f in ok]
    for f in near[3]:             # the cloth has bled onto the skin along the cut: colour of the closest clean skin
        if np.linalg.norm(tone(f)-good) > .13:
            n = spots[int(np.linalg.norm(at-np.array(f.calc_center_median()[:]), axis=1).argmin())]      # ONE spot per face: two spots can lie on two UV islands, and the face then shows everything between them
            for l in f.loops: l[U].uv = n
    dish[k] = plain
    for i in range(1, ROWS+1):
        r = bmesh.ops.extrude_edge_only(b, edges=cur); new = [v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)]; cur = [e for e in r['geom'] if isinstance(e, bmesh.types.BMEdge)]; nx = {}
        for v in new: u = min((e.other_vert(v) for e in v.link_edges if e.other_vert(v) not in new), key=lambda u: (u.co-v.co).length); nx[v] = base.get(u, u.co.copy())
        for v in new: t = np.pi/2*i/(ROWS+.5); d = nx[v]-c; flat = d-ax*d.dot(ax); v.co = c+flat*np.cos(t)+ax*(d.dot(ax)*np.cos(t)+rad*.75*np.sin(t))
        base = nx
        for f in r['geom']:
            if isinstance(f, bmesh.types.BMFace):
                for l in f.loops: l[U].uv = plain
    mid = b.verts.new(c+ax*rad*.75)
    for e in cur:
        for l in b.faces.new((*e.verts, mid)).loops: l[U].uv = plain
    bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); print('COAT', k, 'armhole centre', [round(x, 3) for x in c], 'radius', round(rad, 3))
if arm:                          # the coat is hollow: a skin inside each armhole, or one sees through the body when the arm goes up
    b = bmesh.new(); b.from_mesh(coat.data); U = b.loops.layers.uv.active; left = {e for e in b.edges if e.is_boundary and abs(e.verts[0].co.x) > AX and e.verts[0].co.z > top+.1}
    while left:
        st = [left.pop()]; g = [st[0]]
        while st:
            for v in st.pop().verts:
                for e in v.link_edges:
                    if e in left: left.discard(e); st.append(e); g.append(e)
        if len(g) < 12: continue
        c = sum((v.co for e in g for v in e.verts), Vector())/(2*len(g)); sg = 1 if c.x > 0 else -1; cur = g
        for sc_, dx in ((.97, .012), (.8, .035), (.5, .045), (.2, .05)):
            r = bmesh.ops.extrude_edge_only(b, edges=cur); cur = [e for e in r['geom'] if isinstance(e, bmesh.types.BMEdge)]; prev = 1 if sc_ == .97 else last
            for v in r['geom']:
                if isinstance(v, bmesh.types.BMVert): v.co = Vector((v.co.x+(c.x-v.co.x)*(1-sc_/prev[0])-sg*(dx-prev[1]), c.y+(v.co.y-c.y)*sc_/prev[0], c.z+(v.co.z-c.z)*sc_/prev[0])) if prev != 1 else Vector((v.co.x-sg*dx, c.y+(v.co.y-c.y)*sc_, c.z+(v.co.z-c.z)*sc_))
            last = (sc_, dx)
            for f in r['geom']:
                if isinstance(f, bmesh.types.BMFace):
                    for l in f.loops: l[U].uv = dish['Arm_L' if sg > 0 else 'Arm_R']
        mid = b.verts.new(c-Vector((sg*.05, 0, 0)))
        for e in cur:
            for l in b.faces.new((*e.verts, mid)).loops: l[U].uv = dish['Arm_L' if sg > 0 else 'Arm_R']
    bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(coat.data); b.free()
for o in (coat, trousers):
    for m in o.data.materials: m.use_backface_culling = False       # one sees inside the coat from below
bpy.data.objects.remove(body); print('COAT parts', [(o.name, len(o.data.polygons)) for o in bpy.data.objects if o.type == 'MESH']); bpy.ops.export_scene.gltf(filepath=out, export_format='GLB')
