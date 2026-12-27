"""Head detail for bake.py (exec'd in its namespace): smooth subdivision, and per-character head maps with sculpted relief.
Everything is authored in rest-pose metres on the finished surface, so nothing stretches with the source UVs."""
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, zoom
HEAD=7; BOX=(.632,.142,1.0,.832); HW,HH=(1024,1920) if os.environ.get('DRAFT') else (2048,3840)                          # head island in the source UVs (v up), and the size it is baked at

def smooth(sz,fv,fu,X,uv):
    """One Catmull-Clark step on polygons with separate UV indices. X may carry extra columns (weights)."""
    n=len(fv); fo=np.repeat(np.arange(len(sz)),sz); st=np.concatenate([[0],np.cumsum(sz)[:-1]]).astype(int); k=np.arange(n)-st[fo]; nx=st[fo]+(k+1)%sz[fo]; pv=st[fo]+(k-1)%sz[fo]
    fm=lambda idx,A:np.stack([np.bincount(fo,A[idx,c],len(sz)) for c in range(A.shape[1])],1)/sz[:,None]
    def edges(ix): e=np.sort(np.stack([ix,ix[nx]],1),1); u,i,c=np.unique(e,axis=0,return_inverse=True,return_counts=True); return u,i.ravel(),c
    FP=fm(fv,X); E,ei,ec=edges(fv); mid=X[E].mean(1); fs=np.stack([np.bincount(ei,FP[fo,c],len(E)) for c in range(X.shape[1])],1); inn=ec==2
    EP=np.where(inn[:,None],(mid*2+fs)/4,mid); NV_=len(X); b=~inn; bv=E[b].ravel(); on=E[b][:,::-1].ravel(); bc=np.bincount(bv,minlength=NV_)
    S=lambda i,A:np.stack([np.bincount(i,A[:,c],NV_) for c in range(A.shape[1])],1); val=np.maximum(np.bincount(fv,minlength=NV_),1)[:,None]
    R=S(E.ravel(),np.repeat(mid,2,0))/np.maximum(np.bincount(E.ravel(),minlength=NV_),1)[:,None]; VP=(S(fv,FP[fo])/val+2*R+(val-3)*X)/val
    VP=np.where((bc==2)[:,None],(6*X+S(bv,X[on]))/8,VP); VP=np.where(((bc>0)&(bc!=2)|(np.bincount(fv,minlength=NV_)==0))[:,None],X,VP)
    U,ui,_=edges(fu); a,c=NV_,len(uv)
    Q=np.stack([fv,a+ei,a+len(E)+fo,a+ei[pv]],1); QU=np.stack([fu,c+ui,c+len(U)+fo,c+ui[pv]],1)
    return np.full(len(Q),4),Q.ravel(),QU.ravel(),np.concatenate([VP,EP,FP]),np.concatenate([uv,uv[U].mean(1),fm(fu,uv)])
def finer(q,sz,keep=None):
    if keep is not None: m=np.repeat(keep,sz); q['fv'],q['fu'],sz=q['fv'][m],q['fu'][m],sz[keep]
    sz,q['fv'],q['fu'],Y,q['uv']=smooth(sz,q['fv'],q['fu'],np.c_[q['X'],q['W']],q['uv']); q['X'],q['W']=Y[:,:3],np.clip(Y[:,3:],0,None); q['T']=tris(sz,None); return sz

# ---- noise on points
def h3(i,s): i=i.astype(np.uint32); h=(i[...,0]*np.uint32(73856093))^(i[...,1]*np.uint32(19349663))^(i[...,2]*np.uint32(83492791))^np.uint32(s*2654435761&0xffffffff); h=(h^(h>>np.uint32(13)))*np.uint32(1274126177); h^=h>>np.uint32(16); h=h*np.uint32(2246822519); return ((h^(h>>np.uint32(15)))&np.uint32(0xffffff)).astype('f4')/0xffffff
def n3(p,s=1):
    i=np.floor(p); f=(p-i).astype('f4'); f=f*f*f*(f*(f*6-15)+10); i=i.astype(np.int64); o=0
    for a in(0,1):
        for b in(0,1):
            for c in(0,1): o=o+h3(i+[a,b,c],s)*(f[:,0] if a else 1-f[:,0])*(f[:,1] if b else 1-f[:,1])*(f[:,2] if c else 1-f[:,2])
    return o
def fb3(p,o=4,s=1): return sum(n3(p*2**k,s+k)*.5**k for k in range(o))/sum(.5**k for k in range(o))
def worley(p,s=1):
    i=np.floor(p).astype(np.int64); d1=np.full(len(p),9.,'f4'); d2=d1.copy(); c1=np.zeros(len(p),'f4')
    for a in(-1,0,1):
        for b in(-1,0,1):
            for c in(-1,0,1):
                j=i+[a,b,c]; q=np.stack([h3(j,s+k) for k in range(3)],1); r=((j+.1+q*.8-p)**2).sum(1).astype('f4'); n=r<d1; d2=np.where(n,d1,np.minimum(d2,r)); c1=np.where(n,q[:,0],c1); d1=np.where(n,r,d1)
    return np.sqrt(d1),np.sqrt(d2),c1

def raster(uv,fu,F,X,w,h):
    """Position map: every texel of the head island gets its rest-pose point."""
    M=np.zeros((h,w,3),'f4'); ok=np.zeros((h,w),bool); P=np.stack([(uv[:,0]-BOX[0])/(BOX[2]-BOX[0])*w-.5,(BOX[3]-uv[:,1])/(BOX[3]-BOX[1])*h-.5],1)
    for t,f in zip(fu,F):
        a,b,c=P[t]; x0,y0=np.maximum(np.floor(np.minimum(np.minimum(a,b),c)).astype(int)-1,0); x1,y1=np.ceil(np.maximum(np.maximum(a,b),c)).astype(int)+2; x1,y1=min(x1,w),min(y1,h); d=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if abs(d)<1e-9 or x1<=x0 or y1<=y0: continue
        yy,xx=np.mgrid[y0:y1,x0:x1]; u=((xx-a[0])*(c[1]-a[1])-(c[0]-a[0])*(yy-a[1]))/d; v=((b[0]-a[0])*(yy-a[1])-(xx-a[0])*(b[1]-a[1]))/d; e=.8/np.sqrt(abs(d)); m=(u>=-e)&(v>=-e)&(u+v<=1+e); inside=(u>=0)&(v>=0)&(u+v<=1); m&=inside|~ok[y0:y1,x0:x1]
        q=X[f[0]]+u[...,None]*(X[f[1]]-X[f[0]])+v[...,None]*(X[f[2]]-X[f[0]]); M[y0:y1,x0:x1][m]=q[m]; ok[y0:y1,x0:x1]|=m
    return M,ok

# ---- wrinkles: strokes in the frontal plane (mm from the face centre line, mm above the eye line), width mm, depth mm
def strokes(a,seed):
    r=np.random.default_rng(seed); L=[]; j=lambda s:r.normal(0,s); add=lambda pts,w,d,mirror=True:[L.append(([(sx*x+j(.35),y+j(.35)) for x,y in pts],w*r.uniform(.55,1.05),d*r.uniform(.4,1.0))) for sx in((-1,1) if mirror else (1,))]
    for i,y in enumerate((26,30,34.5,38,43.5,49)):                                 # brow lines: broken, wavy, dipping over the nose
        for _ in range(2): x0,x1=(r.uniform(-52,-30),r.uniform(-4,30)) if _ else (r.uniform(-24,6),r.uniform(30,52)); xs=np.linspace(x0,x1,9); add([(x,y+j(.5)+2.4*np.cos(x/13.+j(.12))-x*x*.0022) for x in xs],1.15,.42*a*(1-.1*i),False)
    add([(3.5,10),(4.6,15),(5.6,20),(5.2,26)],1.2,.55*a); add([(9,9),(9.5,14),(11,18)],1.,.22*a)                                             # between the brows
    for k,(ang,ln) in enumerate(((38,15),(24,20),(10,23),(-5,24),(-19,24),(-33,22),(-46,17))):       # crow's feet: a fan that forks
        t=np.radians(ang+j(3)); x0,y0=48+1.5*np.cos(t),-1+5*np.sin(t); c=[(x0+ln*q*np.cos(t-.28*q),y0+ln*q*np.sin(t-.28*q)) for q in np.linspace(0,1,6)]; add(c,.85,.36*a)
        t2=t+r.uniform(-.22,.22); x,y=c[2]; add([(x+ln*.6*q*np.cos(t2),y+ln*.6*q*np.sin(t2)) for q in np.linspace(0,1,4)],.6,.17*a)
    for k,(dy,d) in enumerate(((-9,.34),(-12,.30),(-15.5,.30),(-19.5,.24))): add([(14+k,dy+3),(21,dy-1.2-k*.4),(30,dy-2.4-k*.6),(39,dy-1-k*.5),(47+k*2,dy+2.5-k)],.9+.12*k,d*a)       # bags
    for k in range(9): x=r.uniform(16,46); y=-11-r.uniform(0,9); t=r.uniform(-.5,.5); add([(x,y),(x+5*np.cos(t),y+5*np.sin(t)),(x+10*np.cos(t-.2),y+10*np.sin(t-.2))],.5,.12*a)
    add([(17,-40),(21.5,-45),(26,-52),(29.5,-60),(31.5,-68),(32,-75)],1.7,.75*a); add([(25,-44),(30,-52),(34.5,-61),(37,-71)],1.1,.24*a)                    # smile fold and its echo
    add([(28,-68),(30,-74),(31,-82),(29,-90)],1.2,.40*a); add([(43,-30),(47,-42),(48,-55),(46,-70)],1.7,.36*a); add([(50,-34),(55,-48),(55,-62)],1.2,.22*a)                   # corners of the mouth, cheeks
    for x in np.linspace(3,21,8): add([(x+j(.6),-54.5),(x*1.03,-58),(x*1.05+j(.4),-61)],.55*r.uniform(.6,1.3),.09*a*r.uniform(.1,1.6)); add([(x*.9,-72),(x*.93+j(.4),-76)],.5,.06*a)                            # lip lines
    add([(0,-81.5),(9,-82.5),(17,-86)],1.6,.32*a)                                                                              # under the lip
    for y in (-128,-140,-153): add([(x,y+j(.8)-abs(x)*.10) for x in np.linspace(-50,50,12)],1.3,.42*a,False)                                                # neck
    for k in range(10): x=r.uniform(38,60); y=r.uniform(-75,-25); add([(x,y),(x+j(2),y-7),(x+j(3),y-14)],.7,.15*a)
    return L

def hairmask(p,d):
    """Where the scalp carries hair, 0 to 1: brow hairline, temples, a sideburn, round the ear and down to the nape."""
    x,y,z=np.abs(p[:,0]),p[:,1]+(fb3(p*150,2,61)-.5)*.012,p[:,2]+(fb3(p*150,2,63)-.5)*.012
    front=d.get('line',1.783)+.010*SS(.020,.045,x)-.16*np.maximum(0,x-.050); side=np.interp(y,[1.60,1.655,1.675,1.690,1.715,1.735,1.755,1.775,1.80],[-.062,-.034,-.018,.013,.016,.024,.040,.052,.06])
    m=np.maximum(SS(front-.009,front+.009,y)*(z>.0),SS(side+.009,side-.009,z)*SS(.030,.052,x+np.maximum(0,-z)*3))*SS(1.598,1.622,y); ear=SS(.0755,.0735,x) if d.get('ears',1) else 1; return m*np.maximum(ear,SS(1.752,1.758,y))
def lash_roots(q,eyes,X):
    """Root and tip of every lash card edge, so lashes can be drawn as hairs. [x,y,z, x,y,z, upper]"""
    e=np.where((X[:,0]<0)[:,None],eyes[0][:3],eyes[1][:3]); r=np.linalg.norm(X-e,axis=1); F=q['fv'][q['T']]; lab=islands(q['fv'],q['T'],len(X)); out=[]
    for l in np.unique(lab[F.ravel()]):
        v=np.unique(F[lab[F[:,0]]==l]); lo=v[r[v]<=np.median(r[v])]; hi=v[r[v]>np.median(r[v])]
        if len(lo) and len(hi):
            t=cKDTree(X[hi]).query(X[lo])[1]; m=X[np.unique(F)]; m=m[(m[:,0]>0)==(X[v[0],0]>0)]; up=float(X[lo,1].mean()>m[:,1].mean()); out+=[[*a,*b,up] for a,b in zip(X[lo].round(5).tolist(),X[hi[t]].round(5).tolist())]
    print('   lash roots',len(out),'islands',len(np.unique(lab[F.ravel()]))); return out

def bake_head(name,S,X,F,fu,uv,eyeL):
    """Colour + cavity, and tangent-space slope maps."""
    d=S['head']; w,h=HW,HH; M,ok=raster(uv,fu,F,X,w,h); p=M[ok]; f=np.zeros((h,w),'f4'); ex,ey=eyeL[0],eyeL[1]; mm=np.stack([p[:,0]*1e3*(31.5e-3/ex),(p[:,1]-ey)*1e3],1); front=SS(-.005,.035,p[:,2])
    def src(im,sat=None): W0,H0=im.size; return np.asarray(im.convert('RGB').crop((int(BOX[0]*W0),int((1-BOX[3])*H0),int(BOX[2]*W0),int((1-BOX[1])*H0))).resize((w,h),Image.BICUBIC)).astype('f4')
    put=lambda v:(lambda g:(g.__setitem__(ok,v),g)[1])(np.zeros((h,w),'f4')); up=w/((BOX[2]-BOX[0])*2048)
    def nblur(g,s): k=ok.astype('f4'); return gaussian_filter(g*k,s)/np.maximum(gaussian_filter(k,s),1e-3)
    x,y=mm.T; ax=np.abs(x); scalp=np.clip(SS(52,60,y+0*x)+SS(-.012,-.035,p[:,2]),0,1); lips=SS(1,.70,(ax/24.5)**2+((y+66.6+.9*np.cos(x/4.2)*(y>-66))/7.0)**2); nose=SS(1.,.55,(ax/15)**2+((y+32)/17)**2); ears=SS(.070,.076,np.abs(p[:,0]))
    # relief, metres: what the photographs show, then strokes, then pores and fine criss-cross
    G=src(tex(d['relief'])).mean(-1); hp=nblur(G,1.1*up)-nblur(G,6*up); hp=hp[ok]; hp/=max(np.std(hp[(scalp<.1)&(front>.8)]),1e-3); H=np.clip(hp,-3.5,2.)*(1-scalp)*(1-.7*lips)*d.get('photo',.00006)
    idx=np.flatnonzero((front>.02)|(y<-90)); sub=p[idx]; FT=cKDTree(mm[idx[::7]]*1e-3); fz=sub[::7,2]; jp=sub+(np.stack([fb3(sub*k,2,q) for k,q in((62,5),(62,9),(62,13))],1)-.5)*.0052+(np.stack([n3(sub*300,q) for q in(6,7,8)],1)-.5)*.0007; wr=np.zeros(len(sub),'f4')
    groove=lambda D,W_,A:-A*.62*np.exp(-(D/W_)**2*1.2)-A*.60*np.exp(-(D/(W_*.30))**2)+A*.42*np.exp(-((D-2.1*W_)/(1.15*W_))**2)
    for k,(pts,wd,dp) in enumerate(strokes(d['age'],d['seed'])):
        c=np.array(pts)*1e-3; t=np.linspace(0,len(c)-1,160); i=np.minimum(t.astype(int),len(c)-2); u=(t-i)[:,None]; q=lambda n:c[np.clip(i+n,0,len(c)-1)]; s=.5*(2*q(0)+(q(1)-q(-1))*u+(2*q(-1)-5*q(0)+4*q(1)-q(2))*u*u+(3*q(0)-q(-1)-3*q(1)+q(2))*u**3)
        dd,ii=FT.query(s,k=6); z=np.where(dd<.006,fz[np.minimum(ii,len(fz)-1)],-9).max(1); g=z>-1
        if not g.any(): continue
        T=np.linspace(0,1,160); tp=np.sin(np.pi*np.clip(T,.02,.98))**.6*(.55+.9*n3(np.c_[T*7,T*0+k,T*0],3)); s3=np.c_[s[:,0]*ex/.0315,s[:,1]+ey,z][g]; tp=tp[g]; W_=wd*1e-3; rch=W_*4.6
        m=np.flatnonzero(((jp>s3.min(0)-rch)&(jp<s3.max(0)+rch)).all(1)); D,ii=cKDTree(s3).query(jp[m],distance_upper_bound=rch,workers=-1); o=np.isfinite(D); m,D,ii=m[o],D[o],ii[o]; wr[m]+=groove(D,W_,dp*1e-3*tp[ii])*SS(rch,rch*.7,D)
    H[idx]+=wr*(1-scalp[idx])
    age=d['age']; sz=1.15-.35*nose; f1,f2,c1=worley(p*(1e3/np.maximum(.95,0))*np.array([1,1,1]),31); g1,g2,_=worley((p+(n3(p*400,8)[:,None]-.5)*.0006)*1e3/.62,57); pd=np.clip(.35+.9*fb3(p*70,2,41),.2,1.1)*(1+.9*nose)*(1-.75*lips)*(1-.6*scalp)
    pores=np.exp(-(f1/.27)**2)*(.35+.65*c1); H-=pores*pd*.000105*d.get('pore',1); H-=np.exp(-((g2-g1)/.16)**2)*.000030*(.6+.6*age)*(1-.6*lips)
    H+=(fb3(p*330,3,71)-.5)*.00008+(fb3(p*90,2,75)-.5)*.00016*(.5+.5*age)
    H-=lips*(np.exp(-(np.abs(np.sin((x+3.2*n3(p*340,4)+1.5*n3(p*900,5))*1.7))/.30)**2))*.00007*(.3+1.2*n3(p*600,6))
    Hm=put(H); k=~ok; Hm[k]=nblur(Hm,3)[k]
    # slopes in metric texel units
    E=np.where(ok[...,None],M,0); fill=np.dstack([nblur(M[...,c],2.5) for c in range(3)]); E=np.where(ok[...,None],M,fill); du=np.linalg.norm(np.gradient(E,axis=1),axis=2); dv=np.linalg.norm(np.gradient(E,axis=0),axis=2); du,dv=(np.maximum(gaussian_filter(q,2),2e-5) for q in(du,dv))
    sx,sy=-np.gradient(Hm,axis=1)/du,-np.gradient(Hm,axis=0)/dv; inv=1/np.sqrt(1+sx*sx+sy*sy); nx,ny=sx*inv,sy*inv
    # colour
    a=src(S['skin'])/255.; a=np.where(ok[...,None],a,0); c=a[ok]**2.2; base=np.median(c[(scalp<.1)&(front>.8)],0); L=c.mean(1,keepdims=True)
    cheeks=np.exp(-((ax-38)/15)**2-((y+30)/16)**2); red=np.clip(0.55*nose+.55*cheeks+.45*ears+.12*np.exp(-(x/16)**2-((y+88)/10)**2),0,1)*(.55+.9*fb3(p*120,3,91)); red+=.35*(fb3(p*210,3,95)-.5); c=c*(1+red[:,None]*np.array(d.get('flush',(.16,-.13,-.16))))
    c=c*(1+(fb3(p*38,3,101)[:,None]-.5)*np.array([.16,.18,.19])); dirt=(fb3(p*900,2,105)[:,None]-.5); c=c*(1+dirt*np.array([.10,.14,.16]))
    t1,_,tc=worley(p*1e3/7.,121); spot=np.exp(-(t1/(.10+.16*tc))**2)*(tc>.62)*SS(.40,.62,fb3(p*45,2,125)); t1,_,tc=worley(p*1e3/2.6,131); spot=np.clip(spot+.7*np.exp(-(t1/(.12+.10*tc))**2)*(tc>.72)*SS(.42,.6,fb3(p*60,2,135)),0,1)*(1-lips)*d.get('spots',.6); c=c*(1-spot[:,None]*np.array([.30,.46,.55]))
    Hs=nblur(Hm,1.2); cav=np.clip((Hs-nblur(Hm,9))/.00022,-1.4,.6)[ok]; fine=np.clip((Hm-nblur(Hm,3))/.00007,-1.5,.8)[ok]; dk=np.clip(-cav,0,1.4); c=c*(1-dk[:,None]*np.array([.045,.095,.11]))*(1+fine[:,None]*np.array([.035,.05,.055])); lipc=np.array(d.get('lip',(1.02,.80,.80))); c=c*(1-lips[:,None]*(1-lipc))
    under=np.clip((y>30)*SS(52,60,y)+SS(-.012,-.035,p[:,2]),0,1)[:,None]; c=c*(1-under)+base*under; g=hairmask(p,d)[:,None]*d.get('under',.6); c=c*(1-g)+c.mean(1,keepdims=True)*np.array(d['root'])*g
    cv=np.clip(1-.36*dk-.14*np.clip(-fine,0,1.5),.3,1)
    C=np.zeros((h,w,3),'f4'); C[ok]=np.clip(c,0,1)**(1/2.2)
    for s in(2,6,20,70):
        m=C.sum(-1)==0; b=np.dstack([gaussian_filter(C[...,q],s) for q in range(3)]); kk=gaussian_filter((~m).astype('f4'),s); g=m&(kk>.02); C[g]=(b/np.maximum(kk,1e-3)[...,None])[g]
    C[C.sum(-1)==0]=C[ok].mean(0); K=np.ones((h,w),'f4'); K[ok]=cv
    im=lambda z:Image.fromarray(np.clip(z,0,255).astype('u1')); im(C*255+.5).save(OUT+name+'_head_c.webp',quality=90,method=6)
    im(np.concatenate([128+127*np.clip(nx*1.25,-1,1),128+127*np.clip(ny*1.25,-1,1),K*255],1)).resize((w*3,h)).save(OUT+name+'_head_n.webp',quality=88,method=6)
    print('   head maps',name,ok.mean().round(3),'slope p99',np.percentile(np.hypot(sx,sy)[ok],[50,90,99]).round(3))
