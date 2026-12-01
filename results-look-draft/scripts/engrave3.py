import bpy, bmesh, math, os, sys, random
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]; OUT,WPX,SAMP=argv[0],int(argv[1]),int(argv[2])
S=0.01
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=SAMP
cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.glossy_bounces=10; cy.max_bounces=14
sc.render.film_transparent=True
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
W,H=5.04,1.2; C=0.5; PAD=1.10
sc.render.resolution_x=WPX; sc.render.resolution_y=int(WPX/(W*PAD)*(H*PAD*1.30)+0.5)
random.seed(5)
def hexpts(w,h,c): return [(-w/2+c,h/2),(w/2-c,h/2),(w/2,0),(w/2-c,-h/2),(-w/2+c,-h/2),(-w/2,0)]
bm=bmesh.new()
def V(x,y,z): return bm.verts.new((x,y,z))
r0=[V(x,y,0) for x,y in hexpts(W,H,C)]; w0=[V(x,y,-0.10) for x,y in hexpts(W,H,C)]
for i in range(6):
    j=(i+1)%6; bm.faces.new((w0[i],w0[j],r0[j],r0[i]))
bm.faces.new(w0)
r1=[V(x,y,random.uniform(0.05,0.09)) for x,y in hexpts(W-0.34,H-0.26,C*0.88)]
for i in range(6):
    j=(i+1)%6; bm.faces.new((r0[i],r0[j],r1[j],r1[i]))
r2=[V(x,y,0.12) for x,y in hexpts(W-0.80,H-0.52,C*0.78)]
for i in range(6):
    j=(i+1)%6; bm.faces.new((r1[i],r1[j],r2[j],r2[i]))
bm.faces.new(r2[::-1])
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
me=bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free()
ob=bpy.data.objects.new('b',me); sc.collection.objects.link(ob); ob.scale=(S,S,S)
def metal(n,col,rough):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=col+(1,); b.inputs['Metallic'].default_value=1.0; b.inputs['Roughness'].default_value=rough; return m
SIL=metal('silver',(0.93,0.94,0.97),0.05); DARK=metal('dark',(0.025,0.03,0.04),0.25)
ob.data.materials.append(SIL)
GW,GH=4.0,0.66; TOPZ=0.12
from PIL import Image, ImageDraw, ImageFont
txt=os.environ.get('TEXT','$22'); IW,IH=1600,264
im=Image.new('L',(IW,IH),255); d=ImageDraw.Draw(im)
fs=int(IH*float(os.environ.get('FS','0.80'))); ft=ImageFont.truetype(os.environ['FONT'],fs)
bb=d.textbbox((0,0),txt,font=ft); tw,th=bb[2]-bb[0],bb[3]-bb[1]
d.text(((IW-tw)/2-bb[0],(IH-th)/2-bb[1]),txt,font=ft,fill=0)
mp=os.environ.get('MASK','/tmp/eng_mask.png'); im.save(mp)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=int(os.environ.get('GX','900')),y_subdivisions=int(os.environ.get('GY','150')),size=1,location=(0,0,(TOPZ+0.002)*S))
g=bpy.context.active_object; g.scale=(GW*S,GH*S,1)
g.data.materials.append(SIL)
for p in g.data.polygons: p.use_smooth=True
img=bpy.data.images.load(mp); img.colorspace_settings.name='Non-Color'
tex=bpy.data.textures.new('m','IMAGE'); tex.image=img; tex.use_interpolation=True
dm=g.modifiers.new('eng','DISPLACE'); dm.texture=tex; dm.texture_coords='UV'; dm.direction='Z'; dm.mid_level=1.0; dm.strength=float(os.environ.get('DEPTH','0.16'))*S
# blackened recess: mix silver and dark by the mask
gm=g.data.materials[0]=bpy.data.materials.new('engraved'); gm.use_nodes=True; nt2=gm.node_tree; nt2.nodes.clear()
o=nt2.nodes.new('ShaderNodeOutputMaterial'); mx=nt2.nodes.new('ShaderNodeMixShader'); ti=nt2.nodes.new('ShaderNodeTexImage'); ti.image=img; ti.interpolation='Linear'
bs=nt2.nodes.new('ShaderNodeBsdfPrincipled'); bs.inputs['Base Color'].default_value=(0.93,0.94,0.97,1); bs.inputs['Metallic'].default_value=1; bs.inputs['Roughness'].default_value=0.05
bd=nt2.nodes.new('ShaderNodeBsdfPrincipled'); bd.inputs['Base Color'].default_value=(0.02,0.025,0.035,1); bd.inputs['Metallic'].default_value=1; bd.inputs['Roughness'].default_value=0.3
nt2.links.new(ti.outputs['Color'],mx.inputs[0]); nt2.links.new(bd.outputs['BSDF'],mx.inputs[1]); nt2.links.new(bs.outputs['BSDF'],mx.inputs[2]); nt2.links.new(mx.outputs['Shader'],o.inputs['Surface'])
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']
tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'],sp.inputs[0])
rp=nt.nodes.new('ShaderNodeValToRGB'); el=rp.color_ramp.elements
for st in [(0.0,0.02),(0.40,0.03),(0.50,1.4),(0.56,0.05),(0.66,0.9),(0.76,0.06),(0.88,1.6),(1.0,2.2)]:
    if st[0]==0.0: el[0].position=0; el[0].color=(st[1],)*3+(1,)
    elif st[0]==1.0: el[1].position=1; el[1].color=(st[1],)*3+(1,)
    else: e=el.new(st[0]); e.color=(st[1],)*3+(1,)
nt.links.new(sp.outputs['Z'],rp.inputs['Fac']); nt.links.new(rp.outputs['Color'],bg.inputs['Color']); bg.inputs['Strength'].default_value=1.0
def box(name,loc,wm,hm,wt):
    l=bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size=wm*0.001; l.size_y=hm*0.001; l.energy=wt
    o=bpy.data.objects.new(name,l); sc.collection.objects.link(o); o.location=Vector(loc)
    o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
box('top',(0,0,0.5),600,600,60); box('l',(-0.28,0.05,0.2),50,300,40); box('r',(0.28,-0.05,0.2),40,300,30)
cd=bpy.data.cameras.new('c'); cd.type='ORTHO'; cd.ortho_scale=W*PAD*S
cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam
tilt=math.radians(16); d=60*S
cam.location=Vector((0,-d*math.sin(tilt),d*math.cos(tilt))); cam.rotation_euler=(Vector((0,0,0))-cam.location).to_track_quat('-Z','Y').to_euler()
sc.render.filepath=OUT; bpy.ops.render.render(write_still=True)
