import sys; sys.path.insert(0,sys.argv[1]+'/pylib')
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
S,render,orig,band_share,out=sys.argv[1],sys.argv[2],sys.argv[3],float(sys.argv[4]),sys.argv[5]
r=np.array(Image.open(render).convert('RGBA')).astype(float)
o=np.array(Image.open(orig).convert('RGBA')).astype(float)
Lf=lambda a:a[...,:3]@[.2126,.7152,.0722]
oa=o[...,3]>200; op=o[oa][:,:3]; ol=Lf(o)[oa]; order=np.argsort(ol); op=op[order]; ol=ol[order]   # original frame colours, dark -> light
F0=ndi.binary_fill_holes(r[...,3]>128); sd=ndi.distance_transform_edt(F0)-ndi.distance_transform_edt(~F0); d=np.where(sd>0,sd,0)
BW=band_share*r.shape[1]; band=(r[...,3]>10)&(d<BW+1)&(d>0)   # frame ring only, not the face
rl=Lf(r)[band]; rk=np.argsort(np.argsort(rl))/max(1,len(rl)-1)   # percentile of each frame pixel
idx=np.clip((rk*(len(op)-1)).astype(int),0,len(op)-1)
res=r.copy(); res[band,:3]=op[idx]
Image.fromarray(res.astype(np.uint8),'RGBA').save(out)
px=res[band][:,:3]; print(out,'frame mean',px.mean(0).round(0),'orig mean',op.mean(0).round(0))
