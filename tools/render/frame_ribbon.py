# The champagne frame as a real twisting flattened tube, built from the measured centreline and width of the owner's frame image.
# usage: python ribbon.py -- <view: S|T> <out.png> <samples>
import bpy, bmesh, math, sys, os, numpy as np, addon_utils
from mathutils import Vector
VIEW, OUT, SAMPLES = sys.argv[sys.argv.index('--') + 1:][:3]; SAMPLES = int(SAMPLES)
E = lambda k, d: float(os.environ.get(k, d))
D = os.environ.get('DIRN','/tmp/claude-0/s/019119789085/scratchpad/rib/')
P = np.load(D + 'centre.npy'); Wpx = np.load(D + 'width.npy'); NS = len(P)
PW, PH = int(E('PW',752)), int(E('PH',1200)); CM = 7.6 / PW
a_px = float(Wpx.max()) / 2; b_px = float(Wpx.min()) / 2
SCL = E('SCL', 1.0)
a, b = a_px * CM * SCL, b_px * CM * SCL
# twist angle from the measured width:  W^2/4 = a^2 cos^2 t + b^2 sin^2 t
c2 = np.clip((Wpx ** 2 / 4 - b_px ** 2) / (a_px ** 2 - b_px ** 2), 0, 1)
phiw = np.arccos(np.sqrt(c2))                           # 0 = widest, pi/2 = pinch
mins = [int(x) for x in os.environ.get('MINS','167,359,551,888,1080,1272').split(',')]                 # the six pinch points found in the image
theta = np.zeros(NS)
for k in range(6):
    s0, s1 = mins[k], mins[(k + 1) % 6]
    idx = [(s0 + i) % NS for i in range(((s1 - s0) % NS) + 1)]
    wmax = int(np.argmax(Wpx[idx]))
    for i, j in enumerate(idx):
        p = (math.pi / 2 - phiw[j]) if i <= wmax else (math.pi / 2 + phiw[j])
        theta[j] = (k + 0.5) * math.pi + p
from scipy.ndimage import gaussian_filter1d
cs = gaussian_filter1d(np.cos(2 * theta), E('TSM', 22), mode='wrap'); sn = gaussian_filter1d(np.sin(2 * theta), E('TSM', 22), mode='wrap')
theta = 0.5 * np.unwrap(np.arctan2(sn, cs))   # the flattened tube repeats every half turn, so smooth the doubled angle around the loop: no kinks and no seam
X = (P[:, 0] - PW / 2) * CM; Y = (PH / 2 - P[:, 1]) * CM
C = np.stack([X, Y], 1)
T = np.roll(C, -1, 0) - np.roll(C, 1, 0); T /= np.linalg.norm(T, axis=1, keepdims=True)
N = np.stack([-T[:, 1], T[:, 0]], 1)                    # in-plane normal
NP = 48; ph = np.linspace(0, 2 * math.pi, NP, endpoint=False)
ZC = a + 0.03
verts = []
for i in range(NS):
    ct, st = math.cos(theta[i]), math.sin(theta[i])
    for q in ph:
        u = a * math.cos(q); v = b * math.sin(q)
        lat = u * ct - v * st; vert = u * st + v * ct
        verts.append((C[i, 0] + lat * N[i, 0], C[i, 1] + lat * N[i, 1], ZC + vert))
faces = []
for i in range(NS):
    i2 = (i + 1) % NS
    for j in range(NP):
        j2 = (j + 1) % NP
        faces.append((i * NP + j, i2 * NP + j, i2 * NP + j2, i * NP + j2))

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('cycles', default_set=False, persistent=False)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles
cy.device = 'CPU'; cy.samples = SAMPLES; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.004
cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 16; cy.glossy_bounces = 12
sc.render.film_transparent = True; sc.render.resolution_x = PW; sc.render.resolution_y = PH; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
me = bpy.data.meshes.new('rib'); me.from_pydata(verts, [], faces); me.update()
ob = bpy.data.objects.new('rib', me); sc.collection.objects.link(ob)
for p_ in me.polygons: p_.use_smooth = True
m = bpy.data.materials.new('champ'); m.use_nodes = True; nt = m.node_tree
b_ = nt.nodes['Principled BSDF']
b_.inputs['Base Color'].default_value = (E('CR', 0.95), E('CG', 0.85), E('CB', 0.68), 1); b_.inputs['Metallic'].default_value = 1.0; b_.inputs['Roughness'].default_value = E('RGH', 0.16)
ob.data.materials.append(m)
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 7.6 * PH / PW
co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
if VIEW == 'S':
    co.location = (0, 0, 40)
else:   # the same frame seen at an angle: proof it is a real object
    d = 40; ax = math.radians(E('TX', 38)); az = math.radians(E('TZ', -22))
    co.location = (d * math.sin(ax) * math.sin(az), -d * math.sin(ax) * math.cos(az), d * math.cos(ax))
    co.rotation_euler = (ax, 0, az)
    cam.ortho_scale = 7.6 * PH / PW * 1.5
# lights: a dark studio with large reflection-only panels (the metal shows what is around it)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
wn = w.node_tree; bgn = wn.nodes['Background']; bgn.inputs['Color'].default_value = (0.92, 0.90, 0.86, 1); bgn.inputs['Strength'].default_value = E('WORLD', 0.8)
def card(name, loc, w_, h_, strength, color=(1, 1, 1)):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc); p = bpy.context.object; p.name = name; p.scale = (w_, h_, 1)
    p.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('Z', 'Y').to_euler()
    pm = bpy.data.materials.new(name); pm.use_nodes = True; n_ = pm.node_tree
    for n in list(n_.nodes): n_.nodes.remove(n)
    o_ = n_.nodes.new('ShaderNodeOutputMaterial'); em = n_.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1); em.inputs['Strength'].default_value = strength
    n_.links.new(em.outputs['Emission'], o_.inputs['Surface']); p.data.materials.append(pm)
    p.visible_camera = False; p.visible_diffuse = False; p.visible_shadow = False
K = E('K', 1.0)
card('main', (-15, 11, 20), 15, 17, 4.5 * K); card('top', (0, 21, 15), 22, 2.0, 8 * K)
card('right', (17, 1, 11), 1.8, 20, 6 * K, (0.95, 1, 1)); card('low', (-4, -19, 12), 16, 2.2, 3 * K, (1, 0.95, 0.88))
card('over', (0, 0, 24), 22, 30, 1.4 * K); card('hl', (-26, 0, 4), 3, 34, 6 * K); card('hr', (26, 0, 4), 3, 34, 4.5 * K)
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('done', OUT)
