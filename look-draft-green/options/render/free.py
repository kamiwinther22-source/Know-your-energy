# FREE! in real path-traced metal. usage: python free.py -- out.png width samples ; env METAL=r,g,b ROUGH
import bpy, math, os, sys
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]; OUT,W,SAMP=argv[0],int(argv[1]),int(argv[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=SAMP
cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.glossy_bounces=8; cy.max_bounces=12
sc.render.film_transparent=True
sc.render.resolution_x=W; sc.render.resolution_y=int(W*0.40)
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - High Contrast'
col=tuple(float(x) for x in os.environ.get('METAL','1,0.77,0.34').split(','))
rough=float(os.environ.get('ROUGH','0.22'))
cu=bpy.data.curves.new('t','FONT'); cu.body='FREE!'; cu.font=bpy.data.fonts.load(os.environ['FONT'])
cu.extrude=float(os.environ.get("EXT","0.34")); cu.bevel_depth=0.03; cu.bevel_resolution=6; cu.size=1.0; cu.space_character=1.0; cu.space_word=1.0
cu.offset_x=0; cu.space_character=1.0; cu.align_x='CENTER'
ob=bpy.data.objects.new('t',cu); sc.collection.objects.link(ob)
ob.rotation_euler=(math.radians(90),0,0); ob.location=(0,0,-0.35)
m=bpy.data.materials.new('m'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value=col+(1,); b.inputs['Metallic'].default_value=1; b.inputs['Roughness'].default_value=rough
ob.data.materials.append(m)
# bright, even surround: no dark reflections
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes['Background']; bg.inputs['Color'].default_value=(1,1,1,1); bg.inputs['Strength'].default_value=float(os.environ.get('WORLD','1.1'))
def area(loc,size,p):
    l=bpy.data.lights.new('a','AREA'); l.size=size[0]; l.size_y=size[1]; l.energy=p
    o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
area((-2,-5,4),(6,3),230); area((4,-4,1.5),(2,5),380); area((0,-6,-1),(8,2),160); area((0,-1,7),(9,4),520); area((-6,-2,2),(2,6),260)
cd=bpy.data.cameras.new('c'); cd.lens=100; cd.sensor_width=36
cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam
cam.location=(-1.3,-10.5,2.6); cam.rotation_euler=(Vector((0,0,0))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.shift_y=-0.02
bpy.context.view_layer.update()
sc.render.filepath=OUT; bpy.ops.render.render(write_still=True)
