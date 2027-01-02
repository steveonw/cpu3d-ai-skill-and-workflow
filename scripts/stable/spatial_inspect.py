"""Optional selective spatial inspection, not a collision solver.
HIT: sampled negative depth exceeds threshold. CLEAR_BY_BOUNDS: disjoint world bounds.
INDETERMINATE: all other cases, including missing fields, near contacts and budget limits.
Reuse local closed Carrier for unchanged rigid geometry; deformed source needs no field.
Distances are in author-space metres, clipped to field band. No continuous guarantee.
"""
import time
import numpy as np
from dataclasses import dataclass
I=np.eye(3)
def points(p,f):
 tr=p[f];e=(tr+np.roll(tr,1,axis=1))/2
 return np.unique(np.round(np.concatenate([p,tr.mean(1),e.reshape(-1,3)]),9),axis=0)
class Solid:
 """Local triangle surface and optional closed Carrier field; construct anew for changed shape."""
 def __init__(self,name,p,f,step=.004,band=.036,make_grid=True):
  self.name=str(name);self.p=np.array(p,float,copy=True);raw=np.asarray(f)
  if not np.issubdtype(raw.dtype,np.integer):raise ValueError("integer triangle indices required")
  self.f=np.array(raw,np.int64,copy=True)
  if self.p.ndim!=2 or self.p.shape[1]!=3 or not len(self.p) or not np.isfinite(self.p).all():raise ValueError("finite nonempty Nx3 vertices required")
  if self.f.ndim!=2 or self.f.shape[1]!=3 or not len(self.f) or self.f.min()<0 or self.f.max()>=len(self.p):raise ValueError("nonempty indexed triangles required")
  self.step=float(step);self.band=float(band)
  if not np.isfinite([self.step,self.band]).all() or self.step<=0 or self.band<=0:raise ValueError("positive finite metre step and band required")
  self.tri=self.p[self.f];self.lo=self.p.min(0);self.hi=self.p.max(0)
  self.probes=points(self.p,self.f);self.car=None;self.build_s=0.
  for x in (self.p,self.f,self.tri,self.lo,self.hi,self.probes):x.setflags(write=False)
  if make_grid:
   import cover
   t=time.perf_counter();self.car=cover.Carrier([(self.p,self.f)],step=self.step,band=self.band);self.build_s=time.perf_counter()-t
 def info(self):return dict(name=self.name,grid_bytes=self.car.d.nbytes if self.car is not None else 0,grid_build_s=self.build_s,step_m=self.step,triangles=len(self.f),probe_bytes=self.probes.nbytes)
@dataclass(frozen=True)
class Pose:
 """Proper rigid transform, author coordinates; one Solid may be shared across poses."""
 s:Solid
 R:np.ndarray
 t:np.ndarray
 def __post_init__(self):
  R=np.array(self.R,float,copy=True);t=np.array(self.t,float,copy=True)
  if R.shape!=(3,3) or t.shape!=(3,) or not np.isfinite(R).all() or not np.isfinite(t).all() or not np.allclose(R.T@R,I,rtol=0,atol=1e-6) or abs(np.linalg.det(R)-1)>1e-6:raise ValueError("proper finite rigid rotation and translation required; rebuild scaled shape")
  R.setflags(write=False);t.setflags(write=False);object.__setattr__(self,"R",R);object.__setattr__(self,"t",t)
 def local_to(self,target,p):
  return (p@self.R.T+self.t-target.t)@target.R
 def world(self,p):return p@self.R.T+self.t
 def box(self):
  p=self.world(self.s.p);return p.min(0),p.max(0)
def pose(s,R=None,t=(0,0,0)):return Pose(s,I if R is None else R,t)
def bbox_overlap(a,b):
 al,ah=a.box();bl,bh=b.box();return bool(np.all(np.minimum(ah,bh)>=np.maximum(al,bl)-1e-12))
def init_result():return dict(probes=0,refined=0,levels=0,budget_exhausted=False,min_m=None,witness=None,direction=None)
def eval_points(a,b,q,r,threshold,refined=False):
 if not len(q):return False
 c=b.s.car
 if c is None:return False
 valid=((q>=c.lo)&(q<=c.lo+(c.shape-1)*c.step)).all(1);q=q[valid]
 if not len(q):return False
 d=c.depth(q);k=int(np.argmin(d));m=float(d[k])
 r['probes']+=len(d)
 if refined:r['refined']+=len(d)
 if r['min_m'] is None or m<r['min_m']:
  r['min_m']=m;r['direction']=a.s.name+' -> '+b.s.name;r['witness']=b.world(q[k:k+1])[0].tolist()
 return m < -threshold
def prune(tr,lo,hi):return tr[((tr.max(1)>=lo)&(tr.min(1)<=hi)).all(1)]
def split4(tr):
 a,b,c=tr[:,0],tr[:,1],tr[:,2];ab=(a+b)/2;bc=(b+c)/2;ca=(c+a)/2
 return np.concatenate([np.stack(x,axis=1) for x in ((a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca))])
def adaptive_direction(a,b,r,threshold,budget=10000,max_depth=8,spacing_factor=1.6):
 # Restrict subdivision to triangles whose target-local bounds overlap actual target bounds.
 # Base samples already include corners, edge midpoints and centroids of original triangles.
 tr=a.local_to(b,a.s.tri.reshape(-1,3)).reshape(-1,3,3)
 lo=b.s.lo-threshold;hi=b.s.hi+threshold
 tr=prune(tr,lo,hi);spacing=b.s.step*spacing_factor;used=0
 for level in range(max_depth):
  if not len(tr):return False
  longest=np.linalg.norm(tr-np.roll(tr,1,axis=1),axis=2).max(1);tr=tr[longest>spacing]
  if not len(tr):return False
  if len(tr)>budget: # bounded work, unresolved remains indeterminate
   r['budget_exhausted']=True;return False
  tr=prune(split4(tr),lo,hi)
  if not len(tr):return False
  q=np.concatenate([tr.mean(1),((tr+np.roll(tr,1,axis=1))/2).reshape(-1,3)])
  q=q[((q>=lo)&(q<=hi)).all(1)]
  q=np.unique(np.round(q,9),axis=0);left=budget-used
  if len(q)>left:
   r['budget_exhausted']=True
   if left<=0:return False
   q=q[np.linspace(0,len(q)-1,left).astype(int)]
  used+=len(q);r['levels']=max(r['levels'],level+1)
  if eval_points(a,b,q,r,threshold,True):return True
  if used>=budget:
   r['budget_exhausted']=True;return False
 if len(tr):r['budget_exhausted']=True
 return False
def _settings(threshold,budget):
 if not np.isfinite(threshold) or threshold<0:raise ValueError("finite nonnegative penetration threshold required")
 if isinstance(budget,(bool,np.bool_)) or not isinstance(budget,(int,np.integer)) or budget<0:raise ValueError("nonnegative integer refinement budget required")

def directional_query(a,b,threshold=.002,adaptive=True,budget=10000):
 """Check actual source a samples against target b's closed field. No proof of clearance inside overlapping bounds."""
 _settings(threshold,budget);r=init_result()
 if not bbox_overlap(a,b):return r|{'status':'CLEAR_BY_BOUNDS','stage':'bounds'}
 if b.s.car is None or threshold>=b.s.band:return r|{'status':'INDETERMINATE','stage':'field_unavailable_or_band'}
 if eval_points(a,b,a.local_to(b,a.s.probes),r,threshold):return r|{'status':'HIT','stage':'base'}
 if adaptive and adaptive_direction(a,b,r,threshold,budget):return r|{'status':'HIT','stage':'refined'}
 return r|{'status':'INDETERMINATE','stage':'refined' if adaptive else 'base'}

def query(a,b,threshold=.002,adaptive=True,budget=10000):
 """Bidirectional query with at most budget extra probes per direction; one or both fields optional."""
 _settings(threshold,budget);r=init_result()
 if not bbox_overlap(a,b):return r|{'status':'CLEAR_BY_BOUNDS','stage':'bounds'}
 usable=[(x,y) for x,y in ((a,b),(b,a)) if y.s.car is not None and threshold<y.s.band]
 if not usable:return r|{'status':'INDETERMINATE','stage':'field_unavailable_or_band'}
 for x,y in usable:
  if eval_points(x,y,x.local_to(y,x.s.probes),r,threshold):return r|{'status':'HIT','stage':'base'}
 if adaptive:
  for x,y in usable:
   if adaptive_direction(x,y,r,threshold,budget):return r|{'status':'HIT','stage':'refined'}
 return r|{'status':'INDETERMINATE','stage':'refined' if adaptive else 'base'}

def support_panel(grid,carrier_vertices,longitudinal,outward,window=.046,lateral_window=.065,gap=.017,smooth=1.3,chunk=64):
 """Shift panel rows outward to a sampled local support envelope; return (new_grid, row_shifts).
 Same author-space points, orthogonal longitudinal/outward directions; gap includes desired shell margin.
 Not a cloth solver: local vertex sampling may miss between-vertex surfaces and unsupported regions.
 """
 from scipy.ndimage import gaussian_filter1d
 g=np.asarray(grid,float);lv=np.asarray(carrier_vertices,float);v=np.asarray(longitudinal,float);n=np.asarray(outward,float)
 if g.ndim!=3 or g.shape[-1]!=3 or min(g.shape[:2])<2 or lv.ndim!=2 or lv.shape[1]!=3 or not len(lv) or not np.isfinite(g).all() or not np.isfinite(lv).all():raise ValueError("finite panel rows and carrier vertices required")
 if v.shape!=(3,) or n.shape!=(3,) or not np.isfinite([v,n]).all() or min(np.linalg.norm(v),np.linalg.norm(n))<1e-12:raise ValueError("nonzero finite panel directions required")
 v=v/np.linalg.norm(v);n=n/np.linalg.norm(n)
 if abs(v@n)>1e-6:raise ValueError("longitudinal and outward directions must be orthogonal")
 if not np.isfinite([window,lateral_window,gap,smooth]).all() or min(window,lateral_window)<=0 or min(gap,smooth)<0 or isinstance(chunk,bool) or int(chunk)!=chunk or chunk<1:raise ValueError("positive windows/chunk, nonnegative gap/smoothing required")
 lateral=np.cross(v,n);flat=g.reshape(-1,3);lq=lv@v;ln=lv@n;lx=lv@lateral;fq=flat@v;fn=flat@n;fx=flat@lateral
 shifts=np.zeros(len(flat))
 # Limit temporary point-pair matrix; preserve exact sampled maximum for every point.
 chunk=min(int(chunk),max(1,2000000//len(lv)))
 for j in range(0,len(flat),chunk):
  sl=slice(j,j+chunk)
  mask=(np.abs(fq[sl,None]-lq[None,:])<window)&(np.abs(fx[sl,None]-lx[None,:])<lateral_window)
  support=np.max(np.where(mask,ln[None,:],-np.inf),axis=1)
  shifts[sl]=np.maximum(0,support+gap-fn[sl])
 shifts=shifts.reshape(g.shape[:2]).max(1)
 if smooth>0:shifts=np.maximum(shifts,gaussian_filter1d(shifts,smooth))
 return g+shifts[:,None,None]*n,shifts
