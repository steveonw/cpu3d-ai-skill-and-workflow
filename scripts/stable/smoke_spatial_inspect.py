"""Optional regression for named selective inspection and support-envelope fitting."""
import math,json
import numpy as np
import hard_surface_kit as hk
from spatial_inspect import Solid,pose,query,directional_query,support_panel

# Repeat the 56 exact oriented-box fixture poses. Positives/negatives here are
# independent analytic SAT, not labels derived from the sampled field.
p,f=hk.box_geo((0,0,0),(.24,.012,.012))
rod=Solid('rod',p,f,step=.002,band=.022)
def sat(a,b):
 p=a.world(a.s.p);q=b.world(b.s.p)
 axes=[*a.R.T,*b.R.T,*[np.cross(x,y) for x in a.R.T for y in b.R.T]]
 margins=[]
 for x in axes:
  n=np.linalg.norm(x)
  if n<1e-9:continue
  x=x/n;u,v=p@x,q@x;margins.append(min(u.max(),v.max())-max(u.min(),v.min()))
 return min(margins)
rng=np.random.default_rng(20270102);pairs=[]
for i in range(32):
 b=pose(rod,hk.rotation('z',rng.uniform(.65,2.45)),(rng.uniform(-.083,.083),rng.uniform(-.045,.045),rng.uniform(-.007,.007)))
 pairs.append((pose(rod),b))
for i in range(24):
 R=hk.rotation('z',rng.uniform(.25,1.3));pairs.append((pose(rod,R),pose(rod,R,R[:,1]*rng.uniform(.014,.042)+R[:,0]*rng.uniform(-.07,.07))))
truth=[sat(a,b)>1e-9 for a,b in pairs]
sparse=[query(a,b,adaptive=False) for a,b in pairs];refined=[query(a,b) for a,b in pairs]
def count(rows):return sum(x['status']=='HIT' for x in rows)
assert sum(truth)==32 and count(sparse)==17 and count(refined)==32
assert all(row['status']!='HIT' for row,t in zip(refined,truth) if not t)
miss=next((a,b) for (a,b),r,s in zip(pairs,refined,sparse) if r['status']=='HIT' and s['status']!='HIT')
assert query(*miss,budget=0)['status']=='INDETERMINATE'
assert query(*miss,budget=0)['budget_exhausted']
assert query(pose(rod),pose(rod,t=(1,0,0)))['status']=='CLEAR_BY_BOUNDS'
src=Solid('source only',p,f,step=.002,band=.022,make_grid=False)
a,b=pose(src),pose(rod,hk.rotation('z',math.pi/2))
assert directional_query(a,b)['status']=='HIT'
assert directional_query(b,a)['status']=='INDETERMINATE'
assert query(a,b)['status']=='HIT'
assert query(a,b,threshold=.022)['status']=='INDETERMINATE'
try:pose(rod,np.diag([2.,1.,1.]));raise AssertionError('scale should be rejected')
except ValueError:pass
assert not rod.p.flags.writeable and not a.R.flags.writeable
assert a.s is src and b.s is rod
# Actual carrier surface samples from two box-like supports; panel starts low.
x=np.linspace(-.08,.08,9);y=np.linspace(-.1,.1,11)
grid=np.stack(np.meshgrid(x,y),-1);grid=np.concatenate([grid,np.zeros((*grid.shape[:2],1))],2)
lv=np.array([[i,j,.025+.01*np.cos(j*20)] for i in x for j in y])
g,sh=support_panel(grid,lv,(0,1,0),(0,0,1),window=.03,lateral_window=.03,gap=.01,chunk=7)
assert np.all(sh>=0) and np.all(g[:,:,2]>=lv[:,2].max()-.02)
assert np.allclose(g[:,:,:2],grid[:,:,:2]) and not np.any(grid[:,:,2])
lq=lv[:,1];ln=lv[:,2]
for old,new in zip(grid.reshape(-1,3),g.reshape(-1,3)):
 mask=(abs(lq-old[1])<.03)&(abs(lv[:,0]-old[0])<.03)
 if mask.any():assert new[2]>=ln[mask].max()+.01-1e-12
g2,sh2=support_panel(grid,lv,(0,1,0),(0,0,1),window=.03,lateral_window=.03,gap=.01,chunk=10000)
assert np.array_equal(g,g2) and np.array_equal(sh,sh2)
print(json.dumps(dict(cases=len(pairs),truth_hits=int(sum(truth)),sparse_hits=count(sparse),adaptive_hits=count(refined),false_hits=0,missing_field_and_budget='OK',support_panel='OK',max_shift_m=float(sh.max()),grid_bytes=rod.info()['grid_bytes'])))
