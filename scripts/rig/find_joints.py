# First guess of the joints of a humanoid generated in ONE piece (A-pose, arms away from the body), from cross-sections. Writes a normalised model, a profile and a control picture.
# Blender: -- body.glb out_body.glb out_profile.json out_check.png [head.glb-will-be-added: cut=<z>]
# ALWAYS look at the picture (and ask agy): baggy trousers move the hips, a vest moves the shoulders. Correct the numbers in the profile by hand.
import bpy, sys, os, json, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import clips
a = sys.argv[sys.argv.index('--')+1:]; src, out, prof, png = a[:4]; cutz = next((float(x[4:]) for x in a[4:] if x.startswith('cut=')), None)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src); obs = [o for o in bpy.data.objects if o.type == 'MESH']
for o in obs: m = o.matrix_world.copy(); o.parent = None; o.data.transform(m); o.matrix_world.identity()
for o in bpy.data.objects: o.select_set(o in obs)
bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join() if len(obs) > 1 else None; o = bpy.context.view_layer.objects.active; o.name = o.data.name = 'Body'; clips.sew(o)
V = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); k = 2/np.ptp(V[:, 2]); low = V[V[:, 2] < V[:, 2].min()+.3/k]; mid = (low[:, 0].min()+low[:, 0].max())/2     # centre between the feet
V = (V-[mid, np.median(V[:, 1]), V[:, 2].min()])*k-[0, 0, 1]; o.data.vertices.foreach_set('co', V.astype(np.float32).ravel()); o.data.update()
o.data.calc_loop_triangles(); T = np.empty(len(o.data.loop_triangles)*3, np.int32); o.data.loop_triangles.foreach_get('vertices', T); A = V[T.reshape(-1, 3)]; n = np.cross(A[:, 1]-A[:, 0], A[:, 2]-A[:, 0]); ar = np.linalg.norm(n, axis=1)
rng = np.random.default_rng(0); i = rng.choice(len(A), 250000, p=ar/ar.sum()); r = rng.random((len(i), 2)); f = r.sum(1) > 1; r[f] = 1-r[f]; P = A[i, 0]+r[:, :1]*(A[i, 1]-A[i, 0])+r[:, 1:]*(A[i, 2]-A[i, 0]); N = n[i]/ar[i][:, None]
def runs(z, side=None, h=.012):       # filled intervals of |x| at height z
    q = P[abs(P[:, 2]-z) < h]; q = q if side is None else q[q[:, 0]*side > 0]; b = np.zeros(110, bool); b[np.clip((abs(q[:, 0])*100).astype(int), 0, 109)] = True; R = []; s = None
    for j, x in enumerate(np.append(b, False)):
        if x and s is None: s = j
        if not x and s is not None: R.append((s/100, j/100)); s = None
    return [(p, q_) for p, q_ in R if q_-p > .015] or [(0, 0)]
Z = np.arange(-.9, .9, .02); crotch = next((z for z in Z if all(runs(z+d)[0][0] < .015 and runs(z+d)[0][1] > .05 for d in (0, .02, .04))), -.1)
hip_z = float(np.clip(crotch+.12, -.03, .05)); box = lambda q: (q.min(0)+q.max(0))/2
def leg(z): p, q = max((x for x in runs(z) if x[1] < .45), key=lambda x: x[1]-x[0]); s = P[(abs(P[:, 2]-z) < .015) & (abs(P[:, 0]) >= p) & (abs(P[:, 0]) <= q)]; return (p+q)/2, float((s[:, 1].min()+s[:, 1].max())/2), q-p
zs = np.arange(-.80, crotch-.03, .03); C = np.array([leg(z)[:2] for z in zs]); fx, fy = np.polyfit(zs, C[:, 0], 1), np.polyfit(zs, C[:, 1], 1)
w = [(leg(z)[2], z) for z in np.arange(-.90, -.80, .01)]; ank = min(w)[1]; ax_, ay, _ = leg(ank); J = {}
J['Leg'] = [max(.075, float(np.polyval(fx, hip_z))*.92), float(np.polyval(fy, hip_z)), hip_z]; kz = (hip_z+ank)/2+.03; kx, ky, _ = leg(kz) if kz < crotch-.02 else (float(np.polyval(fx, kz)), float(np.polyval(fy, kz)), 0); J['Shin'] = [kx, ky-.01, kz]; J['Foot'] = [ax_, ay, float(ank)]
foot = P[P[:, 2] < -.93]; y0, y1 = foot[:, 1].min(), foot[:, 1].max(); at = lambda y: float(np.mean([(abs(q).min()+abs(q).max())/2 for q in [foot[abs(foot[:, 1]-y) < .02][:, 0]]])); yb = y0+.36*(y1-y0); J['ToeBase'] = [at(yb), float(yb), -.965]; J['ToeEnd'] = [at(y0+.02), float(y0), -.965]
apart = lambda z: len(runs(z)) > 1 and runs(z)[-1][0] > .1; first = next((z for z in np.arange(-.1, .5, .01) if apart(z)), .5); arm_z = []       # climb from the hands: the gap above the shoulders (beside the neck) must not count
for z in np.arange(first, .8, .01):
    if apart(z): arm_z.append(z)
    elif not apart(z+.01) and not apart(z+.02): break
assert arm_z and first < .4, 'arms not separated from the body: regenerate in A-pose'; pit = float(max(arm_z)); R = runs(pit); inner = (R[-2][1]+R[-1][0])/2
gap = {round(z, 2): (runs(z)[-2][1]+runs(z)[-1][0])/2 for z in arm_z if len(runs(z)) > 1}; zk = np.array(sorted(gap)); gx = np.array([gap[z] for z in zk]); arm = P[(P[:, 2] < pit) & (P[:, 2] > hip_z-.35) & (abs(P[:, 0]) > np.interp(P[:, 2], zk, gx, left=gx[0]))]; Q = np.abs(arm*[1, 0, 0])+arm*[0, 1, 1]
sh = P[(abs(P[:, 2]-pit-.05) < .02) & (abs(P[:, 0]) > inner-.05)]; top = P[(abs(abs(P[:, 0])-inner-.03) < .02) & (P[:, 2] > pit)][:, 2].max(); shoulder = np.array([inner+.02, float(np.median(sh[:, 1])), (pit+top)/2+.01])
far = Q[np.argsort(-np.linalg.norm(Q-shoulder, axis=1))[:200]].mean(0); d = far-shoulder; L = np.linalg.norm(d); d /= L; t = (Q-shoulder) @ d/L
ring = lambda x: Q[abs(t-x) < .02]; J['Arm'] = shoulder.tolist(); J['ForeArm'] = (box(ring(.35))+[0, .008, 0]).tolist(); wr = min((float(np.prod(np.ptp(ring(x)-np.outer((ring(x)-shoulder) @ d, d), axis=0)[:2])), x) for x in np.arange(.66, .80, .02))[1]; J['Hand'] = box(ring(wr)).tolist(); J['HandEnd'] = far.tolist()
fr = lambda z: P[(abs(P[:, 0]) < .03) & (abs(P[:, 2]-z) < .012)][:, 1].min(); jump = [(fr(z+.02)-fr(z-.02), z) for z in np.arange(max(pit+.12, .5), .86, .01)]; chin = float(min(jump)[1])       # the throat jumps forward to the chin
neck = min((runs(z)[0][1], z) for z in np.arange(chin-.06, chin+.03, .01))[1]
body_y = lambda z: float(box(P[(abs(P[:, 2]-z) < .02) & (abs(P[:, 0]) < .1)])[1]); hz = hip_z+.08; up = lambda f: hz+f*(float(neck)-hz); C0 = {'Hips': hz, 'Spine1': up(.19), 'Spine2': up(.32), 'Chest': up(.45), 'Neck1': float(neck), 'Head': float(neck)+.09}
joints = {n: [0, round(body_y(z)*(.6 if n in ('Hips', 'Spine1', 'Spine2', 'Chest') else 1), 3), round(z, 3)] for n, z in C0.items()} | {'HeadTop': [0, 0, .99]} | {'Right'+n: [round(-v[0], 3), round(v[1], 3), round(v[2], 3)] for n, v in J.items()}
joints['RightShoulder'] = [round(joints['RightArm'][0]*.25, 3), round(joints['RightArm'][1]*.6, 3), round(joints['RightArm'][2]+.07, 3)]      # inner end of the collarbone
B = [[n, p, q] for n, p, q in (('Hips', None, 'Spine1'), ('Spine1', 'Hips', 'Spine2'), ('Spine2', 'Spine1', 'Chest'), ('Chest', 'Spine2', 'Neck1'), ('Neck1', 'Chest', 'Head'), ('Head', 'Neck1', 'HeadTop'))]+[['Right'+n, p, 'Right'+q] for n, p, q in (('Shoulder', 'Chest', 'Arm'), ('Arm', 'RightShoulder', 'ForeArm'), ('ForeArm', 'RightArm', 'Hand'), ('Hand', 'RightForeArm', 'HandEnd'), ('Leg', 'Hips', 'Shin'), ('Shin', 'RightLeg', 'Foot'), ('Foot', 'RightShin', 'ToeBase'), ('ToeBase', 'RightFoot', 'ToeEnd'))]
parts = {'Body': {'auto': True, 'chin': round(chin, 3), 'crotch': round(float(crotch), 3)}}
if cutz is not None:
    import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().z > cutz and abs(f.calc_center_median().x) < .2], context='FACES'); bm.to_mesh(o.data); bm.free(); parts['Body']['chin'] = 9
lines = lambda x: '{\n'+',\n'.join('  %s: %s' % (json.dumps(p), '[\n'+',\n'.join('    '+json.dumps(b) for b in v)+'\n  ]' if p == 'bones' else json.dumps(v)) for p, v in x.items())+'\n}\n'
open(prof, 'w', encoding='utf8').write(lines({'note': 'Guessed by find_joints.py: check the picture, then correct. RIGHT side (x<0), mirrored to the left.', 'ground': -1.0, 'joints': joints, 'bones': B, 'half_bones': {'RightArmSwing': ['RightShoulder', 'RightArm', 1.0, 'RightForeArm', 180], 'RightArmTwist': ['RightArmSwing', 'RightArm', .5]}, 'parts': parts}))
# picture: front and side, joints in red (yellow line = chin, blue = crotch)
S = 720; img = np.full((S, 2*S, 4), .62, np.float32); img[..., 3] = 1
for v, (c, e) in enumerate(((0, 1), (1, 0))):
    u = P[:, c]*(1 if v == 0 else -1); depth = P[:, 1] if v == 0 else P[:, 0]; q = np.argsort(-depth); X = ((u[q]*.45+.5)*S).astype(int)+v*S; Y = ((P[q, 2]*.45+.5)*S).astype(int); sh_ = .25+.6*np.clip(N[q] @ np.array([-.4, -.8, .45] if v == 0 else [-.9, -.3, .4]), 0, 1)
    for dx in (0, 1):
        for dy in (0, 1): img[np.clip(Y+dy, 0, S-1), np.clip(X+dx, 0, 2*S-1), :3] = sh_[:, None]
    pt = lambda n: (lambda j: (int(((j[c] if v == 0 else -j[c])*.45+.5)*S)+v*S, int((j[2]*.45+.5)*S)))(joints[n])
    for n, _, tip in B:
        (x0, y0_), (x1, y1_) = pt(n), pt(tip)
        for s in np.linspace(0, 1, 200): img[int(y0_+(y1_-y0_)*s), int(x0+(x1-x0)*s), :3] = (.1, .8, .2)
    for n in joints: x, y = pt(n); img[y-4:y+5, x-4:x+5, :3] = (.9, .05, .05)
    for z, col in ((chin, (.95, .85, .1)), (float(crotch), (.1, .3, .95))): img[int((z*.45+.5)*S), v*S+200:v*S+520, :3] = col
im = bpy.data.images.new('c', 2*S, S); im.pixels.foreach_set(img.ravel()); im.filepath_raw = png; im.file_format = 'PNG'; im.save()
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True)
print('JOINTS crotch %.2f armpit %.2f neck %.2f chin %.2f' % (crotch, pit, neck, chin)); print('JOINTS', {k_: v for k_, v in joints.items()})
