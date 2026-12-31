"""Isolated seated-action joint-space CPU3D test; no changes to installed skill."""
import os
for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[n]='1'
import sys, math, time, json, heapq, multiprocessing as mp
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
S=Path(os.environ.get('CPU3D_SKILL',str(Path.home()/'.codex/skills/remote-skills/skill-6b263889898c8191a8ebe1cc16e93fe0')))
sys.path.insert(0,str(S/'scripts/stable'))
import motion_math as M
from scene_assembly import BoxIndex, attached_translation
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'deliver';OUT.mkdir(exist_ok=True)
FPS=24;N=192;ANGLES=np.deg2rad(np.arange(-180,180,5.));K=len(ANGLES);ZI=K//2
# +X actor left, -Y forward. Meters.
def box(c,s):
 c=np.array(c);s=np.array(s)/2;return np.r_[c-s,c+s]
FURN={
 'table top':box([0,-.75,.757],[1.28,.80,.046]),
 'table far left leg':box([.58,-1.10,.367],[.065,.065,.734]),
 'table far right leg':box([-.58,-1.10,.367],[.065,.065,.734]),
 'table near left leg':box([.58,-.43,.367],[.065,.065,.734]),
 'seat':box([0,.20,.436],[.49,.27,.048]),
 'chair front left leg':box([.213,.09,.211],[.043,.043,.422]),
 'chair front right leg':box([-.213,.09,.211],[.043,.043,.422]),
 'chair rear left leg':box([.213,.30,.211],[.043,.043,.422]),
 'chair rear right leg':box([-.213,.30,.211],[.043,.043,.422]),
 'chair back':box([0,.33,.80],[.49,.055,.57]),
}
# obstacle-defined scene configuration. Preflight chooses positions; all variants share.
EXTRA={
 'table near right leg':box([-.12,-.48,.367],[.045,.045,.734]),
 'cup pillar outer':box([.355,-.38,.86],[.04,.04,.16]),
 'cup pillar inner':box([.055,-.56,.94],[.04,.04,.322])
}
CUP0=np.array([.17,-.56,.780]);GRIP=np.array([.070,.01,.087])
BALL0=np.array([-.22,-.79,.075]);BALL_R=.075;TOE=.175
def sm(u):
 u=np.clip(u,0,1);return u*u*u*(10+u*(-15+6*u))
def key(t,rows):
 ts=[r[0] for r in rows]
 i=max(0,min(len(rows)-2,np.searchsorted(ts,t,side='right')-1))
 t0,*a=rows[i];t1,*b=rows[i+1]
 return np.array(a)+(np.array(b)-a)*sm((t-t0)/(t1-t0))
ARM_REST=[.32,-.15,.825];ARM_HIGH=[.26,-.25,1.045];ARM_GRIP=CUP0+GRIP;ARM_LIFT=ARM_GRIP+np.array([0,.015,.15])
ARM_ROWS=[(0,*ARM_REST),(.5,*ARM_REST),(1.25,*ARM_HIGH),(2.75,*ARM_GRIP),(3.02,*ARM_GRIP),(4.0,*ARM_LIFT),(5.15,*ARM_LIFT),(6.05,*ARM_GRIP),(6.30,*ARM_GRIP),(7.1,*ARM_HIGH),(7.7,*ARM_REST),(8,*ARM_REST)]
LEG_REST=[-.22,-.35,.10]
LEG_ROWS=[(0,*LEG_REST),(1.35,*LEG_REST),(2.0,-.22,-.32,.135),(2.9,-.22,-.54,.10),(3.36,-.22,-.63,.10),(3.70,-.22,-.60,.145),(4.65,*LEG_REST),(8,*LEG_REST)]
OTHER_ARM_ROWS=[(0,-.32,-.15,.825),(.55,-.32,-.15,.825),(1.2,-.33,-.25,1.04),(1.9,-.32,-.42,.865),(6.15,-.32,-.42,.865),(7.0,-.33,-.25,1.04),(7.7,-.32,-.15,.825),(8,-.32,-.15,.825)]
OTHER_LEG_ROWS=[(0,.19,-.35,.10),(.65,.19,-.35,.10),(1.2,.25,-.39,.135),(1.6,.25,-.39,.10),(6.4,.25,-.39,.10),(7.0,.19,-.35,.135),(7.5,.19,-.35,.10),(8,.19,-.35,.10)]
def limb(name,o,l1,l2,pref,r1,r2,normals,low,rows):
 return dict(name=name,o=np.array(o),l1=l1,l2=l2,pref=np.array(pref),r1=r1,r2=r2,norms=np.array(normals),low=np.array(low),rows=rows)
LIMBS=[
 limb('left reaching arm',[.227,.015,1.11],.318,.335,[.62,.12,-1],.057,.049,[[1,0,0],[0,-1,0],[0,0,-1]],[-.045,-.17,-.11],ARM_ROWS),
 limb('right kicking leg',[-.12,.035,.575],.425,.415,[-.10,-1,.28],.073,.058,[[-1,0,0],[0,-1,0],[0,0,1]],[-.035,.055,-.30],LEG_ROWS),
 limb('right bracing arm',[-.227,.015,1.11],.318,.335,[-.62,.12,-1],.057,.049,[[-1,0,0],[0,-1,0],[0,0,-1]],[-.045,-.17,-.11],OTHER_ARM_ROWS),
 limb('left support leg',[.12,.035,.575],.425,.415,[.10,-1,.28],.073,.058,[[1,0,0],[0,-1,0],[0,0,1]],[-.035,.055,-.30],OTHER_LEG_ROWS)
]
LIMBS[0]['planning_pad']=.006
FLEX=math.radians(145)
def target(l,t):return key(t,l['rows'])
def circle(l,w):
 o=l['o'];a=l['l1'];b=l['l2'];d=w-o;r=np.linalg.norm(d)
 rmin=math.sqrt(a*a+b*b+2*a*b*math.cos(FLEX))
 if not(rmin-1e-9<=r<=a+b+1e-9):return None
 u=d/r;x=(a*a-b*b+r*r)/(2*r);h=math.sqrt(max(0,a*a-x*x))
 v=l['pref']-(l['pref']@u)*u;v/=np.linalg.norm(v);q=np.cross(u,v)
 return o+x*u,h,v,q
def pole(c,a):return np.cos(a)*c[2]+np.sin(a)*c[3]
def grid(c):return c[0]+c[1]*(np.cos(ANGLES)[:,None]*c[2]+np.sin(ANGLES)[:,None]*c[3])
def walls(l,e):return np.all((e-l['o'])@l['norms'].T>=l['low']-1e-10,axis=-1)
def hits(a,b,lo,hi):
 # broadcasting slabs; a/b (...,3), lo/hi (...,3).
 d=b-a;d=np.where(abs(d)<1e-12,1e-12,d);x=(lo-a)/d;y=(hi-a)/d
 return np.maximum(0,np.minimum(x,y).max(-1))<=np.minimum(1,np.maximum(x,y).min(-1))
def furniture():return FURN|EXTRA
def index():
 idx=BoxIndex(.28,3)
 for n,b in furniture().items():idx.add(n,b)
 return idx
INDEX=None
def valid_proxy(l,w,e,idx):
 # Vectorized slab tests against stable BoxIndex candidates covering the whole row.
 if len(e)==0:return np.zeros(0,bool)
 a=np.broadcast_to(l['o'],e.shape);b=np.broadcast_to(w,e.shape);ok=np.ones(len(e),bool)
 for u,v,r in ((a,e,l['r1']),(e,b,l['r2'])):
  extent=np.r_[np.minimum(u.min(0),v.min(0))-r,np.maximum(u.max(0),v.max(0))+r]
  cand=idx.candidates(extent)
  if not cand:continue
  boxes=np.array([idx.boxes[j] for j in cand])
  h=hits(u[:,None,:],v[:,None,:],boxes[None,:,:3]-r,boxes[None,:,3:]+r)
  ok&=~h.any(1)
 # Floor and range.
 ok&=(e[:,2]>=l['r1']) & (w[2]>=l['r2'])
 return ok
def preflight(l,boxes):
 W=np.array([target(l,i/FPS) for i in range(N)])
 circles=[circle(l,w) for w in W]
 if any(c is None for c in circles):return None,None,None
 E=np.stack([grid(c) for c in circles]);valid=walls(l,E)
 for a,b,r in [(l['o'],E,l['r1']),(E,W[:,None,:],l['r2'])]:
  for n,bb in boxes.items():valid &= ~hits(a,b,bb[:3]-r,bb[3:]+r)
 return valid,W,E
def pathfind(valid):
 if not valid[0,ZI] or not valid[-1,ZI]:return None,0
 n,k=valid.shape;cost=np.full((n,k),np.inf);prev=np.full((n,k),-1,np.int16);cost[0,ZI]=0;heap=[(n-1,0.,0,ZI)];nodes=0
 penalty=.065*(np.abs(np.rad2deg(ANGLES))/5)**2
 while heap:
  _,g,i,j=heapq.heappop(heap)
  if g>cost[i,j]+1e-10:continue
  nodes+=1
  if i==n-1 and j==ZI:
   seq=[j]
   for t in range(i,0,-1):j=int(prev[t,j]);seq.append(j)
   return ANGLES[np.array(seq[::-1])],nodes
  if i==n-1:continue
  for dj in (0,-1,1,-2,2):
   j1=(j+dj)%k
   if not valid[i+1,j1]:continue
   gg=g+1+penalty[j1]+.5*dj*dj
   if gg<cost[i+1,j1]-1e-10:
    cost[i+1,j1]=gg;prev[i+1,j1]=j;heapq.heappush(heap,(gg+n-2-i,gg,i+1,j1))
 return None,nodes
def check(l,angles,idx=None,sub=2):
 if idx is None:idx=index()
 bad=0;unreach=0;maxerr=0
 for f in np.arange((N-1)*sub+1)/sub:
  w=target(l,f/FPS);c=circle(l,w)
  if c is None:unreach+=1;continue
  a=np.interp(f,np.arange(N),np.unwrap(angles));e,end,_,di=M.solve2(l['o'],w,l['l1'],l['l2'],pole(c,a),flex_max=FLEX)
  bad+=int(not walls(l,e) or not valid_proxy(l,w,e[None,:],idx)[0]);maxerr=max(maxerr,float(di['residual']))
 return dict(bad_samples=bad,unreachable=unreach,max_wrist_or_ankle_error_mm=1000*maxerr,samples=(N-1)*sub+1)
def smooth_path(l,a):
 if a is None:return None,None
 for sig in (3.0,2.0,1.0,0.0):
  b=gaussian_filter1d(np.unwrap(a),sig,mode='nearest') if sig else a.copy()
  b[[0,-1]]=0
  chk=check(l,b)
  if not(chk['bad_samples'] or chk['unreachable']):return b,sig
 return None,None
if __name__=='__main__' and '--preflight' in sys.argv:
 for l in LIMBS:
  p=l.copy();p['r1']+=l.get('planning_pad',0);p['r2']+=l.get('planning_pad',0)
  v,W,E=preflight(p,furniture())
  if v is None:print(l['name'],'unreachable');continue
  a,n=pathfind(v);b,sig=smooth_path(l,a)
  print(l['name'],'initial/final',v[0,ZI],v[-1,ZI],'direct fails',int((~v[:,ZI]).sum()),'empty rows',int((~v.any(1)).sum()),'path',a is not None,'smooth',sig,'excursion',None if b is None else np.abs(np.rad2deg(b)).max())
  if a is None:
   print('bad t',np.flatnonzero(~v.any(1))[:20]/FPS)
   for name,bb in furniture().items():
    vv,_,_=preflight(l,{name:bb})
    print(name,int((~vv[:,ZI]).sum()),int((~vv.any(1)).sum()),vv[0,ZI])

def eval_row(args):
 mode,li,i=args;st=time.process_time()
 global INDEX
 if INDEX is None:INDEX=index()
 l=LIMBS[li];w=target(l,i/FPS);c=circle(l,w);ok=np.zeros(K,bool);ni=0;wall_ct=0
 if c is not None:
  if mode=='direct':inds=np.array([ZI])
  elif mode=='full':inds=np.arange(K)
  else:
   pred=grid(c);inds=np.flatnonzero(walls(l,pred))
  if mode=='analytic':E=pred[inds]
  else:
   poles=np.cos(ANGLES[inds])[:,None]*c[2]+np.sin(ANGLES[inds])[:,None]*c[3]
   E=np.stack([M.solve2(l['o'],w,l['l1'],l['l2'],p,flex_max=FLEX)[0] for p in poles]) if len(inds) else np.empty((0,3))
   ni=len(inds)
  valid=walls(l,E);wall_ct=int(valid.sum())
  inds=inds[valid];E=E[valid]
  if len(inds):
   p=l.copy();p['r1']+=l.get('planning_pad',0);p['r2']+=l.get('planning_pad',0)
   ok[inds]=valid_proxy(p,w,E,INDEX)
 return li,i,ok,ni,wall_ct,time.process_time()-st,os.getpid()
def mode_plan(pool,mode):
 start=time.perf_counter();cpu0=time.process_time()
 directrows=None;rows=[];maskd={};routes={};sigmas={};visits={};checks={}
 if mode=='adaptive':
  directrows=pool.map(eval_row,[('direct',li,i) for li in range(len(LIMBS)) for i in range(N)],chunksize=4)
  rows+=directrows
  for li,l in enumerate(LIMBS):
   aa=np.zeros(N);v=check(l,aa)
   if v['bad_samples']==0 and v['unreachable']==0:routes[li]=aa;checks[li]=v;sigmas[li]=0;visits[li]=0
  pending=[li for li in range(len(LIMBS)) if li not in routes]
  rr=pool.map(eval_row,[('analytic',li,i) for li in pending for i in range(N)],chunksize=4)
 else:rr=pool.map(eval_row,[(mode,li,i) for li in range(len(LIMBS)) for i in range(N)],chunksize=4)
 rows+=rr
 for li,l in enumerate(LIMBS):
  if li in routes:continue
  mat=np.array([r[2] for r in rr if r[0]==li]);maskd[li]=mat
  if mode=='direct':a=np.zeros(N);sig=0;nodes=0
  else:
   a,nodes=pathfind(mat);a,sig=smooth_path(l,a)
  routes[li]=a;sigmas[li]=sig;visits[li]=nodes
  checks[li]=check(l,a) if a is not None else None
 elapsed=time.perf_counter()-start;parent=time.process_time()-cpu0;worker=sum(r[5] for r in rows)
 return dict(mode=mode,wall_s=elapsed,parent_cpu_s=parent,worker_cpu_s=worker,cpu_s=parent+worker,worker_count=len(set(r[6] for r in rows)),candidate_IK=sum(r[3] for r in rows),candidate_legal=sum(r[4] for r in rows),candidate_rows=len(rows),graph_nodes=sum(visits.values()),routes=routes,checks=checks,mask=maskd,smoothing=sigmas)
def report_entry(r):
 return {k:v for k,v in r.items() if k not in ('routes','mask')}|{'valid_limbs':sum(v is not None and not(v['bad_samples'] or v['unreachable']) for v in r['checks'].values()),'max_joint_swivel_deg':{str(i):None if a is None else float(np.max(np.abs(np.rad2deg(a)))) for i,a in r['routes'].items()}}
def benchmark(rounds=3):
 trials=[];saved={};modes=['direct','full','pruned','analytic','adaptive']
 with mp.get_context('fork').Pool(8) as pool:
  for mode in modes:mode_plan(pool,mode)
  for i in range(rounds):
   for mode in modes[i%len(modes):]+modes[:i%len(modes)]:
    r=mode_plan(pool,mode);trials.append(report_entry(r));saved[mode]=r
    print(mode,i,'cpu',round(r['cpu_s'],3),'wall',round(r['wall_s'],3),'IK',r['candidate_IK'],'valid',trials[-1]['valid_limbs'],flush=True)
 for mode in ('pruned','analytic'):
  for li in range(len(LIMBS)):
   assert np.array_equal(saved[mode]['mask'][li],saved['full']['mask'][li])
   assert np.array_equal(saved[mode]['routes'][li],saved['full']['routes'][li])
 for li in range(len(LIMBS)):
  assert np.array_equal(saved['adaptive']['routes'][li],saved['full']['routes'][li])
  assert saved['adaptive']['routes'][li] is not None
 report=dict(frames=N,fps=FPS,angles=K,affinity=sorted(os.sched_getaffinity(0)),trials=trials,limb_names=[l['name'] for l in LIMBS],furniture={k:v.tolist() for k,v in furniture().items()},modes={})
 for mode in modes:
  t=[r for r in trials if r['mode']==mode];r=report_entry(saved[mode])
  for k in ('cpu_s','wall_s','parent_cpu_s','worker_cpu_s'):r['median_'+k]=float(np.median([x[k] for x in t]))
  report['modes'][mode]=r
 np.savez_compressed(OUT/'seated-plans.npz',direct=np.stack([saved['direct']['routes'][li] for li in range(len(LIMBS))]),planned=np.stack([saved['adaptive']['routes'][li] for li in range(len(LIMBS))]),full=np.stack([saved['full']['routes'][li] for li in range(len(LIMBS))]))
 (OUT/'seated-results.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__' and '--plan' in sys.argv:benchmark()
