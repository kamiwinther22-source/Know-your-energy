# One height map for the whole card (soft rolled-edge ribbon + gently domed face), ONE diffuse light from the lower right.
# Frame colours come from the original frame's own colour ramp; the face is bright white lit by the same light. No specular, no noise.
import sys; sys.path.insert(0,sys.argv[1]+'/pylib')
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
S,shape_src,orig,share,out=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]),sys.argv[5]
A=np.array(Image.open(shape_src).convert('RGBA')).astype(float); h,w=A.shape[:2]; alpha=A[...,3]/255
F0=ndi.binary_fill_holes(A[...,3]>128)
sd=ndi.distance_transform_edt(F0)-ndi.distance_transform_edt(~F0); sd=ndi.gaussian_filter(sd,13.0)
d=np.where(sd>0,sd,0); BW=share*w; U=np.clip(d/BW,0,1)
rise=0.034*w; e=0.34
t_=np.clip(np.minimum(U,1-U)/e,0,1); prof=t_*t_*(3-2*t_)
tt=np.clip((d-BW)/(0.30*w),0,1); dome=0.9*rise*(tt*tt*(3-2*tt))
band=(d>0)&(d<BW); face=d>=BW
Z=np.where(band,0.04*rise+(rise-0.04*rise)*prof,np.where(face,0.04*rise+dome,0)); Z=ndi.gaussian_filter(Z,2.5)
gy,gx=np.gradient(Z); n=np.stack([-gx,-gy,np.ones_like(Z)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True)
L=np.array([0.55,0.45,0.70]); L/=np.linalg.norm(L)        # light from the lower right (image y is down, so +y toward the viewer's bottom)
L=np.array([L[0],L[1],L[2]])
lam=np.clip(n@L,0,1); flat=L[2]
I=0.55+0.45*lam/flat                                       # 1.0 on a flat surface; brighter on slopes facing the light, softly darker on slopes facing away
o=np.array(Image.open(orig).convert('RGBA')).astype(float); oa=o[...,3]>200
op=o[oa][:,:3]; ol=op@[.2126,.7152,.0722]; op=op[np.argsort(ol)]
tcol=np.clip(0.50+1.15*(I-1.0),0,1)*0.92                    # position on the original colour ramp: shaded -> darker tan, lit -> light cream
col=op[np.clip((tcol*(len(op)-1)).astype(int),0,len(op)-1)]
res=np.zeros((h,w,4)); res[...,3]=A[...,3]
res[band,:3]=col[band]
fw=255-(255-250.0)*np.clip(1.6-I[face],0,3)[:,None]*0+0   # base bright pearl-white
shade=np.clip(1.0-I[face],-0.2,0.3)[:,None]                # face shading from the same light, small so it stays bright
res[face,:3]=np.clip(252-shade*40,236,255)*np.array([[1.0,0.995,0.985]])
Image.fromarray(np.clip(res,0,255).astype(np.uint8),'RGBA').save(out)
fl=res[face,:3]@[.2126,.7152,.0722]; b=res[band,:3]
print(out,'face lum min %.0f p50 %.0f max %.0f'%(fl.min(),np.median(fl),fl.max()),'| frame mean',b.mean(0).round(0),'min',b.min(0),'max',b.max(0))
