"""Recolour a spider PBR texture toward target colours per body part, keeping the texture detail.
usage: python retouch_recolor.py <dir with base.png mr.png uv.npz>  -> base_new.png, mr_new.png
Targets: colours measured on the reference photo; material values from Gemini Carbon's critique."""
import sys, os, numpy as np
from PIL import Image, ImageDraw

d = sys.argv[1]
H = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255
# part: 0 abdomen, 1 cephalothorax, 2 legs.  Colours measured on the reference photo (median of the
# spider's pixels per region), times CAL so a render under render_glb.py lighting matches the photo
# brightness (measured: render 0.45 vs photo 0.31 at CAL=1).
CAL = 0.70
BASE = {0: H('#564B46') * CAL, 1: H('#5B4F49') * CAL * 0.88, 2: H('#504540') * CAL}   # cephalothorax a bit darker (Gemini review)
RED = {0: H('#7A3A2E') * CAL, 1: H('#5B4F49') * CAL * 0.88, 2: H('#504540') * CAL}   # brick-red abdomen markings; rings = leg brown (Gemini review)
WARM = np.array([1.06, 1.0, 0.92])  # photo is warmer than the measured medians suggest once lit
ROUGH = {0: 0.58, 1: 0.46, 2: 0.46}   # satin chitin (Gemini review)

img = Image.open(os.path.join(d, 'base.png')).convert('RGB')
W, Hh = img.size
src = np.asarray(img, float) / 255
data = np.load(os.path.join(d, 'uv.npz'))
mask = Image.new('L', (W, Hh), 255)          # 255 = unlabelled (gutter)
dr = ImageDraw.Draw(mask)
for tri, lab in zip(data['tris'], data['labels']):
    dr.polygon([(u * W, (1 - v) * Hh) for u, v in tri], fill=int(lab))
part = np.asarray(mask)
# grow labels into the gutter so texture filtering at seams picks the right colour
for _ in range(8):
    p = part.copy()
    for sh in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        q = np.roll(part, sh, axis=(0, 1)); m = (p == 255) & (q != 255); p[m] = q[m]
    part = p
part[part == 255] = 2

R, G, B = src[..., 0], src[..., 1], src[..., 2]
L = 0.2126 * R + 0.7152 * G + 0.0722 * B
red = np.clip((R - np.maximum(G, B)) / (R + 1e-3), 0, 1)
w_red = np.clip((red - 0.25) / 0.3, 0, 1) * np.clip((R - 0.06) / 0.1, 0, 1)
out = np.zeros_like(src)
for k in (0, 1, 2):
    m = part == k
    if not m.any():
        continue
    Lref = np.median(L[m]) + 1e-3
    shade = np.clip((L / Lref) ** 0.45, 0.6, 2.0)[..., None]   # keep the detail; floor 0.6 = no crushed black patches
    col = (1 - w_red[..., None]) * BASE[k] + w_red[..., None] * RED[k]
    out[m] = np.clip(col * shade * WARM, 0, 1)[m]
# eyes / very dark glossy spots on the cephalothorax stay near-black
eyes = (part == 1) & (L < 0.012)  # only the glossy black eye spheres
out[eyes] = np.minimum(src[eyes], 0.04)   # glossy black eyes
Image.fromarray((out * 255).astype(np.uint8)).save(os.path.join(d, 'base_new.png'))

# glTF metallicRoughness: G = roughness, B = metallic
mr = np.asarray(Image.open(os.path.join(d, 'mr.png')).convert('RGB'), float) / 255
rough = mr[..., 1]
new = np.zeros_like(mr)
for k in (0, 1, 2):
    m = part == k
    r0 = rough[m].mean() if m.any() else 0.5
    new[..., 1][m] = np.clip(ROUGH[k] + (rough[m] - r0) * 0.25, 0.45, 0.9)   # +-0.06-ish micro variation
new[..., 1][eyes] = 0.1
new[..., 2] = 0.0                                                            # chitin is not metal
new[..., 0] = 1.0
Image.fromarray((new * 255).astype(np.uint8)).save(os.path.join(d, 'mr_new.png'))
print('parts px', np.bincount(part.ravel(), minlength=3), 'eyes px', int(eyes.sum()))
