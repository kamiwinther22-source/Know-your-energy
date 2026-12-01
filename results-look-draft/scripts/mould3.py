# Moulded silver frame, lit by the solar-system studio (lights and world copied from the site's hero render).
# usage: python mould.py -- out.png W H scale samples
import bpy, math, sys, os, time
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
OUT=argv[0]; CW=float(argv[1]); CH=float(argv[2]); SCALE=float(argv[3]); SAMP=int(argv[4])
PX=0.0007; S=0.01
NEXP=float(os.environ.get('NEXP','5')); INSET=float(os.environ.get('INSET','5.2')); WID=float(os.environ.get('WID','3.6')); HT=float(os.environ.get('HT','1.0'))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=SAMP
cy.use_adaptive_sampling=True; cy.adaptive_threshold=0.002; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'
cy.max_bounces=28; cy.glossy_bounces=14; cy.caustics_reflective=False; cy.filter_width=1.3
sc.render.film_transparent=True
sc.render.resolution_x=int(CW*SCALE); sc.render.resolution_y=int(CH*SCALE); sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
m=bpy.data.materials.new('plat'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
col=tuple(float(x) for x in os.environ.get('METAL','0.84,0.85,0.87').split(','))
b.inputs['Base Color'].default_value=col+(1,); b.inputs['Metallic'].default_value=1.0; b.inputs['Roughness'].default_value=float(os.environ.get('ROUGH','0.05'))
# world: nearly black, exactly like the hero scene
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']
nt=w.node_tree
tc=nt.nodes.new('ShaderNodeTexCoord'); sep=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'],sep.inputs[0])
ramp=nt.nodes.new('ShaderNodeValToRGB'); el=ramp.color_ramp.elements
stops=[(0.0,0.03),(0.46,0.05),(0.56,0.55),(0.72,0.30),(0.86,1.10),(1.0,1.6)]
while len(el)<len(stops): el.new(0.5)
for e,(p,v) in zip(el,stops): e.position=p; e.color=(v,v,v*1.02,1)
nt.links.new(sep.outputs['Z'],ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'],bg.inputs['Color']); bg.inputs['Strength'].default_value=float(os.environ.get('WORLD','1.0'))
LM=float(os.environ.get('LM','0.04'))
def area(name,loc,wd,ht,p):
    l=bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size=wd*S; l.size_y=ht*S; l.energy=p*LM
    o=bpy.data.objects.new(name,l); sc.collection.objects.link(o); o.location=Vector(loc)*S
    o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
K=float(os.environ.get('K','1'))
area('key_top',(-18,-26,95),70,45,300*K); area('strip_L',(-62,-8,22),14,85,260*K); area('strip_R',(64,-14,18),14,85,200*K)
area('front_soft',(6,-120,50),90,55,40*K); area('rim_back',(34,70,40),22,22,560*K)
area('spark1',(-30,-45,62),7,7,180*K); area('spark2',(28,-38,48),6,6,160*K)
area('fill_L',(-95,-40,45),20,110,float(os.environ.get('FL','260')))
area('fill_R',(95,-40,45),20,110,float(os.environ.get('FL','260')))
area('fill_T',(0,90,50),110,22,float(os.environ.get('FT','220')))
area('fill_B',(0,-95,45),110,22,float(os.environ.get('FT','220')))
# symmetric moulding profile: two soft beads either side of a shallow groove, tapering to nothing at both edges
prof=bpy.data.curves.new('prof','CURVE'); prof.dimensions='2D'
sp=prof.splines.new('BEZIER')
pp=[(-WID,0.0),(-WID*0.86,HT*0.50),(-WID*0.50,HT*0.92),(0,HT),(WID*0.50,HT*0.92),(WID*0.86,HT*0.50),(WID,0.0)]
sp.bezier_points.add(len(pp)-1)
for i,(x,y) in enumerate(pp):
    bp=sp.bezier_points[i]; bp.co=(x,y,0); bp.handle_left_type=bp.handle_right_type='AUTO'
sp.use_cyclic_u=False
# close the profile along the underside
sp2=prof
pob=bpy.data.objects.new('prof',prof); sc.collection.objects.link(pob); pob.scale=(PX,PX,1); pob.hide_render=True
# path: smooth superellipse, no flat corners
SHAPE=os.environ.get('SHAPE','rect')
if SHAPE=='hex':
    cc=float(os.environ.get('HC','11')); ww=CW-2*INSET; hh=CH-2*INSET
    poly=[(-ww/2+cc,hh/2),(ww/2-cc,hh/2),(ww/2,0),(ww/2-cc,-hh/2),(-ww/2+cc,-hh/2),(-ww/2,0)]
    for _ in range(int(os.environ.get("CH","2"))):
        nxt=[]
        for i in range(len(poly)):
            p=poly[i];q=poly[(i+1)%len(poly)]
            nxt.append((0.75*p[0]+0.25*q[0],0.75*p[1]+0.25*q[1])); nxt.append((0.25*p[0]+0.75*q[0],0.25*p[1]+0.75*q[1]))
        poly=nxt
    raw=poly; T=len(raw)
else:
    a=CW/2-INSET; bb=CH/2-INSET; T=3000; raw=[]
    for i in range(T):
        t=2*math.pi*i/T; c=math.cos(t); s_=math.sin(t); raw.append((a*math.copysign(abs(c)**(2/NEXP),c),bb*math.copysign(abs(s_)**(2/NEXP),s_)))
cu=bpy.data.curves.new('path','CURVE'); cu.dimensions='3D'; cu.bevel_mode='OBJECT'; cu.bevel_object=pob; cu.resolution_u=2; cu.use_fill_caps=True
spl=cu.splines.new('POLY'); spl.points.add(T-1); spl.use_cyclic_u=True
for i,(x,y) in enumerate(raw): spl.points[i].co=(x*PX,y*PX,0,1.0)
ob=bpy.data.objects.new('frame',cu); sc.collection.objects.link(ob); ob.data.materials.append(m)
for s_ in cu.splines: s_.use_smooth=True
cd=bpy.data.cameras.new('c'); cd.type='ORTHO'; cd.ortho_scale=max(CW,CH)*PX
cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam
tilt=math.radians(float(os.environ.get('TILT','11.3'))); d=1.2
cam.location=Vector((0,-d*math.sin(tilt),d*math.cos(tilt))); cam.rotation_euler=(Vector((0,0,0))-cam.location).to_track_quat('-Z','Y').to_euler()
t0=time.time(); sc.render.filepath=OUT; bpy.ops.render.render(write_still=True); print('done %.1fs'%(time.time()-t0))
