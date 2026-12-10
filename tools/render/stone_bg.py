# honed speckled stone background, lit by one wide soft light: fine grain and pores, no veins, no patches
import bpy, math, sys, os, addon_utils
from mathutils import Vector
OUT, W, H, SAMPLES = sys.argv[sys.argv.index('--') + 1:][:4]; W, H, SAMPLES = int(W), int(H), int(SAMPLES)
E = lambda k, d: float(os.environ.get(k, d))
C = lambda k, d: tuple(float(x) for x in os.environ.get(k, d).split(','))
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('cycles', default_set=False, persistent=False)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles
cy.device = 'CPU'; cy.samples = SAMPLES; cy.use_adaptive_sampling = True; cy.use_denoising = bool(int(os.environ.get('DN', 1))); cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 12
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = E('EXP', 0)
PWc = 39.0; PHc = PWc * H / W; n = 120
vs = []; fs = []
for j in range(n + 1):
    for i in range(n + 1):
        u = i / n - .5; v = j / n - .5
        z = E('UND', 1.2) * (math.sin(2.2 * u + .8) * math.cos(1.6 * v - .3) + .5 * math.sin(3.4 * v + 1.9 * u))
        vs.append((u * PWc, v * PHc, z))
for j in range(n):
    for i in range(n):
        a = j * (n + 1) + i; fs.append((a, a + 1, a + n + 2, a + n + 1))
me = bpy.data.meshes.new('p'); me.from_pydata(vs, [], fs); me.update()
for p_ in me.polygons: p_.use_smooth = True
ob = bpy.data.objects.new('p', me); sc.collection.objects.link(ob)
m = bpy.data.materials.new('stone'); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
out = nt.nodes['Material Output']; b = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
tc = nt.nodes.new('ShaderNodeTexCoord')
def noise(scale, detail, rough=.5, dist=0.0):
    n_ = nt.nodes.new('ShaderNodeTexNoise'); n_.inputs['Scale'].default_value = scale; n_.inputs['Detail'].default_value = detail; n_.inputs['Roughness'].default_value = rough; n_.inputs['Distortion'].default_value = dist
    nt.links.new(tc.outputs['Object'], n_.inputs['Vector']); return n_
# tone: two fine scales of grain between a lighter and a deeper shade of the same stone colour
g1 = noise(E('G1', 5.5), 6, .55); g2 = noise(E('G2', 40), 4, .6)
mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'ADD'; nt.links.new(g1.outputs['Fac'], mix.inputs[0]); nt.links.new(g2.outputs['Fac'], mix.inputs[1])
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .62; mr.inputs['From Max'].default_value = 1.28; nt.links.new(mix.outputs['Value'], mr.inputs['Value'])
ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.interpolation = 'EASE'
ramp.color_ramp.elements[0].color = (*C('DEEP', '.80,.40,.26'), 1); ramp.color_ramp.elements[1].color = (*C('LIGHT', '.97,.62,.44'), 1)
nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
# fine speckle: tiny grains of a lighter and a darker mineral
vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = E('SPK', 260); vo.feature = 'F1'; nt.links.new(tc.outputs['Object'], vo.inputs['Vector'])
sp = nt.nodes.new('ShaderNodeMapRange'); sp.inputs['From Min'].default_value = .0; sp.inputs['From Max'].default_value = E('SPR', .09); sp.inputs['To Min'].default_value = 1; sp.inputs['To Max'].default_value = 0; sp.clamp = True
nt.links.new(vo.outputs['Distance'], sp.inputs['Value'])
nz = noise(3.0, 2); gate = nt.nodes.new('ShaderNodeMath'); gate.operation = 'GREATER_THAN'; gate.inputs[1].default_value = E('SPG', .55); nt.links.new(nz.outputs['Fac'], gate.inputs[0])
spm = nt.nodes.new('ShaderNodeMath'); spm.operation = 'MULTIPLY'; nt.links.new(sp.outputs['Result'], spm.inputs[0]); nt.links.new(gate.outputs['Value'], spm.inputs[1])
mixc = nt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; mixc.inputs['B'].default_value = (*C('SPECK', '1,.93,.82'), 1)
nt.links.new(ramp.outputs['Color'], mixc.inputs['A']); mixc.inputs['Factor'].default_value = 0; nt.links.new(spm.outputs['Value'], mixc.inputs['Factor'])
nt.links.new(mixc.outputs['Result'], b.inputs['Base Color'])
if os.environ.get('TEXC'):
    ic = nt.nodes.new('ShaderNodeTexImage'); ic.image = bpy.data.images.load(os.environ['TEXC']); ic.interpolation = 'Cubic'
    ih = nt.nodes.new('ShaderNodeTexImage'); ih.image = bpy.data.images.load(os.environ['TEXH']); ih.interpolation = 'Cubic'; ih.image.colorspace_settings.name = 'Non-Color'
    tg = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tg.outputs['Generated'], ic.inputs['Vector']); nt.links.new(tg.outputs['Generated'], ih.inputs['Vector'])
    nt.links.new(ic.outputs['Color'], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = E('RGH', .34); b.inputs['Coat Weight'].default_value = E('COAT', .35); b.inputs['Coat Roughness'].default_value = .18
b.inputs['Specular IOR Level'].default_value = .6
bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = E('BUMP', .12)
n3 = noise(E('G3', 90), 6, .6); nt.links.new((ih.outputs['Color'] if os.environ.get('TEXC') else n3.outputs['Fac']), bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
ob.data.materials.append(m)
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = PWc
co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; co.location = (0, 0, 30)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; wt = w.node_tree
for k in list(wt.nodes): wt.nodes.remove(k)
o2 = wt.nodes.new('ShaderNodeOutputWorld'); bg = wt.nodes.new('ShaderNodeBackground')
tw = wt.nodes.new('ShaderNodeTexCoord'); gv = wt.nodes.new('ShaderNodeVectorMath'); gv.operation = 'SUBTRACT'; gv.inputs[1].default_value = (.5, .5, .5)
sg = wt.nodes.new('ShaderNodeVectorMath'); sg.operation = 'SCALE'; sg.inputs['Scale'].default_value = 2.0
dt = wt.nodes.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; L = Vector((E('LX', -.22), E('LY', .26), .93)).normalized(); dt.inputs[1].default_value = (L.x, L.y, L.z)
wt.links.new(tw.outputs['Generated'], gv.inputs[0]); wt.links.new(gv.outputs[0], sg.inputs[0]); wt.links.new(sg.outputs[0], dt.inputs[0])
mr2 = wt.nodes.new('ShaderNodeMapRange'); mr2.inputs['From Min'].default_value = -1; mr2.inputs['From Max'].default_value = 1; wt.links.new(dt.outputs['Value'], mr2.inputs['Value'])
pw = wt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = E('LOBE', 3); wt.links.new(mr2.outputs['Result'], pw.inputs[0])
ms = wt.nodes.new('ShaderNodeMath'); ms.operation = 'MULTIPLY_ADD'; ms.inputs[1].default_value = E('KEYS', 2.2); ms.inputs[2].default_value = E('WORLD', .9); wt.links.new(pw.outputs['Value'], ms.inputs[0]); wt.links.new(ms.outputs['Value'], bg.inputs['Strength'])
bg.inputs['Color'].default_value = (1, .98, .95, 1); wt.links.new(bg.outputs['Background'], o2.inputs['Surface'])
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
