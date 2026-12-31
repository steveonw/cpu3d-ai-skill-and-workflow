"""Extracted neutral rig, gait and pose helpers from NOW experiment; no scene data."""
import os,sys,math,time,json,subprocess,multiprocessing as mp
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'deliver';OUT.mkdir(exist_ok=True)
SKILL=Path(os.environ.get('CPU3D_SKILL',str(Path.home()/'.codex/skills/remote-skills/skill-6b263889898c8191a8ebe1cc16e93fe0')))
sys.path.insert(0,str(SKILL/'scripts/stable'))
import numpy as np
import parts as P, hard_surface_kit as H, motion_math as M
from motion_rings import ControlledLimb
from motion_adaptive import ComponentCache,dependency_key,prepare_route,sample_route,check_reach
from scene_assembly import FootprintRouter
from native import Raster,basis,unit
from PIL import Image,ImageDraw,ImageFont
def sm(x):x=float(np.clip(x,0,1));return x*x*(3-2*x)
def ease(t,a,b):return sm((t-a)/(b-a))
def rz(a):return M.rot_axis([0,0,1],a)
def rx(a):return M.rot_axis([1,0,0],a)
def ry(a):return M.rot_axis([0,1,0],a)
def norm(x):return float(np.linalg.norm(x))
def mix(a,b,u):return (1-u)*np.asarray(a)+u*np.asarray(b)
I=np.eye(3);PI=math.pi
def mesh_merge(ms):
    p=[];f=[];n=[];c=[];off=0
    for pp,ff,nn,cc in ms:p.append(pp);f.append(ff+off);n.append(nn);c.append(cc);off+=len(pp)
    return tuple(np.concatenate(x) for x in (p,f,n,c))
def built():return {k:mesh_merge(v) for k,v in P.GROUPS.items() if v}
def trans(m,t,r=I):
    p,f,n,c=m;return p@r.T+t,f,n@r.T,c
def box(name,c,s,col,bevel=0.):
    P.grp(name);H.add_box(c,s,col,bevel=bevel)
def ell(name,c,r,col,N=22,Mm=15):
    P.grp(name);P.ellipsoid(c,r,col,N=N,M=Mm)
def capsule(name,a,b,r1,r2,col):
    P.grp(name);P.capsule(a,b,r1,r2,col,N=16)
ARMP=[[0,.061,.052],[.18,.062,.052],[.52,.043,.042],[.77,.039,.037],[1,.032,.030]]
LEGP=[[0,.077,.067],[.16,.071,.063],[.51,.051,.050],[.78,.043,.041],[1,.033,.033]]
class Rig:
    def __init__(self,name,s,shirt,pants,skin,hair,kind):
        self.name=name;self.s=s
        self.shoulders=[np.array([sign*.205,0,.405])*s for sign in (-1,1)]
        self.hips=[np.array([sign*.102,0,0])*s for sign in (-1,1)]
        self.arms=[ControlledLimb(.315*s,.302*s,np.array(ARMP)*[1,s,s],shirt,nr=32,na=20) for _ in range(2)]
        self.legs=[ControlledLimb(.426*s,.419*s,np.array(LEGP)*[1,s,s],pants,nr=36,na=20) for _ in range(2)]
        P.reset()
        def e(n,c,r,col):ell(n,np.array(c)*s,np.array(r)*s,col)
        e('pelvis',[0,0,0],[.163,.114,.115],pants)
        e('shirt',[0,0,.226],[.197,.126,.249],shirt)
        e('shoulder line',[0,0,.382],[.231,.113,.105],shirt)
        e('neck',[0,0,.477],[.055,.058,.078],skin)
        self.body=built()
        P.reset()
        e('head',[0,0,.125],[.108,.094,.135],skin)
        e('hair cap',[0,.018,.191],[.112,.091,.084],hair)
        for side in (-1,1):
            e('ear '+str(side),[side*.104,-.002,.12],[.023,.028,.036],skin)
            e('eye '+str(side),[side*.041,-.084,.142],[.020,.012,.015],'f4ede2')
            e('pupil '+str(side),[side*.041,-.095,.142],[.010,.007,.010],'343038')
            capsule('brow '+str(side),np.array([side*.023,-.091,.171])*s,np.array([side*.062,-.087,.176 if kind=='father' else .168])*s,.008*s,.007*s,hair)
        e('nose',[0,-.091,.114],[.021,.027,.023],skin)
        e('mouth',[0,-.092,.071],[.030,.011,.010],'704841')
        if kind=='wife':e('back hair',[0,.071,.09],[.108,.060,.154],hair)
        if kind=='small':e('hair lock',[-.041,-.055,.21],[.064,.051,.053],hair)
        self.head=built()
        self.neck=np.array([0,0,.475])*s
        P.reset();e('palm',[0,0,-.015],[.045,.060,.031],skin)
        self.palm=built()['palm']
        P.reset();box('shoe',[0,-.054*s,-.038*s],[.106*s,.197*s,.076*s],'41414a',.012*s)
        self.shoe=built()['shoe']
        self.ankle=.076*s
        self.stand=.88*s
def clock(t,a,b,num):
    x=float(np.clip(t-a,0,b-a));d=b-a;r=min(.16,d*.22)
    q=x*x/(2*r) if x<r else d-r-(d-x)**2/(2*r) if x>d-r else x-r/2
    return num*q/(d-r)
def angle_lerp(a,b,u):return a+((b-a+PI)%(2*PI)-PI)*u
def anchor(rig,fn,n,k,i):
    xy,yaw=fn(k/n);sg=(-1 if i==0 else 1);off=np.array([sg*.113,sg*.065,0])*rig.s
    return np.r_[xy+(rz(yaw)@off)[:2],rig.ankle],yaw
def standing(rig,xy,yaw,hipz=None,lean=0.,look=0.,nod=0.):
    f=lambda u:(xy,yaw);f0=[anchor(rig,f,1,0,i) for i in range(2)]
    return dict(hip=np.r_[xy,rig.stand if hipz is None else hipz],yaw=yaw,lean=lean,look=look,nod=nod,feet=[(p,rz(a),True) for p,a in f0],swing=0.,walking=False)
def gait(rig,t,a,b,fn,cycles,urgency=1.):
    c0=clock(t,a,b,cycles);n=min(cycles-1,int(c0));p=c0-n;xy,yaw=fn(c0/cycles)
    amp=sm(min(c0/.23,(cycles-c0)/.23,1.));r=rz(yaw)
    hip=np.r_[xy+(r@np.array([.018*rig.s*amp*math.sin(2*PI*p),0,0]))[:2],rig.stand+.018*rig.s*amp*math.sin(PI*p)**2]
    feet=[]
    for i,(lo,hi) in enumerate(((.03,.47),(.53,.97))):
        w=float(np.clip((p-lo)/(hi-lo),0,1));s=sm(w);v0,y0=anchor(rig,fn,cycles,n,i);v1,y1=anchor(rig,fn,cycles,n+1,i)
        pos=mix(v0,v1,s);pos[2]+=.105*rig.s*amp*math.sin(PI*w)**2;rot=rz(angle_lerp(y0,y1,s))
        feet.append((pos,rot,not(lo<p<hi)))
    # Reach-aware hip cap, fixed foot anchors.
    for i,(v,_,_) in enumerate(feet):
        root=hip+r@rig.hips[i];d=root-v;L=rig.legs[i].l1+rig.legs[i].l2-.009*rig.s
        h2=float(d[:2]@d[:2])
        if h2<L*L:hip[2]=min(hip[2],float(hip[2]-d[2]+math.sqrt(L*L-h2)))
    return dict(hip=hip,yaw=yaw,lean=math.radians(8*amp*urgency),look=0.,nod=0.,feet=feet,swing=amp*math.sin(2*PI*p),walking=True)
def key(*v):return dependency_key(*v)
def use(cache,k,inputs,compute,mode,counts,kind):
    if mode:return cache.evaluate(k,key(*inputs),compute,counts,kind)
    if counts is not None:counts[kind]=counts.get(kind,0)+1
    return compute()
def local_arms(rig,i,kind,amount=0.,swing=0.):
    sg=(-1 if i==0 else 1);s=rig.s
    shoulder=rig.shoulders[i]
    if kind=='held':
        # Child hugs/raises arms gently towards adult, knees tucked separately.
        w=np.array([sg*.12,-.235,.27])*s
    elif kind=='childreact':
        w=mix(np.array([sg*.21,-.035,-.135])*s,np.array([sg*.23,-.21,.18])*s,amount)
    else:
        w=np.array([sg*.24,-.14 if swing>0 else -.04,-.12])*s
        # Passive pendulum rotation around shoulder handled afterward.
        w=np.array([sg*.23,-.055,-.115])*s
    pole=np.array([sg*.6,.65,-.12])
    return shoulder,w,pole
def arm_pose(rig,st,i,w,rt,cache,mode,counts,items,diag,kind):
    sg=(-1 if i==0 else 1);o=st['hip']+rt@rig.shoulders[i];pole=rt@np.array([sg*.65,.56,-.22])
    m,d=use(cache,'arm'+str(i),(o,w,pole),lambda:rig.arms[i].pose(o,w,pole),mode,counts,'active_arm_ik')
    items['arm '+str(i)]=m;diag['arm '+str(i)]=d
    # Palm axis horizontally under child pelvis or door push.
    items['hand '+str(i)]=use(cache,'palm'+str(i),(d['end'],rt),lambda:trans(rig.palm,d['end'],rt),mode,counts,'hand_transforms')
