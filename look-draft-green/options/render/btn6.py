# Button lit exactly like the solar system: same studio lights, camera distance/lens, world, and silver (rough 0.05).
import bpy, bmesh, math, os, sys
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]; OUT,W,SAMP=argv[0],int(argv[1]),int(argv[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=SAMP
cy.use_adaptive_sampling=True; cy.adaptive_threshold=0.002; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'
cy.max_bounces=28; cy.glossy_bounces=14; cy.caustics_reflective=False; cy.filter_width=1.3
sc.render.film_transparent=True
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
S=0.01; LM=0.04
base=tuple(float(x) for x in os.environ.get('METAL','0.97,0.96,0.92').split(','))
m=bpy.data.materials.new('m'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value=base+(1,); b.inputs['Metallic'].default_value=1; b.inputs['Roughness'].default_value=0.05
Wd,Hd,cut=13.0,6.3,2.6
def hexpts(sx,sy,c=cut): return [(-Wd/2*sx+c*sx,Hd/2*sy),(Wd/2*sx-c*sx,Hd/2*sy),(Wd/2*sx,0),(Wd/2*sx-c*sx,-Hd/2*sy),(-Wd/2*sx+c*sx,-Hd/2*sy),(-Wd/2*sx,0)]
bm=bmesh.new(); T=float(os.environ.get('TH','1.1')); D=0.5
outer=[bm.verts.new((x*S,y*S,0)) for x,y in hexpts(1,1)]
inner=[bm.verts.new((x*S,y*S,T*S)) for x,y in hexpts(0.80,0.64)]
low=[bm.verts.new((x*S,y*S,-D*S)) for x,y in hexpts(1,1)]
bm.faces.new(inner)
for i in range(6):
    j=(i+1)%6
    bm.faces.new((outer[i],outer[j],inner[j],inner[i])); bm.faces.new((low[i],low[j],outer[j],outer[i]))
bm.faces.new(low[::-1]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
tbl=[f for f in bm.faces if abs(f.normal.z-1)<1e-4 and abs(f.calc_center_median().z-T*S)<1e-6][0]
bmesh.ops.triangulate(bm,faces=[tbl])
tri=[f for f in bm.faces if abs(f.calc_center_median().z-T*S)<1e-6]
ed=list({e for f in tri for e in f.edges})
bmesh.ops.subdivide_edges(bm,edges=ed,cuts=int(os.environ.get('CUTS','28')),use_grid_fill=True)
DOME=float(os.environ.get('DOME','0.16'))*S
for v in bm.verts:
    if abs(v.co.z-T*S)<1e-6:
        u=v.co.x/(Wd/2*0.8*S); w_=v.co.y/(Hd/2*0.64*S)
        v.co.z+=DOME*max(0,1-u*u)*max(0,1-w_*w_)
me=bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free()
ob=bpy.data.objects.new('b',me); sc.collection.objects.link(ob); ob.data.materials.append(m)
for p in me.polygons: p.use_smooth=True
bv=ob.modifiers.new('bv','BEVEL'); bv.width=0.30*S; bv.segments=6; bv.limit_method='ANGLE'; bv.angle_limit=math.radians(20)
bpy.context.view_layer.objects.active=ob
try: bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
except Exception as e: print('smooth',e)
ob.rotation_euler=(math.radians(90-float(os.environ.get('TILT','11.3'))),0,0)          # plate faces the camera
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
nt=w.node_tree; bg=nt.nodes['Background']
tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); cr=nt.nodes.new('ShaderNodeValToRGB')
el=cr.color_ramp.elements; el[0].position=0.40; el[0].color=(0.01,0.012,0.015,1); el[1].position=0.45; el[1].color=(1,1,1,1)
nt.links.new(tc.outputs['Generated'],sp.inputs['Vector']); nt.links.new(sp.outputs['Z'],cr.inputs['Fac']); nt.links.new(cr.outputs['Color'],bg.inputs['Color'])
bg.inputs['Strength'].default_value=float(os.environ.get('WORLD','1.0'))
def area(name,loc,wd,ht,p):
    l=bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size=wd*S; l.size_y=ht*S; l.energy=p*LM
    o=bpy.data.objects.new(name,l); sc.collection.objects.link(o); o.location=Vector(loc)*S
    o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
# the solar-system studio, verbatim
area('key_top',(-18,-26,95),70,45,300); area('strip_L',(-62,-8,22),14,85,260); area('strip_R',(64,-14,18),14,85,200)
area('front_soft',(6,-120,50),90,55,40); area('rim_back',(34,70,40),22,22,560)
area('spark1',(-30,-45,62),7,7,180); area('spark2',(28,-38,48),6,6,160)
# the solar-system camera: same distance (1.2 m) and lens (from the pearl scale), level with the plate
D_=1.20; FW=470.0
cd=bpy.data.cameras.new('c'); cd.sensor_width=36; cd.lens=36*(D_*100)/((2*4.6)/(130.0/FW)); cd.clip_start=0.05; cd.clip_end=20
cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam
cam.location=(0,-D_,0); cam.rotation_euler=(math.radians(90),0,0)
sc.render.resolution_x=W; sc.render.resolution_y=int(W*0.5)
sc.render.filepath=OUT; bpy.ops.render.render(write_still=True)
