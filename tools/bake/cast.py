# Who they are. Shapes are MakeHuman target names; '*' = both l/r, '%' = both left/right.
def dye(c,sat=0.,con=1.,where=None):
    """Recolour an image about a target colour c (0-255), keeping its light and dark."""
    def f(im):
        a=np.asarray(im.convert('RGBA')).astype(float); rgb=a[...,:3]; L=rgb.mean(-1,keepdims=True); ok=(a[...,3]>40)&(L[...,0]>4); w=where(rgb)>.5 if where is not None else ok; ok2=ok&w; m=np.median(L[ok2]) if ok2.sum()>50 else np.median(L[ok]); t=np.array(c,float)*np.clip(L/m,0,3)**con; o=t*(1-sat)+rgb*sat
        if where is not None: k=where(rgb)[...,None]; o=o*k+rgb*(1-k)
        return Image.fromarray(np.dstack([np.clip(o,0,255),a[...,3]]).astype('u1'),'RGBA')
    return f
def chain(*fs): return lambda im:[im:=f(im) for f in fs][-1]
blue=lambda q:SS(6,26,q[...,2]-q[...,0])                        # denim
red=lambda q:SS(8,24,q[...,0]-q[...,1])                         # striped shirt
def uvbox(f,*boxes):
    def g(im):
        im=im.convert('RGBA'); w,h=im.size
        for b in boxes: b=[int(b[0]*w),int(b[1]*h),int(b[2]*w),int(b[3]*h)]; im.paste(f(im.crop(b)),b[:2])
        return im
    return g
def skin(f,mul,sat,seed):
    a=np.asarray(tex(f).convert('RGB')).astype(float); L=a.mean(-1,keepdims=True); a=(L+(a-L)*sat)*mul; r=np.random.default_rng(seed); n=lambda k:np.asarray(Image.fromarray(r.random((k,k)).astype('f4')).resize((2048,2048),Image.BICUBIC))[...,None]-.5
    a=a*(1+.10*n(40)+.10*n(130)+.08*n(420)); a+=n(64)*np.array([10,-2,-4]); sp=np.clip(n(900)-.42,0,1)*2.2; a*=1-sp*np.array([.35,.5,.6])*(mul[0]>.7)
    return Image.fromarray(np.clip(a,0,255).astype('u1'))
def beard(top,lip,side):
    def f(X):
        x,y,z=np.abs(X[:,0]),X[:,1],X[:,2]; line=top+1.15*np.maximum(0,x-.030); m=SS(line+.009,line-.013,y)*SS(.000,.022,z)*SS(1.606,1.640,y+.35*np.maximum(0,z-.03))
        tash=SS(.032,.026,x)*SS(lip+.021-.25*x,lip+.016-.25*x,y)*SS(lip+.002,lip+.006,y)*SS(.05,.07,z); hole=SS(.029,.023,x)*SS(lip-.026,lip-.020,y)*SS(lip+.008,lip+.003,y)
        return np.clip(np.maximum(m*(1-hole),tash),0,1)*side
    return f
def under_hat(y=1.776):
    def f(X): k=SS(y-.03,y,X[:,1]); X[:,0]=np.where(np.abs(X[:,0])>.079,np.sign(X[:,0])*(.079*k+np.abs(X[:,0])*(1-k)),X[:,0]); c=.004; dz=X[:,2]-c; X[:,2]=c+np.where(np.abs(dz)>.092,np.sign(dz)*(.092*k+np.abs(dz)*(1-k)),dz); return X
    return f
def regions(base,*rs):
    def f(im):
        im=im.convert('RGBA'); o=base(im); w,h=im.size
        for b,g in rs: b=[int(b[0]*w),int(b[1]*h),int(b[2]*w),int(b[3]*h)]; o.paste(g(im.crop(b)),b[:2])
        return o
    return f
E_=lambda t:('eyes','eyes_high-poly',EYE,dict(img=dye((104,100,92),.32,1.)(tex('eyes_'+t+'.png')),dens=.45))
L_=('lashes','eyelashes_eyelashes01',HAIR,dict())
CAST=dict(
 marshal=dict(head=dict(relief='skin_old_caucasian_male.jpg',age=1.,seed=5,spots=.75,root=(1.0,.97,.93),under=.80),race='caucasian',height=1.80,skin=skin('skin_middleage_caucasian_male.jpg',np.array([.82,.76,.71]),.70,1),beard=beard(1.655,1.655,.30),under=True,tail=dict(y0=.888,y1=.42,gap=.50,patch=(.41,.52,.49,.62)),
  shape={**macro('caucasian',58),'head/head-rectangular':.6,'head/head-age-incr':.5,'cheek/*-cheek-inner-decr':.7,'cheek/*-cheek-bones-incr':.6,'nose/nose-hump-incr':.4,'chin/chin-width-incr':.35,'eyes/*-eye-bag-incr':.6,'expression/units/caucasian/eye-%-slit':.42,'expression/units/caucasian/eyebrows-%-down':.55,'expression/units/caucasian/mouth-compression':.3},
  parts=[E_('lightblue'),L_,
   ('clothes','outfit_male_casualsuit05',CLOTH,dict(dens=.8,dye=regions(dye((160,138,104),.05,.85),((0,.555,.598,1),dye((84,70,58),.06,.8)),((0,.12,.158,.23),dye((176,158,128),0,.14)),((.575,0,.70,.31),dye((176,158,128),0,.14)),((.86,.25,1,.56),dye((176,158,128),0,.14)),((.60,.56,.80,.645),dye((176,158,128),0,.14))))),('shoes','shoes_shoes04',LEATHER,dict(dens=.5,dye=dye((92,60,38),0,.8)))]),
 surveyor=dict(head=dict(relief='skin_old_african_male.jpg',age=.9,seed=17,spots=.35,flush=(.10,-.06,-.08),lip=(.95,.80,.80),root=(.95,.93,.92),under=.5,line=1.790),race='african',height=1.76,skin=skin('skin_old_african_male.jpg',np.array([1.05,1.06,1.10]),.62,2),beard=beard(1.662,1.655,1.),
  shape={**macro('african',68),'head/head-square':.4,'head/head-age-incr':.4,'cheek/*-cheek-volume-incr':.25,'eyes/*-eye-bag-incr':.6,'mouth/mouth-laugh-lines-in':.5,'expression/units/african/eyebrows-%-down':.3},
  parts=[E_('darkbrown'),L_,('clothes','outfit_toigo_suit_with_jacket_and_bowtie',CLOTH,dict(dens=1.2,dye=uvbox(dye((92,34,40),.0,.9),(.79,.22,.95,.42)))),('shoes','shoes_shoes04',LEATHER,dict(dens=.5))]),
 drifter=dict(head=dict(relief='skin_middleage_caucasian_male.jpg',age=.30,seed=29,spots=.9,root=(.44,.26,.16),under=.96,line=1.777),race='caucasian',height=1.82,skin=skin('skin_young_caucasian_male.jpg',np.array([.79,.73,.69]),.58,3),beard=beard(1.660,1.655,.62),
  shape={**macro('caucasian',36,'averagemuscle','minweight'),'head/head-invertedtriangular':.4,'cheek/*-cheek-inner-decr':.8,'cheek/*-cheek-bones-incr':.4,'chin/chin-prominent-incr':.3,'nose/nose-width1-decr':.3,'mouth/mouth-laugh-lines-in':.3,'expression/units/caucasian/eyebrows-%-down':.45,'expression/units/caucasian/eye-%-slit':.30,'expression/units/caucasian/mouth-compression':.2},
  parts=[E_('green'),L_,('clothes','outfit_male_casualsuit01',CLOTH,dict(dens=.8,dye=chain(dye((108,120,130),0,1.3,where=lambda q:SS(8,22,q[...,2]-q[...,0])),uvbox(dye((92,74,55),.05,.9),(.36,.045,.725,.47),(.36,.55,.725,1))))),('shoes','shoes_shoes04',LEATHER,dict(dens=.5,dye=dye((98,68,46),0,.8)))]))
for n,S in CAST.items():
    if len(sys.argv)<4 or n in sys.argv[3:]: person(n,S)
