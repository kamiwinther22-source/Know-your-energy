# Pushable button: raised bezel rim around a recessed, gently dished well. Real path-traced metal, lit by the repo's photographed studio.
# usage: python push.py -- out.png width_px samples ; env METAL=r,g,b ROUGH TILT DEPTH
import bpy, bmesh, math, os, sys
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]; OUT,W_PX,SAMP=argv[0],int(argv[1]),int(argv[2])
S=0.01
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=SAMP
cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.glossy_bounces=8; cy.max_bounces=12
sc.render.film_transparent=True
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
W,H=4.7,1.2; C=0.46; PAD=1.10
sc.render.resolution_x=W_PX; sc.render.resolution_y=int(W_PX/(W*PAD)*(H*PAD)+0.5)
def hexpts(w,h,c): return [(-w/2+c,h/2),(w/2-c,h/2),(w/2,0),(w/2-c,-h/2),(-w/2+c,-h/2),(-w/2,0)]
def inset(d): return hexpts(W-2*d, H-2*d, max(C-d*0.55,0.12))
bm=bmesh.new()
MODE=os.environ.get('MODE','bowl')
ZR=0.14; D=float(os.environ.get('DEPTH','0.13'))
NP=8   # points per hex edge -> 48 around
def hexcorners(w,h,c): return [(-w/2+c,h/2),(w/2-c,h/2),(w/2,0),(w/2-c,-h/2),(-w/2+c,-h/2),(-w/2,0)]
HC=hexcorners(W,H,C)
bpts=[]
for i in range(6):
    a0=HC[i]; a1=HC[(i+1)%6]
    for k in range(NP): bpts.append((a0[0]+(a1[0]-a0[0])*k/NP, a0[1]+(a1[1]-a0[1])*k/NP))
def ell(p):  # point on the inscribed ellipse in the same direction
    th=math.atan2(p[1]/(H/2), p[0]/(W/2)); return ((W/2)*math.cos(th),(H/2)*math.sin(th))
def sstep(x): x=max(0,min(1,x)); return x*x*(3-2*x)
def zf(x,y,t):
    sh=sstep(t/0.045)                       # rounded outer shoulder
    if MODE=='bowl':
        s=sstep(max(0,(t-0.07)/0.93)); prof=0.5*(1-math.cos(math.pi*s))
        return ZR*sh - D*prof
    ax,ay=W*0.27,H*0.36                     # thumb dimple: oval, centred
    r=math.sqrt((x/ax)**2+(y/ay)**2)
    prof=0.5*(1+math.cos(math.pi*min(r,1.0))) if r<1 else 0.0
    return ZR*sh - D*prof
N=64; rings=[]
for k in range(N+1):
    t=k/N; mix=sstep(t*1.1); sc_=1-t*0.985
    pts=[]
    for p in bpts:
        e=ell(p); x=(p[0]*(1-mix)+e[0]*mix)*sc_; y=(p[1]*(1-mix)+e[1]*mix)*sc_
        pts.append(bm.verts.new((x,y,zf(x,y,t))))
    rings.append(pts)
M=len(bpts)
wall=[bm.verts.new((p[0],p[1],-0.10)) for p in bpts]
for i in range(M):
    j=(i+1)%M; bm.faces.new((wall[i],wall[j],rings[0][j],rings[0][i]))
bm.faces.new(wall)
for k in range(N):
    a_,b_=rings[k],rings[k+1]
    for i in range(M):
        j=(i+1)%M; bm.faces.new((a_[i],a_[j],b_[j],b_[i]))
bm.faces.new(rings[N][::-1])
bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
for f in bm.faces: f.smooth=True
me=bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free()
ob=bpy.data.objects.new('b',me); sc.collection.objects.link(ob); ob.scale=(S,S,S)
m=bpy.data.materials.new('metal'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
col=tuple(float(x) for x in os.environ.get('METAL','0.86,0.88,0.92').split(','))
b.inputs['Base Color'].default_value=col+(1,); b.inputs['Metallic'].default_value=1; b.inputs['Roughness'].default_value=float(os.environ.get('ROUGH','0.13'))
ob.data.materials.append(m)
# world: the photographed studio
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree
for n in list(nt.nodes):
    if n.type!='OUTPUT_WORLD': nt.nodes.remove(n)
out=[n for n in nt.nodes if n.type=='OUTPUT_WORLD'][0]
bg=nt.nodes.new('ShaderNodeBackground'); et=nt.nodes.new('ShaderNodeTexEnvironment'); mp=nt.nodes.new('ShaderNodeMapping'); tc=nt.nodes.new('ShaderNodeTexCoord')
et.image=bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'studio.jpg'))
mp.inputs['Rotation'].default_value=(0,0,math.radians(float(os.environ.get('ROT','0'))))
nt.links.new(tc.outputs['Generated'],mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'],et.inputs['Vector'])
gm=nt.nodes.new('ShaderNodeGamma'); gm.inputs['Gamma'].default_value=float(os.environ.get('GAMMA','2.6'))
nt.links.new(et.outputs['Color'],gm.inputs['Color']); nt.links.new(gm.outputs['Color'],bg.inputs['Color']); bg.inputs['Strength'].default_value=float(os.environ.get('WORLD','1.6'))
nt.links.new(bg.outputs['Background'],out.inputs['Surface'])
def A(loc,size,p):
    l=bpy.data.lights.new('a','AREA'); l.size=size[0]*S; l.size_y=size[1]*S; l.energy=p
    o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=Vector(loc)*S
    o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
KP=float(os.environ.get('KP','0'))
# photographic softboxes: big overhead box (its reflection sweeps across the dished well), tall side strips for the end bevels, small hard spot for a sparkle
A((0,float(os.environ.get('BY','13')),20),(44,16),KP)
A((-24,0,9),(4,22),KP*0.5); A((24,0,9),(4,22),KP*0.35)
A((-10,-14,12),(2.5,2.5),KP*0.25)
cd=bpy.data.cameras.new('c'); cd.type='ORTHO'; cd.ortho_scale=W*PAD*S
cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam
tilt=math.radians(float(os.environ.get('TILT','14'))); d=60*S
cam.location=Vector((0,-d*math.sin(tilt),d*math.cos(tilt)))
cam.rotation_euler=(Vector((0,0,0))-cam.location).to_track_quat('-Z','Y').to_euler()
sc.render.filepath=OUT; bpy.ops.render.render(write_still=True)
