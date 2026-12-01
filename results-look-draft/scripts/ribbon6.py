# Two broad polished silver ribbons that sweep around a card and cross over each other twice. No wire, no twisting.
# usage: python ribbon.py -- out.png W H scale samples
import bpy, math, sys, os, time
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]
OUT=argv[0]; CW=float(argv[1]); CH=float(argv[2]); SCALE=float(argv[3]); SAMP=int(argv[4])
PX=0.001
RWA=float(os.environ.get('RWA','3.6'))   # main ribbon half-width
RWB=float(os.environ.get('RWB','2.6'))   # second ribbon half-width
RW=RWA
RZA=float(os.environ.get('RZA','2.9'))
RZB=float(os.environ.get('RZB','2.2'))
RZ=RZA
AMP=RWA+RWB+float(os.environ.get('GAP','0.4'))
K=int(os.environ.get('K','1'))           # 1 = the two ribbons cross twice around the whole frame
NEXP=float(os.environ.get('NEXP','3.0'))
EDGE=float(os.environ.get('EDGE','1.0'))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=SAMP
cy.use_adaptive_sampling=True; cy.adaptive_threshold=0.003; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'
cy.max_bounces=16; cy.glossy_bounces=12; cy.filter_width=1.2
sc.render.film_transparent=True
sc.render.resolution_x=int(CW*SCALE); sc.render.resolution_y=int(CH*SCALE); sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
def mat(name,col,rough):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=col+(1,); b.inputs['Metallic'].default_value=1.0; b.inputs['Roughness'].default_value=rough; return m
SILV=[mat('A',(0.92,0.93,0.95),float(os.environ.get('R1','0.17'))),mat('B',(0.95,0.93,0.90),float(os.environ.get('R2','0.20')))]
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']
tc=nt.nodes.new('ShaderNodeTexCoord'); sep=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'],sep.inputs[0])
bg.inputs['Color'].default_value=(1,1,1,1); bg.inputs['Strength'].default_value=float(os.environ.get('WORLD','0.05'))
MODE=os.environ.get('MODE','tide')
WN=int(os.environ.get('WN','7')); WA=float(os.environ.get('WA','4.5'))
EXTRA=float(os.environ.get('EXTRA','0'))
off=EDGE+AMP+RWB+WA+EXTRA
a=CW/2-off; b=CH/2-off
T=6000; raw=[]; tt=[]
for i in range(T):
    t=2*math.pi*i/T; c=math.cos(t); s_=math.sin(t)
    raw.append((a*math.copysign(abs(c)**(2/NEXP),c), b*math.copysign(abs(s_)**(2/NEXP),s_))); tt.append(t)
L=0; cum=[0]
for i in range(T):
    x0,y0=raw[i]; x1,y1=raw[(i+1)%T]; L+=math.hypot(x1-x0,y1-y0); cum.append(L)
STEP=0.5; N=int(L/STEP); pts=[]; tpar=[]; j=0
for k in range(N):
    d=k*L/N
    while cum[j+1]<d: j+=1
    f=(d-cum[j])/max(cum[j+1]-cum[j],1e-9); x0,y0=raw[j]; x1,y1=raw[(j+1)%T]
    pts.append((x0+(x1-x0)*f,y0+(y1-y0)*f)); tpar.append(tt[j])
nor=[]
for k in range(N):
    xa,ya=pts[k-1]; xb,yb=pts[(k+1)%N]; tx,ty=xb-xa,yb-ya; m=math.hypot(tx,ty) or 1; nx,ny=ty/m,-tx/m
    if nx*pts[k][0]+ny*pts[k][1]<0: nx,ny=-nx,-ny
    nor.append((nx,ny))
# waves along the path: the whole silhouette undulates, strongest on the straight sides, calm at the corners
PH=float(os.environ.get('PHASE','0.0'))
wav=[]
for k in range(N):
    t=tpar[k]; win=0.12+0.88*math.exp(-((math.sin(2*t))/0.62)**2)
    wav.append(WA*win*math.sin(2*math.pi*WN*(k/N)+PH))
wp=[(pts[k][0]+nor[k][0]*wav[k], pts[k][1]+nor[k][1]*wav[k]) for k in range(N)]
# normals of the wavy path
nor2=[]
for k in range(N):
    xa,ya=wp[k-1]; xb,yb=wp[(k+1)%N]; tx,ty=xb-xa,yb-ya; m=math.hypot(tx,ty) or 1; nx,ny=ty/m,-tx/m
    if nx*wp[k][0]+ny*wp[k][1]<0: nx,ny=-nx,-ny
    nor2.append((nx,ny))
def make_profile(name,rx,ry):
    prof=bpy.data.curves.new(name,'CURVE'); prof.dimensions='2D'
    sp=prof.splines.new('BEZIER'); sp.bezier_points.add(3); sp.use_cyclic_u=True
    for i,(px,py) in enumerate([(1,0),(0,1),(-1,0),(0,-1)]):
        bp=sp.bezier_points[i]; bp.co=(px,py,0); bp.handle_left_type=bp.handle_right_type='AUTO'
    ob=bpy.data.objects.new(name,prof); sc.collection.objects.link(ob); ob.scale=(rx*PX,ry*PX,1); ob.hide_render=True; return ob
SHARP=float(os.environ.get('SHARP','2.2')); SH=float(os.environ.get('SHIFT','-1.5708'))
def g(th): return math.tanh(SHARP*math.sin(th))/math.tanh(SHARP)
def ribbon(name,prof,mat_i,fn):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_mode='OBJECT'; cu.bevel_resolution=16; cu.bevel_object=prof; cu.resolution_u=2; cu.use_fill_caps=False
    spl=cu.splines.new('POLY'); spl.points.add(N-1); spl.use_cyclic_u=True
    for k in range(N):
        th=2*math.pi*(k/N)+SH; o,z,r=fn(k,th); nx,ny=nor2[k]; x,y=wp[k]
        spl.points[k].co=((x+nx*o)*PX,(y+ny*o)*PX,z*PX,1.0); spl.points[k].radius=r
    ob=bpy.data.objects.new(name,cu); sc.collection.objects.link(ob); ob.data.materials.append(SILV[mat_i])
    for s_ in cu.splines: s_.use_smooth=True
swell=lambda k,ph: math.sin(2*math.pi*WN*(k/N)+PH+ph)
if MODE in ('tide','pearl'):
    PA=make_profile('pa',RWA,RZA); PB=make_profile('pb',RWB,RZB)
    ribbon('A',PA,0,lambda k,th:(0.0,0.0,0.84+0.26*swell(k,1.2)))
    ribbon('B',PB,1,lambda k,th:(AMP*g(th),(RZA+RZB+0.3)*math.cos(th),0.80+0.30*swell(k,2.6)))
elif MODE=='molten':
    PA=make_profile('pa',RWA*1.15,RZA*1.1); PB=make_profile('pb',RWA*0.95,RZA); PC=make_profile('pc',RWB*0.62,RZB*0.7)
    ribbon('A',PA,0,lambda k,th:(-RWA*0.55,0.0,0.88+0.32*swell(k,0.4)))
    ribbon('B',PB,1,lambda k,th:(RWA*0.60,0.8,0.86+0.34*swell(k,2.5)))
    ribbon('C',PC,0,lambda k,th:((RWA*1.6+RWB)*g(th),(RZA+RZB+0.5)*math.cos(th)+1.5,0.9+0.2*swell(k,1.0)))
if MODE=='pearl':
    pm=bpy.data.materials.new('pearl'); pm.use_nodes=True; pb=pm.node_tree.nodes['Principled BSDF']
    pb.inputs['Base Color'].default_value=(0.93,0.89,0.86,1); pb.inputs['Roughness'].default_value=0.16
    for nm,val in (('Coat Weight',1.0),('Coat Roughness',0.04),('Sheen Weight',0.25),('Thin Film Thickness',420.0),('Thin Film IOR',1.5)):
        if nm in pb.inputs: pb.inputs[nm].default_value=val
    idxs=[int(N*f) for f in (0.0,0.25,0.5,0.75)]
    for kk in idxs:
        # place a pearl on each wave crest nearest these positions
        best=max(range(kk-int(N/(2*WN)),kk+int(N/(2*WN))),key=lambda q:wav[q%N]); q=best%N
        x,y=wp[q]; bpy.ops.mesh.primitive_uv_sphere_add(radius=float(os.environ.get('PR','4.2'))*PX,location=(x*PX,y*PX,(RZA+3.0)*PX),segments=64,ring_count=32)
        o=bpy.context.active_object; o.data.materials.append(pm); bpy.ops.object.shade_smooth()
cd=bpy.data.cameras.new('c'); cd.type='ORTHO'; cd.ortho_scale=max(CW,CH)*PX
cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam; cam.location=(0,0,1.0)
def box(name,loc,wm,hm,wt):
    l=bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size=wm*0.001; l.size_y=hm*0.001; l.energy=wt
    o=bpy.data.objects.new(name,l); sc.collection.objects.link(o); o.location=Vector(loc)
    o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
def strip(name,loc,wm,hm,wt):
    box(name,loc,wm,hm,wt)
strip('top',(0,0,0.60),float(os.environ.get('TW','170')),float(os.environ.get('TH','170')),float(os.environ.get('TOP','55')))
strip('left',(-0.24,0.02,0.22),50,420,float(os.environ.get('SL','70')))
strip('right',(0.25,-0.02,0.20),40,400,float(os.environ.get('SR','55')))
strip('front',(0.0,-0.30,0.25),260,40,float(os.environ.get('FR','35')))
strip('back',(0.02,0.31,0.24),240,36,float(os.environ.get('BK','40')))
strip('spark',(-0.10,0.12,0.50),14,14,float(os.environ.get('SP','18')))
t0=time.time(); sc.render.filepath=OUT; bpy.ops.render.render(write_still=True); print('done %.1fs'%(time.time()-t0))
