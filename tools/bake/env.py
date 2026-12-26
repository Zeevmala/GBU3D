"""Bake the CC0 Poly Haven sources (folder of downloads) into the scene's assets."""
import sys,json,struct,io,os,subprocess,tempfile,numpy as np
from PIL import Image
S,OUT,MEANS=sys.argv[1]+'/',sys.argv[2]+'/',None
HERE=os.path.dirname(os.path.abspath(__file__))
def gl(n):
    j=json.load(open(S+f'{n}/{n}.gltf')); B=np.fromfile(S+n+'/'+j['buffers'][0]['uri'],'u1')
    def acc(i): a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; t={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]; c={'SCALAR':1,'VEC2':2,'VEC3':3}[a['type']]; return np.frombuffer(B,t,a['count']*c,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,c)
    return [dict(p=acc(q['attributes']['POSITION']).astype('<f4'),n=acc(q['attributes']['NORMAL']).astype('<f4'),u=acc(q['attributes']['TEXCOORD_0']).astype('<f4'),i=acc(q['indices']).ravel().astype('<u4')) for m in j['meshes'] for q in m['primitives']]
def simp(m,n,*fl):
    with tempfile.TemporaryDirectory() as d:
        d+='/'; m['p'].tofile(d+'p'); np.c_[m['n'],m['u']].astype('<f4').tofile(d+'a'); m['i'].tofile(d+'i'); print(subprocess.run(['node',HERE+'/simp.mjs',d,str(n),*fl],capture_output=True,text=True,check=True).stdout.strip()); i=np.fromfile(d+'o','<u4')
    k,inv=np.unique(i,return_inverse=True); return dict(p=m['p'][k],n=m['n'][k],u=m['u'][k],i=inv.ravel().astype('<u4'))
def glb(name,m,extras={}):
    B=bytearray(); V=[]; A=[]
    def add(a,ct,ty,nm=False,mm=False,tg=34962):
        while len(B)%4: B.append(0)
        V.append(dict(buffer=0,byteOffset=len(B),byteLength=a.nbytes,target=tg)); B.extend(a.tobytes()); d=dict(bufferView=len(V)-1,componentType=ct,count=len(a),type=ty)
        if nm: d['normalized']=True
        if mm: d['min'],d['max']=a.min(0).tolist(),a.max(0).tolist()
        A.append(d); return len(A)-1
    at=dict(POSITION=add(m['p'].astype('<f4'),5126,'VEC3',mm=True),NORMAL=add(np.c_[np.round(m['n']*127),np.zeros(len(m['n']))].astype('i1'),5120,'VEC3',True),TEXCOORD_0=add(m['u'].astype('<f4'),5126,'VEC2')); V[1]['byteStride']=4
    ix=add(m['i'].astype('<u2' if len(m['p'])<65536 else '<u4'),5123 if len(m['p'])<65536 else 5125,'SCALAR',tg=34963)
    while len(B)%4: B.append(0)
    g=dict(asset=dict(version='2.0',copyright='CC0 1.0, derived from Poly Haven'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],meshes=[dict(primitives=[dict(attributes=at,indices=ix)])],accessors=A,bufferViews=V,buffers=[dict(byteLength=len(B))],extras=extras); js=json.dumps(g,separators=(',',':')).encode(); js+=b' '*(-len(js)%4)
    open(OUT+name,'wb').write(struct.pack('<III',0x46546C67,2,28+len(js)+len(B))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(B),0x004E4942)+bytes(B)); print(name,len(m['i'])//3,'tris',28+len(js)+len(B))
def tex(name,files,size,mean=None,sat=1.,q=82,pre=lambda a:a,nq=80,con=1.):
    """files: colour, normal, rough. The colour is levelled to a given linear mean, so the scene's grading still holds."""
    im=Image.open(files[0]).convert('RGB').resize((size,size),Image.LANCZOS); a=(np.asarray(im).astype(float)/255)**2.2; a=pre(a); L=a.mean(-1,keepdims=True); a=L+(a-L)*sat; m=a.mean((0,1)); a=m*(np.maximum(a,1e-4)/m)**con
    if mean is not None: a*=np.array(mean)/a.mean((0,1))
    Image.fromarray((np.clip(a,0,1)**(1/2.2)*255).astype('u1')).save(OUT+name+'_c.webp',quality=q,method=6)
    if len(files)>1: Image.open(files[1]).convert('RGB').resize((size,size),Image.LANCZOS).save(OUT+name+'_n.webp',quality=nq,method=6)
    if len(files)>2: Image.open(files[2]).convert('L').resize((size//2,size//2),Image.LANCZOS).save(OUT+name+'_r.webp',quality=70,method=6)
P=lambda n,*k:[S+f'{n}/{x}.jpg' for x in(k or('Diffuse','nor_gl','Rough'))]
if __name__=='__main__':
    what=sys.argv[3:] or ['tex','rock','tree']
    if 'tex' in what:
        tex('paving',P('stone_pathway'),2048,(.33,.27,.20),.75,con=1.0); tex('ground',P('dry_ground_rocks'),2048,(.48,.435,.36),.60); tex('scree',P('rocks_ground_02','Diffuse','nor_gl'),1024,(.47,.43,.36),.5)
        tex('wall',P('broken_wall'),2048,(.42,.36,.27),.7); tex('wood',P('rough_wood'),1024,(.47,.42,.35),.7); tex('stone',P('rock_boulder_dry','Diffuse','nor_gl'),1024,(.46,.42,.35),.45); tex('bark',P('bark_brown_02','Diffuse','nor_gl'),1024,(.40,.37,.32),.35)
    if 'rock' in what:
        m=gl('namaqualand_boulder_06')[0]; r=simp(m,250); p=r['p']; c=(p.min(0)+p.max(0))/2; h=(p.max(0)-p.min(0))/2; r['p']=((p-c)/h).astype('<f4'); n=r['n']*h; r['n']=n/np.linalg.norm(n,axis=1,keepdims=True); glb('rock.glb',r,dict(half=h.tolist())); T=S+'namaqualand_boulder_06/textures/namaqualand_boulder_06_'; tex('rock',[T+'diff_1k.jpg',T+'nor_gl_1k.jpg'],1024,(.47,.43,.355),.35)
    if 'tree' in what:
        tr,lf,br=gl('island_tree_02'); t=simp(tr,2600); b=simp(br,5200,'Prune'); 
        p=lf['p']; I=lf['i'].reshape(-1,3); lab=np.arange(len(p)); 
        for _ in range(12): k=lab[I].min(1); np.minimum.at(lab,I.ravel(),np.repeat(k,3)); lab=lab[lab]
        ids,inv=np.unique(lab,return_inverse=True); inv=inv.ravel(); cnt=np.bincount(inv); C=np.stack([np.bincount(inv,p[:,k])/cnt for k in range(3)],1); print('leaves',len(C))
        rng=np.random.default_rng(4); sel=[rng.integers(len(C))]; d=np.linalg.norm(C-C[sel[0]],axis=1)      # farthest-point sample of the real canopy
        for _ in range(849): sel.append(int(d.argmax())); d=np.minimum(d,np.linalg.norm(C-C[sel[-1]],axis=1))
        o=np.array([.03,0,.95]); base=tr['p'][tr['p'][:,1]<.35].mean(0)*[1,0,1]; H=p[:,1].max()
        b['u']=b['u']*np.array([.02,.02],'f'); m=dict(p=np.concatenate([t['p'],b['p']])-base,n=np.concatenate([t['n'],b['n']]),u=np.concatenate([t['u']*3,b['u']]),i=np.concatenate([t['i'],b['i']+len(t['p'])])); m['p']/=H
        glb('oak.glb',m,dict(leaf=((C[sel]-base)/H).round(4).ravel().tolist(),mid=((C.mean(0)-base)/H).round(4).tolist()))
        # four sprigs for the leaf cards: every leaf and twig inside a small ball of the canopy
        d=OUT+'sprig_src/'; os.makedirs(d,exist_ok=True); R=.30; dens=[(np.linalg.norm(C-C[s],axis=1)<R).sum() for s in sel[:400]]; top=[]
        for s in np.argsort(dens)[::-1]:
            c=C[sel[s]]
            if all(np.linalg.norm(c-x)>.7 for x in top): top.append(c)
            if len(top)==4: break
        for k,c in enumerate(top):
            for nm,g in(('l',lf),('b',br)): T=g['i'].reshape(-1,3); q=T[np.linalg.norm(g['p'][T].mean(1)-c,axis=1)<R*(1 if nm=='l' else .8)]; z,iv=np.unique(q,return_inverse=True); glb(f'sprig_src/{nm}{k}.glb',dict(p=g['p'][z]-c,n=g['n'][z],u=g['u'][z],i=iv.ravel()))
