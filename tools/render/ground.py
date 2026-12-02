# Path-traced ground for the results page: a polished peacock-emerald metal sheet with slow curvature, lit by a studio
# cyclorama, with fine metallic flakes that catch small lights (real glitter, not a drawn effect).
# usage: python ground.py -- ground <out.png> <widthPx> <heightPx> <samples> [cropFracTop cropFracBottom]
#        python ground.py -- letters <mask.png> <out.png> <samples> [hex colour]
import bpy, math, sys, os, random
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]
E = os.environ.get

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return [((v + .055) / 1.055) ** 2.4 if v > .04045 else v / 12.92 for v in c]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
cy = sc.cycles
cy.device = 'CPU'
cy.use_denoising = bool(E('DENOISE'))
if E('DENOISE'): cy.denoiser = 'OPENIMAGEDENOISE'
cy.max_bounces = 12; cy.glossy_bounces = 8; cy.transmission_bounces = 8; cy.diffuse_bounces = 2
cy.caustics_reflective = True
cy.sample_clamp_direct = 0; cy.sample_clamp_indirect = 20
sc.view_settings.view_transform = E('VT','Standard')
sc.view_settings.look = 'None'
sc.view_settings.exposure = float(E('EXPO', '0'))

# ---------- world: a studio cyclorama (cool white top, teal glow band, deep floor), never black ----------
def world(top, mid, low, strength):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); cr = nt.nodes.new('ShaderNodeValToRGB')
    bg = nt.nodes.new('ShaderNodeBackground'); out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], sep.inputs['Vector'])
    nt.links.new(sep.outputs['Z'], cr.inputs['Fac'])
    cr.color_ramp.elements[0].position = .15; cr.color_ramp.elements[0].color = (*lin(low), 1)
    cr.color_ramp.elements[1].position = .9; cr.color_ramp.elements[1].color = (*lin(top), 1)
    e = cr.color_ramp.elements.new(.5); e.color = (*lin(mid), 1)
    bg.inputs['Strength'].default_value = strength
    nt.links.new(cr.outputs['Color'], bg.inputs['Color']); nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
world(E('TOP', '#eaffff'), E('MID', '#14a99a'), E('LOW', '#052a2e'), float(E('WORLD', '1.0')))

def area(loc, size, energy, col='#ffffff', shape='RECTANGLE', size_y=None, rot=(0, 0, 0)):
    d = bpy.data.lights.new('a', 'AREA'); d.shape = shape; d.size = size
    if size_y: d.size_y = size_y
    d.energy = energy; d.color = lin(col)
    o = bpy.data.objects.new('a', d); o.location = loc; o.rotation_euler = rot; sc.collection.objects.link(o); return o
def pt(loc, energy, r=.03, col='#ffffff'):
    d = bpy.data.lights.new('p', 'POINT'); d.energy = energy; d.shadow_soft_size = r; d.color = lin(col)
    o = bpy.data.objects.new('p', d); o.location = loc; sc.collection.objects.link(o); return o

if MODE == 'ground':
    OUT, WPX, HPX, SAMPLES = argv[1], int(argv[2]), int(argv[3]), int(argv[4])
    c0 = float(argv[5]) if len(argv) > 5 else 0.0; c1 = float(argv[6]) if len(argv) > 6 else 1.0
    cy.samples = SAMPLES
    sc.render.resolution_x = WPX; sc.render.resolution_y = HPX; sc.render.resolution_percentage = 100
    if len(argv) > 6:
        sc.render.use_border = True; sc.render.use_crop_to_border = True
        sc.render.border_min_x = 0; sc.render.border_max_x = 1; sc.render.border_min_y = 1 - c1; sc.render.border_max_y = 1 - c0
    U = 3.9; V = U * HPX / WPX
    # sheet: subdivided grid, slowly curved so strip lights and the cyclorama slide across it
    nx, ny = 64, int(64 * V / U)
    me = bpy.data.meshes.new('sheet')
    xs = np.linspace(-U * .75, U * .75, nx + 1); ys = np.linspace(-V * .58, V * .58, ny + 1)
    vs = [];
    A1, A2, A3 = float(E('A1', .55)), float(E('A2', .35)), float(E('A3', .2))
    def Z(x, y):
        return (A1 * math.sin(y / 3.1 + .4) + A2 * math.sin(x * 1.3 + y / 1.9) * .6 + A3 * math.cos(y / 1.1 - x * .8)) * .5
    for y in ys:
        for x in xs: vs.append((x, y, Z(x, y)))
    fs = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    me.from_pydata(vs, [], fs); me.update()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new('sheet', me); sc.collection.objects.link(ob)
    # material: polished peacock-emerald metal + sparse polished flakes
    m = bpy.data.materials.new('metal'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    base = nt.nodes.new('ShaderNodeBsdfPrincipled')
    base.inputs['Base Color'].default_value = (*lin(E('COL', '#0a7d72')), 1); base.inputs['Metallic'].default_value = 1; base.inputs['Roughness'].default_value = float(E('ROUGH', .06))
    fl = nt.nodes.new('ShaderNodeBsdfPrincipled')
    fl.inputs['Base Color'].default_value = (*lin(E('FLAKE', '#d9fff6')), 1); fl.inputs['Metallic'].default_value = 1; fl.inputs['Roughness'].default_value = float(E('FROUGH', .07))
    fl.inputs['Emission Color'].default_value = (*lin(E('FLAKE', '#d9fff6')), 1); fl.inputs['Emission Strength'].default_value = float(E('FEMIT', .35))
    tcn = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 1)
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.feature = 'F1'; vor.voronoi_dimensions = '3D'; vor.inputs['Scale'].default_value = float(E('FSCALE', 58)); vor.inputs['Randomness'].default_value = 1
    # random per-cell value -> flake mask (sparse) and random per-cell normal (full tilt range)
    nt.links.new(tcn.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], vor.inputs['Vector'])
    pos = nt.nodes.new('ShaderNodeVectorMath'); pos.operation = 'ADD'; pos.inputs[1].default_value = (0, 0, 0)
    nt.links.new(vor.outputs['Color'], pos.inputs[0])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(pos.outputs['Vector'], sep.inputs['Vector'])
    thr = nt.nodes.new('ShaderNodeMath'); thr.operation = 'LESS_THAN'; thr.inputs[1].default_value = float(E('DENS', .10))
    nt.links.new(sep.outputs['X'], thr.inputs[0])
    rad = nt.nodes.new('ShaderNodeMath'); rad.operation = 'LESS_THAN'; rad.inputs[1].default_value = float(E('FR', .55))
    nt.links.new(vor.outputs['Distance'], rad.inputs[0])
    msk = nt.nodes.new('ShaderNodeMath'); msk.operation = 'MULTIPLY'
    nt.links.new(thr.outputs[0], msk.inputs[0]); nt.links.new(rad.outputs[0], msk.inputs[1])
    # normal tilt for the flakes from the cell's random colour
    rv = nt.nodes.new('ShaderNodeVectorMath'); rv.operation = 'SCALE'; rv.inputs['Scale'].default_value = float(E('FTILT', 2.0))
    cen = nt.nodes.new('ShaderNodeVectorMath'); cen.operation = 'SUBTRACT'; cen.inputs[1].default_value = (.5, .5, .5)
    nt.links.new(pos.outputs['Vector'], cen.inputs[0]); nt.links.new(cen.outputs['Vector'], rv.inputs['Vector'])
    nrm = nt.nodes.new('ShaderNodeVectorMath'); nrm.operation = 'ADD'
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    nt.links.new(geo.outputs['Normal'], nrm.inputs[0]); nt.links.new(rv.outputs['Vector'], nrm.inputs[1])
    nn = nt.nodes.new('ShaderNodeVectorMath'); nn.operation = 'NORMALIZE'; nt.links.new(nrm.outputs['Vector'], nn.inputs[0])
    nt.links.new(nn.outputs['Vector'], fl.inputs['Normal'])
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(msk.outputs[0], mix.inputs['Fac']); nt.links.new(base.outputs['BSDF'], mix.inputs[1]); nt.links.new(fl.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    ob.data.materials.append(m)
    # lights: a long soft strip, a cool strip and a handful of small bright lights (these are what the flakes flash against)
    S_=float(E('STRIP', 1.0))
    area((-3.6, 4.0, 6.5), .45, 1500*S_, '#fff0cf', 'RECTANGLE', 16, (0, math.radians(24), math.radians(8)))
    area((3.9, -3.0, 6.0), .35, 1400*S_, '#8fd6ff', 'RECTANGLE', 14, (0, math.radians(-26), math.radians(-6)))
    area((0.2, 7.5, 7.0), .30, 1100*S_, '#ffffff', 'RECTANGLE', 13, (0, math.radians(5), math.radians(70)))
    area((-1.0, -6.0, 6.5), .30, 900*S_, '#c9b8ff', 'RECTANGLE', 11, (0, math.radians(10), math.radians(-60)))
    rnd = random.Random(7); n = int(E('NPT', 10))
    for i in range(n):
        pt((rnd.uniform(-6, 6), rnd.uniform(-V / 2, V / 2), rnd.uniform(5, 9)), float(E('PTE', 900)), .02, rnd.choice(['#ffffff', '#fff1d6', '#d6efff']))
    cam = bpy.data.cameras.new('c'); cam.lens = 110; cam.sensor_width = 36; cam.sensor_fit = 'HORIZONTAL'
    D = U * 110 / 36
    co = bpy.data.objects.new('c', cam); co.location = (0, 0, D); sc.collection.objects.link(co); sc.camera = co
    sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)

if MODE == 'letters':
    # usage: letters sharp.png soft.png out.png samples [hex]
    SH, SO, OUT, SAMPLES = argv[1], argv[2], argv[3], int(argv[4]); COLH = argv[5] if len(argv) > 5 else '#2a7bff'
    img = bpy.data.images.load(SH); WPX, HPX = img.size
    cy.samples = SAMPLES; sc.render.film_transparent = True
    sc.render.resolution_x = WPX; sc.render.resolution_y = HPX; sc.render.resolution_percentage = 100
    U = 3.9; V = U * HPX / WPX
    bpy.ops.mesh.primitive_plane_add(size=1); ob = bpy.context.active_object; ob.scale = (U, V, 1)
    me = ob.data
    m = bpy.data.materials.new('blue'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    pr = nt.nodes.new('ShaderNodeBsdfPrincipled'); pr.inputs['Base Color'].default_value = (*lin(COLH), 1); pr.inputs['Metallic'].default_value = 1; pr.inputs['Roughness'].default_value = float(E('LROUGH', .09))
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    ts = nt.nodes.new('ShaderNodeTexImage'); ts.image = bpy.data.images.load(SH); ts.image.colorspace_settings.name = 'Non-Color'; ts.interpolation = 'Linear'
    tb = nt.nodes.new('ShaderNodeTexImage'); tb.image = bpy.data.images.load(SO); tb.image.colorspace_settings.name = 'Non-Color'; tb.interpolation = 'Linear'
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = float(E('BUMP', 1.0)); bm.inputs['Distance'].default_value = float(E('BDIST', .05))
    nt.links.new(tb.outputs['Color'], bm.inputs['Height']); nt.links.new(bm.outputs['Normal'], pr.inputs['Normal'])
    nt.links.new(ts.outputs['Color'], mx.inputs['Fac']); nt.links.new(tr.outputs['BSDF'], mx.inputs[1]); nt.links.new(pr.outputs['BSDF'], mx.inputs[2])
    nt.links.new(mx.outputs['Shader'], out.inputs['Surface'])
    # pixel-exact UV so the picture lines up with the page
    me.materials.append(m)
    area((-2.0, 1.2, 4.0), .35, float(E('LS', 900)), '#fff3dc', 'RECTANGLE', 5, (0, math.radians(30), 0))
    area((2.2, -1.2, 3.5), .3, float(E('LS', 900)) * .8, '#a9d8ff', 'RECTANGLE', 5, (0, math.radians(-30), 0))
    area((0.0, 2.0, 5.0), 2.5, float(E('LS', 900)) * .4, '#ffffff', 'RECTANGLE', 1.0, (math.radians(-20), 0, 0))
    cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = U
    co = bpy.data.objects.new('c', cam); co.location = (0, 0, 8); sc.collection.objects.link(co); sc.camera = co
    sc.render.filepath = OUT; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    bpy.ops.render.render(write_still=True)
