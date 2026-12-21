import sys, numpy as np, colorsys
from PIL import Image, ImageDraw
d = np.load(sys.argv[1]); V, dom, names = d['V'], d['dom'], list(d['names'])
LEGS = ['L1','L2','L3','L4','R1','R2','R3','R4']
def col(n):
    if n == 'body': return (220, 30, 30)
    if n == 'abdomen': return (150, 150, 150)
    leg, seg = n[4:6], int(n[-1])
    return tuple(int(255 * c) for c in colorsys.hsv_to_rgb(LEGS.index(leg) / 8 + 0.06, 0.9, 1.0 - 0.18 * (seg - 1)))
pal = {n: col(n) for n in names}
lo, hi = V.min(0), V.max(0); S = 900
def panel(ax0, ax1, flip):
    img = Image.new('RGB', (S, S), 'white'); dr = ImageDraw.Draw(img); sc = (S - 60) / (hi - lo).max()
    P = lambda p: (30 + (p[ax0] - lo[ax0]) * sc, S - 30 - (p[ax1] - lo[ax1]) * sc if flip else 30 + (p[ax1] - lo[ax1]) * sc)
    order = np.argsort(V[:, 2 if ax1 != 2 else 1])
    for i in order[::2]:
        dr.point(P(V[i]), fill=pal[names[dom[i]]] if dom[i] >= 0 else (0, 0, 0))
    for n, h, t in [z for z in zip(d['bn'], d['bh'], d['bt']) if not str(z[0]).startswith(('ik_', 'pole_'))]:
        dr.line([P(h), P(t)], fill='black', width=3); dr.ellipse([P(h)[0] - 4, P(h)[1] - 4, P(h)[0] + 4, P(h)[1] + 4], fill='black')
        dr.text(((P(h)[0] + P(t)[0]) / 2, (P(h)[1] + P(t)[1]) / 2), str(n).replace('leg_', ''), fill='black')
    return img
W = Image.new('RGB', (S * 2, S), 'white'); W.paste(panel(0, 1, True), (0, 0)); W.paste(panel(0, 2, True), (S, 0)); W.save(sys.argv[2])
