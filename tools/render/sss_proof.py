import bpy, bmesh, math, sys, os, addon_utils
from mathutils import Vector
OUT, SSS, SAMPLES = sys.argv[sys.argv.index('--') + 1:][:3]; SSS = float(SSS); SAMPLES = int(SAMPLES)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('cycles', default_set=False, persistent=False)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles
cy.device = 'CPU'; cy.samples = SAMPLES; cy.use_adaptive_sampling = True; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 24; cy.volume_bounces = 8
sc.render.resolution_x = 900; sc.render.resolution_y = 640; sc.render.film_transparent = True
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 0.0
# a thick card corner: rounded slab, 6 x 4.2 x 0.4 cm
bpy.ops.mesh.primitive_cube_add(size=1); ob = bpy.context.object; ob.scale = (6, 4.2, .4)
bpy.ops.object.transform_apply(scale=True)
bv = ob.modifiers.new('b', 'BEVEL'); bv.width = .16; bv.segments = 10; bv.limit_method = 'NONE'
bpy.ops.object.modifier_apply(modifier='b')
for p_ in ob.data.polygons: p_.use_smooth = True
ob.rotation_euler = (math.radians(-52), 0, math.radians(-14))
m = bpy.data.materials.new('pearl'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (.98, .945, .88, 1); b.inputs['Roughness'].default_value = .32
b.inputs['Coat Weight'].default_value = .55; b.inputs['Coat Roughness'].default_value = .12
b.inputs['Subsurface Weight'].default_value = SSS
b.inputs['Subsurface Radius'].default_value = (1.0, .5, .3); b.inputs['Subsurface Scale'].default_value = .45
bn = nt.nodes.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = .035
n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 220; n2.inputs['Detail'].default_value = 6
tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], n2.inputs['Vector']); nt.links.new(n2.outputs['Fac'], bn.inputs['Height']); nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
ob.data.materials.append(m)
cam = bpy.data.cameras.new('c'); cam.lens = 85; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
co.location = (3.2, -21, 7); co.rotation_euler = ((Vector((0, 0, 0)) - co.location).to_track_quat('-Z', 'Y')).to_euler()
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.95, .93, .90, 1); bg.inputs['Strength'].default_value = .35
def area(name, loc, size, power, col):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.size = size; l.color = col
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
area('key', (-9, -7, 11), 12, 1600, (1, .97, .92))      # soft key, upper left front
area('back', (6, 9, 2), 10, 2600, (1, .93, .86))        # strong light BEHIND the card: shows whether light travels through and comes back out
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
