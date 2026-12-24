# Blender: -- in.npz out.npy     thickness of a mesh at each vertex, by a ray sent inwards (P points, T triangles, N normals). Called by animal_skin.py
import sys, numpy as np; from mathutils import Vector; from mathutils.bvhtree import BVHTree
a, b = sys.argv[-2:]; z = np.load(a); P, T, N = z['P'], z['T'], z['N']; t = BVHTree.FromPolygons([Vector(p) for p in P], T.tolist()); np.save(b, [(t.ray_cast(Vector(p-n*1e-3), Vector(-n))[3] or 1.) for p, n in zip(P, N)])
