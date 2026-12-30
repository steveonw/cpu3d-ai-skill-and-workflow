"""CPU3D Motion Lab / quadruped walk. Experimental, no skill edits.
Real named meshes, original Studio renderer, general sparse frame rule and
controlled circular fillets including a local inner-crease compression.
Author axes +Z up, -Y forward, +X own left. One numerical thread.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import sys,time,math,json
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results';OUT.mkdir(exist_ok=True)
sys.path[:0]=[str(ROOT.parent/'motion_lab_rest'),str(ROOT)]
import rest_pose_lab as M
from frames_kernel import Kernel
from optimizations import RingNormals,width
m=M;parts=m.parts;loft=m.loft
FPS=24;CYCLE=24;DUTY=.67;STRIDE=.465;SPEED=STRIDE/(CYCLE/FPS);FRAMES=240
GOLD=np.array([205,151,79.]);CREAM=np.array([235,197,135.])
def vec(v):return np.asarray(v,float)
def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)
def rgb(p):
    q=np.clip((.64-p[:,2])/.43,0,1)[:,None]
    c=GOLD*(1-q*.82)+CREAM*q*.82
    return c
def meshrows(rows,col):
    p,f=loft.closed_strip(rows);parts.reset();parts.grp('p');parts.add(p,f,col(p) if callable(col) else col);return parts.GROUPS['p'][0]
def ell(c,r,col,N=40,M=26,rot=None):
    parts.reset();parts.grp('p');parts.ellipsoid(c,r,col,N=N,M=M,rot=rot);return parts.GROUPS['p'][0]
def tube(pts,rad,col,N=16,steps=4,aspect=1):
    parts.reset();parts.grp('p');parts.tube(pts,rad,col,N=N,steps=steps,aspect=aspect);return parts.GROUPS['p'][0]
def yloft(st,profile,nr=76,na=64,col=rgb):
    # profile columns: x halfwidth, lower and upper z, x center
    y=np.linspace(st[0],st[-1],nr);r=PchipInterpolator(st,np.asarray(profile),axis=0)(y)
    a=np.arange(na)*2*np.pi/na;z=(r[:,1]+r[:,2])/2;h=(r[:,2]-r[:,1])/2
    rows=np.stack([r[:,3,None]+r[:,0,None]*np.cos(a),np.broadcast_to(y[:,None],(nr,na)),z[:,None]+h[:,None]*np.sin(a)],-1)
    return meshrows(rows,col)
def sweep(pts,radii,col,nr=42,na=40,axis=(1,0,0)):
    pts=np.asarray(pts);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))];u=np.linspace(0,t[-1],nr)
    p=PchipInterpolator(t,pts,axis=0)(u);d=unit(np.gradient(p,axis=0));u1=unit(vec(axis)-d*(d@vec(axis))[:,None]);u2=np.cross(d,u1)
    rr=PchipInterpolator(t,radii,axis=0)(u);a=np.arange(na)*2*np.pi/na
    rows=p[:,None]+u1[:,None]*(rr[:,0,None,None]*np.cos(a)[None,:,None])+u2[:,None]*(rr[:,1,None,None]*np.sin(a)[None,:,None])
    return meshrows(rows,col)
def blendcol(lo,hi):
    def f(p):
        q=np.clip((p[:,2]-p[:,2].min())/max(.001,np.ptp(p[:,2])),0,1)[:,None]
        return vec(lo)*(1-q)+vec(hi)*q
    return f
def local(mesh,o):
    p,f,n,c=mesh;return p-vec(o),f,n,c
class Rings:
    def __init__(self,name,lens,profiles,col,K,nr=68,na=40):
        self.name=name;self.lens=np.asarray(lens,float);self.knots=np.r_[0,np.cumsum(self.lens)];self.s=np.linspace(0,self.knots[-1],nr);self.nr=nr;self.na=na
        self.rr=PchipInterpolator(np.array(profiles)[:,0]*self.knots[-1],np.array(profiles)[:,1:],axis=0)(self.s)
        a=np.arange(na)*2*np.pi/na
        self.off=np.stack([np.zeros((nr,na)),self.rr[:,0,None]*np.cos(a),self.rr[:,1,None]*np.sin(a)],-1)
        rest=self.off+np.c_[self.s,np.zeros((nr,2))][:,None];p,f=loft.closed_strip(rest)
        q=p-p.mean(0);aa,bb,cc=q[f.T];fn=np.cross(bb-aa,cc-aa)
        self.faces=(f[:,[0,2,1]] if (aa*fn).sum()<0 else f).astype('i4')
        self.color=np.tile(parts.col(col),(len(p),1));t=np.r_[np.repeat(np.linspace(0,1,nr),na),0,1]
        self.color=self.color*(1-t[:,None]*.12)+vec([232,200,143])*t[:,None]*.12
        self.ids=np.array([K.frame(name+'/'+str(i)) for i in range(nr)])
        K.add(name,np.vstack([self.off.reshape(-1,3),self.off[0].mean(0),self.off[-1].mean(0)]),np.r_[np.repeat(self.ids,na),self.ids[0],self.ids[-1]][:,None])
    def set(self,T,points,K,adaptive=False):
        # Exact original controlled-ring fillet formula, extended to each joint of a chain.
        points=np.asarray(points);seg=np.diff(points,axis=0);dirs=unit(seg)
        # Actual endpoints can be clamped by IK; all segment lengths supplied equal to designed lengths.
        ctr=np.zeros((self.nr,3));tg=np.zeros_like(ctr);bend=[]
        ix=np.clip(np.searchsorted(self.knots,self.s,side='right')-1,0,len(self.lens)-1)
        ctr=points[ix]+dirs[ix]*(self.s-self.knots[ix])[:,None];tg=dirs[ix].copy()
        for j in range(1,len(points)-1):
            u,v=dirs[j-1],dirs[j];angle=math.acos(float(np.clip(u@v,-1,1)))
            if angle<1e-6:continue
            w=unit(v-u*(v@u));h=width(angle,*self.lens[j-1:j+1],adaptive=adaptive);rad=h/math.tan(angle/2)
            ids=np.flatnonzero((self.s>self.knots[j]-h)&(self.s<self.knots[j]+h));q=(self.s[ids]-self.knots[j]+h)/(2*h);th=q*angle
            ctr[ids]=points[j]-h*u+rad*np.sin(th)[:,None]*u+rad*(1-np.cos(th))[:,None]*w
            tg[ids]=np.cos(th)[:,None]*u+np.sin(th)[:,None]*w
            inward=-np.sin(th)[:,None]*u+np.cos(th)[:,None]*w
            taper=m.smooth(q/.13)*m.smooth((1-q)/.13)
            bend.append((ids,inward,taper,.82*rad))
        X=vec([1,0,0]);lat=unit(X-tg*(tg@X)[:,None]);dep=np.cross(tg,lat);B=np.stack([tg,lat,dep],-1)
        T[self.ids,:3]=B.transpose(0,2,1);T[self.ids,3]=ctr
        corrections=[]
        for ids,inward,taper,cap in bend:
            offw=np.einsum('ijk,ilk->ijl',self.off[ids],B[ids]);x=np.einsum('ijk,ik->ij',offw,inward)
            d=-taper[:,None]*np.maximum(0,x-cap);row,col=np.nonzero(d)
            if len(row):corrections.append((K.parts[self.name].start+ids[row]*self.na+col,d[row,col,None]*inward[row]))
        return corrections
class Dog:
    def __init__(self):
        self.K=K=Kernel();self.meta={};self.rings={};self.pawids={};self.roots={};self.pawnames={}
        self.body=K.frame('body');self.head=K.frame('head');self.earids={s:K.frame('ear'+str(s)) for s in (-1,1)}
        def rigid(n,mesh,id):
            K.add(n,mesh[0],np.full((len(mesh[0]),1),id));self.meta[n]=(mesh[1],mesh[2],mesh[3],id)
        # Deep chest, tuck under loin, solid rump. Continuous transverse sections.
        b=yloft([-.553,-.526,-.489,-.447,-.408,-.35,-.26,-.08,.14,.29,.38,.43,.45],[
          [.032,.705,.768,0],[.063,.626,.785,0],[.082,.541,.771,0],[.101,.437,.727,0],[.129,.352,.673,0],[.153,.305,.629,0],[.158,.305,.623,0],[.146,.329,.608,0],[.124,.369,.604,0],[.147,.375,.61,0],[.12,.4,.59,0],[.065,.442,.551,0],[.003,.49,.496,0]],112,72)
        rigid('torso_and_neck',b,self.body)
        # Forehead stop, long blunt muzzle, cheeks and jaw formed in one longitudinal loft.
        h=yloft([-.805,-.79,-.744,-.693,-.65,-.604,-.55,-.51,-.487],[
          [.011,.688,.71,0],[.043,.676,.731,0],[.053,.669,.741,0],[.067,.663,.754,0],[.075,.668,.807,0],[.092,.669,.843,0],[.092,.678,.847,0],[.064,.699,.818,0],[.006,.752,.769,0]],85,64,blendcol([224,185,123],[213,157,83]))
        rigid('head_and_muzzle',h,self.head)
        rigid('nose',ell([0,-.803,.706],[.041,.022,.028],'342720',44,24),self.head)
        for s in (-1,1):
            rigid('nostril_'+str(s),ell([s*.021,-.818,.711],[.011,.004,.006],'191715',20,12),self.head)
            # Eyes seated on the sloped side-front plane; lids slightly larger than visible eyeball.
            rc=m.rot_axis([0,0,1],s*.35)
            rigid('eye_rim_'+str(s),ell([s*.071,-.649,.773],[.008,.020,.014],'855c36',32,18,rc),self.head)
            rigid('eye_'+str(s),ell([s*.077,-.653,.773],[.007,.014,.010],'422c1f',32,16,rc),self.head)
            rigid('eye_glint_'+str(s),ell([s*.081,-.659,.778],[.0024,.0035,.0027],'f5e3be',16,12,rc),self.head)
            # Slight closed-mouth crease, follows the muzzle contour to corner.
            rigid('mouth_'+str(s),tube([[s*.025,-.803,.687],[s*.039,-.779,.682],[s*.053,-.743,.676],[s*.063,-.705,.675],[s*.067,-.683,.682]],[.002,.0025,.0027,.0027,.002],'67462f',N=12),self.head)
            ear=sweep([[s*.057,-.554,.823],[s*.079,-.542,.798],[s*.087,-.54,.754],[s*.084,-.559,.712],[s*.073,-.577,.691]],[[.014,.025],[.020,.051],[.019,.046],[.012,.032],[.002,.006]],blendcol([178,119,55],[210,149,76]),46,36)
            rigid('ear_'+str(s),ear,self.earids[s])
        # Front and hind paws with four subtle toe lobes; geometry rests on z=0.
        for kind in ('fore','hind'):
            for s in (-1,1):
                n=kind+('_left' if s==1 else '_right');id=K.frame('paw_'+n);self.pawids[n]=id;self.pawnames[n]=[]
                def paw(nm,mesh):rigid(nm,mesh,id);self.pawnames[n].append(nm)
                pw=.033 if kind=='fore' else .030
                paw('paw_'+n,ell([0,-.018,-.026],[pw,.050,.026],'dbb577',40,20))
                for j,x in enumerate(np.linspace(-pw*.63,pw*.63,4)):
                    paw('toe_'+n+'_'+str(j),ell([x,-.048+.005*abs(j-1.5),-.033],[pw*.30,.020,.018],'e0bc81',22,16))
                    paw('claw_'+n+'_'+str(j),ell([x,-.065+.005*abs(j-1.5),-.036],[.0045,.008,.006],'a78861',16,12))
                if kind=='fore':
                    self.roots[n]=vec([s*.082,-.31,.515])
                    lens=[.240,.273];prof=[[0,.030,.040],[.08,.048,.058],[.17,.059,.067],[.28,.050,.062],[.43,.036,.046],[.50,.032,.035],[.73,.026,.027],[.89,.020,.023],[1,.023,.026]]
                else:
                    self.roots[n]=vec([s*.081,.315,.528])
                    lens=[.216,.223,.116];prof=[[0,.033,.047],[.075,.053,.067],[.18,.073,.082],[.30,.055,.062],[.42,.043,.047],[.55,.033,.038],[.72,.027,.029],[.80,.024,.027],[.88,.021,.024],[1,.022,.025]]
                self.rings[n]=Rings(n,lens,prof,'cfa265',K,nr=86,na=48)
                r=self.rings[n];self.meta[n]=(r.faces,None,r.color,-1)
        # Long tapering muscular tail, its own continuous swept ring chain.
        self.tail=Rings('tail',[.095]*4,[[0,.044,.044],[.16,.046,.043],[.42,.036,.033],[.75,.021,.019],[1,.003,.003]],'c99550',K,nr=58,na=42)
        self.meta['tail']=(self.tail.faces,None,self.tail.color,-1)
        K.compile()
        self.ring_normals={n:RingNormals(r.nr,r.na,r.faces,m.loft,m.normals) for n,r in (self.rings|{"tail":self.tail}).items()}
    def prepare(self,i,neutral=False,adaptive=False):
        t=i/CYCLE;ph=2*np.pi*t
        T=np.empty_like(self.K.T);corr=[];states={}
        def setframe(id,R,p):T[id,:3]=R.T;T[id,3]=p
        # Small body weight shift and double-frequency rise/fall, pivot near trunk center.
        roll=0 if neutral else .034*np.sin(ph);pitch=0 if neutral else .018*np.sin(2*ph+.6);yaw=0 if neutral else .018*np.sin(ph+.5)
        R=m.rot_axis([0,0,1],yaw)@m.rot_axis([0,1,0],roll)@m.rot_axis([1,0,0],pitch)
        pivot=vec([0,0,.49]);shift=vec([0 if neutral else .008*np.sin(ph),0,0 if neutral else .008*np.cos(2*ph)])
        pos=lambda p:(p-pivot)@R.T+pivot+shift
        bt=pivot+shift-R@pivot;setframe(self.body,R,bt)
        hp=vec([0,-.51,.716]);HR=R@m.rot_axis([1,0,0],0 if neutral else -.024*np.sin(2*ph+.3));ht=pos(hp)-HR@hp;setframe(self.head,HR,ht)
        for s in (-1,1):
            e=vec([s*.06,-.554,.815]);ER=HR@m.rot_axis([0,1,0],0 if neutral else s*.055*np.sin(2*ph+s*.6));setframe(self.earids[s],ER,HR@e+ht-ER@e)
        offsets={'hind_left':0.,'fore_left':.20,'hind_right':.5,'fore_right':.70}
        for n,r in self.rings.items():
            s=1 if n.endswith('left') else -1;kind=n.split('_')[0];u=(t-offsets[n])%1
            y0=-.318 if kind=='fore' else .353
            stance=neutral or u<DUTY
            if neutral:dy=0;h=0;ang=0
            elif stance:dy=STRIDE*(u-DUTY/2);h=0;ang=0
            else:
                q=(u-DUTY)/(1-DUTY);a=STRIDE*DUTY/2;vel=STRIDE*(1-DUTY)
                # Hermite: stance velocity continuous at lift and contact, slight swing overshoot.
                dy=(2*q**3-3*q*q+1)*a+(q**3-2*q*q+q)*vel+(-2*q**3+3*q*q)*(-a)+(q**3-q*q)*vel
                h=.080*(math.sin(math.pi*q)**2);ang=.15*math.sin(2*math.pi*q)
            target=vec([s*(.104 if kind=='fore' else .106),y0+dy,.052+h])
            root=pos(self.roots[n])
            if kind=='fore':
                j,end,st,di=m.solve2(root,target,*r.lens,[0,1,0],flex_max=math.radians(145));pts=[root,j,end]
            else:
                # Hock lies above and behind the paw. It retains an exact fixed metatarsal length.
                tilt=.30 if stance else .30+.45*math.sin(math.pi*q)
                hk=target+vec([0,r.lens[-1]*math.sin(tilt),r.lens[-1]*math.cos(tilt)])
                j,end,st,di=m.solve2(root,hk,*r.lens[:2],[0,-1,0],flex_max=math.radians(145));target=end-vec([0,r.lens[-1]*math.sin(tilt),r.lens[-1]*math.cos(tilt)]);pts=[root,j,end,target];end=target
            corr+=r.set(T,pts,self.K,adaptive)
            setframe(self.pawids[n],m.rot_axis([1,0,0],ang),end)
            states[n]=dict(stance=bool(stance),target=target.tolist(),actual=np.asarray(end).tolist(),ik_error=float(di['residual']),clamped=bool(di['clamped']))
        # Secondary tail animation, exact prepared frame transforms. Tail follows body rather than floating.
        tailpts=[vec([0,.389,.544])]
        for j,l in enumerate(self.tail.lens):
            frac=(j+1)/len(self.tail.lens);a=(0 if neutral else .40*np.sin(ph-frac*.9))*frac
            elevation=-.19+.23*frac+(0 if neutral else .07*np.sin(ph-frac))
            direction=vec([math.sin(a)*math.cos(elevation),math.cos(a)*math.cos(elevation),math.sin(elevation)])
            tailpts.append(tailpts[-1]+l*direction)
        corr+=self.tail.set(T,pos(np.asarray(tailpts)),self.K,False)
        return T,corr,states
    def pose(self,prep,fast=False):
        T,corr,_=prep;P=self.K.pose(T)
        for ind,delta in corr:P[ind]+=delta
        out={}
        for n,(f,no,c,id) in self.meta.items():
            p=P[self.K.parts[n]].astype('f4');nn=(self.ring_normals[n](p) if fast and n in self.ring_normals else m.normals(p,f)) if id<0 else (no@T[id,:3]).astype('f4');out[n]=(p,f,nn,c)
        return out
def floor(travel):
    parts.reset()
    m.box('ground',[0,0,-.017],[2.6,3.1,.034],'b5b4a5')
    # Subtle paving seams demonstrate world-space translation in tracking camera.
    for j in range(int(-travel/.30)-6,int(-travel/.30)+7):
        y=j*.30+travel
        if abs(y)<1.50:m.box('line'+str(j),[0,y,.0006],[2.51,.003,.0012],'a19f93')
    return m.frozen(m.get_groups())
def ground_shadow(groups):
    # Deliberately graphic soft ground-contact cue, not a physical shadow solve.
    parts.reset()
    def patch(name,center,radii,strength,z):
        rings=np.linspace(.002,1,12);a=np.arange(48)*2*np.pi/48
        p=np.stack([center[0]+radii[0]*rings[:,None]*np.cos(a),center[1]+radii[1]*rings[:,None]*np.sin(a),np.full((len(rings),len(a)),z)],axis=-1).reshape(-1,3)
        faces=[]
        for k in range(len(rings)-1):
            for j in range(len(a)):
                i=k*len(a)+j;l=k*len(a)+(j+1)%len(a)
                faces.extend([[i,l,l+len(a)],[i,l+len(a),i+len(a)]])
        base=vec([181,180,165]);c=base[None,:]*(1-strength*(1-np.repeat(rings,len(a))[:,None])**1.5)
        parts.grp(name);parts.add(p,np.asarray(faces),c)
    patch('body_shadow',[0,-.012],[.21,.61],.23,.002)
    for n,g in groups.items():
        if n.startswith('paw_'):
            p=g[0];h=max(0,float(p[:,2].min()));c=p[:,:2].mean(0)
            patch('shadow_'+n,c,[.052+h*.18,.080+h*.2],.32*math.exp(-h*22),.0028)
    return m.frozen(m.get_groups())
def render_dog(r,groups,travel,yaw,pitch=8,size=(960,540),center=(0,-.04,.42),scale=450):
    return m.render_scene(r,groups|floor(travel)|ground_shadow(groups),center,scale,yaw,pitch,size)
