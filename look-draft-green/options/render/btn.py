import bpy, bmesh, math, os, sys
from mathutils import Vector
argv=sys.argv[sys.argv.index('--')+1:]; OUT,W,SAMP=argv[0],int(argv[1]),int(argv[2])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=SAMP
cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.glossy_bounces=8
sc.render.film_transparent=True; sc.render.resolution_x=W; sc.render.resolution_y=int(W*64/260)
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - High Contrast'
col=tuple(float(x) for x in os.environ.get('METAL','0.86,0.90,0.95').split(','))
m=bpy.data.materials.new('m'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value=col+(1,); b.inputs['Metallic'].default_value=1; b.inputs['Roughness'].default_value=0.12
def hexplate(name,w,h,cut,depth,z,bevel):
    bm=bmesh.new(); pts=[(-w/2+cut,h/2),(w/2-cut,h/2),(w/2,0),(w/2-cut,-h/2),(-w/2+cut,-h/2),(-w/2,0)]
    vs=[bm.verts.new((x,0,y)) for x,y in pts]; f=bm.faces.new(vs)
    r=bmesh.ops.extrude_face_region(bm,geom=[f]); 
    for v in [e for e in r['geom'] if isinstance(e,bmesh.types.BMVert)]: v.co.y-=depth
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o=bpy.data.objects.new(name,me); sc.collection.objects.link(o); o.data.materials.append(m)
    o.location=(0,0,0); mod=o.modifiers.new('b','BEVEL'); mod.width=bevel; mod.segments=5; mod.limit_method='ANGLE'
    for p in me.polygons: p.use_smooth=True
    return o
hexplate('rim',2.6,0.64,0.24,0.10,0,0.028)
inner=hexplate('face',2.28,0.40,0.20,0.06,0,0.02); inner.location.y=-0.09
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes['Background']; bg.inputs['Color'].default_value=(1,1,1,1); bg.inputs['Strength'].default_value=float(os.environ.get('WORLD','1.4'))
def area(loc,size,p):
    l=bpy.data.lights.new('a','AREA'); l.size=size[0]; l.size_y=size[1]; l.energy=p
    o=bpy.data.objects.new('a',l); sc.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
area((-2,-5,3),(5,3),500); area((3,-4,-1),(5,2),300); area((0,-3,6),(8,3),600)
cd=bpy.data.cameras.new('c'); cd.type='ORTHO'; cd.ortho_scale=2.75
cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam
cam.location=(0,-6,0.0); cam.rotation_euler=(math.radians(90),0,0)
sc.render.filepath=OUT; bpy.ops.render.render(write_still=True)
