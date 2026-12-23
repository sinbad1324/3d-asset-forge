# Flat parts straight from their pictures, no 3D generation: single feathers (tip up, plain background) -> one 1024 texture with alpha (feathers.png) and the outline of each (feathers.json).
# Hunyuan3D python, run from its folder, 10 s, no GPU:  feather_atlas.py out_dir wing.jpg small.jpg tail.jpg      Look at feathers_check.png (pink = transparent).
import sys,json,os,numpy as np
sys.path.insert(0,os.environ.get('HUNYUAN_DIR',os.path.expanduser('~/Documents/hunyuan3d'))+'/hy3dshape')
from PIL import Image,ImageFilter
from scipy import ndimage as nd
from hy3dshape.rembg import BackgroundRemover
out,*pics=sys.argv[1:]; rem=BackgroundRemover(); H=1024; at=np.zeros((H,H,4),np.uint8); X=8; info={}
for p in pics:
    im=Image.open(p).convert('RGB'); a=np.asarray(rem(im).convert('RGBA'))[...,3].astype(float)/255; rgb=np.asarray(im).astype(float)
    bg=np.median(np.concatenate([rgb[:40].reshape(-1,3),rgb[-40:].reshape(-1,3)]),0); warm=(rgb[...,0]-rgb[...,2])-(bg[0]-bg[2]); d=np.maximum(np.abs(rgb-bg).max(2),4*warm); a=np.minimum(a,np.clip((d-10)/35,0,1))       # slits between the barbs are background again
    lab,n=nd.label(a>.3); big=lab==1+np.argmax(nd.sum(a>.3,lab,range(1,n+1))); a*=nd.binary_dilation(big,iterations=6)
    ys,xs=np.where(a>.4); y0,y1,x0,x1=ys.min(),ys.max(),xs.min(),xs.max()
    i=nd.distance_transform_edt(a<.95,return_distances=False,return_indices=True); rgb=rgb[tuple(i)]                    # colour of the feather runs on under the transparent edge: no pale line
    c=np.dstack([rgb,a*255])[y0:y1+1,x0:x1+1].astype(np.uint8); s=(H-16)/c.shape[0]; w=round(c.shape[1]*s); c=np.asarray(Image.fromarray(c).resize((w,H-16),Image.LANCZOS)); assert X+w+8<=H,'atlas full'
    at[8:H-8,X:X+w]=c; al=c[...,3]>100; rows=[]
    for k in range(0,41):
        r=al[max(0,(H-17)-int(k/40*(H-17))-6):(H-17)-int(k/40*(H-17))+7]; z=np.where(r.any(0))[0]; rows.append([int(z.min()),int(z.max())] if len(z) else [w//2,w//2])
    info[os.path.splitext(os.path.basename(p))[0]]=dict(x=X,w=w,h=H-16,rows=rows); X+=w+12
Image.fromarray(at).save(out+'/feathers.png'); json.dump(dict(size=H,f=info),open(out+'/feathers.json','w')); b=Image.new('RGBA',(H,H),(255,0,255,255)); b.alpha_composite(Image.fromarray(at)); b.convert('RGB').save(out+'/feathers_check.png'); print({k:(v['x'],v['w']) for k,v in info.items()})
