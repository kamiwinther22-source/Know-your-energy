# Two smooth metal ribbons winding around each other all the way round a card (the approved sketch, drawn at high resolution with soft shading).
# usage: python ribbon_flat.py out.png W H BAND [NT] [LIGHT_HEX] [DARK_HEX]      (W,H css px; output is 4x)
import math, sys
from PIL import Image, ImageDraw, ImageFilter
OUT = sys.argv[1]; CW = float(sys.argv[2]); CH = float(sys.argv[3]); BAND = float(sys.argv[4])
NT = int(sys.argv[5]) if len(sys.argv) > 5 else 5
hx = lambda h: tuple(int(h.lstrip('#')[i:i+2], 16) for i in (0, 2, 4))
LIGHT = hx(sys.argv[6]) if len(sys.argv) > 6 else (226, 150, 104)
DARK = hx(sys.argv[7]) if len(sys.argv) > 7 else (140, 66, 30)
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
im = Image.new('RGBA', (int(CW * K), int(CH * K)), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
segs = []
for sign, col in ((1, LIGHT), (-1, DARK)):
    for i in range(7000):
        s_ = Lt * i / 7000; u = 2 * math.pi * s_ / pitch; x, y = at(s_, D0 + sign * HALF * math.sin(u)); segs.append((sign * math.cos(u), x, y, col))
segs.sort(key=lambda t: t[0])
for z, x, y, col in segs:
    px, py = (x + CW / 2) * K, (CH / 2 - y) * K; rr = HALF * K; sh = .72 + .28 * z
    dr.ellipse((px - rr, py - rr, px + rr, py + rr), fill=tuple(min(255, int(c * sh)) for c in col) + (255,))
im = im.resize((int(CW * 4), int(CH * 4)), Image.LANCZOS)
im.save(OUT)
