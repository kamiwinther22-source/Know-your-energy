import bpy, bmesh, math, os, sys
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]; OUT,W,SAMP=argv[0],int(argv[1]),int(argv[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=SAMP
cy.use_adaptive_sampling=True; cy.adaptive_threshold=0.002; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'
cy.max_bounces=28; cy.glossy_bounces=14; cy.transmission_bounces=28; cy.diffuse_bounces=4; cy.caustics_reflective=False; cy.filter_width=1.3
sc.render.film_transparent=True
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
S=0.01; LM=0.04
def mat(name, **kw):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes['Principled BSDF']
    for k, v in kw.items():
        k = k.replace('_', ' ')
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v
        else:
            print('!! no input', k)
    return m

PEARL = mat('pearl', Base_Color=(0.86, 0.79, 0.74, 1), Metallic=0.0, Roughness=0.15,
            Subsurface_Weight=0.25, Subsurface_Scale=0.004, Subsurface_Radius=(1.0, 0.55, 0.45),
            Coat_Weight=1.0, Coat_Roughness=0.05, Coat_IOR=1.6,
            Sheen_Weight=0.15, Sheen_Roughness=0.4, Thin_Film_Thickness=420.0, Thin_Film_IOR=1.5)
# nacre: very fine surface variation so the pearl reads as grown, not machined
nt = PEARL.node_tree
noise = nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = 9000
noise.inputs['Detail'].default_value = 6
bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.035; bump.inputs['Distance'].default_value = 0.0004
nt.links.new(noise.outputs['Fac'], bump.inputs['Height'])
nt.links.new(bump.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])

PV = os.environ.get('PV', '')
_b = PEARL.node_tree.nodes['Principled BSDF']
if 'f' in PV: _b.inputs['Thin Film Thickness'].default_value = 0
if 's' in PV: _b.inputs['Subsurface Weight'].default_value = 0
if 'c' in PV: _b.inputs['Coat Weight'].default_value = 0
if 'h' in PV: _b.inputs['Sheen Weight'].default_value = 0
if 'b' in PV:
    for l in list(PEARL.node_tree.links): PEARL.node_tree.links.remove(l)
PRE = {
 'v1': dict(base=(0.88,0.80,0.76,1), rough=0.20, coat=0.45, croug=0.22, tf=550, sheen=0.15, ss=0.25),
 'v2': dict(base=(0.90,0.78,0.77,1), rough=0.26, coat=0.25, croug=0.30, tf=800, sheen=0.25, ss=0.35),
 'v3': dict(base=(0.91,0.84,0.78,1), rough=0.22, coat=0.0,  croug=0.30, tf=500, sheen=0.35, ss=0.30),
 'v4': dict(base=(0.88,0.82,0.80,1), rough=0.30, coat=0.6,  croug=0.35, tf=650, sheen=0.30, ss=0.40),
}
if os.environ.get('PP') in PRE:
    q = PRE[os.environ['PP']]
    _b.inputs['Base Color'].default_value = q['base']; _b.inputs['Roughness'].default_value = q['rough']
    _b.inputs['Coat Weight'].default_value = q['coat']; _b.inputs['Coat Roughness'].default_value = q['croug']
    _b.inputs['Thin Film Thickness'].default_value = q['tf']; _b.inputs['Sheen Weight'].default_value = q['sheen']
    _b.inputs['Subsurface Weight'].default_value = q['ss']
FLIP = os.environ.get('FLIP', '1') == '1'
BODY = float(os.environ.get('BODY', '0.62'))
if os.environ.get('PP', 'orient') == 'orient':
    nt = PEARL.node_tree
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    cr = nt.nodes.new('ShaderNodeValToRGB')
    el = cr.color_ramp.elements
    # position 0 = grazing edge ... 1 = facing the viewer
    el[0].position = 0.0; el[0].color = (0.88 * BODY, 0.89 * BODY, 0.91 * BODY, 1)     # cool green-teal edge orient
    el[1].position = 1.0; el[1].color = (1.02 * BODY, 1.02 * BODY, 1.03 * BODY, 1)  # ivory-cream centre
    e2 = el.new(0.34); e2.color = (1.0 * BODY, 1.0 * BODY, 1.01 * BODY, 1)           # rose overtone
    out = lw.outputs['Facing']
    if FLIP:
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
        nt.links.new(out, inv.inputs[1]); out = inv.outputs['Value']
    nt.links.new(out, cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'], _b.inputs['Base Color'])
    _b.inputs['Roughness'].default_value = 0.17
    _b.inputs['Coat Weight'].default_value = 0.5; _b.inputs['Coat Roughness'].default_value = 0.07
    _b.inputs['Sheen Weight'].default_value = 0.2; _b.inputs['Subsurface Weight'].default_value = 0.3
# the live button's outline, measured from img/btn-short-k2.webp (348x168): hexagon
PX=[(54,0),(293,0),(347,84),(293,167),(54,167),(0,84)]
k=13.0/348.0   # cm per px (button ~13 cm wide in the studio)
pts=[((x-174)*k,-(y-84)*k) for x,y in PX]
T=float(os.environ.get('TH','0.35'))
bm=bmesh.new()
top=[bm.verts.new((x*S,y*S,T*S)) for x,y in pts]; bot=[bm.verts.new((x*S,y*S,0)) for x,y in pts]
bm.faces.new(top)
for i in range(6):
    j=(i+1)%6; bm.faces.new((bot[i],bot[j],top[j],top[i]))
bm.faces.new(bot[::-1]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
tbl=[f for f in bm.faces if abs(f.calc_center_median().z-T*S)<1e-6 and f.normal.z>0.9][0]
bmesh.ops.triangulate(bm,faces=[tbl])
ed=list({e for f in bm.faces if abs(f.calc_center_median().z-T*S)<1e-6 for e in f.edges if all(abs(v.co.z-T*S)<1e-6 for v in e.verts)})
bmesh.ops.subdivide_edges(bm,edges=ed,cuts=36,use_grid_fill=True)
DOME=float(os.environ.get('DOME','1.3'))*S; hx=max(abs(x) for x,y in pts)*S; hy=max(abs(y) for x,y in pts)*S
for v in bm.verts:
    if abs(v.co.z-T*S)<1e-6:
        u=v.co.x/hx; w_=v.co.y/hy
        v.co.z+=DOME*max(0.0,1-u**4)*max(0.0,1-w_**2)**1.0
me=bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free()
ob=bpy.data.objects.new('b',me); sc.collection.objects.link(ob); ob.data.materials.append(PEARL)
for p in me.polygons: p.use_smooth=True
bv=ob.modifiers.new('bv','BEVEL'); bv.width=0.45*S; bv.segments=8; bv.limit_method='ANGLE'; bv.angle_limit=math.radians(20)
bpy.context.view_layer.objects.active=ob
try: bpy.ops.object.shade_auto_smooth(angle=math.radians(35))
except Exception as e: print('smooth',e)
ob.rotation_euler=(math.radians(90-float(os.environ.get('TILT','8'))),0,0)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes['Background']; bg.inputs['Color'].default_value=(0.03,0.03,0.03,1); bg.inputs['Strength'].default_value=0.05
def area(name,loc,wd,ht,p):
    l=bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size=wd*S; l.size_y=ht*S; l.energy=p*LM
    o=bpy.data.objects.new(name,l); sc.collection.objects.link(o); o.location=Vector(loc)*S
    o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
area('key_top',(-18,-26,95),70,45,300); area('strip_L',(-62,-8,22),14,85,260); area('strip_R',(64,-14,18),14,85,200)
area('front_soft',(6,-120,50),90,55,40); area('rim_back',(34,70,40),22,22,560)
area('spark1',(-30,-45,62),7,7,180); area('spark2',(28,-38,48),6,6,160)
D_=1.20; FW=470.0
cd=bpy.data.cameras.new('c'); cd.sensor_width=36; cd.lens=36*(D_*100)/((2*4.6)/(130.0/FW)); cd.clip_start=0.05; cd.clip_end=20
cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam
cam.location=(0,-D_,0); cam.rotation_euler=(math.radians(90),0,0)
sc.render.resolution_x=W; sc.render.resolution_y=int(W*0.5)
sc.render.filepath=OUT; bpy.ops.render.render(write_still=True)
