# Path-traced results-page card: a thick rounded champagne metal frame around a pearl-enamel face, lit by studio strip lights.
# usage: python card_frame.py -- <shape.webp> <out.png> <width_px> <samples>
# The OUTLINE is taken from the existing champagne frame image (its outer edge); the band is made thicker, inward.
import bpy, bmesh, math, sys, os, numpy as np, addon_utils
from PIL import Image
from scipy import ndimage as ndi

SRC, OUT, WIDTH, SAMPLES = sys.argv[sys.argv.index('--') + 1:][:4]
WIDTH, SAMPLES = int(WIDTH), int(SAMPLES)
E = lambda k, d: float(os.environ.get(k, d))
BAND = E('BAND', 0.112)      # band width as a share of card width (0.112 = 21px on a 188px card)
RISE = E('RISE', 0.034)      # frame height as a share of card width
FACE_Z = E('FACEZ', 0.04)    # face height as a share of RISE
LK = E('LK', 1.0)

im = Image.open(SRC).convert('RGBA'); A = np.array(im)[..., 3] > 128
Hpx, Wpx = A.shape
F0 = ndi.binary_fill_holes(A)
sd = ndi.distance_transform_edt(F0) - ndi.distance_transform_edt(~F0)   # signed distance, + inside
sd = ndi.gaussian_filter(sd, E('SM', 13.0))                                       # removes the 1px edge steps that made the metal ripple
F = sd > 0
d = np.where(F, sd, 0.0)
BW = BAND * Wpx
U = np.clip(d / BW, 0, 1)
band = F & (d < BW)
face = F & (d >= BW)
S = 10.0 / Wpx * 0.01 * 100 / 10   # not used; cm per source pixel below
CM = 7.52 / Wpx                    # card is 7.52 cm wide
rise = RISE * Wpx * CM
if os.environ.get('PROF', 'flat') == 'round':   # one continuous rounded cross-section: no plateau, no creases
    prof = np.sin(np.pi * np.clip(U, 0, 1)) ** E('PW', 0.9)
else:
    _e = E('EDGE', 0.22)
    _t = np.clip(np.minimum(U, 1 - U) / _e, 0, 1)
    prof = _t * _t * (3 - 2 * _t)
fz = rise * FACE_Z
tt = np.clip((d - BW) / (0.30 * Wpx), 0, 1); dome = E('DOME', 0.30) * rise * (tt * tt * (3 - 2 * tt))
Z = np.where(band, fz + (rise - fz) * prof, np.where(face, fz + dome, 0.0))
Z = ndi.gaussian_filter(Z, 2.0)

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('cycles', default_set=False, persistent=False)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles
cy.device = 'CPU'; cy.samples = SAMPLES; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.003
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces = 24; cy.glossy_bounces = 14; cy.caustics_reflective = False; cy.filter_width = 1.2
sc.render.film_transparent = True
sc.render.resolution_x = WIDTH; sc.render.resolution_y = int(WIDTH * Hpx / Wpx); sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
try:
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = E('EXPO', 0.0)
except Exception as e: print('vt', e)

# ---- mesh: height field, kept where inside the card
STR = max(1, int(round(Wpx / (WIDTH * 1.0))))
ys, xs = np.mgrid[0:Hpx:STR, 0:Wpx:STR]
Zs = Z[::STR, ::STR]; Fs = ndi.binary_dilation(F, iterations=STR)[::STR, ::STR]
gh, gw = Zs.shape
vid = -np.ones((gh, gw), int); idx = np.argwhere(Fs); vid[Fs] = np.arange(len(idx))
verts = [((xs[i, j] - Wpx / 2) * CM, (Hpx / 2 - ys[i, j]) * CM, Zs[i, j]) for i, j in idx]
faces = []
for i in range(gh - 1):
    for j in range(gw - 1):
        a, b, c, e = vid[i, j], vid[i, j + 1], vid[i + 1, j + 1], vid[i + 1, j]
        if min(a, b, c, e) >= 0: faces.append((int(a), int(b), int(c), int(e)))
me = bpy.data.meshes.new('card'); me.from_pydata(verts, [], faces); me.update()
ob = bpy.data.objects.new('card', me); sc.collection.objects.link(ob)
for p in me.polygons: p.use_smooth = True
# material per region: metal on the band, pearl on the face (by vertex height + mask via vertex colour)
va = me.color_attributes.new('reg', 'FLOAT_COLOR', 'POINT')
for k, (i, j) in enumerate(idx): va.data[k].color = (float(np.clip((d[min(ys[i, j], Hpx - 1), min(xs[i, j], Wpx - 1)] - BW) / 6.0 + 0.5, 0, 1)), 0, 0, 1)

m = bpy.data.materials.new('card'); m.use_nodes = True; nt = m.node_tree
for n in list(nt.nodes): nt.nodes.remove(n)
out = nt.nodes.new('ShaderNodeOutputMaterial')
def principled(**kw):
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    for k, v in kw.items(): b.inputs[k.replace('_', ' ')].default_value = v
    return b
METAL = principled(Base_Color=(E('MR_', 0.97), E('MG_', 0.80), E('MB_', 0.50), 1), Metallic=E('METAL', 1.0), Roughness=E('MR', 0.09), Coat_Weight=E('COAT', 0.0), Coat_Roughness=0.35, Sheen_Weight=E('SHEEN', 0.0), Sheen_Roughness=0.5)
PEARL = principled(Base_Color=(0.9, 0.9, 0.9, 1), Metallic=0.0, Roughness=0.17, Subsurface_Weight=0.3, Subsurface_Scale=0.004,
                   Subsurface_Radius=(1.0, 0.55, 0.45), Coat_Weight=0.5, Coat_Roughness=0.07, Coat_IOR=1.6, Sheen_Weight=0.2, Sheen_Roughness=0.4)
lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
nt.links.new(lw.outputs['Facing'], inv.inputs[1])
pr = nt.nodes.new('ShaderNodeValToRGB'); pe = pr.color_ramp.elements; B = E('BODY', 0.92)
pe[0].position = 0.0; pe[0].color = (E('PE0R', 0.80) * B, E('PE0G', 0.90) * B, E('PE0B', 0.92) * B, 1)      # cool edge
pe[1].position = 1.0; pe[1].color = (1.02 * B, 1.02 * B, 1.03 * B, 1)      # lit centre
e2 = pr.color_ramp.elements.new(0.34); e2.color = (1.0 * B, E('PE2G', 0.93) * B, E('PE2B', 0.94) * B, 1)  # faint rose overtone
nt.links.new(inv.outputs['Value'], pr.inputs['Fac']); nt.links.new(pr.outputs['Color'], PEARL.inputs['Base Color'])
ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'reg'
sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(ca.outputs['Color'], sep.inputs['Color'])
mix = nt.nodes.new('ShaderNodeMixShader')
nt.links.new(sep.outputs['Red'], mix.inputs['Fac']); nt.links.new(METAL.outputs['BSDF'], mix.inputs[1]); nt.links.new(PEARL.outputs['BSDF'], mix.inputs[2])
nt.links.new(mix.outputs['Shader'], out.inputs['Surface']); ob.data.materials.append(m)

# ---- camera (orthographic, straight on) and studio lights
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 7.52 * Hpx / Wpx
co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); co.location = (0, 0, 40); sc.camera = co
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
wn = w.node_tree; bgn = wn.nodes['Background']; bgn.inputs['Strength'].default_value = E('WORLD', 1.0)
tc = wn.nodes.new('ShaderNodeTexCoord'); sp = wn.nodes.new('ShaderNodeSeparateXYZ'); wn.links.new(tc.outputs['Generated'], sp.inputs['Vector'])
mp = wn.nodes.new('ShaderNodeMapRange'); mp.inputs['From Min'].default_value = 0.0; mp.inputs['From Max'].default_value = 1.0
wn.links.new(sp.outputs['Z'], mp.inputs['Value'])
cr = wn.nodes.new('ShaderNodeValToRGB'); wn.links.new(mp.outputs['Result'], cr.inputs['Fac'])
el = cr.color_ramp.elements; el[0].position = 0.0; el[0].color = (E('S0', 0.24), E('S0', 0.24) * E('SG', 0.78), E('S0', 0.24) * E('SB', 0.55), 1); el[1].position = 1.0; el[1].color = (E('SKY', 1.7), E('SKY', 1.7), E('SKY', 1.7) * 0.97, 1)
for pos, col in [(0.46, (E('S1', 0.34), E('S1', 0.34) * E('SG', 0.78), E('S1', 0.34) * E('SB', 0.55), 1)), (0.58, (0.34, 0.33, 0.31, 1)), (0.8, (0.9, 0.88, 0.84, 1))]:
    e = cr.color_ramp.elements.new(pos); e.color = col
wn.links.new(cr.outputs['Color'], bgn.inputs['Color'])
def area(name, loc, w_, h_, power, tgt=(0, 0, 0)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'RECTANGLE'; ld.size = w_; ld.size_y = h_; ld.energy = power
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    from mathutils import Vector
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
Hc = 7.52 * Hpx / Wpx
MODE = os.environ.get('LIGHTS', 'A')
def area_c(name, loc, w_, h_, power, color):
    area(name, loc, w_, h_, power); sc.objects[name].data.color = color
if MODE == 'C':    # one large soft key light from the LOWER RIGHT (shade falls to the upper left); neutral pearl, no tinted fills
    area('key_lr', (E('KX', 15), E('KY', -11), E('KZ', 26)), 34, 34, E('KLR', 2500) * LK)
    area('top_fill', (0, 14, 30), 18, 12, E('TF', 60) * LK)
elif MODE == 'A':    # grazing light from the LOWER RIGHT: a long soft band sweeps up the face; teal bounce from the green ground below
    area('graze',  (22, -16, 7),  6, 30, E('GZ', 3200) * LK)
    area('top_fill', (0, 14, 30), 18, 12, E('TF', 260) * LK)
    area_c('bounce', (-6, -22, 4), 20, 6, E('BN', 700) * LK, (0.35, 1.0, 0.9))
    area('front', (0, 0, 40), 22, 30, E('FR', 700) * LK)
elif MODE == 'B':  # light rising from the BOTTOM EDGE (like the first page's glow off the ground), plus a thin cool rim from the right
    area('rise',   (0, -20, 6),   26, 5, E('RS', 3600) * LK)
    area_c('rimR', (20, 2, 10),   3, 24, E('RR', 900) * LK, (0.8, 1.0, 1.0))
    area('top_fill', (0, 14, 30), 18, 12, E('TF', 200) * LK)
    area('front', (0, 0, 40), 22, 30, E('FR', 700) * LK)
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('done', OUT)
