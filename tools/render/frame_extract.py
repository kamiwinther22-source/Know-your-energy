import sys,numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.ndimage import gaussian_filter1d as g1
from skimage.morphology import skeletonize
src,out=sys.argv[1],sys.argv[2]
a=np.array(Image.open(src).convert('RGBA'))[...,3]>20
d=ndi.distance_transform_edt(a); sk=skeletonize(a)
ys,xs=np.where(sk); cy,cx=ys.mean(),xs.mean()
ang=np.arctan2(cy-ys,xs-cx); NS=1440
b=((ang+np.pi)/(2*np.pi)*NS).astype(int)%NS
P=np.full((NS,2),np.nan);W=np.full(NS,np.nan)
for i in range(NS):
    m=b==i
    if m.any(): P[i]=(xs[m].mean(),ys[m].mean()); W[i]=2*d[ys[m],xs[m]].mean()
for arr in (P[:,0],P[:,1],W):
    ok=~np.isnan(arr); idx=np.arange(NS)
    arr[~ok]=np.interp(idx[~ok],idx[ok],arr[ok],period=NS)
P[:,0]=g1(P[:,0],3,mode='wrap');P[:,1]=g1(P[:,1],3,mode='wrap');W=g1(W,6,mode='wrap')
np.save(out+'centre.npy',P);np.save(out+'width.npy',W)
# six pinch minima
from scipy.signal import argrelextrema
mi=argrelextrema(np.r_[W,W[:50]],np.less,order=60)[0]%NS; mi=sorted(set(int(m) for m in mi if W[m]<W.min()+0.35*(W.max()-W.min())))
print(src.split('/')[-1],'W',W.min().round(1),W.max().round(1),'minima',mi)
