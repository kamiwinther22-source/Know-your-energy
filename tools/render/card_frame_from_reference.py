import sys,numpy as np
from PIL import Image
from scipy import ndimage as ndi
S='/tmp/claude-0/-home-user-Know-your-energy/f484076f-3dcf-57d9-b8e0-9a34dcaa8eab/scratchpad/'
SRC='/root/.claude/uploads/f484076f-3dcf-57d9-b8e0-9a34dcaa8eab/d56d83be-image.jpg'
im=Image.open(SRC).convert('RGB'); s=im.size[0]/1016.0
def masks(a):
    L=a@[.2126,.7152,.0722]; C=a.max(2)-a.min(2)
    card=ndi.binary_fill_holes(ndi.binary_opening(L>118,iterations=2))
    lab,n=ndi.label(card); card=lab==(np.argmax(ndi.sum(card,lab,range(1,n+1)))+1)
    neu=ndi.binary_closing((C<9)&(L>236),iterations=4)
    lab,n=ndi.label(neu); neu=lab==(np.argmax(ndi.sum(neu,lab,range(1,n+1)))+1)
    face=ndi.binary_fill_holes(neu); face=ndi.binary_closing(face,iterations=10); face=ndi.binary_fill_holes(face); face=ndi.binary_opening(face,iterations=6)
    face=ndi.gaussian_filter(face.astype(float),4.0)>0.5
    ys,xs=np.nonzero(face); y0,y1=np.percentile(ys,[0.5,99.5]); x0,x1=np.percentile(xs,[0.5,99.5])
    r=0.16*(x1-x0); yy,xx=np.mgrid[0:face.shape[0],0:face.shape[1]]
    cx=np.clip(xx,x0+r,x1-r); cy=np.clip(yy,y0+r,y1-r)
    rr=((xx-cx)**2+(yy-cy)**2)<=r*r                      # clean rounded rectangle, like the reference face
    inside=(xx>=x0)&(xx<=x1)&(yy>=y0)&(yy<=y1)&rr
    return card,inside&card
def tight(img,card):
    ys,xs=np.nonzero(card); return img[ys.min():ys.max()+1, xs.min():xs.max()+1], ys.min(),xs.min()
def build(name,crop_disp,rotate=None,out_w=None,out_h=None):
    box=tuple(int(v*s) for v in crop_disp); crop=im.crop(box)
    if rotate is not None:
        crop=crop.rotate(rotate,resample=Image.BICUBIC,expand=True,fillcolor=(3,41,42))
    a=np.array(crop).astype(float); card,face=masks(a)
    a_t,y0,x0=tight(a,card); card_t=card[y0:y0+a_t.shape[0],x0:x0+a_t.shape[1]]; face_t=face[y0:y0+a_t.shape[0],x0:x0+a_t.shape[1]]
    band=card_t&~face_t
    # extend band colours outward and into the face (nearest band pixel) so resizing has no halos
    idx=ndi.distance_transform_edt(~band,return_distances=False,return_indices=True)
    fill=a_t[idx[0],idx[1]]
    alpha=ndi.gaussian_filter(card_t.astype(float),1.2)
    H,W=card_t.shape; oh=out_h or H*3; ow=out_w or W*3
    rgb=Image.fromarray(fill.astype(np.uint8)).resize((ow,oh),Image.BICUBIC)
    al=Image.fromarray((np.clip(alpha,0,1)*255).astype(np.uint8)).resize((ow,oh),Image.BICUBIC)
    fc=Image.fromarray((ndi.gaussian_filter(face_t.astype(float),1.2)*255).astype(np.uint8)).resize((ow,oh),Image.BICUBIC)
    # smooth the colour field a touch (JPEG blocks) then paint the face bright white
    rgb=np.array(rgb).astype(float); rgb=np.stack([ndi.gaussian_filter(rgb[...,k],1.6) for k in range(3)],-1)
    fcm=np.array(fc).astype(float)/255; fcm=ndi.gaussian_filter(fcm,1.0)
    white=np.array([252,252,251.0])
    out=rgb*(1-fcm[...,None])+white*fcm[...,None]
    res=np.dstack([out,np.array(al).astype(float)]).clip(0,255).astype(np.uint8)
    Image.fromarray(res,'RGBA').save(S+'ex/%s.png'%name); print(name,'src card',W,H,'-> out',ow,oh,'aspect',round(W/H,3),'band share',round(band.sum()/card_t.sum(),3))
    return W/H
if __name__=='__main__':
    build('reading',(95,1395,405,1985),None,428,816)
    # taller card (fan): scale the same frame to 752 wide, keep top and bottom 600 rows, crossfade the straight middle
    build('fan_full',(95,1395,405,1985),None,752,1433)
    from PIL import Image as I
    f=np.array(I.open(S+'ex/fan_full.png')).astype(float); top=f[:600]; bot=f[-600:]
    out=np.concatenate([top,bot],0)
    # crossfade 80 rows around the seam so the straight sides join smoothly
    k=80; seam=600; wgt=np.linspace(0,1,k)[:,None,None]
    a=f[600-k//2:600+k//2]; b=f[-600-k//2:-600+k//2] if False else f[-600-k//2-0:-600+k//2] if False else None
    I.fromarray(out.astype(np.uint8),'RGBA').save(S+'ex/fan.png'); print('fan',out.shape)
