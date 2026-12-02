# Card frame for the results page: one twisted rope of polished champagne metal. Two touching strands wind around each other all the way round the card. Lit by the first page's studio.
# usage: python cord_frame.py -- out.png W H scale samples      (BAND = width of the cord in css px; the white face is inset BAND px)
import bpy, math, sys, os
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]; CW = float(argv[1]); CH = float(argv[2]); SCALE = float(argv[3]); SAMP = int(argv[4])
PX = 0.0007; S = 0.01; E = os.environ.get
BAND = float(E('BAND', 20)); RAD = float(E('RAD', 34))
def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = SAMP
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.002; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces = 28; cy.glossy_bounces = 14; cy.caustics_reflective = False; cy.filter_width = 1.3
sc.render.film_transparent = True
sc.render.resolution_x = int(CW * SCALE); sc.render.resolution_y = int(CH * SCALE); sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
m = bpy.data.materials.new('champagne'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (*lin(E('METAL', '#f6dfc4')), 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = float(E('ROUGH', .07))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
ramp = nt.nodes.new('ShaderNodeValToRGB'); el = ramp.color_ramp.elements
stops = [(0.0, 0.03), (0.46, 0.05), (0.56, 0.55), (0.72, 0.30), (0.86, 1.10), (1.0, 1.6)]
while len(el) < len(stops): el.new(0.5)
for e, (p, v) in zip(el, stops): e.position = p; e.color = (v, v, v * 1.02, 1)
nt.links.new(sep.outputs['Z'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = float(E('WORLD', 1.0))
LM = float(E('LM', .04)); K = float(E('K', 1)); FILL = float(E('FILL', 70))
def area(name, loc, wd, ht, p):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = wd * S; l.size_y = ht * S; l.energy = p * LM
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = Vector(loc) * S
    o.rotation_euler = (Vector((0, 0, 0)) - o.location).to_track_quat('-Z', 'Y').to_euler()
area('key_top', (-18, -26, 95), 70, 45, 300 * K); area('strip_L', (-62, -8, 22), 14, 85, 260 * K); area('strip_R', (64, -14, 18), 14, 85, 200 * K)
area('front_soft', (6, -120, 50), 90, 55, 40 * K); area('rim_back', (34, 70, 40), 22, 22, 560 * K)
area('spark1', (-30, -45, 62), 7, 7, 180 * K); area('spark2', (28, -38, 48), 6, 6, 160 * K)
area('fill_L', (-95, -40, 45), 20, 110, FILL); area('fill_R', (95, -40, 45), 20, 110, FILL)
area('fill_T', (0, 90, 50), 110, 22, FILL * .85); area('fill_B', (0, -95, 45), 110, 22, FILL * .85)
a_, b_, r_ = CW / 2, CH / 2, RAD; P = []
def arc(cx, cy, a0, a1, n):
    for i in range(n): t = a0 + (a1 - a0) * i / n; P.append((cx + r_ * math.cos(t), cy + r_ * math.sin(t)))
def line(x0, y0, x1, y1, n):
    for i in range(n): t = i / n; P.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
line(0, b_, a_ - r_, b_, 60); arc(a_ - r_, b_ - r_, math.pi / 2, 0, 50); line(a_, b_ - r_, a_, -b_ + r_, 180); arc(a_ - r_, -b_ + r_, 0, -math.pi / 2, 50)
line(a_ - r_, -b_, -a_ + r_, -b_, 120); arc(-a_ + r_, -b_ + r_, -math.pi / 2, -math.pi, 50); line(-a_, -b_ + r_, -a_, b_ - r_, 180); arc(-a_ + r_, b_ - r_, math.pi, math.pi / 2, 50); line(-a_ + r_, b_, 0, b_, 60)
d = [0.0]
for i in range(1, len(P) + 1):
    p = P[i % len(P)]; q = P[i - 1]; d.append(d[-1] + math.hypot(p[0] - q[0], p[1] - q[1]))
Lt = d[-1]
def at(s, inset):
    s %= Lt; lo, hi = 0, len(d) - 1
    while hi - lo > 1:
        mm = (lo + hi) // 2
        if d[mm] <= s: lo = mm
        else: hi = mm
    t = (s - d[lo]) / max(d[hi] - d[lo], 1e-9); p = P[lo % len(P)]; q = P[hi % len(P)]
    x = p[0] + (q[0] - p[0]) * t; y = p[1] + (q[1] - p[1]) * t; tx, ty = q[0] - p[0], q[1] - p[1]; L = math.hypot(tx, ty) or 1
    return (x + ty / L * inset, y - tx / L * inset)      # inward from the card edge
HALF = BAND * float(E('HALFF', .24)); OFF = 0; D0 = BAND * .5; NT = float(E('NT', 2)); PITCH = Lt / NT
def strand(name, sign, n=2400):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = HALF * PX; cu.bevel_resolution = 10; cu.resolution_u = 2; cu.use_fill_caps = False
    spl = cu.splines.new('POLY'); spl.points.add(n - 1); spl.use_cyclic_u = True
    for i in range(n):
        s_ = Lt * i / n; u = 2 * math.pi * s_ / PITCH         # strands touch: centres are 2 x HALF apart, winding all the way round
        x, y = at(s_, D0 + sign * HALF * math.sin(u)); spl.points[i].co = (x * PX, y * PX, sign * HALF * math.cos(u) * PX, 1.0)
    ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob); ob.data.materials.append(m)
    for s2 in cu.splines: s2.use_smooth = True
strand('A', 1); strand('B', -1)
cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = max(CW, CH) * PX
cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
tilt = math.radians(float(E('TILT', 11.3))); dd = 1.2
cam.location = Vector((0, -dd * math.sin(tilt), dd * math.cos(tilt))); cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
