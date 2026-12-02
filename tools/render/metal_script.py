# Polished metal script lettering (real glyph outlines, extruded with a rounded bevel, path traced).
# usage: python metal_script.py -- <text> <metal silver|steelblue|rosecopper> <font.ttf> <out.png> <width_px> <samples>
import bpy, math, sys, os, addon_utils
from mathutils import Vector
TEXT, METAL, FONT, OUT, WIDTH, SAMPLES = sys.argv[sys.argv.index('--') + 1:][:6]
WIDTH, SAMPLES = int(WIDTH), int(SAMPLES)
E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('cycles', default_set=False, persistent=False)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles
cy.device = 'CPU'; cy.samples = SAMPLES; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.003
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 24; cy.glossy_bounces = 16; cy.filter_width = 1.1
sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = E('EXPO', 0.0)

cu = bpy.data.curves.new('t', 'FONT'); cu.body = TEXT; cu.font = bpy.data.fonts.load(FONT)
cu.size = 1.0; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
cu.extrude = E('EXTRUDE', 0.035); cu.bevel_depth = E('BEVEL', 0.022); cu.bevel_resolution = 6; cu.resolution_u = 24
ob = bpy.data.objects.new('t', cu); sc.collection.objects.link(ob)
bpy.context.view_layer.update()
dims = ob.dimensions; W3, H3 = dims.x + 0.3, dims.y + 0.3

METALS = {   # base colours picked from the first page's ring gradients (sapphire / copper / platinum+cyan)
    'silver':     dict(Base_Color=(0.86, 0.88, 0.92, 1), Metallic=1.0, Roughness=0.05),
    'steelblue':  dict(Base_Color=(0.20, 0.42, 0.93, 1), Metallic=1.0, Roughness=0.07),
    'rosecopper': dict(Base_Color=(0.95, 0.46, 0.30, 1), Metallic=1.0, Roughness=0.07),
    'cyan':       dict(Base_Color=(0.45, 0.88, 0.94, 1), Metallic=1.0, Roughness=0.06),
}
m = bpy.data.materials.new('metal'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
for k, v in METALS[METAL].items(): b.inputs[k.replace('_', ' ')].default_value = v
ob.data.materials.append(m)

cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = W3
co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); co.location = (0, 0, 20); sc.camera = co
sc.render.resolution_x = WIDTH; sc.render.resolution_y = max(2, int(WIDTH * H3 / W3)); sc.render.resolution_percentage = 100

# studio sky for the metal to reflect: bright above, dark horizon band, bright below
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; wn = w.node_tree; bg = wn.nodes['Background']
tc = wn.nodes.new('ShaderNodeTexCoord'); sp = wn.nodes.new('ShaderNodeSeparateXYZ'); wn.links.new(tc.outputs['Generated'], sp.inputs['Vector'])
cr = wn.nodes.new('ShaderNodeValToRGB'); wn.links.new(sp.outputs['Z'], cr.inputs['Fac'])
el = cr.color_ramp.elements; el[0].position = 0.0; el[0].color = (0.02, 0.05, 0.05, 1); el[1].position = 1.0; el[1].color = (E('SKY', 3.0) * E('ENV', 1.0),) * 3 + (1,)
for pos, col in [(0.40, (0.02, 0.04, 0.04, 1)), (0.50, (0.9 * E('ENV', 1.0),) * 3 + (1,)), (0.7, (1.6 * E('ENV', 1.0),) * 3 + (1,))]:
    e = cr.color_ramp.elements.new(pos); e.color = col
wn.links.new(cr.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0
def area(name, loc, w_, h_, power):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'RECTANGLE'; ld.size = w_; ld.size_y = h_; ld.energy = power
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
s_ = W3 / 4.0
area('key_lr', (E('KX', 1.4) * s_, -E('KY', 1.0) * s_, 3.0 * s_), 3 * s_, 3 * s_, E('KEY', 900) * E('ENV', 1.0) * s_ * s_)
area('strip_L', (-3.2 * s_, 0.3 * s_, 1.6 * s_), 0.8 * s_, 4 * s_, E('SL', 520) * E('ENV', 1.0) * s_ * s_)
area('strip_R', (3.4 * s_, -0.6 * s_, 1.4 * s_), 0.8 * s_, 4 * s_, E('SR', 420) * E('ENV', 1.0) * s_ * s_)
area('top', (0, 2.2 * s_, 3.2 * s_), 4 * s_, 1.2 * s_, E('TOP', 300) * E('ENV', 1.0) * s_ * s_)
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('done', OUT, 'dims', round(W3, 2), round(H3, 2))
