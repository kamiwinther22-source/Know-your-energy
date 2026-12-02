# Frame = original frame's own colours laid out by position across the band (dark tan outside -> light cream inside, soft patches).
# Face = the rendered pearl. usage: compose.py <S> <render.png> <orig_frame.webp> <band_share> <out.png>
import sys; sys.path.insert(0,sys.argv[1]+'/pylib')
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
S,render,orig,share,out=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]),sys.argv[5]
r=np.array(Image.open(render).convert('RGBA')).astype(float); h,w=r.shape[:2]
o=np.array(Image.open(orig).convert('RGBA')).astype(float); oa=o[...,3]>200
op=o[oa][:,:3]; ol=op@[.2126,.7152,.0722]; op=op[np.argsort(ol)]
F0=ndi.binary_fill_holes(r[...,3]>128)
sd=ndi.distance_transform_edt(F0)-ndi.distance_transform_edt(~F0); sd=ndi.gaussian_filter(sd,13.0)   # same smoothed outline as the render
d=np.where(sd>0,sd,0); BW=share*w; U=np.clip(d/BW,0,1)
rng=np.random.default_rng(11)
def field(sig,amp): 
    f=ndi.gaussian_filter(rng.standard_normal((h,w)),sig); return amp*f/f.std()
t=0.12+0.62*(U**0.8)                       # darker tan at the outer edge, lighter cream toward the face
t=t+field(w*0.06,0.05)+field(w*0.02,0.012)   # broad soft patches
t=np.clip(t,0,1)*0.92
idx=np.clip((t*(len(op)-1)).astype(int),0,len(op)-1)
col=op[idx]
band=(d>0)&(d<BW)
res=r.copy()
res[band,:3]=col[band]
# soft seam between frame and face: the face darkens a little right at the frame, so the pearl reads as sitting inside it
dd=np.clip((d-BW)/ (0.035*w),0,1); face=d>=BW
res[face,:3]=255-(255-res[face,:3])*0.22     # lift the shaded side toward white, gradient kept
res[face,:3]=res[face,:3]*(0.975+0.025*dd[face][:,None])
Image.fromarray(np.clip(res,0,255).astype(np.uint8),'RGBA').save(out)
px=res[band][:,:3]; print(out,'frame mean',px.mean(0).round(0),'p5 outer',res[(d>0)&(d<BW*0.15)][:,:3].mean(0).round(0),'inner',res[(d>BW*0.8)&(d<BW)][:,:3].mean(0).round(0))
