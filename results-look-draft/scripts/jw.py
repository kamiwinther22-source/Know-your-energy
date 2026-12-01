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

MODE=os.environ.get('MODE','arch')
def pearl_mat():
    pm=bpy.data.materials.new('pearl'); pm.use_nodes=True; pb=pm.node_tree.nodes['Principled BSDF']
    pb.inputs['Base Color'].default_value=(0.94,0.86,0.84,1); pb.inputs['Roughness'].default_value=0.10
    for nm,val in (('Coat Weight',1.0),('Coat Roughness',0.05),('Sheen Weight',0.6),('Sheen Roughness',0.4),('Thin Film Thickness',520.0),('Thin Film IOR',1.5),('Subsurface Weight',0.25),('Subsurface Scale',0.004)):
        if nm in pb.inputs: pb.inputs[nm].default_value=val
    return pm
PEARL=pearl_mat()
# RAMPWORLD: banded studio sky so thin metal gets crisp dark/bright reflections
_nt=sc.world.node_tree; _bg=_nt.nodes['Background']
_tc=_nt.nodes.new('ShaderNodeTexCoord'); _sp=_nt.nodes.new('ShaderNodeSeparateXYZ'); _nt.links.new(_tc.outputs['Generated'],_sp.inputs[0])
_rp=_nt.nodes.new('ShaderNodeValToRGB'); _el=_rp.color_ramp.elements
for _st in [(0.0,0.02),(0.40,0.03),(0.50,1.4),(0.56,0.05),(0.66,0.9),(0.76,0.06),(0.88,1.6),(1.0,2.2)]:
    if _st[0]==0.0: _el[0].position=0;_el[0].color=(_st[1],)*3+(1,)
    elif _st[0]==1.0: _el[1].position=1;_el[1].color=(_st[1],)*3+(1,)
    else: _e=_el.new(_st[0]);_e.color=(_st[1],)*3+(1,)
_nt.links.new(_sp.outputs['Z'],_rp.inputs['Fac']); _nt.links.new(_rp.outputs['Color'],_bg.inputs['Color']); _bg.inputs['Strength'].default_value=float(os.environ.get('RW','0.9'))
def tube(name,pts3,radius,mat,cyclic=True,swell=None):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=PX; cu.bevel_resolution=18; cu.resolution_u=2; cu.use_fill_caps=False
    sp=cu.splines.new('POLY'); sp.points.add(len(pts3)-1); sp.use_cyclic_u=cyclic
    for i,(x,y,z) in enumerate(pts3):
        sp.points[i].co=(x*PX,y*PX,z*PX,1.0); sp.points[i].radius=radius*(swell(i,len(pts3)) if swell else 1.0)
    ob=bpy.data.objects.new(name,cu); sc.collection.objects.link(ob); ob.data.materials.append(mat)
    for s_ in cu.splines: s_.use_smooth=True
    return ob
def sphere(name,x,y,z,r,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r*PX,location=(x*PX,y*PX,z*PX),segments=96,ring_count=48)
    o=bpy.context.active_object; o.name=name; o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o
def resample(poly,step):
    out=[];acc=0
    L=sum(math.hypot(poly[(i+1)%len(poly)][0]-poly[i][0],poly[(i+1)%len(poly)][1]-poly[i][1]) for i in range(len(poly)))
    n=max(8,int(L/step)); cum=[0]
    for i in range(len(poly)):
        p=poly[i];q=poly[(i+1)%len(poly)];cum.append(cum[-1]+math.hypot(q[0]-p[0],q[1]-p[1]))
    j=0
    for k in range(n):
        d=k*L/n
        while cum[j+1]<d: j+=1
        f=(d-cum[j])/max(cum[j+1]-cum[j],1e-9);p=poly[j];q=poly[(j+1)%len(poly)]
        out.append((p[0]+(q[0]-p[0])*f,p[1]+(q[1]-p[1])*f))
    return out
if MODE=='arch':
    # an arched medallion: ring + a tilted orbit with a pearl on it
    m=float(os.environ.get('MARGIN','9')); a=CW/2-m-3; top=CH/2-m-3; yc=top-a; bot=-(CH/2-m-3); rc=a*0.32
    poly=[]
    for i in range(0,181): t=math.pi*i/180; poly.append((a*math.cos(t),yc+a*math.sin(t)))     # top semicircle, right -> left
    for i in range(0,91): t=math.pi+ (math.pi/2)*i/90; poly.append((-(a-rc)+rc*math.cos(t),bot+rc-rc*math.sin(-t)*-1 if False else bot+rc+rc*math.sin(t)))   # bottom-left corner
    poly=[]
    for i in range(0,181): t=math.pi*i/180; poly.append((a*math.cos(t),yc+a*math.sin(t)))
    poly.append((-a,bot+rc))
    for i in range(0,91): t=math.pi+(math.pi/2)*i/90; poly.append((-(a-rc)+rc*math.cos(t),bot+rc+rc*math.sin(t)))
    poly.append((a-rc,bot))
    for i in range(0,91): t=1.5*math.pi+(math.pi/2)*i/90; poly.append(((a-rc)+rc*math.cos(t),bot+rc+rc*math.sin(t)))
    poly.append((a,yc))
    pts=resample(poly,0.6)
    RA=float(os.environ.get('RA','3.2'))
    tube('ring',[(x,y,0) for x,y in pts],RA,SILV[0],swell=lambda i,n:0.85+0.2*math.sin(2*math.pi*3*i/n))
    # orbit: a thinner ring that weaves around the arch, passing over it and under it once each (two crossings), carrying a pearl
    N=len(pts); AMP=RA+float(os.environ.get('RB','1.9'))+0.4; RBr=float(os.environ.get('RB','1.9'))
    nrm=[]
    for k in range(N):
        xa,ya=pts[k-1]; xb,yb=pts[(k+1)%N]; tx,ty=xb-xa,yb-ya; mm=math.hypot(tx,ty) or 1; nx,ny=ty/mm,-tx/mm
        if nx*pts[k][0]+ny*(pts[k][1]-(top+bot)/2)<0: nx,ny=-nx,-ny
        nrm.append((nx,ny))
    SH=float(os.environ.get('SH','0.0')); o3=[]
    for k,(x,y) in enumerate(pts):
        th=2*math.pi*k/N+SH; o=AMP*math.sin(th); z=(RA+RBr+0.4)*math.cos(th)
        o3.append((x+nrm[k][0]*o,y+nrm[k][1]*o,z))
    tube('orbit',o3,RBr,SILV[1])
    kp=int(N*float(os.environ.get('PK','0.18'))); th=2*math.pi*kp/N+SH
    sphere('pearl',o3[kp][0],o3[kp][1],o3[kp][2]+3.0,float(os.environ.get('PR','5.8')),PEARL)
elif MODE=='ringpearl':
    pr=float(os.environ.get('PR','19')); rr=float(os.environ.get('RR','31')); tilt=math.radians(float(os.environ.get('TILT','66'))); rot=math.radians(float(os.environ.get('ROT','-16')))
    sphere('p',0,0,0,pr,PEARL)
    r3=[]
    for i in range(1200):
        t=2*math.pi*i/1200; x=rr*math.cos(t); y=rr*math.sin(t)*math.cos(tilt); z=rr*math.sin(t)*math.sin(tilt)
        r3.append((x*math.cos(rot)-y*math.sin(rot),x*math.sin(rot)+y*math.cos(rot),z))
    tube('ring',r3,float(os.environ.get('RT','2.4')),SILV[0],swell=lambda i,n:0.9+0.2*math.sin(2*math.pi*2*i/n))
    r4=[(0.66*x,0.66*y,0.66*z) for x,y,z in r3]
    tube('ring2',r4,1.3,SILV[1])
elif MODE=='orbits':
    NR=int(os.environ.get('NR','2')); tilt=math.radians(float(os.environ.get('TILT','64'))); rot=math.radians(float(os.environ.get('ROT','-14')))
    bm_=bpy.data.materials.new('blue'); bm_.use_nodes=True; bb=bm_.node_tree.nodes['Principled BSDF']
    bb.inputs['Base Color'].default_value=tuple(float(x) for x in os.environ.get('BLUE','0.05,0.38,0.72').split(','))+(1,); bb.inputs['Metallic'].default_value=1.0; bb.inputs['Roughness'].default_value=0.06
    R0=float(os.environ.get('R0','30')); DR=float(os.environ.get('DR','10')); outer=None
    for i in range(NR):
        rr=R0+DR*i; r3=[]
        for k in range(1400):
            t=2*math.pi*k/1400; x=rr*math.cos(t); y=rr*math.sin(t)*math.cos(tilt); z=rr*math.sin(t)*math.sin(tilt)
            r3.append((x*math.cos(rot)-y*math.sin(rot),x*math.sin(rot)+y*math.cos(rot),z))
        mat_=bm_ if (i==0 and NR>1) else SILV[i%2]
        tube('ring%d'%i,r3,float(os.environ.get('RT','1.5')),mat_,swell=lambda q,n:0.9+0.2*math.sin(2*math.pi*2*q/n+i))
        outer=r3
    if os.environ.get('PLANET')=='1':
        sphere('planet',0,0,0,float(os.environ.get('PLR','19')),PEARL)
    else:
      kp=int(len(outer)*float(os.environ.get('PK','0.14')))
      sphere('pearl',outer[kp][0],outer[kp][1],outer[kp][2]+0.5,float(os.environ.get('PR','5.2')),PEARL)
elif MODE=='pearlonly':
    sphere('p',0,0,0,float(os.environ.get('PR','24')),PEARL)
elif MODE=='pearlband':
    NEXP=float(os.environ.get('NEXP','3.6')); m=float(os.environ.get('MARGIN','8')); a=CW/2-m-4; b=CH/2-m-4
    raw=[]
    for i in range(3000):
        t=2*math.pi*i/3000; c=math.cos(t); s_=math.sin(t); raw.append((a*math.copysign(abs(c)**(2/NEXP),c),b*math.copysign(abs(s_)**(2/NEXP),s_)))
    pts=resample(raw,0.6)
    tube('band',[(x,y,0) for x,y in pts],float(os.environ.get('RB','3.8')),PEARL,swell=lambda i,n:0.9+0.16*math.sin(2*math.pi*5*i/n))
    ins=[(0.94*x,0.94*y,1.0) for x,y in pts]
    tube('line',[(x,y,z) for (x,y),z in zip([(p[0]*0.935,p[1]*0.935) for p in pts],[1.0]*len(pts))],1.05,SILV[0])
    for (x,y) in ((0,b),(0,-b),(a,0),(-a,0)):
        sphere('bead',x,y,2.0,5.0,PEARL)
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
