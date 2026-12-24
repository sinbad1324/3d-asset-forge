"""Called by finish.py. Removes the scraps floating beside the object, and the broad flat facets that Pixal3D leaves on smooth areas (forehead, cheeks, robes); grooves, eyelids and hair stay.
clean.py in.glb out.glb [rounds=60] [angle=9]      A point moves only where the surface turns slowly (less than the angle), the volume is kept (Taubin). Textures and UV stay."""
import sys, numpy as np, trimesh, scipy.sparse as S, scipy.sparse.csgraph
src, dst = sys.argv[1:3]; rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 60; angle = float(sys.argv[4]) if len(sys.argv) > 4 else 9
sc = trimesh.load(src); g = list(sc.geometry.values()); assert len(g) == 1, len(g); m = g[0]; V = np.asarray(m.vertices, float); F = np.asarray(m.faces)
size = np.ptp(V, axis=0).max(); _, first, back = np.unique(np.round(V/(size*1e-6)).astype(np.int64), axis=0, return_index=True, return_inverse=True); back = back.ravel(); P = V[first].copy(); T = back[F]; T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; n = len(P)
E = np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]; A = S.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (n, n)).tocsr(); A = ((A+A.T) > 0).astype(float); L = S.diags(1/np.maximum(A.sum(1).A1, 1)) @ A
def normals(P): f = np.cross(P[T[:, 1]]-P[T[:, 0]], P[T[:, 2]]-P[T[:, 0]]); N = np.zeros((n, 3)); [np.add.at(N, T[:, i], f) for i in range(3)]; return N/np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-30)
def blur(x, k):
    for _ in range(k): x = L @ x
    return x
_, lab = S.csgraph.connected_components(A, directed=False); big = np.bincount(lab).argmax(); lo, hi = P[lab == big].min(0), P[lab == big].max(0); c_lo, c_hi = [np.full((lab.max()+1, 3), x) for x in (np.inf, -np.inf)]; np.minimum.at(c_lo, lab, P); np.maximum.at(c_hi, lab, P)
apart = ((c_lo > hi) | (c_hi < lo)).any(1)      # a scrap floating outside the box of the object: invented by the AI, removed
N = normals(P); near = blur(N, 6); far = blur(N, 30); near /= np.linalg.norm(near, axis=1, keepdims=True)+1e-12; far /= np.linalg.norm(far, axis=1, keepdims=True)+1e-12
bend = np.degrees(np.arccos(np.clip((near*far).sum(1), -1, 1))); w = np.clip((angle-bend)/(angle*.5), 0, 1); w = np.minimum(w, blur(w, 8))[:, None]; P0 = P.copy()
for _ in range(rounds):
    for k in (.6, -.61): P = P+w*k*(blur(P, 4)-P)
print('UNFACET %d points, %.0f %% smoothed, moved %.4f of the size at most, median bend %.1f deg' % (n, 100*(w > .5).mean(), np.linalg.norm(P-P0, axis=1).max()/size, np.median(bend))); assert np.linalg.norm(P-P0, axis=1).max() < .02*size
m.vertices = P[back]; m.vertex_normals = normals(P)[back]; keep = ~apart[lab[back[F[:, 0]]]]; print('SCRAPS removed', int(apart.sum()), 'with', int((~keep).sum()), 'faces'); m.update_faces(keep); m.remove_unreferenced_vertices(); sc.export(dst)
