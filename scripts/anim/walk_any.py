# A walk for ANY legged creature that has a skeleton (UniRig output): finds the legs, plants the feet, sways tail, neck and antennae. No profile, no bone names.
# Blender: -- rigged.glb out.glb legs=4 [front=-y|x|-x|y] [stride=.5] [lift=.12] [seconds=1.2]      legs = the REAL number: it stops when the skeleton has another one
# stride and lift are fractions of the leg height. In-place cycle, 30 fps, clip "Walk". Humanoids: use Kimodo and rig_humanoid.py instead.
import bpy, sys, os, math, numpy as np
from mathutils import Vector, Quaternion, Matrix
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import clips
a = sys.argv[sys.argv.index('--')+1:]; src, out = a[:2]; opt = dict(x.split('=') for x in a[2:]); assert set(opt) <= {'front', 'stride', 'lift', 'seconds', 'legs'}, f'unknown option in {a[2:]}'; assert 'legs' in opt, 'legs=<real number of legs> is missing'; FWD = {'-y': Vector((0, -1, 0)), 'y': Vector((0, 1, 0)), 'x': Vector((1, 0, 0)), '-x': Vector((-1, 0, 0))}[opt.get('front', '-y')]; UP = Vector((0, 0, 1)); SIDE = FWD.cross(UP)
rig, obs = clips.load(src); rig.animation_data_clear(); [bpy.data.actions.remove(x) for x in list(bpy.data.actions)]; W = rig.matrix_world; B = rig.data.bones; T = Matrix.Translation
R = {b.name: W @ b.matrix_local for b in B}; H = {n: m.translation.copy() for n, m in R.items()}; par = {b.name: b.parent and b.parent.name for b in B}; kids = {b.name: [c.name for c in b.children] for b in B}; order = [b.name for b in B if not b.parent]
for n in order: order.extend(kids[n])
P = np.array([(o.matrix_world @ v.co)[:] for o in obs for v in o.data.vertices]); ground = P[:, 2].min(); tall = float(np.ptp(P[:, 2]))
def lopsided(axis):             # how different are the two halves of the body along this axis (8 models: left and right .00 to .17, head and tail .11 to .47, except a leopard with its tail curled to one side: .35 and .31, caught further down)
    s = P @ np.array(axis); s = s-(s.min()+s.max())/2; b = np.minimum((np.abs(s)/np.abs(s).max()*12).astype(int), 11); top = np.full((2, 12), ground); np.maximum.at(top, ((s > 0).astype(int), b), P[:, 2]); return float(np.abs(top[0]-top[1]).mean())/tall
WRONG = f'front={opt.get("front", "-y")}: the creature seems to look along the other axis: '; assert lopsided(SIDE) < max(.05, 2*lopsided(FWD)), WRONG+'left and right are far less alike than head and tail'
NEAR = {}                       # points close to the ground, by the bone they follow most
TIP = {}                        # the skeleton often stops at the last joint: the real end of the limb is the lowest skin that follows its last bone
for o in obs:
    g = {i: v.name for i, v in enumerate(o.vertex_groups)}
    for v in o.data.vertices:
        if v.groups and (o.matrix_world @ v.co).z < ground+.15*tall: NEAR.setdefault(g[max(v.groups, key=lambda x: x.weight).group], []).append((*(o.matrix_world @ v.co), 1))
        for x in v.groups:
            if x.weight > .5 and not kids[g[x.group]]: TIP.setdefault(g[x.group], []).append(o.matrix_world @ v.co)
def tip(q): z = min(p.z for p in q); l = [p for p in q if p.z < z+.012*tall]; m = sum(l, Vector())/len(l); m.z = z; return m        # middle of the sole, not its far end: the foot must not slide when the leg turns
TIP = {n: tip(q) for n, q in TIP.items()}
# leg = a branch whose ends are all on the ground, side by side: one foot, with or without toes
below = lambda n: [n]+[y for c in kids[n] for y in below(c)]; end = lambda n: TIP.get(n, H[n]); down = lambda n: min(end(n).z, H[n].z) < ground+.1*tall; centre = float(np.median(P @ np.array(SIDE)))      # not the middle of the box: a tail curled to one side moves it
foot_of = lambda e, n: down(e) and (end(e)-end(n)).to_2d().length < .25*tall and (end(e).dot(SIDE) > centre) == (end(n).dot(SIDE) > centre)
legs = []; seen = set()        # one chain hip -> toe each
for n in sorted((n for n in order if not kids[n] and down(n)), key=lambda n: end(n).z):
    if n in seen: continue
    c = [n]; p = par[n]
    while p and par[p] and all(foot_of(e, n) for e in below(p) if not kids[e]): c.insert(0, p); p = par[p]
    if len(c) > 2 and H[c[0]].z-ground > .2*tall and H[c[0]].z-end(n).z > .15*tall: legs.append(c); seen |= set(below(c[0]))
# every leg has a twin on the other side; a tail that touches the ground has none
flip = lambda v: v-SIDE*2*(v.dot(SIDE)-centre); gap = lambda c, d: ((flip(H[c[0]])-H[d[0]]).length+(flip(end(c[-1]))-end(d[-1])).length)/tall
twin = [min((j for j in range(len(legs)) if j != i), key=lambda j: gap(legs[i], legs[j]), default=i) for i in range(len(legs))]; alone = [i for i in range(len(legs)) if twin[i] == i or twin[twin[i]] != i or gap(legs[i], legs[twin[i]]) > .35]
tails = [legs[i] for i in alone]; legs = [c for i, c in enumerate(legs) if i not in alone]; double = [c[-1] for c in tails if any((end(c[-1])-end(l[-1])).length < .25*tall for l in legs)]; assert not double, f'two chains of bones in the same leg: {double}. Bad skeleton, run rig.sh with another seed'
if tails: print('NOT LEGS (no twin on the other side, a tail?):', *(c[-1] for c in tails))
for c in legs if len(legs) < 6 else []:        # two or four legs: those that hang from the same bone are left and right of each other, whatever the shape says (an insect may carry two legs of one side on one bone)
    m = [end(d[-1]).dot(SIDE) > centre for d in legs if par[d[0]] == par[c[0]]]; assert len(m) != 2 or m[0] != m[1], WRONG+f'{c[-1]} and the leg on the same bone are not left and right'
toes = {x for c in legs for x in below(c[0])}-{x for c in legs for x in c}        # toes: the other bones of the foot, they follow rigidly
assert len(legs) == int(opt['legs']) > 1, f'{len(legs)} legs found instead of {opt["legs"]}: a leg without bones, or a creature that does not look straight along {opt.get("front", "-y")} (turn it first). Found: {legs}'
# foot = the last bones, those whose joint is lower than a third of the hip (10 models: feet and hocks 33 % at most, knees 42 % and more): it moves as one block and the leg ends at its first joint; none (spider) = it ends at its tip
END, FLAT = {}, {}; lies = lambda x, c: H[x].z-ground < .35*(H[c[0]].z-ground)
for c in legs:
    i = len(c)
    while i > 2 and lies(c[i-1], c): i -= 1
    END[c[-1]] = [H[x] for x in c[:i+1]] if i < len(c) else [H[x] for x in c]+[end(c[-1])]; FLAT[c[-1]] = i
mid = sum((H[c[-1]].dot(SIDE) for c in legs))/len(legs); rows = [sorted((c for c in legs if (H[c[-1]].dot(SIDE) > mid) == s), key=lambda c: -H[c[0]].dot(FWD)) for s in (True, False)]; assert len(rows[0]) == len(rows[1]), 'legs not in pairs'
n = len(rows[0]); phase = {}
for s, row in enumerate(rows):
    for i, c in enumerate(row): phase[c[-1]] = (.25*i+.5*s) % 1 if n == 2 else (.5*((i+s) % 2))        # a foot lands at 1-phase. Four legs: hind, then front of the SAME side, as real animals do; six or eight: alternate
duty = .65 if n == 2 else .55; F = round(30*float(opt.get('seconds', 1.2))); height = {c[-1]: H[c[0]].z-END[c[-1]][-1].z for c in legs}; low = min(height.values()); STR, LIFT = float(opt.get('stride', .5))*low, float(opt.get('lift', .12))*low
HOME = {}                       # middle of the step: halfway between the two legs of a pair. A model is often sculpted in mid-stride: around its own place, one leg would stay behind the other for ever
for p, q in zip(*rows):
    m = (END[p[-1]][-1]-END[q[-1]][-1]).dot(FWD)/2; HOME[p[-1]], HOME[q[-1]] = END[p[-1]][-1]-FWD*m, END[q[-1]][-1]+FWD*m
DROOP = {}                      # toes hang in the air, but never by more than half the lift
for c in legs: L = (end(c[-1])-END[c[-1]][-1]).to_2d().length; DROOP[c[-1]] = min(math.radians(25), math.asin(min(1, .5*LIFT/max(L, 1e-6))))
def foot(c, t):                # in place: planted = slides straight back at constant speed; in the air = forward and up
    u = (t+phase[c[-1]]) % 1
    if u < duty: return HOME[c[-1]]+FWD*STR*(.5-u/duty), 0
    v = (u-duty)/(1-duty); m = -(1-duty)/duty; s = (v*v*(3-2*v)-.5)+m*(v*(1-v)**2+v*v*(v-1)); up = math.sin(math.pi*v)      # leaves and meets the ground at the speed of the ground, or the foot skids at both ends of the step
    return HOME[c[-1]]+FWD*STR*s+UP*LIFT*up, up
def upright(p): d = p[-1]-p[0]; return abs(d.dot(SIDE)) < .6*abs(d.z)        # legs under the body; insects and spiders spread theirs
def step(p0, target):          # legs under the body fold forward and back ONLY: every joint keeps its sideways place, the leg is solved flat, seen from the side. Folded where the knee is modelled, it opens outwards
    if not upright(p0): return solve(p0, target)
    n = len(p0)-1; slip = (target-p0[-1]).dot(SIDE); s = [v.dot(SIDE)+slip*i/n for i, v in enumerate(p0)]; flat = lambda v: v-SIDE*v.dot(SIDE); q = [flat(p0[0])]
    for i in range(n): a, L = flat(p0[i+1]-p0[i]), (p0[i+1]-p0[i]).length; q.append(q[-1]+a.normalized()*math.sqrt(max(L*L-(s[i+1]-s[i])**2, (.2*L)**2)))
    return [v+SIDE*x for v, x in zip(solve(q, flat(target)), s)]
def solve(p0, target):         # FABRIK from the rest shape: the leg keeps bending the way it was modelled
    L = [(q-p).length for p, q in zip(p0, p0[1:])]; tot = sum(L); p = [v.copy() for v in p0]; ax = (p[-1]-p[0]).normalized(); off = [v-p[0]-ax*(v-p[0]).dot(ax) for v in p]
    root = p0[0]; reach = (target-root).length; goal = target if reach < .998*tot else root+(target-root)*(.998*tot/reach)
    if max(o.length for o in off) < .04*tot:      # a straight leg does not say where it folds: the top only swings, the last two segments fold with the knee forward (folding higher makes the chest swell)
        q = ax.rotation_difference(goal-root); p = [root+q @ (v-root) for v in p0]; e = p[-3]; d = (goal-e).length; u = (goal-e)/d; f = (FWD-u*FWD.dot(u)).normalized(); x = max(-L[-2], min(L[-2], (L[-2]**2-L[-1]**2+d*d)/(2*d))); p[-2] = e+u*x+f*max(math.sqrt(max(L[-2]**2-x*x, 0)), .02*tot)
    for _ in range(60):
        p[-1] = goal.copy()
        for i in range(len(p)-2, -1, -1): p[i] = p[i+1]+(p[i]-p[i+1]).normalized()*L[i]
        p[0] = root.copy()
        for i in range(len(p)-1): p[i+1] = p[i]+(p[i+1]-p[i]).normalized()*L[i]
    return p
drop = 0                        # lower the body just enough for the longest step
for c, g in ((c, g) for c in legs for g in (.5, -.5)):        # both ends of the step
    e = END[c[-1]]; tot = sum((q-p).length for p, q in zip(e, e[1:])); d = HOME[c[-1]]+FWD*STR*g-e[0]; flat = d.x**2+d.y**2; assert flat < (.98*tot)**2, 'stride too long for the legs'; drop = max(drop, -d.z-math.sqrt((.985*tot)**2-flat))
legset = {x for c in legs for x in c}; depth = {}
for x in order: depth[x] = 0 if not par[x] else depth[par[x]]+1
free = [x for x in order if x not in legset | toes and par[x]]
NEAR = {x: np.array(p) for x, p in NEAR.items() if x in free and min(q[2] for q in p) < ground+.03*tall}
DRAG = {}                       # first bone of the tail -> its bones that touch the ground
for x in NEAR:
    y = x
    while par[y] and not legset & set(below(par[y])): y = par[y]
    if par[y] and not legset & set(below(y)): DRAG.setdefault(y, []).append(x)
rig['not_feet'] = ' '.join(x for xs in DRAG.values() for x in xs)        # check_creature_walk.py must not take a tail for a foot; skin on the ground that follows the BODY still counts: that is a leg without bones
rig['knees'] = ' '.join(x for c in legs if upright(END[c[-1]]) for x in c[1:FLAT[c[-1]]+1])        # the check measures how far these joints go sideways
# free bones sway a little, later and later along the chain; those away from the middle (wings, claws, ears) hardly do, or they swing like arms
tailset = {x for y in DRAG for x in below(y)}
def pose(t):
    w = 2*math.pi*t; D = {}
    for x in order:
        if not par[x]: D[x] = T(UP*(-drop+.012*low*math.sin(2*w)))@T(H[x])@Quaternion(FWD, math.radians(1.2)*math.sin(w)).to_matrix().to_4x4()@T(-H[x])
        elif x in legset or x in toes: continue
        else:
            k = .5 if legset & set(below(x)) else .4 if abs(H[x].dot(SIDE)-centre) > .06*tall and not x in tailset else 2.6 if len(kids[x]) < 2 else .8; q = Quaternion(UP, math.radians(k)*math.sin(w-.5*depth[x]))@Quaternion(SIDE, math.radians(.8*k)*math.sin(2*w-.5*depth[x])); D[x] = D[par[x]]@T(H[x])@q.to_matrix().to_4x4()@T(-H[x])
    for y, xs in DRAG.items():  # the tail turns up at its first bone, just enough to stay at the height it was modelled
        for _ in range(3):
            q = np.concatenate([NEAR[x] @ np.array(D[x]).T for x in xs]); p = q[q[:, 2].argmin()]; deep = min(NEAR[x][:, 2].min() for x in xs)-p[2]; h = D[y] @ H[y]; d = Vector((p[0]-h.x, p[1]-h.y, 0))
            if deep > 0 and d.length > deep: m = T(h)@Quaternion(d.cross(UP).normalized(), math.asin(deep/d.length)).to_matrix().to_4x4()@T(-h); D.update({x: m@D[x] for x in below(y)})
    err = 0; todo = sorted(legs, key=lambda c: depth[c[0]])
    for c in todo:
        base = D.get(par[c[0]], Matrix()); r0 = END[c[-1]]; p0 = [base@x for x in r0]; g, air = foot(c, t); p = step(p0, g); err = max(err, (p[-1]-g).length)
        for i, x in enumerate(c):
            if i < FLAT[c[-1]]: q = (r0[i+1]-r0[i]).rotation_difference(p[i+1]-p[i]); D[x] = T(p[i])@q.to_matrix().to_4x4()@T(-H[x])
            else: D[x] = T(p[-1])@Quaternion(SIDE, -DROOP[c[-1]]*air).to_matrix().to_4x4()@T(-r0[-1])
    for x in order:
        if x in toes: D[x] = D[par[x]]
    return D, err
for _ in range(5):              # the sway of the spine lifts some hips: lower the body until every foot reaches its place
    miss = max(pose(f/F)[1] for f in range(F))
    if miss < .001*tall: break
    drop += miss
act = bpy.data.actions.new('Walk'); rig.animation_data_create().action = act; PB = rig.pose.bones; prev = {}; worst = 0
for f in range(F+1):
    D, e = pose((f % F)/F); worst = max(worst, e)
    for x in order:
        b = (R[x].inverted()@(D[par[x]].inverted() if par[x] else Matrix())@D[x]@R[x]); pb = PB[x]; pb.rotation_mode = 'QUATERNION'; q = b.to_quaternion(); q = -q if x in prev and prev[x].dot(q) < 0 else q; prev[x] = q; pb.rotation_quaternion = q; pb.location = b.translation; pb.keyframe_insert('rotation_quaternion', frame=f); pb.keyframe_insert('location', frame=f)
assert worst < .01*tall, f'a foot misses its place by {worst/tall:.3f} of the height: shorter stride'
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, F; bpy.ops.export_scene.gltf(filepath=out, export_animation_mode='ACTIONS', export_force_sampling=True, export_extras=True)
print(f'WALK {len(legs)} legs, {len(free)} free bones, {F} frames, body lowered by {drop/low*100:.0f} % of the leg, worst foot error {worst/tall*100:.2f} % of the height; feet in landing order:', *sorted((c[-1] for r in rows for c in r), key=lambda n: -phase[n] % 1))
