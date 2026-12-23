"""Did the generator invent a floor under the object? (It then fills the whole volume and the object keeps less than half of the detail.)
python checks.py <x_shape.glb> ...      reads <x_shape>_nobg.png next to it. Y is up in these files.
A flat board on edge instead of the object (ratio .03 for a feather) is refused too. The floor needs BOTH signs, because a good part seen at an angle fails the first one: silhouette much wider than in the image, and a slab at the bottom as wide as everything."""
import sys, numpy as np
def floor_disc(verts, alpha):
    ys, xs = np.where(np.asarray(alpha) > 127); lo, hi = verts.min(0), verts.max(0); e = hi-lo; ratio = (e[0]/e[1])/((np.ptp(xs)+1)/(np.ptp(ys)+1)); low = verts[verts[:, 1] < lo[1]+.05*e[1]]; span = np.ptp(low, axis=0)/e
    return bool(ratio < .5 or ratio > 1.25 and min(span[0], span[2]) > .9), f'silhouette ratio {ratio:.2f}, bottom slab spans {span[0]:.2f} x {span[2]:.2f}'
if __name__ == '__main__':
    import trimesh; from PIL import Image
    for f in sys.argv[1:]: bad, why = floor_disc(np.asarray(trimesh.load(f, force='mesh', process=False).vertices), np.array(Image.open(f[:-4]+'_nobg.png').convert('RGBA'))[..., 3]); print('FLOOR DISC' if bad else 'ok        ', f[-45:], why)
