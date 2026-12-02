# Two metal ribbons winding around each other all the way round a card, each shaded like a polished tube (dark edge, body, crisp highlight, specular line).
# usage: python ribbon_metal.py out.png W H BAND NT metalA metalB      metals: gold | platinum | copper
import math, sys
from PIL import Image, ImageDraw
OUT = sys.argv[1]; CW = float(sys.argv[2]); CH = float(sys.argv[3]); BAND = float(sys.argv[4]); NT = int(sys.argv[5]); MA = sys.argv[6]; MB = sys.argv[7]
METALS = {   # dark rim, shadow body, body, light, highlight, specular line
 'gold':     [(70, 40, 8), (150, 96, 20), (214, 156, 44), (250, 214, 110), (255, 238, 170), (255, 252, 226)],
 'platinum': [(40, 52, 78), (108, 124, 154), (192, 204, 224), (232, 240, 252), (250, 253, 255), (255, 255, 255)],
 'copper':   [(60, 22, 8), (128, 52, 22), (196, 104, 58), (236, 156, 106), (250, 200, 160), (255, 236, 214)],
}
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
    return x + ty / L * ins, y - tx / L * ins, tx / L, ty / L
K = 12; HALF = BAND * .24; D0 = BAND * .5
im = Image.new('RGBA', (int(CW * K), int(CH * K)), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
segs = []
for sign, mn in ((1, MA), (-1, MB)):
    for i in range(7000):
        s_ = Lt * i / 7000; u = 2 * math.pi * s_ / pitch; x, y, tx, ty = at(s_, D0 + sign * HALF * math.sin(u)); segs.append((sign * math.cos(u), x, y, mn))
LAYERS = [(1.00, 0), (0.90, 1), (0.74, 2), (0.52, 3), (0.30, 4), (0.12, 5)]     # radius fraction, tone index
def paint(group):
    for f, ti in LAYERS:                                        # layer by layer, so highlights run in one unbroken line along the ribbon
        for z, x, y, mn in group:
            tones = METALS[mn]; px, py = (x + CW / 2) * K, (CH / 2 - y) * K; rr = HALF * K; cr = rr * f
            off = (rr - cr) * .55; ox, oy = px - off * .75, py - off * .75      # highlight slides toward the light (up-left): the tube reads round
            dr.ellipse((ox - cr, oy - cr, ox + cr, oy + cr), fill=tones[ti] + (255,))
paint([t for t in segs if t[0] <= 0]); paint([t for t in segs if t[0] > 0])     # the strand that is underneath first, then the one on top
im = im.resize((int(CW * 4), int(CH * 4)), Image.LANCZOS)
im.save(OUT)
