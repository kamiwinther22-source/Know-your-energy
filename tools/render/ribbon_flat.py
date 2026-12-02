# Two smooth ribbons of ONE metal winding around each other all the way round a card (the approved shape). Shaded lengthwise with a tone ramp
# SAMPLED FROM A GEM ON THE METALS PALETTE CARD (dark -> body -> crisp step -> highlight): the gem's own light/dark contrast, nothing added by hand.
# usage: python ribbon_flat.py out.png W H BAND NT gem.png        (gem.png = a crop of one gem on the palette card)
import math, sys
import numpy as np
from PIL import Image, ImageDraw
OUT = sys.argv[1]; CW = float(sys.argv[2]); CH = float(sys.argv[3]); BAND = float(sys.argv[4]); NT = int(sys.argv[5]); GEM = sys.argv[6]
def tones(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(float) / 255; L = .2126 * a[..., 0] + .7152 * a[..., 1] + .0722 * a[..., 2]; m = L < .82
    px, Lp = a[m], L[m]; out = []
    for p in (3, 15, 35, 60, 85, 98):
        lo, hi = np.percentile(Lp, [max(p - 3, 0), min(p + 3, 100)]); out.append(px[(Lp >= lo) & (Lp <= hi)].mean(0) * 255)
    return out
def ramp(T, t):
    import os; C = int(os.environ.get('CAP', 5)); stops = [(0, T[0]), (.22, T[1]), (.52, T[2]), (.62, T[min(3, C)]), (.68, T[min(4, C)]), (.9, T[C]), (1, T[C])]     # CAP = highest gem tone used (4 keeps the ribbon darker than the white face)
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if a <= t <= b: u = (t - a) / (b - a); return tuple(int(v) for v in ca + (cb - ca) * u)
    return tuple(int(v) for v in T[5])
T = tones(GEM)
RAD = 34 * min(CW / 188, 1.0) + 4
a, b, r = CW / 2, CH / 2, RAD; P = []
def arc(cx, cy, a0, a1, n):
    for i in range(n): t = a0 + (a1 - a0) * i / n; P.append((cx + r * math.cos(t), cy + r * math.sin(t)))
def line(x0, y0, x1, y1, n):
    for i in range(n): t = i / n; P.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
line(0, b, a - r, b, 60); arc(a - r, b - r, math.pi / 2, 0, 50); line(a, b - r, a, -b + r, 180); arc(a - r, -b + r, 0, -math.pi / 2, 50)
line(a - r, -b, -a + r, -b, 120); arc(-a + r, -b + r, -math.pi / 2, -math.pi, 50); line(-a, -b + r, -a, b - r, 180); arc(-a + r, b - r, math.pi, math.pi / 2, 50); line(-a + r, b, 0, b, 60)
d = [0.0]
for i in range(1, len(P) + 1):
    p = P[i % len(P)]; q = P[i - 1]; d.append(d[-1] + math.hypot(p[0] - q[0], p[1] - q[1]))
Lt = d[-1]; pitch = Lt / NT
def at(s, ins):
    s %= Lt; lo, hi = 0, len(d) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if d[m] <= s: lo = m
        else: hi = m
    t = (s - d[lo]) / max(d[hi] - d[lo], 1e-9); p = P[lo % len(P)]; q = P[hi % len(P)]
    x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t; tx, ty = q[0] - p[0], q[1] - p[1]; L = math.hypot(tx, ty) or 1
    return x + ty / L * ins, y - tx / L * ins
K = 12; HALF = BAND * .24; D0 = BAND * .5
im = Image.new('RGBA', (int(CW * K), int(CH * K)), (0, 0, 0, 0)); dr = ImageDraw.Draw(im); segs = []
for sign in (1, -1):
    for i in range(7000):
        s_ = Lt * i / 7000; u = 2 * math.pi * s_ / pitch; x, y = at(s_, D0 + sign * HALF * math.sin(u)); segs.append((sign * math.cos(u), x, y))
segs.sort(key=lambda t: t[0])
for z, x, y in segs:
    px, py = (x + CW / 2) * K, (CH / 2 - y) * K; rr = HALF * K
    dr.ellipse((px - rr, py - rr, px + rr, py + rr), fill=ramp(T, (z + 1) / 2) + (255,))
im.resize((int(CW * 4), int(CH * 4)), Image.LANCZOS).save(OUT)
