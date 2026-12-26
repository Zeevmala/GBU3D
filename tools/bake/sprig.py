"""Finish the leaf-card atlas: bleed colour under transparent pixels so mip levels keep clean edges."""
import sys,numpy as np
from PIL import Image
a=np.asarray(Image.open(sys.argv[1]).convert('RGBA')).astype(float); k=a[...,3:]/255; pyr=[(a[...,:3]*k,k)]
f=lambda z,s:np.dstack([np.asarray(Image.fromarray(z[...,i].astype('f4')).resize((s,s),Image.BOX if s<z.shape[1] else Image.BILINEAR)) for i in range(z.shape[2])])
while pyr[-1][0].shape[0]>8: c,k=pyr[-1]; s=c.shape[0]//2; pyr.append((f(c,s),f(k,s)))
o=pyr[-1][0]/np.maximum(pyr[-1][1],1e-4)
for c,k in pyr[-2::-1]: u=f(o,c.shape[1]); g=np.clip(k*3,0,1); o=np.where(k>1e-3,c/np.maximum(k,1e-3),u)*g+u*(1-g)
Image.fromarray(np.dstack([np.clip(o,0,255),a[...,3]]).astype('u1'),'RGBA').resize((1024,1024),Image.LANCZOS).save(sys.argv[2],quality=86,method=6,exact=True)
