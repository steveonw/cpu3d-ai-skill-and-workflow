"""CPU3D combined contact-aware motion experiment. No production writes."""
import os,sys,math,time,json,subprocess,multiprocessing as mp
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'deliver';OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT.parent/'cane_walk_lab'))
import cane_walk as C
import numpy as np
from scipy.interpolate import PchipInterpolator
from scene_assembly import FootprintRouter,BoxIndex
from PIL import Image,ImageDraw
S,R=C.S,C.R;FPS=24;ORIG=C.ORIG
A=1.20;DOCKY=-.20
START=np.array([A,2.70]);STAGE=np.array([A,DOCKY]);END=np.array([A,-2.60])
BENCH=S.box([1.20,1.45,.32],[.58,.70,.64])
FURN={k:v.copy() for k,v in S.FURN.items() if not k.startswith('table')}
# Right-side compact table leaves the actual side-step corridor open; same
# mug destination height/location, no moving furniture to hide collision.
FURN['table top']=S.box([-.625,-.78,.757],[.72,.72,.046])
for name,x,y in [('near left',-.32,-.47),('far left',-.32,-1.09),('near right',-.93,-.47),('far right',-.93,-1.09)]:
 FURN['table '+name+' leg']=S.box([x,y,.367],[.055,.055,.734])
FURN['bench']=BENCH
# Actual stable FootprintRouter for approach; local docking explicitly separate.
router=FootprintRouter([.25,-3.6,3.3,3.7],.4)
for name,b in [('bench',BENCH),('chair',S.box([0,.20,.4],[.49,.31,.8])),('table',FURN['table top'])]:router.add_box(name,b[[0,1,3,4]])
RAW,ROUTE_INFO=router.plan(START,[A,.22],radius=.57,step=.10)
assert RAW is not None and ROUTE_INFO['reason']=='detour'
RAW=np.vstack([RAW,STAGE])
# Round corners with quadratic blends; verify reduced .48 m actor footprint.
def rounded(path):
 result=[path[0]]
 # start/end headings fixed to face forward; corner radius limited by segment lengths
 for i in range(1,len(path)-1):
  a,b,c=path[i-1:i+2];v=b-a;w=c-b;rr=min(.24,np.linalg.norm(v)*.36,np.linalg.norm(w)*.36)
  p=b-v/np.linalg.norm(v)*rr;q=b+w/np.linalg.norm(w)*rr
  result.append(p)
  for t in np.linspace(0,1,11)[1:]:result.append((1-t)**2*p+2*t*(1-t)*b+t*t*q)
 result.append(path[-1]);return np.array(result)
PTH=rounded(RAW);LENS=np.r_[0,np.cumsum(np.linalg.norm(np.diff(PTH,axis=0),axis=1))];DIST=float(LENS[-1])
# arc-length heading, continuous via interpolated central derivatives and
# end orientations ramped to -Y for docking.
DERV=np.gradient(PTH,LENS,axis=0);YAWS=np.unwrap(np.arctan2(DERV[:,0],-DERV[:,1]));YAWS[0]=0;YAWS[-1]=0
for i in range(len(PTH)-1):assert router.line_clear(PTH[i],PTH[i+1],.48,sample=.025),('rounded route not clear',i)
def at_path(s):
 d=np.clip(s,0,1)*DIST
 xy=np.array([np.interp(d,LENS,PTH[:,i]) for i in range(2)])
 yaw=float(np.interp(d,LENS,YAWS))
 return xy,yaw
# Stage geometry, table and chair identical to seated experiment. No ball,
# tabletop trial pillars or rails. Bench is actual obstructing furniture.
R.P.reset();R.P.grp('studio floor');R.H.add_box([.95,-.02,-.035],[5.5,7.0,.07],'c6cbd0')
for name,b in FURN.items():
 R.P.grp(name);col='87664e' if name=='table top' else '496c82' if 'chair' in name or name=='seat' else '657a84' if name=='bench' else '455d69'
 R.H.add_box((b[:3]+b[3:])/2,b[3:]-b[:3],col,bevel=0.0)
# mark router line in floor to show actual route; markers not collisions.
for i,v in enumerate(np.linspace(0,1,31)):
 p,_=at_path(v);R.P.grp('route inlaid marker %02d'%i);R.H.add_box([*p,.001],[.045,.045,.002],'7e9ca5',bevel=0.0)
ENV=R.built();R.STAT=ENV
BODY=C.BODY
# Mirror original glove for right-handed mug pickup, keeping consistent geometry.
R.build_props();FINGERS=list(R.P.GROUPS['left palm'])
def mirror(m):
 p,f,n,c=m;flip=np.array([-1.,1.,1.]);return p*flip,f[:,[0,2,1]],n*flip,c
RF=[mirror(m) for m in FINGERS]
RIGHT_GRIP=R.mesh_merge(RF)
MUG0=np.array([-.63,-.17,0.]);MUG1=np.array([-.43,-.48,.78])
GRIP=np.array([-.07,.01,.087]);LOW=MUG0+GRIP;HIGH=MUG1+GRIP;REST=np.array([-.32,-.15,.825])
# Fixed plants from familiar seated rig.
FIN_F={1:np.array([-.22,-.35,.1]),3:np.array([.19,-.35,.1])}
CANETIP=np.array([.34,-.125,0.]);CANER=S.M.rot_axis([0,1,0],math.radians(-11))
def cane_floor(xy,rot,lift):
 z=-min(float((v[0]@rot.T)[:,2].min()) for v in C.CANE.values())+lift
 return np.r_[xy,z]
CANEEND=cane_floor(CANETIP[:2],CANER,0)
# Action timeline (s), 33.8 seconds.
T=[0.,10.,15.2,16.8,25.8,27.4,32.6,37.0];N=round(T[-1]*FPS);FR=np.arange(N)
NEAR_CYC=7;EXIT_CYC=4;SIDE_CYC=3
def ease(t,a,b):return float(S.sm((t-a)/(b-a)))
def clock(t,a,b,num):
 # Smooth initial/final speed and exact endpoint
 x=np.clip(t-a,0,b-a);d=b-a;r=.38
 q=x*x/(2*r) if x<r else d-r-(d-x)**2/(2*r) if x>d-r else x-r/2
 return num*q/(d-r)
def rz(a):return S.M.rot_axis([0,0,1],a)
def rx(a):return S.M.rot_axis([1,0,0],a)
def ry(a):return S.M.rot_axis([0,1,0],a)
def interp_angle(a,b,u):return a+((b-a+math.pi)%(2*math.pi)-math.pi)*u
def foot_floor(xy,rot,lift):
 return np.r_[xy,-float((R.PROPS['shoe'][0]@rot.T)[:,2].min())+lift]
def gait_anchor(route,num,k,li):
 xy,yaw=route(k/num);rot=rz(yaw)
 l=np.array([-.125,.145,0.]) if li==1 else np.array([.125,-.145,0.]) if li==3 else np.array([.36,.075,0.])
 return xy+(rot@l)[:2],yaw
def gait(t,a,b,route,num):
 u=clock(t,a,b,num);c=min(num-1,int(u));p=u-c;xy,yaw=route(u/num);rot=rz(yaw)
 amp=S.sm(min(u/.22,(num-u)/.22,1.));roll=amp*math.radians(2)*math.sin(2*math.pi*p);dy=amp*math.radians(3.2)*math.sin(2*math.pi*p)
 hip=np.r_[xy+(rot@np.array([amp*.04*math.sin(2*math.pi*p),0,0]))[:2],.897+amp*.017*math.sin(2*math.pi*p)**2]
 rp=rot@rz(dy*.4);rt=rot@rz(-dy)@ry(roll)@rx(math.radians(3)+amp*math.radians(1)*math.sin(4*math.pi*p))
 targets={};contact={}
 for li in (1,3,0):
  aa,bb=(.085,.455) if li==1 else (.555,.925) if li==3 else (.055,.407)
  u1,m=C.swing(p,aa,bb);s=S.sm(u1);p0,y0=gait_anchor(route,num,c,li);p1,y1=gait_anchor(route,num,c+1,li)
  qq=p0+(p1-p0)*s;yy=interp_angle(y0,y1,s)
  lift=(.065 if li==0 else .085)*math.sin(math.pi*u1)**2 if m else 0
  pitch=math.radians(-6 if li==0 else 16)*math.sin(2*math.pi*u1)*math.sin(math.pi*u1) if m else 0
  rr=rz(yy)@rx(pitch);pos=cane_floor(qq,rr,lift) if li==0 else foot_floor(qq,rr,lift)
  targets[li]=(pos,rr);contact[li]=not m
 return dict(hip=hip,rp=rp,rt=rt,pivot=0.,feet=targets,contact=contact,free='passive',swing=amp*math.radians(9)*math.sin(2*math.pi*p-.3),phase='WALK TO CHAIR' if a==0 else 'WALK AWAY')
def route_exit(u):return STAGE+(END-STAGE)*u,0.
def gait_stage():
 return {i:gait_anchor(lambda u:(STAGE,0.),1,0,i)[0] for i in (0,1,3)}
STAGE_AN=gait_stage()
# Side shuffle: actor remains facing table; cane advances with right foot when
# entering, left-first when exiting. Every planted anchor is unchanged in world.
def side_anchor(k,li,enter):
 s=k/SIDE_CYC
 if not enter:s=1-s
 if li==0:return (1-s)*STAGE_AN[0]+s*CANETIP[:2],math.radians(-11)*s
 return (1-s)*STAGE_AN[li]+s*FIN_F[li][:2],0.
def sidestep(t,a,b,enter):
 u=clock(t,a,b,SIDE_CYC);c=min(SIDE_CYC-1,int(u));p=u-c;s=u/SIDE_CYC if enter else 1-u/SIDE_CYC
 hip=np.array([A*(1-s),DOCKY,.897-.008*math.sin(math.pi*p)**2]);rt=rx(math.radians(3))
 targets={};contact={}
 for li in (1,3,0):
  first=li in ((1,0) if enter else (3,0));aa,bb=(.07,.46) if first else (.55,.94)
  if li==0:aa=.045;bb=.42
  uu,m=C.swing(p,aa,bb);ss=S.sm(uu);p0,a0=side_anchor(c,li,enter);p1,a1=side_anchor(c+1,li,enter)
  xy=p0+(p1-p0)*ss;ang=a0+(a1-a0)*ss;rr=ry(ang) if li==0 else np.eye(3)
  lift=(.055 if li==0 else .07)*math.sin(math.pi*uu)**2 if m else 0.
  w=cane_floor(xy,rr,lift) if li==0 else foot_floor(xy,rr,lift)
  targets[li]=(w,rr);contact[li]=not m
 return dict(hip=hip,rp=np.eye(3),rt=rt,pivot=0.,feet=targets,contact=contact,free='passive',swing=0.,phase='SIDE-STEP TO CHAIR' if enter else 'SIDE-STEP CLEAR')
def still_targets():return {i:(v,np.eye(3)) for i,v in FIN_F.items()}|{0:(CANEEND,CANER)}
# Right arm during seated pick-up. Mirrored floor mug experiment.
LEAN=63.;DIR=np.array([-.96,-.28,0]);DIR/=np.linalg.norm(DIR);AXIS=np.array([-DIR[1],DIR[0],0.])
MROWS=[(0,*REST,0),(.65,*REST,0),(1.20,-.36,-.15,.76,12),(1.80,-.50,-.16,.43,40),(2.60,*LOW,LEAN),(2.95,*LOW,LEAN),(3.55,-.70,-.16,.28,55),(4.15,-.65,-.17,.59,32),(4.85,-.59,-.19,.955,0),(5.20,-.59,-.19,.955,0),(5.85,-.50,-.47,.955,0),(6.45,*HIGH,0),(6.78,*HIGH,0),(7.20,-.50,-.36,.94,0),(8.15,*REST,0),(9,*REST,0)]
def mkey(t,rows):
 ts=[r[0] for r in rows];i=max(0,min(len(rows)-2,np.searchsorted(ts,t,side='right')-1));a,b=rows[i],rows[i+1]
 return np.array(a[1:])+(np.array(b[1:])-a[1:])*S.sm((t-a[0])/(b[0]-a[0]))
def torso_t(st):return st['hip']+np.array([0,0,st['pivot']])-st['rt']@(ORIG+np.array([0,0,st['pivot']]))
def passive_targets(st):
 rr=st['rt'];aff=rr@rx(st.get('swing',0.));o=torso_t(st)+rr@C.PASS_O;w=o+aff@(C.PASS_W-C.PASS_O);pole=aff@C.PASS_POLE
 return w,pole,aff@rx(math.radians(62))
def sitstand(t,a,b,sitting):
 s=ease(t,a,b) if sitting else 1-ease(t,a,b)
 hip=np.array([0,DOCKY+s*(ORIG[1]-DOCKY),.897+s*(.575-.897)])
 # Lean slightly forward during descent/rise, return to upright at chair.
 rt=rx(math.radians(3*(1-s)+10*math.sin(math.pi*s)))
 st=dict(hip=hip,rp=np.eye(3),rt=rt,pivot=0.,feet=still_targets(),contact={0:True,1:True,3:True},free='active',swing=0.,phase='SIT DOWN' if sitting else 'STAND UP')
 w,pole,hr=passive_targets(st)
 st.update(wrist=w*(1-s)+REST*s,pole=pole*(1-s)+(rt@S.LIMBS[2]['pref'])*s,handrot=rx(math.radians(62)*(1-s)),aperture=0.,gaze=0.,seated=s)
 return st
def state(t):
 if t<T[1]:st=gait(t,T[0],T[1],at_path,NEAR_CYC)
 elif t<T[2]:st=sidestep(t,T[1],T[2],True)
 elif t<T[3]:st=sitstand(t,T[2],T[3],True)
 elif t<T[4]:
  tt=t-T[3];v=mkey(tt,MROWS);deg=float(v[3]);rr=S.M.rot_axis(AXIS,math.radians(deg))
  g=float(mkey(tt,[(0,0),(.35,0),(1.2,1),(3.1,1),(4.8,.15),(6.5,.12),(8,0),(9,0)])[0])
  ap=24*S.sm((tt-.8)/.6)*(1-S.sm((tt-2.45)/.45))+24*S.sm((tt-6.78)/.18)*(1-S.sm((tt-7.25)/.65))
  st=dict(hip=ORIG.copy(),rp=np.eye(3),rt=rr,pivot=.075,feet=still_targets(),contact={0:True,1:True,3:True},free='active',wrist=v[:3],pole=rr@S.LIMBS[2]['pref'],handrot=np.eye(3),aperture=float(ap),gaze=g,seated=1.,phase='RETRIEVE FLOOR MUG' if tt<4.85 else 'PLACE MUG / REST')
 elif t<T[5]:st=sitstand(t,T[4],T[5],False)
 elif t<T[6]:st=sidestep(t,T[5],T[6],False)
 else:st=gait(t,T[6],T[7],route_exit,EXIT_CYC)
 if t<T[2] or t>=T[5]:
  # All planted targets stay unchanged. When a diagonal/side-step extends
  # a limb, reduce pelvis height just enough to preserve anatomical length.
  hip=st['hip'];rp=st['rp'];rt=st['rt'];cap=float(hip[2])
  for li in (0,1,3):
   w,cr=st['feet'][li]
   if li==0:o=torso_t(st)+rt@S.LIMBS[0]['o'];w=w+cr@(C.CANE_GRIP+C.WRIST_OFFSET)
   else:o=hip+rp@(S.LIMBS[li]['o']-ORIG)
   L=S.LIMBS[li]['l1']+S.LIMBS[li]['l2']-.008
   delta=o-w;horizontal=float(delta[:2]@delta[:2])
   if horizontal<L*L:
    cap=min(cap,float(hip[2]-delta[2]+math.sqrt(L*L-horizontal)))
  hip[2]=cap
 st['mug_phase']='floor' if t<T[3]+2.95 else 'held' if t<T[3]+6.78 else 'table'
 return st
def arrkey(*aa):return tuple(float(x) for a in aa for x in np.asarray(a).ravel())
def use(cache,key,values,make,mode,counts,ct):
 # One exact state per component; cache invalidation by all dependencies.
 if mode and key in cache and cache[key][0]==values:return cache[key][1]
 v=make()
 if mode:cache[key]=(values,v)
 if counts is not None:counts[ct]=counts.get(ct,0)+1
 return v
def palm_mesh(w,rr,a):
 if abs(a)<1e-9:return R.transf(RIGHT_GRIP,w,rr)
 aa=math.radians(a);out=[]
 for j,m in enumerate(RF):
  if j==0:out.append(R.transf(m,w,rr));continue
  if j<=4:p=np.array([.024,-.024,[-.027,-.011,.005,.021][j-1]]);ang=-aa
  else:p=np.array([.020,.025,.015]);ang=aa*.85
  r=rz(ang);out.append(R.transf(m,w+rr@(p-r@p),rr@r))
 return R.mesh_merge(out)
def passive_local():
 m,d=R.RIG[2].pose(C.PASS_O,C.PASS_W,C.PASS_POLE)
 return m,d
PASS=passive_local()
def pose(t,mode=0,cache=None,counts=None):
 if cache is None:cache={}
 st=state(t);hip=st['hip'];rp=st['rp'];rt=st['rt'];tr=torso_t(st);items={};di={}
 for name,m in BODY.items():
  low=name=='seated pelvis' or 'leg' in name
  r=rp if low else rt;p=hip-r@ORIG if low else tr
  if name=='head':
   g=st.get('gaze',0.);point=np.array([0.,.014,1.20]);h=rz(-math.radians(34)*g)@rx(math.radians(36)*g);p=tr+rt@(point-h@point);r=rt@h
  k='pelvis' if name=='seated pelvis' else name
  items[k]=use(cache,k,arrkey(p,r),lambda m=m,p=p,r=r:R.transf(m,p,r),mode,counts,'body_transforms')
 for li in (1,3):
  w,rr=st['feet'][li];o=hip+rp@(S.LIMBS[li]['o']-ORIG);pole=rp@np.array([-.045 if li==1 else .045,-1,.075])
  name='right leg' if li==1 else 'left leg'
  m,d=use(cache,name,arrkey(o,w,pole),lambda:R.RIG[li].pose(o,w,pole),mode,counts,'leg_ik')
  items[name]=m;di[li]=d
  items[name+' shoe']=use(cache,name+' shoe',arrkey(w,rr),lambda:R.transf(R.PROPS['shoe'],w,rr),mode,counts,'shoe_transforms')
 pos,cr=st['feet'][0];items.update(use(cache,'cane',arrkey(pos,cr),lambda:{k:R.transf(v,pos,cr) for k,v in C.CANE.items()},mode,counts,'cane_transforms'))
 w=pos+cr@(C.CANE_GRIP+C.WRIST_OFFSET);o=tr+rt@S.LIMBS[0]['o']
 # Bracing elbow preference switches smoothly as hip descends.
 seated=st.get('seated',0.);pole=rt@(np.array([.48,.65,-.5])*(1-seated)+S.LIMBS[0]['pref']*seated)
 m,d=use(cache,'left arm',arrkey(o,w,pole),lambda:R.RIG[0].pose(o,w,pole),mode,counts,'cane_arm_ik')
 items['left cane arm']=m;di[0]=d;items['left grip']=use(cache,'left grip',arrkey(w,cr),lambda:R.transf(R.PROPS['left palm'],w,cr@C.GRIP_R),mode,counts,'hand_transforms')
 if st['free']=='passive':
  m,d=PASS if mode else passive_local()
  if counts is not None and not mode:counts['free_arm_ik']=counts.get('free_arm_ik',0)+1
  aff=rt@rx(st.get('swing',0.));o=tr+rt@C.PASS_O;off=o-aff@C.PASS_O
  items['right arm']=use(cache,'right arm passive',arrkey(off,aff),lambda:R.transf(m,off,aff),mode,counts,'passive_transforms')
  ww=off+aff@d['end'];hr=aff@rx(math.radians(62));ap=0.
 else:
  ww=st['wrist'];o=tr+rt@S.LIMBS[2]['o'];pole=st['pole'];m,d=use(cache,'right arm active',arrkey(o,ww,pole),lambda:R.RIG[2].pose(o,ww,pole),mode,counts,'free_arm_ik')
  items['right arm']=m;di[2]=d;ww=d['end'];hr=st['handrot'];ap=st['aperture']
 items['right palm']=use(cache,'right palm',arrkey(ww,hr,ap),lambda:palm_mesh(ww,hr,ap),mode,counts,'hand_transforms')
 cup=MUG0 if st['mug_phase']=='floor' else MUG1 if st['mug_phase']=='table' else ww-GRIP
 items['mug']=use(cache,'mug',arrkey(cup),lambda:R.transf(R.PROPS['cup'],cup),mode,counts,'mug_transforms')
 return items,di,st,cup,w
def validate():
 hit={};hf={};res={};clamp=0;prev={};drift={i:0. for i in (0,1,3)};ground=0;minz=1.;cup_anchor=0.;first=[];phase_stats={};cache={}
 idx=BoxIndex(.40,3)
 for k,b in FURN.items():idx.add(k,b)
 for f in np.arange((N-1)*2+1)/2:
  t=f/FPS;it,di,st,cup,cw=pose(t,1,cache);phase=st['phase'];counts=phase_stats.setdefault(phase,{'samples':0,'collision_samples':0,'max_ik_error_m':0.});counts['samples']+=1
  bad={}
  for k,m in it.items():
   p=m[0];mn=float(p[:,2].min());minz=min(minz,mn)
   if mn<-.00002:ground+=1;bad[k+' / ground']=int(np.sum(p[:,2]<-.00002))
   bb=C.bb(m)
   for j in idx.candidates(bb):
    name=idx.names[j];b=idx.boxes[j]
    # Intentional pelvis/seat support is separately reported.
    if k=='pelvis' and name=='seat':continue
    if not(np.all(bb[3:]>b[:3]+1e-5) and np.all(bb[:3]<b[3:]-1e-5)):continue
    n,dep=R.verts_box(p,b)
    if n:bad[k+' / '+name]=n
  err=max(float(d['residual']) for d in di.values());counts['max_ik_error_m']=max(counts['max_ik_error_m'],err)
  for i,d in di.items():
   res[str(i)]=max(res.get(str(i),0.),float(d['residual']));clamp+=int(float(d['residual'])>1e-5)
  if st['mug_phase']=='held':cup_anchor=max(cup_anchor,float(np.linalg.norm(di[2]['end']-cup-GRIP)))
  for i in (0,1,3):
   pos,r=st['feet'][i]
   if st['contact'][i] and i in prev and prev[i][0]:
    drift[i]=max(drift[i],float(np.linalg.norm(pos-prev[i][1])))
   prev[i]=(st['contact'][i],pos)
  if bad:
   counts['collision_samples']+=1
   if len(first)<20:first.append((t,bad))
   for k,n in bad.items():hit[k]=hit.get(k,0)+1;hf[k]=max(hf.get(k,0),n)
  if (f%240)==0:print('QC progress',f,phase,flush=True)
 v=dict(samples=(N-1)*2+1,hit_pairs=hit,max_vertices_per_pair=hf,phase_stats=phase_stats,first_hits=first,clamped_samples=clamp,max_IK_error_m=res,ground_hits=ground,min_z_m=minz,planted_anchor_max_drift_m=drift,max_mug_anchor_error_m=cup_anchor)
 print('QC',json.dumps(v),flush=True);return v
F32=R.font(30,True);F22=R.font(21,True);F18=R.font(18);F16=R.font(16,True)
def panel(f,detail=False,mode=1,cache=None):
 t=f/FPS;it,di,st,cup,w=pose(t,mode,cache);hip=st['hip'];phase=st['phase']
 im=Image.new('RGB',(1280,800),'#15202b');d=ImageDraw.Draw(im)
 d.text((25,13),'ADAPTIVE MOTION / COMBINED TEST',font=F32,fill='#eef4f5')
 d.text((1255,23),f'{t:05.2f} s',font=F18,anchor='ra',fill='#b9cbd0');d.text((25,56),phase,font=F22,fill='#a4dfc8')
 # Wide camera on approach/exit; matching closer view during seated action.
 if t<T[1]:v=(-50,22,[1.1,1.1,.8],205)
 elif t<T[2] or t>=T[5] and t<T[6]:v=(57,13,[.38,-.22,.78],285)
 elif t<T[5]:v=(80,11,[0,-.25,.87],320)
 else:v=(55,14,[.8,-1.2,.84],235)
 if detail:v=(80,12,[0,-.25,.7],365)
 im.paste(R.draw_view(it,v,True,(1280,650)),(0,91))
 labels=[('RIGHT FOOT',1),('LEFT FOOT',3),('CANE',0)]
 for j,(lab,i) in enumerate(labels):
  x=25+j*255;pl=st['contact'][i];d.ellipse((x,760,x+12,772),fill='#a4dfc8' if pl else '#e9b975');d.text((x+20,754),lab+('  PLANTED' if pl else '  SWING'),font=F16,fill='#dfe7e8')
 d.text((1253,754),'MUG: '+st['mug_phase'].upper(),font=F16,anchor='ra',fill='#c8d8dc')
 return im
def render_chunk(fs):
 cache={}
 for f in fs:panel(f,mode=1,cache=cache).save(ROOT/'frames'/f'{f:04d}.jpg',quality=91,subsampling=0)
 return fs[0]
def timed_raster(args):
 mode,fs=args;cache={};st=time.process_time();check=0
 for f in fs:
  im=panel(f,mode=mode,cache=cache);check+=sum(im.getpixel((x,y))[0] for x,y in ((640,400),(700,500),(250,500)))
 return time.process_time()-st,check,os.getpid()
def raster_benchmark():
 # Matched contiguous native-resolution 16-frame windows in all eight phases.
 starts=[2.7,12.0,15.4,19.0,23.0,26.0,29.2,34.0]
 chunks=[list(range(round(x*FPS),round(x*FPS)+16)) for x in starts]
 rows=[]
 with mp.get_context('fork').Pool(8) as pool:
  for j in range(4):
   for mode in (j%2,1-j%2):
    c=time.process_time();w=time.perf_counter();rr=pool.map(timed_raster,[(mode,fs) for fs in chunks],chunksize=1)
    v=dict(mode=mode,trial=j,cpu_s=time.process_time()-c+sum(r[0] for r in rr),wall_s=time.perf_counter()-w,checksum=sum(r[1] for r in rr),workers=len({r[2] for r in rr}))
    if j:rows.append(v)
    print('RASTER BENCH',v,flush=True)
 med={}
 for mode in (0,1):
  rs=[v for v in rows if v['mode']==mode];med[str(mode)]={k:float(np.median([v[k] for v in rs])) for k in ('cpu_s','wall_s','workers')}
 return dict(frames=128,window_starts_s=starts,resolution=[1280,800],medians=med,trials=rows,scope='pose and native raster plus labels, no JPEG/encoding; paired 16-frame windows from each phase')
def timed(args):
 mode,fs=args;n={};cache={};st=time.process_time();check=0.
 for f in fs:
  it,*_=pose(f/FPS,mode,cache,n);check+=sum(float(m[0][0,0]) for m in it.values())
 return time.process_time()-st,n,check,os.getpid()
def benchmark():
 checks=0;cache={}
 for f in FR:
  a,*_=pose(f/FPS,0);b,*_=pose(f/FPS,1,cache)
  assert a.keys()==b.keys()
  for k in a:
   for x,y in zip(a[k],b[k]):
    assert np.array_equal(x,y),(f,k,np.max(abs(x-y)));checks+=1
 trials=[];chunks=[list(x) for x in np.array_split(FR,16)]
 with mp.get_context('fork').Pool(8) as pool:
  for j in range(4):
   for mode in (j%2,1-j%2):
    c=time.process_time();w=time.perf_counter();rr=pool.map(timed,[(mode,fs) for fs in chunks],chunksize=1)
    keys=set().union(*(r[1] for r in rr));v=dict(mode=mode,trial=j,cpu_s=time.process_time()-c+sum(r[0] for r in rr),wall_s=time.perf_counter()-w,counts={k:sum(r[1].get(k,0) for r in rr) for k in sorted(keys)},workers=len({r[3] for r in rr}),checksum=sum(r[2] for r in rr))
    if j:trials.append(v)
    print('BENCH',v,flush=True)
 med={}
 for mode in (0,1):
  rs=[v for v in trials if v['mode']==mode];med[str(mode)]={k:float(np.median([v[k] for v in rs])) for k in ('cpu_s','wall_s','workers')};med[str(mode)]['counts']=rs[0]['counts']
 return dict(medians=med,trials=trials,exact_mesh_array_comparisons=checks)
def export(f,path):
 it,*_=pose(f/FPS,1);R.P.reset()
 for k,m in (ENV|it).items():R.P.grp(k);R.P.GROUPS[k].append(m)
 R.P.export(str(path))
if __name__=='__main__':
 if '--preview' in sys.argv:
  print('ROUTE',RAW.tolist(),DIST,ROUTE_INFO,flush=True);qc=validate()
  (OUT/'combined-results.json').write_text(json.dumps(dict(route=RAW.tolist(),smoothed_distance_m=DIST,router=ROUTE_INFO,timeline_s=T,qc=qc,frames=N),indent=2))
  for t in (0,2.7,5,8,10,12,14.5,16,16.8,19.45,21,23.4,25.8,27.4,30,34,36.9):panel(round(t*FPS)).save(ROOT/f'preview-{t}.png')
  sys.exit()
 res=json.loads((OUT/'combined-results.json').read_text());res['benchmark']=benchmark();(OUT/'combined-results.json').write_text(json.dumps(res,indent=2))
 res['raster_benchmark']=raster_benchmark();(OUT/'combined-results.json').write_text(json.dumps(res,indent=2))
 export(round(19.45*FPS),OUT/'combined-pickup-pose.glb')
 start=time.perf_counter()
 with mp.get_context('fork').Pool(8) as pool:
  for f in pool.imap_unordered(render_chunk,[list(range(i,min(i+24,N))) for i in range(0,N,24)],chunksize=1):
   if f%96==0:print('render',f,flush=True)
 rtsec=time.perf_counter()-start
 subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate',str(FPS),'-i',str(ROOT/'frames/%04d.jpg'),'-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-threads','8','-movflags','+faststart',str(OUT/'combined-motion.mp4')],check=True)
 res['render_wall_s']=rtsec;res['encode_wall_s']=time.perf_counter()-start-rtsec;(OUT/'combined-results.json').write_text(json.dumps(res,indent=2))
 panel(round(19.45*FPS)).save(OUT/'combined-pickup.png')
