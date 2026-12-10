# Results-page preview in real 3D: card (frame + face), buttons, lettering, one lit studio.
# usage: python apply.py -- <P|E> <out.png> <width> <samples>
import bpy, bmesh, math, sys, os, numpy as np, addon_utils
from PIL import Image
from scipy import ndimage as ndi
from mathutils import Vector

OPT, OUT, W, S = sys.argv[sys.argv.index('--') + 1:][:4]
W, S = int(W), int(S); H = int(W * 844 / 390)
E = lambda k, d: float(os.environ.get(k, d))
SRC = '/home/user/Know-your-energy/img/results/cord-champ-188x300.webp'
INTER = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
SYM = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
BRUSH = '/tmp/claude-0/s/019119789085/scratchpad/fonts/AlexBrush.ttf'

# ------------------------------------------------------------------ card height field (the owner's frame outline)
A = np.array(Image.open(SRC).convert('RGBA'))[..., 3] > 128
Hpx, Wpx = A.shape
F0 = ndi.binary_fill_holes(A)
CW = 7.6; CM = CW / Wpx; CH = CW * Hpx / Wpx
sdo = ndi.gaussian_filter(ndi.distance_transform_edt(F0) - ndi.distance_transform_edt(~F0), 6.0)
F = sdo > 0
Bm = ndi.gaussian_filter(A.astype(float), 3.5) > 0.5
Bm = (ndi.distance_transform_edt(~Bm) < E('GROW', 6)) & F
dband = ndi.gaussian_filter(ndi.distance_transform_edt(Bm) - ndi.distance_transform_edt(~Bm), 4.0).clip(0, None)
hw = ndi.gaussian_filter(ndi.maximum_filter(dband, size=int(E('HWS', 30))), 10)
u = np.clip(dband / np.maximum(hw, 1), 0, 1)
prof = np.sqrt(np.clip(1 - (1 - u) ** 2, 0, 1))
RISE = E('RISE', 0.20); FZ = 0.07
face = F & ~Bm
dface = ndi.distance_transform_edt(face); tt = np.clip(dface / (0.30 * Wpx), 0, 1)
Z = np.where(Bm, FZ + RISE * prof, np.where(face, FZ + 0.015 + E('DOME', 0.05) * (1 - (1 - tt) ** 2), 0.0))
fil = (u < E('FIL', 0.0)) & Bm if OPT == 'E' else np.zeros_like(Bm)
if OPT == 'E':
    fw = E('FILW', 0.24)
    fil = Bm & ((u < fw) | (dband < 0))   # wire along both band edges
    Z = Z + fil * 0.05
Z = ndi.gaussian_filter(Z, 3.0)

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('cycles', default_set=False, persistent=False)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles
cy.device = 'CPU'; cy.samples = S; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.004
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces = 16; cy.glossy_bounces = 10; cy.transmission_bounces = 6; cy.caustics_reflective = False; cy.filter_width = 1.1
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = E('EXPO', 0.0)

STR = int(E('STR', 1))
ys, xs = np.mgrid[0:Hpx:STR, 0:Wpx:STR]
Fs = ndi.binary_dilation(F, iterations=STR + 1)[::STR, ::STR]
gy_, gx_ = np.gradient(sdo)
sdv = sdo[::STR, ::STR]; gxs = gx_[::STR, ::STR]; gys = gy_[::STR, ::STR]
nrm = np.maximum(np.hypot(gxs, gys), 1e-6)
mv = np.where(sdv < 0, -sdv, 0.0)                    # outside vertices slide onto the true smooth outline
xs2 = np.clip(xs + mv * gxs / nrm, 0, Wpx - 1); ys2 = np.clip(ys + mv * gys / nrm, 0, Hpx - 1)
Zs = ndi.map_coordinates(Z, [ys2, xs2], order=1)
gh, gw = Zs.shape
vid = -np.ones((gh, gw), int); idx = np.argwhere(Fs); vid[Fs] = np.arange(len(idx))
CX, CY = 0.0, E('CARDY', 1.9)
verts = [((xs2[i, j] - Wpx / 2) * CM + CX, (Hpx / 2 - ys2[i, j]) * CM + CY, Zs[i, j]) for i, j in idx]
a = vid[:-1, :-1]; b = vid[:-1, 1:]; c = vid[1:, 1:]; e = vid[1:, :-1]
ok = (a >= 0) & (b >= 0) & (c >= 0) & (e >= 0)
faces = list(zip(a[ok].tolist(), b[ok].tolist(), c[ok].tolist(), e[ok].tolist()))
me = bpy.data.meshes.new('card'); me.from_pydata(verts, [], faces); me.update()
bm = bmesh.new(); bm.from_mesh(me)
bnd = [ed for ed in bm.edges if len(ed.link_faces) == 1]
ext = bmesh.ops.extrude_edge_only(bm, edges=bnd)
for v in [g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)]: v.co.z = 0.0
bm.to_mesh(me); bm.free()
ob = bpy.data.objects.new('card', me); sc.collection.objects.link(ob)
for p in me.polygons: p.use_smooth = True
va = me.color_attributes.new('reg', 'FLOAT_COLOR', 'POINT')
fs = ndi.gaussian_filter(face.astype(float), 1.0); gf = ndi.gaussian_filter(fil.astype(float), 1.0)
for k, (i, j) in enumerate(idx):
    y_, x_ = int(min(ys2[i, j], Hpx - 1)), int(min(xs2[i, j], Wpx - 1))
    va.data[k].color = (float(fs[y_, x_]), float(gf[y_, x_]), 0, 1)
# skirt vertices were appended after the originals: colour them like their top neighbour (silver/face edge)
n0 = len(idx)
for k in range(n0, len(va.data)): va.data[k].color = (0, 0, 0, 1)

# ------------------------------------------------------------------ materials
def mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    return m, nt
def principled(nt, **kw):
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    for k, v in kw.items(): b.inputs[k.replace('_', ' ')].default_value = v
    return b
def silver_node(nt, rough=0.07, tint=(0.95, 0.96, 0.97)):
    return principled(nt, Base_Color=(*tint, 1), Metallic=1.0, Roughness=rough)
def nacre_node(nt):
    p = principled(nt, Base_Color=(0.93, 0.91, 0.90, 1), Metallic=0.0, Roughness=0.10, Coat_Weight=1.0, Coat_Roughness=0.02,
                   Subsurface_Weight=0.30, Subsurface_Scale=0.01, Subsurface_Radius=(1.0, 0.6, 0.5), Sheen_Weight=0.25, Sheen_Roughness=0.3)
    tc = nt.nodes.new('ShaderNodeTexCoord'); no = nt.nodes.new('ShaderNodeTexNoise')
    no.inputs['Scale'].default_value = 0.55; no.inputs['Detail'].default_value = 3.0; no.inputs['Distortion'].default_value = 1.6
    nt.links.new(tc.outputs['Object'], no.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); el = ramp.color_ramp.elements
    el[0].position = 0.30; el[0].color = (1.0, 0.82, 0.90, 1)      # rose
    el[1].position = 0.70; el[1].color = (0.82, 0.98, 0.96, 1)      # aqua
    mid = el.new(0.5); mid.color = (0.92, 0.85, 1.0, 1)            # lilac
    nt.links.new(no.outputs['Fac'], ramp.inputs['Fac'])
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.4
    mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; mixc.blend_type = 'MULTIPLY'
    mixc.inputs['Factor'].default_value = 1.0; mixc.inputs['A'].default_value = (0.98, 0.97, 0.96, 1)
    nt.links.new(ramp.outputs['Color'], mixc.inputs['B']); nt.links.new(mixc.outputs['Result'], p.inputs['Base Color'])
    # thin-film thickness varies slowly: the shell colour shifts with angle and place
    tf = nt.nodes.new('ShaderNodeMath'); tf.operation = 'MULTIPLY_ADD'; tf.inputs[1].default_value = 520.0; tf.inputs[2].default_value = 180.0
    nt.links.new(no.outputs['Fac'], tf.inputs[0]); nt.links.new(tf.outputs['Value'], p.inputs['Thin Film Thickness'])
    p.inputs['Thin Film IOR'].default_value = 1.55
    return p
def enamel_ivory_node(nt):
    return principled(nt, Base_Color=(0.96, 0.94, 0.88, 1), Roughness=0.05, Coat_Weight=1.0, Coat_Roughness=0.01,
                      Subsurface_Weight=0.45, Subsurface_Scale=0.02, Subsurface_Radius=(1.0, 0.75, 0.5), Sheen_Weight=0.0)
def enamel_red_node(nt, bump=True, base=(0.48, 0.005, 0.02), sss=0.35):
    p = principled(nt, Base_Color=(*base, 1), Metallic=0.0, Roughness=0.02, Coat_Weight=1.0, Coat_Roughness=0.01,
                   Subsurface_Weight=sss, Subsurface_Scale=0.03, Subsurface_Radius=(1.0, 0.12, 0.10))
    if bump:   # engine-turned (guilloche) engraving under the glaze
        tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave')
        wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'; wv.wave_profile = 'SIN'
        wv.inputs['Scale'].default_value = 14.0; wv.inputs['Distortion'].default_value = 2.5
        wv.inputs['Detail'].default_value = 2.0; wv.inputs['Detail Scale'].default_value = 1.4
        nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = E('BUMP', 0.07); bp.inputs['Distance'].default_value = 0.02
        nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], p.inputs['Normal'])
    return p

cardm, nt = mat('card'); out = nt.nodes.new('ShaderNodeOutputMaterial')
ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'reg'
sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(ca.outputs['Color'], sep.inputs['Color'])
if OPT == 'P':
    band_sh = silver_node(nt, 0.065); face_sh = nacre_node(nt)
    mixF = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(sep.outputs['Red'], mixF.inputs['Fac']); nt.links.new(band_sh.outputs['BSDF'], mixF.inputs[1]); nt.links.new(face_sh.outputs['BSDF'], mixF.inputs[2])
else:
    band_sh = enamel_red_node(nt); wire = silver_node(nt, 0.10, (0.96, 0.95, 0.93)); face_sh = enamel_ivory_node(nt)
    mixW = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(sep.outputs['Green'], mixW.inputs['Fac']); nt.links.new(band_sh.outputs['BSDF'], mixW.inputs[1]); nt.links.new(wire.outputs['BSDF'], mixW.inputs[2])
    mixF = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(sep.outputs['Red'], mixF.inputs['Fac']); nt.links.new(mixW.outputs['Shader'], mixF.inputs[1]); nt.links.new(face_sh.outputs['BSDF'], mixF.inputs[2])
nt.links.new(mixF.outputs['Shader'], out.inputs['Surface']); ob.data.materials.append(cardm)

def solid(name, build):
    m, n = mat(name); o = n.nodes.new('ShaderNodeOutputMaterial'); sh = build(n); n.links.new(sh.outputs['BSDF'], o.inputs['Surface']); return m
INK = solid('ink', lambda n: principled(n, Base_Color=(0.01, 0.01, 0.012, 1), Roughness=0.35, Specular_IOR_Level=0.4))
IVORY = solid('ivory', lambda n: principled(n, Base_Color=(0.97, 0.95, 0.90, 1), Roughness=0.06, Coat_Weight=1.0, Coat_Roughness=0.01))
NUM = {1: ((.80, .03, .05), .16), 2: ((.92, .06, .50), .16), 3: ((1.0, .82, .12), .15), 5: ((.78, .34, .20), .20), 6: ((.0, .30, .95), .16)}
def metal(n):
    rgb, r = NUM[n]; return solid('n%d' % n, lambda nt_: principled(nt_, Base_Color=(*rgb, 1), Metallic=1.0, Roughness=r))
SILV = solid('silv', lambda n: silver_node(n, 0.07))
STEEL = solid('steel', lambda n: principled(n, Base_Color=(0.62, 0.64, 0.68, 1), Metallic=1.0, Roughness=0.14))
if OPT == 'P':
    INLAY = solid('inlay', nacre_node)
else:
    INLAY = solid('inlay', lambda n: enamel_red_node(n, bump=False, base=(E('IR', 0.42), 0.0, 0.012), sss=0.0))
TXT_BTN = INK if OPT == 'P' else IVORY

# ------------------------------------------------------------------ ground: satin green, lit (no flat fill)
BG = os.environ.get('BG', 'G')
bpy.ops.mesh.primitive_plane_add(size=44, location=(0, 0, -0.002)); gp = bpy.context.object
gm, nt = mat('ground'); go = nt.nodes.new('ShaderNodeOutputMaterial')
if BG == 'G':
    gb = principled(nt, Base_Color=(E('GR', 0.020), E('GG', 0.07), E('GB', 0.05), 1), Roughness=0.8, Sheen_Weight=0.0)
elif BG == 'N':   # nacre field: the same shell material as the card, deeper, with thin-film colour moving across it
    gb = principled(nt, Roughness=0.24, Coat_Weight=1.0, Coat_Roughness=0.08, Subsurface_Weight=0.15, Subsurface_Scale=0.02, Subsurface_Radius=(0.5, 1.0, 0.8))
    tc = nt.nodes.new('ShaderNodeTexCoord'); no = nt.nodes.new('ShaderNodeTexNoise')
    no.inputs['Scale'].default_value = E('NS', 0.11); no.inputs['Detail'].default_value = 1.0; no.inputs['Distortion'].default_value = 1.1
    nt.links.new(tc.outputs['Object'], no.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); el = ramp.color_ramp.elements
    el[0].position = 0.30; el[0].color = (0.34, 0.06, 0.13, 1)   # rose-garnet
    el[1].position = 0.74; el[1].color = (0.02, 0.34, 0.24, 1)   # sea-green
    m2 = el.new(0.52); m2.color = (0.0, 0.26, 0.22, 1)           # deep teal
    nt.links.new(no.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], gb.inputs['Base Color'])
    tf = nt.nodes.new('ShaderNodeMath'); tf.operation = 'MULTIPLY_ADD'; tf.inputs[1].default_value = 620.0; tf.inputs[2].default_value = 160.0
    nt.links.new(no.outputs['Fac'], tf.inputs[0]); nt.links.new(tf.outputs['Value'], gb.inputs['Thin Film Thickness'])
    gb.inputs['Thin Film IOR'].default_value = 1.6
    sw = nt.nodes.new('ShaderNodeTexNoise'); sw.inputs['Scale'].default_value = E('SWS', 0.09); sw.inputs['Detail'].default_value = 2.0
    nt.links.new(tc.outputs['Object'], sw.inputs['Vector'])
    sb = nt.nodes.new('ShaderNodeBump'); sb.inputs['Strength'].default_value = E('SWB', 2.5); sb.inputs['Distance'].default_value = 1.0
    nt.links.new(sw.outputs['Fac'], sb.inputs['Height']); nt.links.new(sb.outputs['Normal'], gb.inputs['Normal'])
else:             # enamel field: deep translucent glaze over engine-turned (guilloche) engraving
    gb = principled(nt, Base_Color=(0.006, 0.20, 0.13, 1), Roughness=0.035, Coat_Weight=1.0, Coat_Roughness=0.01,
                    Subsurface_Weight=0.35, Subsurface_Scale=0.03, Subsurface_Radius=(0.15, 1.0, 0.6))
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp1 = nt.nodes.new('ShaderNodeMapping'); mp2 = nt.nodes.new('ShaderNodeMapping')
    mp1.inputs['Rotation'].default_value = (0, 0, math.radians(35)); mp2.inputs['Rotation'].default_value = (0, 0, math.radians(-35))
    nt.links.new(tc.outputs['Object'], mp1.inputs['Vector']); nt.links.new(tc.outputs['Object'], mp2.inputs['Vector'])
    ws = []
    for mp_ in (mp1, mp2):
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.wave_profile = 'TRI'
        wv.inputs['Scale'].default_value = E('GUIL', 2.0); wv.inputs['Distortion'].default_value = 0.0
        wv.inputs['Detail'].default_value = 0.0
        nt.links.new(mp_.outputs['Vector'], wv.inputs['Vector']); ws.append(wv)
    ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'
    nt.links.new(ws[0].outputs['Fac'], ad.inputs[0]); nt.links.new(ws[1].outputs['Fac'], ad.inputs[1])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = E('GBUMP', 2.0); bp.inputs['Distance'].default_value = 0.03
    nt.links.new(ad.outputs['Value'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], gb.inputs['Normal'])
nt.links.new(gb.outputs['BSDF'], go.inputs['Surface']); gp.data.materials.append(gm)

# ------------------------------------------------------------------ lettering
def text(s, x, y, z, size, mat_, font, ext=0.02, bev=0.004, ax='CENTER'):
    bpy.ops.object.text_add(location=(x, y, z)); t = bpy.context.object
    t.data.body = s; t.data.size = size; t.data.extrude = ext; t.data.bevel_depth = bev; t.data.bevel_resolution = 3
    t.data.align_x = ax; t.data.align_y = 'CENTER'; t.data.font = bpy.data.fonts.load(font); t.data.materials.append(mat_); return t
TOP = FZ + 0.015 + E('DOME', 0.05) + 0.02
text('Ava · Astrology', CX, CY + 4.75, TOP, 1.15, INK, BRUSH, ext=0.012, bev=0.002)
rows = [("☉", "SUN", 1, "Pisces", "HOUSE 6", "Work & Health"), ("☽", "MOON", 2, "Scorpio", "HOUSE 1", "Self & Identity"),
        ("☿", "MERCURY", 5, "Pisces", "HOUSE 6", "Work & Health"), ("♀", "VENUS", 6, "Aquarius", "HOUSE 4", "Home & Roots"),
        ("♃", "JUPITER", 3, "Cancer", "HOUSE 9", "Philosophy & Travel")]
y0 = CY + 3.15
for i, (sy, nm, n, sign, hl, ht) in enumerate(rows):
    y = y0 - i * 1.55; M_ = metal(n)
    text(sy, CX - 2.55, y, TOP, 0.66, M_, SYM, ext=0.035, bev=0.013)
    text(nm, CX - 1.95, y, TOP, 0.46, M_, INTER, ext=0.035, bev=0.013, ax='LEFT')
    text(sign, CX + 2.7, y, TOP, 0.36, INK, INTER, ext=0.012, bev=0.002, ax='RIGHT')
    text(hl, CX - 1.95, y - 0.62, TOP, 0.28, INK, INTER, ext=0.012, bev=0.002, ax='LEFT')
    text(ht, CX + 2.7, y - 0.62, TOP, 0.31, INK, INTER, ext=0.012, bev=0.002, ax='RIGHT')
    bpy.ops.mesh.primitive_cube_add(size=1, location=(CX + 0.4, y - 0.98, TOP)); r = bpy.context.object
    r.scale = (5.3, 0.02, 0.02); r.data.materials.append(INK)

# ------------------------------------------------------------------ faceted ingot buttons (the site's own shape)
def ingot(cx, cy, w, h, c, th, base=0.14, inset=0.28, label=None, lsize=0.42, dome=0.0):
    b = bmesh.new()
    def hexa(w, h, c, z, s=1.0):
        pts = [(-w / 2, 0), (-w / 2 + c, h / 2), (w / 2 - c, h / 2), (w / 2, 0), (w / 2 - c, -h / 2), (-w / 2 + c, -h / 2)]
        return [b.verts.new((cx + x * s, cy + y * s, z)) for x, y in pts]
    s = (h - 2 * inset) / h
    b0 = hexa(w, h, c, 0); b1 = hexa(w, h, c, base); t1 = hexa(w, h, c, base + th, s)
    f0 = b.faces.new(b0[::-1]); f0.material_index = 1
    for i in range(6):
        j = (i + 1) % 6
        f = b.faces.new([b0[i], b0[j], b1[j], b1[i]]); f.material_index = 1
        f = b.faces.new([b1[i], b1[j], t1[j], t1[i]]); f.material_index = 0
    if dome > 0:   # a gently domed (cabochon) top: the glaze catches light across its curve instead of mirroring one flat reflection
        cxy = Vector((cx, cy)); rings = [t1]
        for k in range(1, 9):
            sk = 1 - k / 9.0
            rings.append([b.verts.new((cx + (v.co.x - cx) * sk, cy + (v.co.y - cy) * sk, base + th + dome * (1 - sk * sk))) for v in t1])
        for k in range(len(rings) - 1):
            for i in range(6):
                j = (i + 1) % 6
                f = b.faces.new([rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]]); f.material_index = 2
        cap = b.faces.new(rings[-1]); cap.material_index = 2
        for f in b.faces: f.smooth = False
    else:
        top = b.faces.new(t1); top.material_index = 2
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:])
    mm = bpy.data.meshes.new('ing'); b.to_mesh(mm); b.free()
    o = bpy.data.objects.new('ing', mm); sc.collection.objects.link(o)
    for m_ in (SILV, STEEL, INLAY): o.data.materials.append(m_)
    if label: text(label, cx, cy, base + th + dome * 0.92 + 0.004, lsize, TXT_BTN, INTER, ext=0.015, bev=0.003)
    return o
ingot(0, -6.35, 5.8, 1.55, 0.68, 0.22, label='Save / Print', lsize=0.44, dome=E('BDOME', 0.10))
ingot(3.25, 8.95, 1.9, 1.05, 0.40, 0.16, base=0.10, inset=0.2, label='×', lsize=0.62, dome=E('BDOME', 0.10) * 0.6)

# ------------------------------------------------------------------ camera
bpy.ops.object.camera_add(location=(0, 0.7, 30)); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 128; cam.data.sensor_width = 36; cam.data.sensor_fit = 'HORIZONTAL'
cam.rotation_euler = (0, 0, 0)

# ------------------------------------------------------------------ light: one studio, bright toward the upper left
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
wn = w.node_tree; bgn = wn.nodes['Background']
tc = wn.nodes.new('ShaderNodeTexCoord')
sub = wn.nodes.new('ShaderNodeVectorMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = (0.5, 0.5, 0.5)
mul = wn.nodes.new('ShaderNodeVectorMath'); mul.operation = 'SCALE'; mul.inputs['Scale'].default_value = 2.0
dot = wn.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
K = Vector((-0.55, 0.50, 0.67)).normalized(); dot.inputs[1].default_value = tuple(K)
wn.links.new(tc.outputs['Generated'], sub.inputs[0]); wn.links.new(sub.outputs[0], mul.inputs[0]); wn.links.new(mul.outputs[0], dot.inputs[0])
mp = wn.nodes.new('ShaderNodeMapRange'); mp.inputs['From Min'].default_value = -1.0; mp.inputs['From Max'].default_value = 1.0
wn.links.new(dot.outputs['Value'], mp.inputs['Value'])
cr = wn.nodes.new('ShaderNodeValToRGB'); wn.links.new(mp.outputs['Result'], cr.inputs['Fac'])
el = cr.color_ramp.elements
el[0].position = 0.0; el[0].color = (0.020, 0.026, 0.024, 1); el[1].position = 1.0; el[1].color = (E('WZ', 2.4),) * 3 + (1,)
for pos, col in [(0.38, (0.07, 0.08, 0.075)), (0.58, (0.55, 0.55, 0.54)), (0.80, (1.25, 1.25, 1.22))]:
    e_ = cr.color_ramp.elements.new(pos); e_.color = (*col, 1)
wn.links.new(cr.outputs['Color'], bgn.inputs['Color']); bgn.inputs['Strength'].default_value = E('WORLD', 0.05)
def refl_card(name, loc, w_, h_, strength, tgt=(0, 0.7, 0), color=(1, 1, 1)):
    # a studio panel that only shows up in reflections (it lights nothing and is not seen by the camera)
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc); p = bpy.context.object; p.name = name
    p.scale = (w_, h_, 1); p.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('Z', 'Y').to_euler()
    pm_, n_ = mat(name); o_ = n_.nodes.new('ShaderNodeOutputMaterial'); em = n_.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1); em.inputs['Strength'].default_value = strength
    n_.links.new(em.outputs['Emission'], o_.inputs['Surface']); p.data.materials.append(pm_)
    p.visible_camera = False; p.visible_diffuse = False; p.visible_shadow = False; p.visible_volume_scatter = False
    return p
def area(name, loc, w_, h_, power, tgt=(0, 0.7, 0), color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'RECTANGLE'; ld.size = w_; ld.size_y = h_; ld.energy = power; ld.color = color
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area('key', (-17, 15, 24), 16, 16, E('KEY', 4200))
area('strip_r', (22, 3, 11), 3, 22, E('STRIP', 500), color=(0.95, 1.0, 1.0))
area('warm_low', (4, -20, 10), 18, 5, E('WARM', 250), color=(1.0, 0.96, 0.9))
R = E('REFL', 1.0)
area('fill', (0, 0.7, 26), 30, 30, E('FILL', 4800)); sc.objects['fill'].visible_glossy = bool(int(E('FILLG', 0)))
refl_card('r_hr', (26, 0, 4), 3, 34, E('HR', 4.5) * R, color=(0.96, 1.0, 1.0))
refl_card('r_hl', (-26, 0, 4), 3, 34, E('HL', 6.0) * R)
refl_card('r_over', (0, 0.7, 24), 22, 30, E('OVER', 0.9))
refl_card('r_main', (-15, 11, 20), 15, 17, 2.6 * R)
refl_card('r_top', (0, 21, 15), 22, 2.0, 6.0 * R)
refl_card('r_right', (17, 1, 11), 1.8, 20, 5.0 * R, color=(0.95, 1.0, 1.0))
refl_card('r_low', (-4, -19, 12), 16, 2.2, 2.0 * R, color=(1.0, 0.95, 0.88))
if os.environ.get('BORDER'):
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = 0.05, 0.95, 0.052, 0.171
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('done', OUT)
