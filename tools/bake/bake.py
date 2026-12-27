"""Bake the three figures of Vesper Hollow from the CC0 MakeHuman data (npm: ara3d-data 1.4.0) to rigged GLB files.
   python3 bake.py <data assets dir> <out dir> [name]"""
import sys,os,json,struct,io,gzip,numpy as np
from PIL import Image,ImageFilter
A,OUT=sys.argv[1].rstrip('/')+'/',sys.argv[2].rstrip('/')+'/'
def pack(f):
    b=open(A+f,'rb').read()
    if b[:2]==b'\x1f\x8b': b=gzip.decompress(b)
    n=struct.unpack('<I',b[4:8])[0]; h=json.loads(b[8:8+n]); o=8+n; T=dict(Float32Array='<f4',Uint32Array='<u4',Uint16Array='<u2',Int16Array='<i2',Uint8Array='u1')
    return h['meta'],{a['name']:np.frombuffer(b,T[a['type']],a['length'],o+a['offset']) for a in h['arrays']}
BM,BA=pack('base.pack'); TM,TA=pack('targets.pack'); BASE=BA['positions'].reshape(-1,3).astype(float); NV=len(BASE)
def target(n):
    o,c,q=TM['targets'][n]; s=slice(o,o+c); d=lambda a:np.cumsum(TA[a+'lo'][s].astype(np.uint16)|(TA[a+'hi'][s].astype(np.uint16)<<8),dtype=np.uint16).astype(np.int16).astype(float)*q
    i=TA['idx'][s].astype(int); i=i if (np.diff(i)>0).all() else np.cumsum(TA['idx'][s],dtype=np.uint16).astype(int); return i,np.stack([d('x'),d('y'),d('z')],1)
def shape(P,W):
    for n,w in W.items():
        for m in ([n] if n in TM['targets'] else [n.replace('*',k) for k in 'lr'] if '*' in n else [n.replace('%',k) for k in('left','right')]):
            i,d=target(m); P[i]+=d*w
    return P
# ---- the scene's rest skeleton (metres, arms straight down, facing +Z)
J={'hips':(0,.96,0),'spine':(0,1.06,0),'chest':(0,1.24,0),'neck':(0,1.53,-.005),'head':(0,1.60,0)}
for s,x in(('R',-1),('L',1)): J.update({'uarm'+s:(.205*x,1.455,0),'farm'+s:(.205*x,1.165,0),'hand'+s:(.205*x,.90,0),'fing'+s:(.205*x,.815,0),'fin2'+s:(.205*x,.777,0),'thigh'+s:(.095*x,.92,0),'shin'+s:(.095*x,.50,0),'foot'+s:(.095*x,.09,0)})
BONES=['hips','spine','chest','neck','head','hat','eyeR','eyeL','lids','uarmR','farmR','handR','fingR','fin2R','uarmL','farmL','handL','fingL','fin2L','thighR','shinR','footR','thighL','shinL','footL','gun']
def mybone(n):
    s=n[-1] if n[-2:] in('.L','.R') else ''; k=n[:-2] if s else n
    if k.startswith('finger'): f,p=k[6],k[8]; return ('hand' if f=='1' and p=='1' else 'fing' if p=='1' or f=='1' else 'fin2')+s
    for a,b in(('metacarpal','hand'),('wrist','hand'),('lowerarm','farm'),('upperarm','uarm'),('shoulder','chest'),('clavicle','chest'),('breast','chest'),('upperleg','thigh'),('lowerleg','shin'),('foot','foot'),('toe','foot')):
        if k.startswith(a): return b+(s if b!='chest' else '')
    if k in('root','pelvis','spine05'): return 'hips'
    if k in('spine04','spine03'): return 'spine'
    if k in('spine02','spine01'): return 'chest'
    if k.startswith('neck'): return 'neck'
    if k=='eye': return 'eye'+s
    return 'head'
MAP=np.array([BONES.index(mybone(b['name'])) for b in BM['bones']])
WB=np.zeros((NV,len(BONES))); rows=np.repeat(np.arange(NV),np.diff(BA['wOff'])); np.add.at(WB,(rows,MAP[BA['wBone']]),BA['wVal']); WB/=np.maximum(WB.sum(1,keepdims=True),1e-9)
joint=lambda P,n:P[BM['joints'][n]].mean(0)
def frame(d,ref):
    y=d/np.linalg.norm(d); x=np.cross(y,ref); x/=np.linalg.norm(x); return np.stack([x,y,np.cross(x,y)],1)
def rig(P,H):
    """4x4 per bone, from the shaped MakeHuman pose (dm) to the scene's rest pose (m)."""
    M={}; s=H; j=lambda n:joint(P,n)
    def seg(b,h,t,T,U,ref=(0,0,1),tref=(0,0,1),g=s):
        h,t,T,U=map(np.asarray,(h,t,T,U)); a,c=t-h,U-T; k=np.linalg.norm(c)/np.linalg.norm(a); R=frame(c,np.asarray(tref,float))@np.diag([g,k,g])@frame(a,np.asarray(ref,float)).T; m=np.eye(4); m[:3,:3]=R; m[:3,3]=T-R@h; M[b]=m
    def move(b,src,dst,S): m=np.eye(4); m[:3,:3]=np.diag(S); m[:3,3]=np.asarray(dst)-np.diag(S)@src; M[b]=m
    hip=(j('upperleg01.L____head')+j('upperleg01.R____head'))/2; sh=(j('upperarm01.L____head')+j('upperarm01.R____head'))/2; nk=j('neck01____head'); eyes=(j('eye.L____head')+j('eye.R____head'))/2
    ky=(1.455-.92)/(sh[1]-hip[1]); kx=.5*s+.5*.205/abs(j('upperarm01.L____head')[0])
    for b in('hips','spine','chest'): move(b,hip,(0,.92,-.004),(kx,ky,s))
    move('head',eyes,(0,1.721,.0745),(s,s,s)); nb=M['chest']@np.append(nk,1); hd=M['head']@np.append(j('head____head'),1); seg('neck',nk,j('head____head'),nb[:3],hd[:3])
    for b in('hat','eyeR','eyeL','lids'): M[b]=M['head']
    for S in 'RL':
        L=lambda n:j(n+'.'+S+'____head'); u,f,w=L('upperarm01'),L('lowerarm01'),L('wrist'); k3=(L('finger3-1')+L('finger4-1'))/2; k32=(L('finger3-2')+L('finger4-2'))/2; thumb=L('finger2-1')-L('finger5-1')
        ref=np.array((0,0,1.)); seg('uarm'+S,u,f,J['uarm'+S],J['farm'+S],ref); mid=thumb/np.linalg.norm(thumb)+ref*1.; seg('farm'+S,f,w,J['farm'+S],J['hand'+S],mid)
        seg('hand'+S,w,k3,J['hand'+S],np.add(J['hand'+S],(0,-np.linalg.norm(k3-w)*s,0)),thumb); M['fing'+S]=M['fin2'+S]=M['hand'+S]
        seg('thigh'+S,L('upperleg01'),L('lowerleg01'),J['thigh'+S],J['shin'+S]); seg('shin'+S,L('lowerleg01'),L('foot'),J['shin'+S],J['foot'+S]); move('foot'+S,L('foot'),J['foot'+S],(s,s,s))
    M['gun']=np.eye(4); return np.stack([M[b] for b in BONES])
def tris(sz,fv):
    o=np.concatenate([[0],np.cumsum(sz)[:-1]]).astype(int); T=[]
    for k in range(1,int(sz.max())-1): m=sz>k+1; T.append(np.stack([o[m],o[m]+k,o[m]+k+1],1))
    return np.concatenate(T)
def proxy(kind,P,W):
    m,a=pack('proxies/'+kind+'.pack'); r=a['refs'].reshape(-1,3).astype(int); w=a['weights'].reshape(-1,3); sc=[1 if q is None else abs(P[q[0]][i]-P[q[1]][i])/q[2] for i,q in enumerate(m['scale'])]
    X=(P[r]*w[...,None]).sum(1)+a['offsets'].reshape(-1,3)*sc; Q=np.clip((W[r]*np.clip(w,0,1)[...,None]).sum(1),0,None); return dict(X=X,W=Q,T=tris(a['faceSizes'],a['faceVerts']),sz=a['faceSizes'].astype(int),fv=a['faceVerts'].astype(int),fu=a['faceUVs'].astype(int),uv=a['uvs'].reshape(-1,2).astype(float),hide=a['deleteVerts'],mat=m.get('material') or {})
tex=lambda f:Image.open(A+'textures/'+f)
def normals(X,F):
    n=np.zeros_like(X); f=np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]])
    for k in range(3): np.add.at(n,F[:,k],f)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
def bleed(im,uv,fu,T):
    """Replace every pixel no triangle uses with the nearest used colours, so seams and mip levels never pick up the backdrop."""
    from PIL import ImageDraw
    w,h=im.size; m=Image.new('L',(w,h),0); d=ImageDraw.Draw(m); P=uv*[w,-h]+[0,h]
    for t in fu[T]: d.polygon([tuple(P[i]) for i in t],fill=255)
    a=np.asarray(im.convert('RGB')).astype('f4'); k=(np.asarray(m)>0).astype('f4')[...,None]; pyr=[(a*k,k)]
    f=lambda z,sz:np.dstack([np.asarray(Image.fromarray(z[...,c]).resize(sz,Image.BOX if sz[0]<z.shape[1] else Image.BILINEAR)) for c in range(z.shape[2])])
    while min(pyr[-1][0].shape[:2])>4: c,q=pyr[-1]; sz=(c.shape[1]//2,c.shape[0]//2); pyr.append((f(c,sz),f(q,sz)))
    c,q=pyr[-1]; o=c/np.maximum(q,1e-6)
    for c,q in pyr[-2::-1]: u=f(o,(c.shape[1],c.shape[0])); g=np.clip(q*4,0,1); o=np.where(q>1e-3,c/np.maximum(q,1e-3),u)*g+u*(1-g)
    return Image.fromarray(np.clip(o,0,255).astype('u1')).convert('RGBA')
def islands(fu,T,n):
    p=np.arange(n)
    def f(i):
        while p[i]!=i: p[i]=p[p[i]]; i=p[i]
        return i
    for a,b,c in fu[T]: 
        x,y,z=f(a),f(b),f(c); p[y]=x; p[f(z)]=x
    return np.array([f(i) for i in range(n)])
SS=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
SKIN,CLOTH,HAIR,EYE,LEATHER,FELT=1,2,3,4,5,6
exec(open(__file__.replace('bake.py','head.py')).read())
def person(name,S):
    P=shape(BASE.copy(),S['shape']); body=np.unique(BA['faceVerts']); st=np.ptp(P[body][:,1]); H=S['height']/st; M=rig(P,H); W=WB.copy()
    # upper lids: weight so a 0.85 rad turn about the eye axis gives the shape's own closure
    race=S['race']; e=(joint(P,'eye.L____head')+joint(P,'eye.R____head'))/2
    for sd in('left','right'):
        i,d=target(f'expression/units/{race}/eye-{sd}-closure'); r=np.hypot(P[i][:,1]-e[1],P[i][:,2]-e[2]); w=np.clip(np.where(d[:,1]<0,-d[:,1],0)/(.85*np.maximum(r,.05)),0,1); k=BONES.index('lids'); W[i]*=(1-w)[:,None]; W[i,k]+=w
    parts=[]; hide=np.zeros(NV,bool)
    for kind,f,cls,o in S['parts']:
        q=proxy(f,P,W); q.update(cls=cls,name=kind,**o)
        if cls==CLOTH: finer(q,q['sz'])
        if q.get('rigid'): q['W'][:]=0; q['W'][:,BONES.index(q['rigid'])]=1
        if not q.get('nohide'): hide[q['hide']]=1
        parts.append(q)
    fv=BA['faceVerts'].astype(int); sk=dict(X=P,W=W,fv=fv,fu=BA['faceUVs'].astype(int),uv=BA['uvs'].reshape(-1,2).astype(float),cls=SKIN,name='skin',img=S['skin'],dens=1.,mat={}); finer(sk,np.full(len(fv)//4,4),~hide[fv.reshape(-1,4)].all(1))
    m=sk['uv'][sk['fu'][sk['T']]].mean(1); m=(m[:,0]>.632)&(m[:,1]>.142)&(m[:,1]<.832)&~((m[:,0]<.79)&(m[:,1]<.21)); hd=dict(sk,T=sk['T'][m],cls=HEAD,name='head',all=sk['T'],auv=np.stack([(sk['uv'][:,0]-BOX[0])/(BOX[2]-BOX[0]),(BOX[3]-sk['uv'][:,1])/(BOX[3]-BOX[1])],1)); sk['all']=sk['T']; sk['T']=sk['T'][~m]
    parts[:0]=[sk,hd]; eye=[M[4]@np.append(joint(P,f'eye.{s}____head'),1) for s in 'RL']
    # ---- atlas
    rects=[]
    for q in parts:
        if q['cls']==HEAD or q['name']=='lashes': continue
        im=q['img'] if 'img' in q else tex(q['mat']['diffuse']); im=q['dye'](im) if 'dye' in q else im; im=im.convert('RGBA'); im=bleed(im,q['uv'],q['fu'],q['T']) if q['cls'] in(SKIN,CLOTH,LEATHER) else im; q['im']=im; q['nm']=tex(q['mat']['normal']).convert('RGB').resize(im.size) if q['mat'].get('normal') else None
        lab=islands(q['fu'],q['T'],len(q['uv'])); used=np.unique(q['fu'][q['T']]); q['cell']=np.full(len(q['uv']),-1); B=[]
        for l in np.unique(lab[used]):
            v=used[lab[used]==l]; u=q['uv'][v]; B.append([*u.min(0),*u.max(0),v])
        B.sort(key=lambda b:-(b[2]-b[0])*(b[3]-b[1])); G=[]
        for b in B:      # fold small or overlapping islands into the box they sit in
            for g in G:
                if b[0]>=g[0]-.004 and b[1]>=g[1]-.004 and b[2]<=g[2]+.004 and b[3]<=g[3]+.004: g[4].append(b[4]); break
            else: G.append([*b[:4],[b[4]]])
        for g in G:
            w,h=im.size; x0,y0=max(0,int(g[0]*w)-3),max(0,int((1-g[3])*h)-3); x1,y1=min(w,int(np.ceil(g[2]*w))+3),min(h,int(np.ceil((1-g[1])*h))+3)
            if x1<=x0 or y1<=y0: x0,y0,x1,y1=0,0,w,h
            rects.append(dict(q=q,box=(x0,y0,x1,y1),v=np.concatenate(g[4]),d=q.get('dens',1.)))
    AW,AH=S.get('atlas',(4096,2048)); k=1.
    while True:
        R=sorted(rects,key=lambda r:-(r['box'][3]-r['box'][1])*r['d']); x=y=row=0; ok=True
        for r in R:
            w=max(4,int((r['box'][2]-r['box'][0])*r['d']*k)); h=max(4,int((r['box'][3]-r['box'][1])*r['d']*k)); 
            if x+w+8>AW: x=0; y+=row+8; row=0
            if y+h>AH or w+8>AW: ok=False; break
            r['at']=(x+4,y+4,w,h); x+=w+8; row=max(row,h+4)
        if ok: break
        k*=.97
    scl=k; at=Image.new('RGBA',(AW,AH),(90,70,55,255)); nm=Image.new('RGB',(AW//2,AH//2),(128,128,255))
    for r in R:
        q,(x0,y0,x1,y1),(ax,ay,w,h)=r['q'],r['box'],r['at']; c=q['im'].crop(r['box']).resize((w,h),Image.LANCZOS); at.paste(c.resize((w+8,h+8)),(ax-4,ay-4)); at.paste(c,(ax,ay))
        if q['nm']: nm.paste(q['nm'].crop(r['box']).resize((max(1,w//2),max(1,h//2)),Image.LANCZOS),(ax//2,ay//2))
        u=q['uv'][r['v']]; W0,H0=q['im'].size; q.setdefault('auv',np.zeros((len(q['uv']),2)))[r['v']]=np.stack([(ax+(u[:,0]*W0-x0)/(x1-x0)*w)/AW,(ay+((1-u[:,1])*H0-y0)/(y1-y0)*h)/AH],1)
    # ---- merge, skin into the rest pose
    O=dict(p=[],n=[],u=[],j=[],w=[],c=[],b=[]); I=[]; base=0
    for q in parts:
        L=np.einsum('vb,bij->vij',q['W']/np.maximum(q['W'].sum(1,keepdims=True),1e-9),M); X=np.einsum('vij,vj->vi',L,np.c_[q['X'],np.ones(len(q['X']))])[:,:3]
        ax=np.abs(X[:,0]); k=SS(1.28,1.45,X[:,1])*SS(1.62,1.52,X[:,1]); o=SS(.15,.25,ax)
        if q['cls'] in(SKIN,CLOTH,HEAD): X[:,0]=np.sign(X[:,0])*(ax-.034*o*k); X[:,1]-=.020*o*k
        if 'fix' in q: X=q['fix'](X)
        if q['cls']==EYE:      # the lens bulge is shaded, not modelled, so it cannot poke through a narrowed lid
            e=np.where((X[:,0]<0)[:,None],eye[0][:3],eye[1][:3]); r=np.linalg.norm(X-e,axis=1); X=e+(X-e)*np.minimum(1,np.median(r)/r)[:,None]
        if q['name']=='lashes': LASH=lash_roots(q,[k[:3] for k in eye],X); continue
        if q['cls'] in(SKIN,HEAD) and S.get('under'): y=X[:,1]; k=1-.22*SS(1.30,1.40,y)*SS(1.535,1.47,y); X[:,0]*=np.where(np.abs(X[:,0])<.14,k,1); X[:,2]*=k
        if q['name']=='clothes' and S.get('under'):      # the shirt collar lies flat beneath the neckerchief
            lab=islands(q['fv'],q['T'],len(X)); used=np.unique(q['fv'][q['T']])
            for l in np.unique(lab[used]):
                v=used[lab[used]==l]; y=X[v,1]
                if .89<y.min()<.95 and y.max()>1.585: k=(1-.24*SS(1.44,1.54,y)); X[v,0]*=k; X[v,2]=X[v,2]*k-.004*SS(1.40,1.50,y); print('   shirt tucked',len(v))
        if 'keep' in q: q['T']=q['T'][q['keep'](X[q['fv'][q['T']]].mean(1))]
        if q['name']=='clothes' and 'tail' in S: TAIL=X
        F=q['fv'][q['T']]; N=normals(X,q['fv'][q['all']] if 'all' in q else F)
        if q['cls']==HEAD and not os.environ.get('GEOMETRY_ONLY'): bake_head(name,S,X,F,q['fu'][q['T']],q['uv'],eye[1])
        if q['cls']==CLOTH:      # stitch panels: snap open edges to the open edge of the neighbouring panel, and shade across the seam
            e=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); ue,ct=np.unique(e,axis=0,return_counts=True); bv=np.unique(ue[ct==1]); lab=islands(q['fv'],q['T'],len(X)); D=np.linalg.norm(X[bv][:,None]-X[bv][None],axis=2); D[lab[bv][:,None]==lab[bv][None]]=9; j_=D.argmin(1); dm=D.min(1); ok=(dm<.004)&((N[bv]*N[bv[j_]]).sum(1)>.5)
            Y=X.copy(); Y[bv[ok]]=(X[bv[ok]]+X[bv[j_[ok]]])/2; X=Y; Z=N.copy(); al=(N[bv]*N[bv[j_]]).sum(1)>.3; g=ok&al; Z[bv[g]]=N[bv[g]]+N[bv[j_[g]]]; N=Z/np.maximum(np.linalg.norm(Z,axis=1,keepdims=True),1e-9)
        key=np.stack([q['fv'],q['fu']],1); uq,inv=np.unique(key[q['T'].ravel()],axis=0,return_inverse=True); inv=inv.ravel(); v,t=uq[:,0],uq[:,1]
        wt=q['W'][v]; top=np.argsort(-wt,1)[:,:4]; ww=np.take_along_axis(wt,top,1); ww=ww/np.maximum(ww.sum(1,keepdims=True),1e-9); ww8=np.round(ww*255).astype(int); ww8[:,0]+=255-ww8.sum(1)
        bd=S['beard'](X[v]) if q['name'] in('skin','head') and 'beard' in S else np.zeros(len(v))
        O['p'].append(X[v]); O['n'].append(N[v]); O['u'].append(q['auv'][t]); O['j'].append(top); O['w'].append(ww8); O['c'].append(np.full(len(v),q['cls'])); O['b'].append(bd); O.setdefault('h',[]).append(hairmask(X[v],S['head']) if q['name']=='head' else np.zeros(len(v))); I.append(inv+base); base+=len(v)
        print(f"  {q['name']:9s} {len(inv)//3:6d} tris  y {X[v][:,1].min():.3f}..{X[v][:,1].max():.3f}  x {np.abs(X[v][:,0]).max():.3f}")
    if 'tail' in S:      # carry the jacket on down as a riding coat, taking its outline from the hem
        t=S['tail']; X=TAIL; m=(X[:,1]>t['y0']-.02)&(X[:,1]<t['y0']+.05)&(np.abs(X[:,0])<.215); a=np.arctan2(X[m][:,0],X[m][:,2]); r=np.hypot(X[m][:,0],X[m][:,2]); nu,nv=120,26; g=t['gap']; ph=np.linspace(g,2*np.pi-g,nu); q=(ph+np.pi)%(2*np.pi)-np.pi
        rr=np.array([np.percentile(r[np.abs((a-z+np.pi)%(2*np.pi)-np.pi)<.16],92) for z in q]); 
        for _ in range(12): rr[1:-1]=(rr[:-2]+2*rr[1:-1]+rr[2:])/4
        tv=np.linspace(0,1,nv); G=np.zeros((nv,nu,3))
        for i,v in enumerate(tv):
            f=SS(.0,.9,v); rad=(rr-.014+.040*v+.034*v*v+f*(.020*np.sin(q*7+.6)+.011*np.sin(q*13+2+v))); G[i]=np.stack([np.sin(ph)*rad,np.full(nu,t['y0']+.012-(t['y0']-t['y1'])*v),np.cos(ph)*rad-.006*v],1)
        X=G.reshape(-1,3); i,j=np.mgrid[0:nv-1,0:nu-1]; o=(i*nu+j).ravel(); F=np.concatenate([np.stack([o,o+nu,o+1],1),np.stack([o+1,o+nu,o+nu+1],1)]); N=normals(X,F)
        if (N*X*[1,0,1]).sum()<0: F=F[:,::-1]; N=-N
        w=np.zeros((len(X),4),int); v=np.repeat(tv,nu); th=np.round(SS(.12,.9,v)*.62*255); l=SS(-.09,.09,X[:,0]); w[:,1]=th*l; w[:,2]=th*(1-l); w[:,0]=255-w[:,1]-w[:,2]; jt=np.tile([BONES.index(b) for b in('hips','thighL','thighR','hips')],(len(X),1))
        cq=[p for p in parts if p['name']=='clothes'][0]; c0,c1=np.array(t['patch'][:2]),np.array(t['patch'][2:]); r=[r for r in R if r['q'] is cq and r['box'][0]<=c0[0]*cq['im'].size[0]<=r['box'][2] and r['box'][1]<=(1-c0[1])*cq['im'].size[1]<=r['box'][3]][0]
        tri=lambda z:1-np.abs(z%2-1); uv=c0+(c1-c0)*np.stack([tri(np.tile(np.linspace(0,7,nu),nv)),tri(v*3)],1); W0,H0=cq['im'].size; (x0,y0,x1,y1),(ax,ay,wd,ht)=r['box'],r['at']
        u=np.stack([(ax+(uv[:,0]*W0-x0)/(x1-x0)*wd)/AW,(ay+((1-uv[:,1])*H0-y0)/(y1-y0)*ht)/AH],1)
        for k_,z in zip('pnujwcbh',(X,N,u,jt,w,np.full(len(X),CLOTH),np.zeros(len(X)),np.zeros(len(X)))): O[k_].append(z)
        O.setdefault('s',{})[base]=SS(.05,1,v); I.append(F.ravel()+base); base+=len(X)
    sway=np.zeros(base)
    for o,z in O.get('s',{}).items(): sway[o:o+len(z)]=z
    p,n,u,jn,w,c,b=[np.concatenate(O[k]) for k in 'pnujwcb']; idx=np.concatenate(I).astype('<u2' if base<65536 else '<u4')
    B=bytearray(); V=[]; AC=[]
    def add(a,ct,ty,norm=False,mm=False,tgt=34962):
        while len(B)%4: B.append(0)
        V.append(dict(buffer=0,byteOffset=len(B),byteLength=a.nbytes,target=tgt)); B.extend(a.tobytes()); d=dict(bufferView=len(V)-1,componentType=ct,count=len(a),type=ty)
        if norm: d['normalized']=True
        if mm: d['min'],d['max']=a.min(0).tolist(),a.max(0).tolist()
        AC.append(d); return len(AC)-1
    at4=dict(POSITION=add(p.astype('<f4'),5126,'VEC3',mm=True),NORMAL=add(np.c_[np.round(n*32767),np.zeros(len(n))].astype('<i2')[:,:4].copy(),5122,'VEC3',True),TEXCOORD_0=add(np.round(np.clip(u,0,1)*65535).astype('<u2'),5123,'VEC2',True),JOINTS_0=add(jn.astype('u1'),5121,'VEC4'),WEIGHTS_0=add(w.astype('u1'),5121,'VEC4',True),_KIND=add(np.c_[c,np.round(b*255),np.round(sway*255),np.round(np.concatenate(O['h'])*255)].astype('u1'),5121,'VEC4'))
    V[1]['byteStride']=8; ix=add(idx,5123 if idx.dtype.itemsize==2 else 5125,'SCALAR',tgt=34963)
    def img(i,**o): 
        f=io.BytesIO(); i.save(f,'WEBP',method=6,**o); 
        while len(B)%4: B.append(0)
        V.append(dict(buffer=0,byteOffset=len(B),byteLength=f.tell())); B.extend(f.getvalue()); return dict(bufferView=len(V)-1,mimeType='image/webp')
    ims=[img(at,quality=88,alpha_quality=90),img(nm,quality=86)]
    nodes=[dict(mesh=0,name=name)]
    g=dict(asset=dict(version='2.0',generator='Vesper Hollow bake.py',copyright='CC0 1.0, derived from MakeHuman'),extensionsUsed=['EXT_texture_webp'],extensionsRequired=['EXT_texture_webp'],scene=0,scenes=[dict(nodes=[0])],nodes=nodes,meshes=[dict(primitives=[dict(attributes=at4,indices=ix,material=0)])],materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0),normalTexture=dict(index=1),alphaMode='MASK',doubleSided=True)],textures=[dict(extensions=dict(EXT_texture_webp=dict(source=i))) for i in(0,1)],images=ims,accessors=AC,bufferViews=V,extras=dict(bones=BONES,eyeR=eye[0][:3].round(5).tolist(),eyeL=eye[1][:3].round(5).tolist(),lash=LASH))
    while len(B)%4: B.append(0)
    g['buffers']=[dict(byteLength=len(B))]; js=json.dumps(g,separators=(',',':')).encode(); js+=b' '*(-len(js)%4)
    open(OUT+name+'.glb','wb').write(struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(B))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(B),0x004E4942)+bytes(B))
    print(name,'tris',len(idx)//3,'verts',base,'atlas scale %.2f'%scl,'bytes',28+len(js)+len(B),'eyes',eye[1][:3].round(4))
def macro(race,age,mus='averagemuscle',wt='averageweight'):
    o=max(0,min(1,(age-25)/65)); R={f'macrodetails/{race}-male-young':1-o,f'macrodetails/{race}-male-old':o}
    for a,w in(('young',1-o),('old',o)):
        n=f'macrodetails/universal-male-{a}-{mus}-{wt}'
        if n in TM['targets']: R[n]=w
        else: print('no',n)
    return R
exec(open(__file__.replace('bake.py','cast.py')).read())
