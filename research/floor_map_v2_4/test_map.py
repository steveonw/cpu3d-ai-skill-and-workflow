"""Independent FloorMap lab: original router vs object/part AABBs vs triangle-map.
No production writes. Test-only fixtures; distances validated against actual OBB solids."""
import os,sys,math,time,json,multiprocessing as mp
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
from scipy.ndimage import label
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'deliver';OUT.mkdir(exist_ok=True)
SK=Path(os.environ.get('CPU3D_SKILL',Path.home()/'.codex/skills/remote-skills/skill-6b263889898c8191a8ebe1cc16e93fe0'))
sys.path.insert(0,str(SK/'scripts/stable'))
from scene_assembly import FootprintRouter
from motion_adaptive import prepare_route
from motion_math import box_arrays
from floor_map_claude import FloorMap
from floor_map_candidate import FloorMap as Candidate, mesh_digest
from PIL import Image,ImageDraw,ImageFont
R=.29; CELL=.05; STEP=.14; LOW=.10; HIGH=1.75; SAMPLE=.035; MAX_NODES=16000
def rot(a):
 c,s=math.cos(a),math.sin(a);return np.array([[c,-s],[s,c]])
def part(name,group,xy,sz,z,yaw=0.):
 p,f=box_arrays([0,0,z],sz);p[:,:2]=p[:,:2]@rot(yaw).T+xy
 return dict(name=name,group=group,xy=np.array(xy),size=np.array(sz),z=z,yaw=yaw,p=p,f=f)
def chair(group,xy,yaw):
 def b(name,local,size,z):return part(name,group,np.array(xy)+rot(yaw)@local,size,z,yaw)
 return [b('seat',[0,0],[.45,.45,.07],.46),b('back',[0,.20],[.46,.055,.55],.75)]+[b('leg',[x,y],[.052,.052,.43],.215) for x in [-.185,.185] for y in [-.185,.185]]
def table(group,xy,yaw):
 def b(name,local,size,z):return part(name,group,np.array(xy)+rot(yaw)@local,size,z,yaw)
 return [b('tabletop',[0,0],[1.24,.8,.08],.75)]+[b('leg',[x,y],[.085,.085,.71],.355) for x in [-.51,.51] for y in [-.30,.30]]
def scene(name,bounds,parts,queries):
 return dict(name=name,bounds=np.array(bounds,float),parts=parts,queries=queries)
def q(name,a,b,expect='exact'):return dict(name=name,a=list(a),b=list(b),expect=expect)
# Two angled long walls leave a genuine diagonal passage, hidden by their AABBs.
normal=np.array([-.70710678,.70710678]); diag=np.array([.70710678,.70710678])
p=[part('angled wall '+str(i),'wall'+str(i),normal*i*.52,[4.5,.18,1.8],.9,math.pi/4) for i in [-1,1]]
angled=scene('Diagonal corridor',[-3.5,-3.5,3.5,3.5],p,[q('through diagonal opening',-diag*3.5,diag*3.5),q('reverse diagonal',diag*3.5,-diag*3.5),q('inside diagonal lane',-diag*1.5,diag*1.5),q('around outside',[-2.75,1.9],[2.75,-1.9])])
p=[part('wall lower','lower',[0,-1.87],[.18,2.86,1.8],.9),part('wall upper','upper',[0,1.87],[.18,2.86,1.8],.9)]
# bounds extend to the room walls. Clear passage between -0.44 and +0.44.
gap=scene('Doorway',[-3.2,-3.3,3.2,3.3],p,[q('straight doorway',[-2,0],[2,0]),q('offset entry',[-2.2,-1.3],[2.2,1.3]),q('reverse offset',[2.2,-1.3],[-2.2,1.3])])
# Tavern: four independent table/chair groups, bar and counter. Queries sampled from
# geometrically clear predeclared waypoints (not picked by candidate performance).
p=[]
for i,(xy,a) in enumerate([([-2.35,-1.4],.48),([.75,-1.35],-.52),([-2.30,1.35],-.66),([.80,1.35],.62)]):
 p+=table('table'+str(i),xy,a)
 for s in [-1,1]:p+=chair('chair'+str(i)+str(s),np.array(xy)+rot(a)@np.array([0,s*.72]),a+(math.pi if s<0 else 0))
p+=[part('bar','bar',[3.27,.05],[.68,3.5,1.12],.56),part('barrel storage','storage',[-3.75,0],[.50,1.1,1.1],.55)]
way=[[-3.9,-2.8],[-.80,-2.8],[2.4,-2.8],[-3.8,2.8],[-.8,2.8],[2.4,2.8],[-.78,.05],[2.13,.05],[-2.25,.00]]
pairs=[(0,1),(0,2),(0,3),(0,4),(0,5),(0,6),(0,7),(0,8),(1,3),(1,4),(1,5),(1,6),(1,7),(2,3),(2,4),(2,5),(2,6),(2,7),(3,4),(3,5),(3,6),(4,7),(6,8)]
tavern=scene('Tavern',[-4.4,-3.4,4.4,3.4],p,[q(f'route {i+1:02}',way[a],way[b]) for i,(a,b) in enumerate(pairs)])
p=[part('full height wall','wall',[0,0],[.18,6.0,2.4],1.2)]
blocked=scene('Closed wall',[-3,-3,3,3],p,[q('opposite side',[-1.8,0],[1.8,0],'blocked'),q('same side',[-1.8,-2],[-1.8,2])])
p=[part('Tall solid block','block',[0,0],[1.6,1.8,2.4],1.2)]
block=scene('Solid and invalid endpoint',[-3,-3,3,3],p,[q('walk around solid',[-2,0],[2,0]),q('goal inside solid',[-2,0],[0,0],'blocked'),q('start inside solid',[0,0],[2,0],'blocked'),q('both points inside solid',[-.32,0],[.32,0],'blocked')])
# Non-axis-aligned tall frame/wall ring: one connected closed mesh with genuine
# opening (a courtyard). An independent union of four oriented box volumes is ground truth.
def frame_mesh(outer,inner,z0,z1):
 a,b=outer[0]/2,outer[1]/2;c,d=inner[0]/2,inner[1]/2
 quad=lambda x,y:[[-x,-y],[x,-y],[x,y],[-x,y]]
 v=np.array([[x,y,z] for z in [z0,z1] for ab in [(a,b),(c,d)] for x,y in quad(*ab)])
 faces=[]
 def tri(a,b,c,d):faces.extend([[a,b,c],[a,c,d]])
 for k in range(4):
  l=(k+1)%4;tri(k,l,l+8,k+8);tri(k+4,k+12,l+12,l+4);tri(k,k+4,l+4,l);tri(k+8,l+8,l+12,k+12)
 return v,np.array(faces)
p=[part('top','frame',[0,1.15],[3.0,.5,2.4],1.2),part('bottom','frame',[0,-1.15],[3.0,.5,2.4],1.2),part('left','frame',[-1.25,0],[.5,1.8,2.4],1.2),part('right','frame',[1.25,0],[.5,1.8,2.4],1.2)]
ring=scene('Hollow solid frame',[-3,-3,3,3],p,[q('inside genuine courtyard',[-.5,0],[.5,0]),q('outside to courtyard',[-2.4,0],[0,0],'blocked'),q('outside edge',[-2.4,-2.4],[2.4,-2.4])])
ring['map_meshes']=[frame_mesh([3,2.8],[2,1.8],0,2.4)]
SCENES={s['name']:s for s in [angled,gap,tavern,blocked,block,ring]}
def active(p):
 z=p['z'];h=p['size'][2]/2;return z+h>LOW and z-h<HIGH
def clearance(s,points):
 points=np.asarray(points);d=np.minimum(points-s['bounds'][:2],s['bounds'][2:]-points).min(1)
 for p in s['parts']:
  if not active(p):continue
  q0=(points-p['xy'])@rot(p['yaw']);a=abs(q0)-p['size'][:2]/2
  dist=np.linalg.norm(np.maximum(a,0),axis=1)+np.minimum(np.max(a,axis=1),0)
  d=np.minimum(d,dist)
 return d
def make_box_router(s,groups):
 r=FootprintRouter(s['bounds'],.4);g={}
 for p in s['parts']:
  if not active(p):continue
  g.setdefault(p['group'] if groups else p['group']+'/'+p['name']+str(len(g)),[]).append(p['p'][:,:2])
 for k,ps in g.items():
  v=np.concatenate(ps);r.add_box(k,np.r_[v.min(0),v.max(0)])
 return r
def build(s,mode):
 if mode=='A':return make_box_router(s,True),None
 if mode=='P':return make_box_router(s,False),None
 meshes=s.get('map_meshes',[(p['p'],p['f']) for p in s['parts']])
 fm=(FloorMap(meshes,s['bounds'],cell=CELL,low=LOW,high=HIGH) if mode=='B' else Candidate(meshes,s['bounds'],cell=CELL,low=LOW,high=HIGH,fast=(mode=='D')))
 return fm.router,fm
def densify(path,step=.012):
 return np.concatenate([np.linspace(a,b,max(2,int(np.ceil(np.linalg.norm(b-a)/step))+1)) for a,b in zip(path[:-1],path[1:])])
def measure(s,query,router):
 a,b=np.array(query['a']),np.array(query['b']);tm=time.process_time()
 path,info=router.plan(a,b,radius=R,step=STEP,sample=SAMPLE,max_nodes=MAX_NODES)
 dt=time.process_time()-tm
 if path is None:return dict(found=False,cpu_s=dt,reason=info.get('reason'),nodes=info.get('nodes',0),tests=info.get('tests',0))
 path=np.array(path);pts=densify(path);cl=clearance(s,pts);d=float(cl.min());return dict(found=True,valid=d>=R-.002,clearance_m=d,path=path.tolist(),length_m=float(np.linalg.norm(np.diff(path,axis=0),axis=1).sum()),cpu_s=dt,reason=info.get('reason'),nodes=info.get('nodes',0),tests=info.get('tests',0))
CACHE={}
MODES=['A','P','B','C','D']
def worker(arg):
 iteration,sname,i=arg;s=SCENES[sname];query=s['queries'][i];res={}
 order=MODES[(i+iteration)%len(MODES):]+MODES[:(i+iteration)%len(MODES)]
 for mode in order:
  key=(sname,mode)
  if key not in CACHE:CACHE[key]=build(s,mode)
  r,_=CACHE[key];res[mode]=measure(s,query,r)
 return dict(scene=sname,query=query,mode=res,pid=os.getpid())
def build_bench():
 d={}
 for name,s in SCENES.items():
  d[name]={}
  for mode in MODES:
   cpu=[];r=fm=None
   for _ in range(3):
    t=time.process_time();r,fm=build(s,mode);cpu.append(time.process_time()-t)
   row=dict(cpu_s=float(np.median(cpu)),rects=len(r.index.boxes),raw_trials_s=cpu)
   if fm is not None:
    import io
    f=io.BytesIO();np.savez_compressed(f,solid=fm.solid,room=fm.room.astype('f4'),bounds=s['bounds'],cell=CELL)
    row.update(cells=int(fm.solid.size),occupied_cells=int(fm.solid.sum()),bytes_grid=fm.solid.nbytes+fm.room.nbytes,compressed_map_bytes=len(f.getvalue()))
    if mode in ('C','D'):row.update(closed_components=fm.closed_components,open_components=fm.open_components)
   d[name][mode]=row
 return d
def main():
 # Ensure query "exact" endpoints are both inside the true free region.
 for name,s in SCENES.items():
  for query in s['queries']:
   c=clearance(s,[query['a'],query['b']]);query['endpoint_clearance_m']=c.tolist()
   if query['expect']=='exact' and c.min()<R:print('endpoint test invalid',name,query['name'],c,flush=True)
 print('begin build benchmark',flush=True);bd=build_bench();print('built',json.dumps(bd),flush=True)
 jobs=[(name,i) for name,s in SCENES.items() for i in range(len(s['queries']))]
 # Run one matched pass to start (parallel; full query, no failed routes omitted).
 with mp.get_context('fork').Pool(8) as pool:
  t=time.perf_counter();res=[]
  for trial in range(3):
   for rr in pool.imap_unordered(worker,[(trial,name,i) for name,i in jobs],chunksize=1):
    rr['trial']=trial;res.append(rr);print(trial,rr['scene'],rr['query']['name'],{m:(r['found'],r.get('valid'),round(r['cpu_s'],3)) for m,r in rr['mode'].items()},flush=True)
 wall=time.perf_counter()-t
 out=dict(config=dict(radius_m=R,cell_m=CELL,step_m=STEP,router_sample_m=SAMPLE,independent_sample_m=.012,workers=8,max_nodes=MAX_NODES),build=bd,queries=res,wall_s=wall,modes=MODES,workers_used=len({r['pid'] for r in res}))
 (ROOT/'candidate-results.json').write_text(json.dumps(out,indent=2))
 print('done',wall,flush=True)
if __name__=='__main__':main()
