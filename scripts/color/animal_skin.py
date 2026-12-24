"""Scales in relief, one palette and the place of the claws, over a WHOLE animal at once (references/animal.md). CPU, about 15 s.
<python of Hunyuan3D> animal_skin.py model.glb out_dir profile.json      model.glb = the coloured file of generate.py; profile: copy profiles/dragon_animal.json
Writes out_dir/color.png, normal.png, claws.npy, read by assemble/animal_build.py. Cream zones (belly, ribs) and thin spikes get no scales."""
import json, os, subprocess, sys, tempfile
import numpy as np, trimesh, scipy.sparse as sp; from PIL import Image; from scipy.spatial import cKDTree; from scipy.cluster.vq import kmeans2
src, out, prof = sys.argv[1:4]; C = json.load(open(prof, encoding='utf8')); os.makedirs(out, exist_ok=True); here = os.path.dirname(os.path.abspath(__file__)); BL = os.environ.get('BLENDER', r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'); rng = np.random.default_rng(5)
step = lambda x, a, b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1)); grey = np.array([.3, .59, .11])
m = trimesh.load(src).dump(concatenate=True); img = getattr(m.visual, 'material', None); img = getattr(img, 'baseColorTexture', None)
if img is None: sys.exit('REFUSED: this model has no colours: give the textured file, not *_shape.glb')
# frame: looks at +X, Z up, ground 0, height 1
g = m.vertices; a = np.radians(-C['front']); x, y = g[:, 0], -g[:, 2]; V = np.c_[x*np.cos(a)-y*np.sin(a), x*np.sin(a)+y*np.cos(a), g[:, 1]]; V = (V-[0, 0, V[:, 2].min()])/np.ptp(V[:, 2])
F = m.faces; A = np.asarray(img.convert('RGB')).astype(np.float32)/255; H, W = A.shape[:2]; UV = np.c_[m.visual.uv[:, 0]*W-.5, (1-m.visual.uv[:, 1])*H-.5]
# welded copy: a seam of the picture is not a seam of the skin
_, first, inv = np.unique(V.round(5), axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); P = V[first]; T = inv[F]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; n = len(P); w = trimesh.Trimesh(P, T, process=False)
E = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); G = sp.coo_matrix((np.ones(2*len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n)).tocsr(); G.data[:] = 1; G = sp.diags(1/np.maximum(np.asarray(G.sum(1)).ravel(), 1)) @ G
def smooth(x, k):
    for _ in range(k): x = .5*x+.5*(G @ x)
    return x
c = np.zeros((n, 3)); cnt = np.zeros(n); px = A[np.clip(UV[:, 1].round().astype(int), 0, H-1), np.clip(UV[:, 0].round().astype(int), 0, W-1)]; np.add.at(c, inv, px); np.add.at(cnt, inv, 1); c /= cnt[:, None]
lum = c @ grey; sat = (c.max(1)-c.min(1))/np.maximum(c.max(1), .01); cream = smooth(((lum > .42) & (sat < .5)).astype(float), 3); brown = 1-step(cream, .25, .6)
with tempfile.TemporaryDirectory() as tmp:
    np.savez(tmp+'/a.npz', P=P, T=T, N=w.vertex_normals); subprocess.run([BL, '-b', '--factory-startup', '--python-exit-code', '1', '--python', here+'/thickness.py', '--', tmp+'/a.npz', tmp+'/b.npy'], check=True, capture_output=True); thick = smooth(np.minimum(np.load(tmp+'/b.npy'), .3), 4)
# a spike is much thinner than what surrounds it; a toe too, so the legs are left out of this test
near = np.array([thick[i].max() for i in cKDTree(P).query_ball_point(P, .055)]); leg = (P[:, 0] > C['leg']['x_min']) & (abs(P[:, 1]) > C['leg']['y_min']); spike = smooth(np.where(leg, 0, 1-step(thick/near, .42, .62)), 1); skin = brown*(1-spike)*np.where(leg, 1, step(thick, .008, .02))
b = np.maximum(brown, .02)[:, None]; base = smooth(c*b, 14)/smooth(b, 14)      # the palette of the model itself, without its half-painted scales
# claws: the tips of the toes, for each of the four feet
f = C['foot']; claws = []; low = (P[:, 2] < f['top']) & (P[:, 0] > f['x_min'])
for sy in (-1, 1):
    q = np.where(low & (P[:, 1]*sy > f['y_min']))[0]
    if len(q) < 50: sys.exit(f'REFUSED: no feet where the profile says (side {sy}): check "front" and "foot"')
    xs = P[q, 0]; _, lab = kmeans2(xs[:, None], np.array([[xs.min()], [xs.max()]]), minit='matrix')
    for s in (0, 1):
        k = q[lab == s]; ankle = P[k][P[k][:, 2] > .7*f['top']][:, :2]
        if len(k) < 30 or not len(ankle): sys.exit('REFUSED: a foot is missing: check "front" and "foot"')
        r = np.linalg.norm(P[k, :2]-ankle.mean(0), axis=1); t = cKDTree(P[k])
        for i in np.argsort(-r):
            if r[i] < f['toe_from_ankle']: break
            if r[i] >= r[t.query_ball_point(P[k[i]], .03)].max(): p = P[k[t.query_ball_point(P[k[i]], .016)]].mean(0); u = (p-P[k[t.query_ball_point(P[k[i]], .05)]].mean(0))*[1, 1, 0]; claws.append(np.r_[p, u/np.linalg.norm(u)])
print('claws', len(claws))
if len(claws) != C['claws']: sys.exit(f'REFUSED: {len(claws)} claws found, {C["claws"]} in the profile. Tail or heel counted? Change "foot", or count again on the picture')
np.save(out+'/claws.npy', claws)
# every texel: its place on the skin, and what the vertices say there
val = np.c_[P, base, skin, brown][inv]; tex = np.full((H, W, 8), np.nan, np.float32); size = np.full((H, W), 1e-3, np.float32)
for t in F:
    p, q = UV[t], val[t]; d = (p[1, 0]-p[0, 0])*(p[2, 1]-p[0, 1])-(p[2, 0]-p[0, 0])*(p[1, 1]-p[0, 1])
    if abs(d) < 1e-6: continue
    x0, y0 = np.maximum(np.floor(p.min(0)-2).astype(int), 0); x1, y1 = np.minimum(np.ceil(p.max(0)+2).astype(int), (W-1, H-1)); gx, gy = np.meshgrid(np.arange(x0, x1+1), np.arange(y0, y1+1)); u = ((gx-p[0, 0])*(p[2, 1]-p[0, 1])-(p[2, 0]-p[0, 0])*(gy-p[0, 1]))/d; v = ((p[1, 0]-p[0, 0])*(gy-p[0, 1])-(gx-p[0, 0])*(p[1, 1]-p[0, 1]))/d; e = 2/abs(d)**.5
    inside = (u > -1e-3) & (v > -1e-3) & (u+v < 1.001); o = (u > -e) & (v > -e) & (u+v < 1+e) & (inside | np.isnan(tex[gy, gx, 0])); tex[gy[o], gx[o]] = (q[0]+u[..., None]*(q[1]-q[0])+v[..., None]*(q[2]-q[0]))[o]; size[gy[o], gx[o]] = (np.linalg.norm(np.cross(q[1, :3]-q[0, :3], q[2, :3]-q[0, :3]))/abs(d))**.5
ok = ~np.isnan(tex[..., 0]); Q = tex[ok]; pos = Q[:, :3]
# scales: seeds at a distance that depends on the zone, each texel belongs to its nearest seed
S, fi = trimesh.sample.sample_surface(w, 260000, seed=5); S = S[skin[T[fi]].mean(1) > .05]; rad = np.interp(S[:, 2], *C['scale_by_height'])*np.interp(S[:, 0], *C['scale_by_length']); t = cKDTree(S); alive = np.ones(len(S), bool); seeds = []
for i in range(len(S)):
    if alive[i]: seeds.append(i); alive[t.query_ball_point(S[i], rad[i])] = False
S, rad = S[seeds], rad[seeds]; d, k = cKDTree(S).query(pos, k=2, workers=8); k = k[:, 0]; edge = (d[:, 1]-d[:, 0])/rad[k]; tilt = np.clip(((S[k]-pos)*[1, 0, .35]).sum(1)/rad[k], -1, 1); sk = np.clip(Q[:, 6], 0, 1); print('scales', len(S))
h = np.zeros((H, W), np.float32); h[ok] = rad[k]*(.22*step(edge, 0, .5)+.16*tilt*step(edge, 0, .3))*sk; gx = np.zeros_like(h); gy = np.zeros_like(h); ox = ok[:, 2:] & ok[:, :-2]; oy = ok[2:] & ok[:-2]; gx[:, 1:-1][ox] = ((h[:, 2:]-h[:, :-2])/2)[ox]; gy[1:-1][oy] = ((h[2:]-h[:-2])/2)[oy]
nm = np.dstack([-gx/size, gy/size, np.ones_like(h)]); nm /= np.linalg.norm(nm, axis=2, keepdims=True); Image.fromarray(((nm*.5+.5)*255).round().astype(np.uint8)).save(out+'/normal.png')
bb = np.clip(Q[:, 3:6], 0, 1); bw = np.clip(Q[:, 7], 0, 1)[:, None]; pat = (.70+.34*step(edge, 0, .3))*(1+.10*tilt)*rng.normal(1, .07, len(S))[k]; new = np.clip((bb*.86+(bb @ grey)[:, None]*.14)*1.04, 0, 1)*pat[:, None]
A[ok] = (bb*bw+A[ok]*(1-bw))*(1-sk[:, None])+new*sk[:, None]; Image.fromarray((np.clip(A, 0, 1)*255).astype(np.uint8)).save(out+'/color.png'); print('SKIN done', out)
