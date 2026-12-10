# creamy white pearl card face, seen straight on: a slightly domed solid plate, light entering the surface and coming back out, a soft lustre coat, one soft key light from upper left
import bpy, math, sys, os, addon_utils
from mathutils import Vector
OUT, W, H, SAMPLES = sys.argv[sys.argv.index('--') + 1:][:4]; W, H, SAMPLES = int(W), int(H), int(SAMPLES)
E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('cycles', default_set=False, persistent=False)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles
cy.device = 'CPU'; cy.samples = SAMPLES; cy.use_adaptive_sampling = True; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 24
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = E('EXP', 0)
PWc = 7.6; PHc = PWc * H / W; n = 150
vs = []; fs = []
for j in range(n + 1):
    for i in range(n + 1):
        u = i / n - .5; v = j / n - .5
        z = E('DOME', .5) * (1 - (2 * u) ** 2) * (1 - (2 * v) ** 2) + .07 * math.sin(3.1 * u + 1.2) * math.cos(2.4 * v + .4)
        vs.append((u * PWc, v * PHc, z))
for j in range(n):
    for i in range(n):
        a = j * (n + 1) + i; fs.append((a, a + 1, a + n + 2, a + n + 1))
me = bpy.data.meshes.new('p'); me.from_pydata(vs, [], fs); me.update()
for p_ in me.polygons: p_.use_smooth = True
ob = bpy.data.objects.new('p', me); sc.collection.objects.link(ob)
so = ob.modifiers.new('s', 'SOLIDIFY'); so.thickness = E('THK', .5); so.offset = -1
m = bpy.data.materials.new('pearl'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (E('BR', 1.0), E('BG', .935), E('BB', .80), 1); b.inputs['Roughness'].default_value = E('RGH', .34)
b.inputs['Coat Weight'].default_value = E('COAT', .5); b.inputs['Coat Roughness'].default_value = E('CRGH', .16)
b.inputs['Subsurface Weight'].default_value = E('SSS', .6); b.inputs['Subsurface Radius'].default_value = (1.0, .55, .38); b.inputs['Subsurface Scale'].default_value = E('SSC', .5)
b.inputs['Sheen Weight'].default_value = .5; b.inputs['Sheen Roughness'].default_value = .45; b.inputs['Sheen Tint'].default_value = (1, .93, .90, 1)
bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = E('GR', .03)
n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 200; n2.inputs['Detail'].default_value = 6
tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], n2.inputs['Vector']); nt.links.new(n2.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
ob.data.materials.append(m)
cam = bpy.data.cameras.new('c'); cam.lens = 120; cam.sensor_width = 36
co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
dist = 120 * (PWc / 36); co.location = (0, 0, dist + .5)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; wt = w.node_tree
for k in list(wt.nodes): wt.nodes.remove(k)
out = wt.nodes.new('ShaderNodeOutputWorld'); bgn = wt.nodes.new('ShaderNodeBackground')
tcw = wt.nodes.new('ShaderNodeTexCoord'); nrm = wt.nodes.new('ShaderNodeVectorMath'); nrm.operation = 'NORMALIZE'
dt = wt.nodes.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; L = Vector((-.30, .30, .90)).normalized(); dt.inputs[1].default_value = (L.x, L.y, L.z)
wt.links.new(tcw.outputs['Generated'], nrm.inputs[0]); nrm.inputs[0].default_value = (0, 0, 1)
gv = wt.nodes.new('ShaderNodeVectorMath'); gv.operation = 'SUBTRACT'; gv.inputs[1].default_value = (.5, .5, .5)
wt.links.new(tcw.outputs['Generated'], gv.inputs[0]); dbl = wt.nodes.new('ShaderNodeVectorMath'); dbl.operation = 'SCALE'; dbl.inputs['Scale'].default_value = 2.0
wt.links.new(gv.outputs[0], dbl.inputs[0]); wt.links.new(dbl.outputs[0], dt.inputs[0])
mr = wt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 1
wt.links.new(dt.outputs['Value'], mr.inputs['Value'])
pw = wt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = E('LOBE', 5)
wt.links.new(mr.outputs['Result'], pw.inputs[0])
ms = wt.nodes.new('ShaderNodeMath'); ms.operation = 'MULTIPLY_ADD'; ms.inputs[1].default_value = E('KEYS', 9); ms.inputs[2].default_value = E('WORLD', .45)
wt.links.new(pw.outputs['Value'], ms.inputs[0]); wt.links.new(ms.outputs['Value'], bgn.inputs['Strength'])
bgn.inputs['Color'].default_value = (1, .955, .90, 1); wt.links.new(bgn.outputs['Background'], out.inputs['Surface'])
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
