"""Isolated CPU3D cane walk: contact schedule, moving roots, passive limb cache."""
import sys,os,math,time,json,subprocess,multiprocessing as mp
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'deliver';OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT.parent/'seated_action_lab'))
import seated_lab as S
import render_seated as R
import numpy as np
from PIL import Image,ImageDraw
FPS=24;N=216;FR=np.arange(N);DUR=9.;START=.65;WALK=7.7;CYCLES=4;STRIDE=.60
ORIG=np.array([0.,.035,.575])
# Reuse named character geometry; no furniture. Flat scene and floor marks.
R.P.reset();R.P.grp('walkway');R.H.add_box([0,-1.18,-.026],[2.3,4.2,.052],'c7cbd0')
for i in range(-1,8):
 R.P.grp('ground reference mark %d'%i);R.H.add_box([-.85,-.45*i,.0004],[.15,.012,.0008],'8696a1')
R.P.grp('walkway boundary left');R.H.add_box([.92,-1.18,.0004],[.018,3.98,.0008],'9ca8ae')
R.P.grp('walkway boundary right');R.H.add_box([-.92,-1.18,.0004],[.018,3.98,.0008],'9ca8ae')
ENV=R.built()
BODY={k:m for k,m in R.STAT.items() if k in ('seated pelvis','torso','chest panel','neck','head') or 'root joint' in k}
R.STAT=ENV
# Straight single-tip cane; handle along Y, grip axis through the horizontal bar.
# Named shaft, rubber foot, grip, collar. Local origin under tip, bottom exactly z=0.
R.P.reset()
R.P.grp('cane shaft');R.P.capsule([0,0,.026],[0,0,.852],.0125,.014,'ad8253',N=24)
R.P.grp('cane rubber tip');R.H.add_box([0,0,.016],[.054,.054,.032],'354047',bevel=.010)
R.P.grp('cane collar');R.P.capsule([0,0,.808],[0,0,.860],.018,.018,'d7c3a4',N=24)
R.P.grp('cane grip');R.P.capsule([0,.065,.885],[0,-.112,.885],.026,.024,'344851',N=24)
CANE=R.built()
CANE_GRIP=np.array([0.,-.025,.885])
# Reorient the existing C-shaped glove to a horizontal handle; aligned anchor.
GRIP_R=S.M.rot_axis([1,0,0],-math.pi/2)
WRIST_OFFSET=GRIP_R@np.array([.067,.010,0.])
# Local neutral arm pose, unchanged under FK pendulum. Existing arm's colors.
PASS_O=S.LIMBS[2]['o'].copy();PASS_W=np.array([-.330,-.022,.492])
PASS_POLE=np.array([-.42,.9,-.05])
def passive_local():
 m,d=R.RIG[2].pose(PASS_O,PASS_W,PASS_POLE)
 hr=S.M.rot_axis([1,0,0],math.radians(62))
 return {S.LIMBS[2]['name']:m,'right palm':R.transf(R.PROPS['right palm'],d['end'],hr)}
PASS=passive_local()
# hip, shoulders and frame labels. State is generated in world coordinates;
# phase uses ramp-in/out, so feet and body begin and end at rest.
def progress(t):
 x=np.clip(t-START,0,WALK);r=.40
 q=x*x/(2*r) if x<r else WALK-r-(WALK-x)**2/(2*r) if x>WALK-r else x-r/2
 return CYCLES*q/(WALK-r)
def phase(t):
 u=progress(t);c=min(CYCLES-1,int(u));p=u-c;return u,c,p
def swing(p,a,b):
 if p<=a:return 0.,False
 if p>=b:return 1.,False
 return (p-a)/(b-a),True
def shoe_state(li,c,p):
 # right foot and left cane swing together; left foot goes beyond them.
 a,b=(.085,.455) if li==1 else (.555,.925)
 u,m=swing(p,a,b);s=S.sm(u)
 x=-.125 if li==1 else .125;y0=.145 if li==1 else -.145
 y=y0-STRIDE*(c+s)
 # Whole-foot support remains fixed outside swing. Toe down early, toe up late.
 lift=.085*math.sin(math.pi*u)**2 if m else 0.
 pitch=math.radians(16)*math.sin(2*math.pi*u)*math.sin(math.pi*u) if m else 0.
 rot=S.M.rot_axis([1,0,0],pitch)
 z=-float((R.PROPS['shoe'][0]@rot.T)[:,2].min())+lift
 return np.array([x,y,z]),rot,m,lift
def cane_state(c,p):
 u,m=swing(p,.055,.407);s=S.sm(u)
 # Horizontal moving tip, lifts first and plants slightly before right foot.
 x=.36;y=.075-STRIDE*(c+s)
 lift=.065*math.sin(math.pi*u)**2 if m else 0.
 pitch=math.radians(-6)*math.sin(2*math.pi*u)*math.sin(math.pi*u) if m else 0.
 rot=S.M.rot_axis([1,0,0],pitch)
 z=-min(float((v[0]@rot.T)[:,2].min()) for v in CANE.values())+lift if m else 0.
 return np.array([x,y,z]),rot,m,lift
def body_state(t,u,c,p):
 # Gentle lateral transfer to stance side, vertical excursions and forward lean.
 # Damp all cyclic sway at beginning/end while retaining exact world plants.
 amp=S.sm(min(u/.22,(CYCLES-u)/.22,1.))
 hip=np.array([amp*.040*math.sin(2*math.pi*p),-STRIDE*u,.897+amp*.017*math.sin(2*math.pi*p)**2])
 yaw=amp*math.radians(3.2)*math.sin(2*math.pi*p)
 roll=amp*math.radians(2)*math.sin(2*math.pi*p)
 lean=math.radians(3)+amp*math.radians(1.0)*math.sin(4*math.pi*p)
 rp=S.M.rot_axis([0,0,1],yaw*.4)
 rt=S.M.rot_axis([0,0,1],-yaw)@S.M.rot_axis([0,1,0],roll)@S.M.rot_axis([1,0,0],lean)
 return hip,rp,rt,amp
def pose(t,mode=0,cache=None,counts=None):
 if cache is None:cache={}
 u,c,p=phase(t);hip,rp,rt,amp=body_state(t,u,c,p)
 items={};joints={};contact={};roots={}
 for k,m in BODY.items():
  rr=rp if k=='seated pelvis' or 'leg' in k else rt
  name='pelvis' if k=='seated pelvis' else k.replace('root joint','joint')
  items[name]=R.transf(m,hip-rr@ORIG,rr)
 for li in (1,3):
  w,rot,moving,lift=shoe_state(li,c,p);o=hip+rp@(S.LIMBS[li]['o']-ORIG);roots[li]=o
  pole=rp@np.array([-.045 if li==1 else .045,-1,.075])
  mesh,d=R.RIG[li].pose(o,w,pole)
  name='right leg' if li==1 else 'left leg';items[name]=mesh;joints[li]=d
  key=(tuple(w),tuple(rot.ravel()))
  if mode and cache.get(name,{}).get('key')==key:
   shoe=cache[name]['mesh']
  else:
   # Stable IK residual is subnanometre; use target for exact stance geometry.
   shoe=R.transf(R.PROPS['shoe'],w,rot)
   cache[name]={'key':key,'mesh':shoe}
   if counts is not None:counts['shoe_transform']+=1
  items[name+' shoe']=shoe
  contact[name]={'planted':not moving,'anchor':w.tolist(),'lift':lift}
  if counts is not None:counts['leg_ik']+=1
 pos,cr,cmove,clift=cane_state(c,p)
 ck=(tuple(pos),tuple(cr.ravel()))
 if mode and cache.get('cane',{}).get('key')==ck:
  can=cache['cane']['mesh']
 else:
  can={k:R.transf(v,pos,cr) for k,v in CANE.items()};cache['cane']={'key':ck,'mesh':can}
  if counts is not None:counts['cane_transform']+=1
 items.update(can)
 w=pos+cr@(CANE_GRIP+WRIST_OFFSET);o=hip+rt@(S.LIMBS[0]['o']-ORIG);roots[0]=o
 # Elbow behind and outwards, mild flex; do not freely search arm.
 pole=rt@np.array([.48,.65,-.5])
 m,d=R.RIG[0].pose(o,w,pole);items['left cane arm']=m;joints[0]=d
 items['left grip']=R.transf(R.PROPS['left palm'],d['end'],cr@GRIP_R)
 if counts is not None:counts['cane_arm_ik']+=1
 contact['cane']={'planted':not cmove,'anchor':pos.tolist(),'lift':clift}
 # The nonparticipating arm does not need IK in world space. Its local bend
 # stays fixed; a small pendulum angle follows steps through parent transforms.
 passive=PASS if mode else passive_local()
 aff=rt@S.M.rot_axis([1,0,0],amp*math.radians(9)*math.sin(2*math.pi*p-.3))
 offset=hip+rt@(PASS_O-ORIG)-aff@PASS_O
 for k,m in passive.items():items['free arm' if 'arm' in k else 'free hand']=R.transf(m,offset,aff)
 if counts is not None and not mode:counts['free_arm_ik']+=1
 return items,joints,contact,roots,hip,w
def bb(m):
 p=m[0];return np.r_[p.min(0),p.max(0)]
def gap(a,b):
 delta=np.maximum(a[:3]-b[3:],b[:3]-a[3:])
 return float(np.linalg.norm(np.maximum(delta,0))) if (delta>0).any() else float(delta.max())
def sliced_x_separation(a,b,step=.015):
 # Conservative narrow phase: for each common-Z slab, enclose ALL triangles
 # touching it. Positive separation on X proves these two closed surfaces
 # are disjoint in each slab (not just closest sampled vertices).
 aa=a[0][a[1]];bb_=b[0][b[1]]
 az0=aa[:,:,2].min(1);az1=aa[:,:,2].max(1);bz0=bb_[:,:,2].min(1);bz1=bb_[:,:,2].max(1)
 lo=max(float(az0.min()),float(bz0.min()));hi=min(float(az1.max()),float(bz1.max()))
 if hi<lo:return float('inf')
 n=max(1,int(np.ceil((hi-lo)/step)));edges=np.linspace(lo,hi,n+1);best=float('inf')
 for z0,z1 in zip(edges[:-1],edges[1:]):
  ia=(az1>=z0)&(az0<=z1);ib=(bz1>=z0)&(bz0<=z1)
  if not ia.any() or not ib.any():continue
  # Use enclosing triangle vertices; actual triangle projection lies within.
  lowa=aa[ia,:,0].min();higha=aa[ia,:,0].max();lowb=bb_[ib,:,0].min();highb=bb_[ib,:,0].max()
  best=min(best,float(max(lowb-higha,lowa-highb)))
 return best
def verify():
 n=(N-1)*2+1;err={};min_floor=1.;min_actual={'right leg shoe':1.,'left leg shoe':1., 'cane rubber tip':1.};max_grip=0.;clamped=0;min_support=3;support_motion={k:0. for k in ('right leg','left leg','cane')};prev={};max_foot_z={k:0. for k in min_actual};warn={};narrow={};bad=[];tracks=[]
 for f in np.arange(n)/2:
  t=f/FPS;it,js,c,roots,hip,w=pose(t,1)
  mn=min(float(m[0][:,2].min()) for m in it.values());min_floor=min(min_floor,mn)
  if mn<-1e-5:bad.append([float(f),mn])
  for li,di in js.items():
   res=float(di['residual']);err[str(li)]=max(res,err.get(str(li),0.));clamped+=int(bool(di.get('clamped',False)))
  max_grip=max(max_grip,float(np.linalg.norm(js[0]['end']-w)))
  min_support=min(min_support,sum(int(x['planted']) for x in c.values()))
  for k,cc in c.items():
   anchor=np.array(cc['anchor'])
   if k in prev and cc['planted'] and prev[k]['planted']:
    support_motion[k]=max(support_motion[k],float(np.linalg.norm(anchor-np.array(prev[k]['anchor']))))
   shape=k+' shoe' if k!='cane' else 'cane rubber tip'
   z=float(it[shape][0][:,2].min());min_actual[shape]=min(min_actual[shape],z)
   if cc['planted']:max_foot_z[shape]=max(max_foot_z[shape],abs(z))
  prev=c
  # Disjoint enclosing boxes: overlapping AABBs are only warnings, not exact intersections.
  for a,b in [('left leg','right leg'),('left leg shoe','right leg shoe'),('cane shaft','left leg'),('cane shaft','right leg'),('cane rubber tip','left leg shoe'),('cane rubber tip','right leg shoe'),('free arm','left leg'),('free arm','right leg'),('free hand','left leg'),('free hand','right leg')]:
   g=gap(bb(it[a]),bb(it[b]))
   if g<0:
    k=a+' / '+b;warn[k]=warn.get(k,0)+1
    g2=sliced_x_separation(it[a],it[b])
    v=narrow.setdefault(k,{'sample_count':0,'unresolved':0,'min_x_gap_m':100.})
    v['sample_count']+=1;v['unresolved']+=int(g2<=0);v['min_x_gap_m']=min(v['min_x_gap_m'],g2)
  tracks.append([hip.tolist(),c])
 v=dict(samples=n,max_residual_m=err,clamped_limb_samples=clamped,minimum_mesh_z_m=min_floor,ground_failures=len(bad),first_ground_failures=bad[:6],planted_anchor_max_step_m=support_motion,max_planted_surface_gap_m=max_foot_z,minimum_support_contacts=min_support,max_cane_wrist_error_m=max_grip,AABB_overlap_warning_samples=warn,narrow_phase=narrow)
 print('QC',json.dumps(v),flush=True);return v
# Render same gait from moving front-oblique and side view. Ground markers reveal
# world travel; status bar identifies ground contact without claiming dynamics.
F32=R.font(32,True);F22=R.font(22,True);F18=R.font(18);F16=R.font(16,True)
def panel(f,side=0):
 t=f/FPS;it,j,c,roots,hip,w=pose(t,1)
 im=Image.new('RGB',(1280,800),'#15202b');d=ImageDraw.Draw(im)
 d.text((24,15),'CANE-ASSISTED WALK / CPU3D',font=F32,fill='#edf4f6')
 d.text((1252,24),f'{t:4.2f} s  |  {-hip[1]:.2f} m',font=F18,anchor='ra',fill='#c0d2da')
 v=[(-48,7,[0,hip[1]-.08,.87],318),(72,8,[0,-1.20,.88],305)][side]
 im.paste(R.draw_view(it,v,True,(1280,650)),(0,82))
 for i,(name,label) in enumerate([('right leg','RIGHT FOOT'),('left leg','LEFT FOOT'),('cane','CANE TIP')]):
  x=25+i*280;pl=c[name]['planted'];color='#a4dfc8' if pl else '#f4c080'
  d.ellipse((x,755,x+13,768),fill=color);d.text((x+22,750),label+('  PLANTED' if pl else '  SWING'),font=F18,fill=color)
 d.text((1252,751),'FREE ARM: FK FOLLOWER',font=F16,fill='#b9cbd0',anchor='ra')
 return im
def render(i):
 f=i%N;side=i//N;panel(f,side).save(ROOT/'frames'/f'{i:04d}.jpg',quality=91,subsampling=0);return i
def countstart():return dict(leg_ik=0,cane_arm_ik=0,free_arm_ik=0,shoe_transform=0,cane_transform=0)
def timed(args):
 mode,fs=args;cache={};n=countstart();st=time.process_time();check=0.
 for f in fs:
  it,*_=pose(f/FPS,mode,cache,n);check+=sum(float(m[0][0,0]) for m in it.values())
 return time.process_time()-st,n,check,os.getpid()
def bench():
 cache={};identity=0
 for f in FR:
  a,*_=pose(f/FPS,0);b,*_=pose(f/FPS,1,cache)
  for k in a:
   for x,y in zip(a[k],b[k]):
    assert np.array_equal(x,y),(f,k,np.max(abs(x-y)));identity+=1
 trials=[];chunks=[list(range(i,min(i+27,N))) for i in range(0,N,27)]
 with mp.get_context('fork').Pool(8) as pool:
  for j in range(4):
   for mode in (j%2,1-j%2):
    s=time.process_time();w=time.perf_counter();rs=pool.map(timed,[(mode,ch) for ch in chunks],chunksize=1)
    row=dict(mode=mode,trial=j,cpu_s=time.process_time()-s+sum(q[0] for q in rs),wall_s=time.perf_counter()-w,counts={k:sum(q[1][k] for q in rs) for k in countstart()},checksum=sum(q[2] for q in rs),workers=len({q[3] for q in rs}))
    if j:trials.append(row)
    print('BENCH',row,flush=True)
 med={}
 for mode in (0,1):
  a=[r for r in trials if r['mode']==mode];med[str(mode)]={k:float(np.median([r[k] for r in a])) for k in ('cpu_s','wall_s','workers')};med[str(mode)]['counts']=a[0]['counts']
 return dict(medians=med,trials=trials,exact_array_comparisons=identity)
def export(f,path):
 it,*_=pose(f/FPS,1);R.P.reset()
 for k,v in (ENV|it).items():R.P.grp(k);R.P.GROUPS[k].append(v)
 R.P.export(str(path))
if __name__=='__main__':
 if '--preview' in sys.argv:
  qc=verify();(OUT/'cane-results.json').write_text(json.dumps(dict(qc=qc),indent=2))
  for f in (0,30,45,65,88,118,160,200,215):
   for s in (0,1):panel(f,s).save(ROOT/f'preview-{f}-{s}.png')
  sys.exit()
 res=json.loads((OUT/'cane-results.json').read_text());res['benchmark']=bench();(OUT/'cane-results.json').write_text(json.dumps(res,indent=2))
 export(66,OUT/'cane-walk-pose.glb')
 start=time.perf_counter()
 with mp.get_context('fork').Pool(8) as pool:
  for i in pool.imap_unordered(render,range(N*2),chunksize=2):
   if i%48==0:print('render',i,flush=True)
 rt=time.perf_counter()-start
 subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate',str(FPS),'-i',str(ROOT/'frames/%04d.jpg'),'-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-threads','8','-movflags','+faststart',str(OUT/'cane-walk.mp4')],check=True)
 res['render_wall_s']=rt;res['encode_wall_s']=time.perf_counter()-start-rt;(OUT/'cane-results.json').write_text(json.dumps(res,indent=2))
 panel(66,0).save(OUT/'cane-walk-detail.png')
