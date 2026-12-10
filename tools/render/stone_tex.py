# painted granite grain: cool grey ground, light and dark mineral grains at three sizes, tiny pores; returns colour map and height map
import numpy as np, sys
from PIL import Image
from scipy.ndimage import gaussian_filter
W,H,seed,out=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]
rng=np.random.default_rng(seed)
def grains(density,sigma,thresh_sigma=None):
    f=gaussian_filter(rng.standard_normal((H,W)),sigma); f=(f-f.mean())/f.std(); return f
base=np.zeros((H,W))
ground=gaussian_filter(rng.standard_normal((H,W)),W/6); ground=(ground-ground.mean())/ground.std()   # very slow tone drift
a=grains(1,1.1); b=grains(1,2.2); c=grains(1,4.5)
light=np.clip((a-1.35)*1.0,0,1.5)+np.clip((b-1.5)*0.9,0,1.5)+np.clip((c-1.7)*0.8,0,1.2)      # pale feldspar-like grains
dark =np.clip((-a-1.35)*1.0,0,1.5)+np.clip((-b-1.5)*0.9,0,1.5)+np.clip((-c-1.8)*0.8,0,1.2)    # dark mica-like grains
fine=gaussian_filter(rng.standard_normal((H,W)),0.8)*0.10
import os
BASE=float(os.environ.get('BASE',.6));LG=float(os.environ.get('LG',.20));DG=float(os.environ.get('DG',.28))
L=BASE+0.03*ground+LG*light-DG*dark+fine                 # luminance
L=np.clip(L,0,1)
# cool tint: grey with a blue-teal lean; light grains slightly bluer-white, dark grains slightly violet
r=L*0.955; g=L*0.99; bl=L*1.04
img=np.stack([r,g,bl],-1)
Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8)).save(out+'_col.png')
hm=np.clip(0.5+0.18*light-0.22*dark+fine*0.6,0,1)
Image.fromarray((hm*255).astype(np.uint8)).save(out+'_h.png')
a=np.array(Image.open(out+'_col.png')).astype(float);print('mean',a.mean((0,1)).round(0),'min',a.min().round(),'max',a.max().round())
