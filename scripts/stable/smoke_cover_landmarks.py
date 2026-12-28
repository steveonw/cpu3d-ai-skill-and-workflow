"""Self-test for fit_points.py and cover.py with answers that are known. Run: python scripts/stable/smoke_cover_landmarks.py"""
import numpy as np,parts,hard_surface_kit as HK
from fit_points import *;from cover import *
# match by points: a table drawn by a camera we know; the tool must find the sizes back
def table(s):w,d,h,t=s['w'],s['d'],s['h'],s['t'];P={f'foot{a}{b}':(a*w/2,b*d/2,0) for a in(-1,1) for b in(-1,1)};P.update({f'top{a}{b}':(a*w/2,b*d/2,h) for a in(-1,1) for b in(-1,1)});P.update({f'under{a}':(a*w/2,-d/2,h-t) for a in(-1,1)});return P
true=dict(w=1.30,d=.62,h=.74,t=.05);cams=[np.array([35,14,1.,np.log(1700),np.log(3.6),0,0,.35]),np.array([-60,8,0.,np.log(1500),np.log(3.2),0,0,.3])];r=np.random.default_rng(3);S=(1200,900)
V=[View(f'v{i}',S,{k:tuple(project(c,np.array(p,float)[None],S)[0]+r.normal(0,.7,2)) for k,p in table(true).items()},yaw=y) for i,(c,y) in enumerate(zip(cams,(30,-50)))]
s0=dict(w=1.,d=1.,h=.74,t=.1);L=dict(w=(.4,2),d=(.3,2),h=(.4,1),t=(.02,.2));f=fit(table,s0,L,V,fixed=dict(h=.74));e={k:abs(f.settings[k]-true[k]) for k in s0};print(f.report());print('size errors in mm',{k:round(v*1000,1) for k,v in e.items()});assert max(e.values())<.015
# bug regression: wholly missing and partially observed landmarks
import numpy as np
from fit_points import View,fit,project
p={'a':(-1,0,0),'b':(1,0,0),'c':(-1,0,1),'d':(1,0,1),'e':(.2,0,.4),'invisible':(2,0,2)}
c=[0,0,0,np.log(640),np.log(3),0,0,.5]
obs={k:tuple(project(c,[v],(640,480),True)[0]) for k,v in p.items()}
obs['invisible']=(None,None);obs['e']=(obs['e'][0],None)
v=View('regression',(640,480),obs,flat=True,pitch=0)
r=fit(lambda _:p,{},{},[v],tries=1)
assert 'invisible' not in r.errors['regression'] and 'e' in r.errors['regression']
try:fit(lambda _:p,{},{},[View('inadequate',(640,480),{'a':(1,1),'b':(2,2),'c':(3,3),'d':(None,None)})])
except ValueError:pass
else:raise AssertionError('unseen landmark incorrectly satisfies minimum')
print('PASS: hidden landmark not counted; partial landmark retained; inadequate view rejected.')

# cover: a band on a ball
parts.reset();parts.grp('a');parts.ellipsoid((0,0,0),(.1,.1,.1),(1,1,1),N=96,M=64);ball=parts.GROUPS['a'][0][:2];C=Carrier([ball],step=.002,band=.03);full=lambda x,y,z:(.02-np.abs(z))*np.ones(np.broadcast_shapes(x.shape,y.shape,z.shape))
c=C.cover(full,gap=.003,thick=.006);q=np.linalg.norm(c[0],axis=1);print('band between',q.min().round(4),q.max().round(4),'expected .103 to .109');assert SJ.closed(c[1]) and .1015<q.min() and q.max()<.1100
C2=C.add(c);c2=C2.cover(lambda x,y,z:full(x,y,z)-.006,gap=.0005,thick=.005);assert C2.last_clearance['effective_min_gap']>=.00149 and pokes(c,c2,C)[0]==0 and pokes(c,(c2[0]*[.93,.93,1],c2[1]),C)[0]>0;print('second layer over the first: nothing pokes, and a sash that is too small is noticed')
try:C.cover(full,thick=.001);raise SystemExit('should have refused')
except ValueError as x:print('refused:',x)
# drop: a sheet on two crates
cr=[HK.rounded_box_geo((0,0,.2),(.5,.4,.4),.006),HK.rounded_box_geo((.05,.02,.5),(.34,.3,.2),.006)];K=Carrier(cr,step=.006,band=.04);x,y=np.meshgrid(np.linspace(-.55,.6,56),np.linspace(-.5,.5,48),indexing='ij');p,g,_=drop(K,np.stack([x,y,.63+0*x],-1),thick=.006,stiff=.5,steps=160)
u=[covered(b,(p,g)) for b in cr];assert SJ.closed(g) and min(u)>.99 and all(pokes(b,(p,g))[0]==0 for b in cr);print('tarp: crates covered',u,'nothing pokes');print('ALL PASSED')
