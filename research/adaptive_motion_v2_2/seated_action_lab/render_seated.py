"""Use actual CPU3D posed continuous limbs and editable named furniture/prop meshes."""
from seated_lab import *
import subprocess
import parts as P, hard_surface_kit as H
from motion_rings import ControlledLimb
from native import Raster,basis,unit
from PIL import Image, ImageDraw, ImageFont
from collections import OrderedDict
C=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
SKIN='e3ab68';SLATE='607f8f';BOD='344e62'
def mesh_merge(meshes):
 p=[];f=[];n=[];c=[];off=0
 for pp,ff,nn,cc in meshes:
  p.append(pp);f.append(ff+off);n.append(nn);c.append(cc);off+=len(pp)
 return tuple(np.concatenate(a) for a in (p,f,n,c))
def built():return {k:mesh_merge(v) for k,v in P.GROUPS.items() if v}
def build_static():
 P.reset()
 # Floor and a subtle stage platform. Furniture AABBs match planner exactly.
 P.grp('stage floor');H.add_box([0,-.38,-.026],[2.7,2.6,.05],'c3c7c9')
 for name,b in furniture().items():
  P.grp(name);color='7c6048' if name=='table top' else ('416276' if 'chair' in name or name=='seat' else '3e535b')
  if name=='cup pillar outer' or name=='table near right leg':color='cc5945'
  if name=='cup pillar inner':color='536c74'
  H.add_box((b[:3]+b[3:])/2,b[3:]-b[:3],color,bevel=0.)
 # Chair upholstery and intentional body support contact are the exact seat and back.
 P.grp('seated pelvis');P.ellipsoid([0,.097,.572],[.164,.137,.115],'385268',N=36,M=20)
 P.grp('torso');P.ellipsoid([0,.034,.862],[.205,.126,.268],BOD,N=40,M=26)
 P.ellipsoid([0,.022,1.067],[.227,.129,.097],'477188',N=36,M=20)
 # Chest badge is a simple material plate, no decorative writing.
 P.grp('chest panel');P.ellipsoid([0,-.088,.945],[.084,.025,.086],'54778a',N=24,M=16)
 P.grp('neck');P.ellipsoid([0,.014,1.165],[.064,.068,.067],'4e606a',N=24,M=16)
 P.grp('head');P.ellipsoid([0,.005,1.325],[.110,.106,.133],'a5bdc3',N=36,M=24)
 P.ellipsoid([0,-.080,1.343],[.096,.035,.05],'274756',N=32,M=20)
 P.ellipsoid([0,-.105,1.343],[.072,.014,.031],'48727f',N=30,M=16)
 for li,l in enumerate(LIMBS):
  P.grp(l['name']+' root joint')
  r=.061 if 'arm' in l['name'] else .074
  P.ellipsoid(l['o'],[r,r,r],'43677a',N=24,M=16)
 return built()
STAT=build_static()
# Rigid glove C-shaped grip. Fixed orientation deliberately limits this fixture's task to joint swivel.
def build_props():
 P.reset();P.grp('left palm')
 P.ellipsoid([-.010,0,-.005],[.027,.032,.034],'304c5a',N=28,M=18)
 # Four fingers gently wrap the front of the cylinder at the grasp pose.
 for j,dz in enumerate([-.027,-.011,.005,.021]):
  P.tube([[-.024,-.024,dz],[-.043,-.047,dz],[-.076,-.062,dz],[-.103,-.047,dz]],[.009,.010,.009,.008],'496a77',N=10,steps=3)
 P.capsule([-.020,.025,.015],[-.056,.046,.011],.015,.010,'496a77',N=16)
 P.tube([[-.056,.046,.011],[-.082,.038,.008],[-.100,.024,.001]],[.010,.009,.008],'496a77',N=12,steps=3)
 P.grp('right palm');P.ellipsoid([0,-.018,-.029],[.032,.035,.030],'304c5a',N=26,M=18)
 # Flat brace at tabletop: lower palm face exactly reaches .780 when wrist z=.865.
 P.ellipsoid([0,-.058,-.055],[.036,.051,.030],'496a77',N=32,M=18)
 for x in [-.023,-.008,.008,.023]:P.capsule([x,-.076,-.055],[x,-.118,-.055],.009,.007,'496a77',N=12)
 P.grp('shoe');H.add_box([0,-.07,-.05],[.108,.21,.10],'2f4655',bevel=.013)
 H.add_box([0,-.07,-.092],[.108,.21,.016],'52636d',bevel=.002)
 # Hollow ceramic cup. Bottom at local z=0, elevated lip.
 P.grp('cup')
 profile=[[0,0],[.035,0],[.044,.006],[.046,.093],[.045,.108],[.041,.110],[.038,.103],[.038,.015],[.034,.011],[0,.011]]
 p,f=H.lathe_geo(profile,axis='z',segments=64);P.add(p,f,'e1e6d9')
 # exterior band at mid-height
 p,f=H.lathe_geo([[.0454,.035],[.0460,.035],[.0462,.064],[.0455,.064]],axis='z',segments=64,closed=True);P.add(p,f,'277e81')
 P.grp('ball')
 def ballcolor(loc,rr):
  u=loc/np.maximum(np.linalg.norm(loc,axis=1,keepdims=True),1e-12)
  # Distinct dark patches around six axes, giving visible roll.
  a=np.max(np.abs(u),axis=1)
  color=np.tile(P.col('ede8d7'),(len(loc),1));color[a>.91]=P.col('283e55')
  return color
 P.ellipsoid([0,0,0],[BALL_R]*3,'ede8d7',N=64,M=40,colorfun=ballcolor)
 return built()
PROPS=build_props()
ARMPROFILE=[[0,.053,.050],[.15,.052,.050],[.37,.041,.040],[.51,.040,.039],[.68,.038,.036],[.86,.032,.030],[1,.027,.027]]
LEGPROFILE=[[0,.064,.063],[.18,.064,.061],[.40,.057,.054],[.51,.051,.049],[.68,.050,.048],[.85,.041,.040],[1,.031,.033]]
RIG=[ControlledLimb(l['l1'],l['l2'],ARMPROFILE if 'arm' in l['name'] else LEGPROFILE,SKIN if i<2 else SLATE,nr=72,na=36) for i,l in enumerate(LIMBS)]
def transf(m,t,R=np.eye(3)):
 p,f,n,c=m;return p@R.T+t,f,n@R.T,c
CONTACT=2.90;RELEASE=3.16
def ball(t):
 w=target(LIMBS[1],RELEASE);v=-(target(LIMBS[1],RELEASE+.001)[1]-target(LIMBS[1],RELEASE-.001)[1])/.002
 if t<CONTACT:y=BALL0[1]
 elif t<=RELEASE:y=target(LIMBS[1],t)[1]-TOE-BALL_R
 else:
  dt=np.clip(t-RELEASE,0,1.45);y=w[1]-TOE-BALL_R-v*dt+.5*v/1.45*dt*dt
 return np.array([BALL0[0],y,BALL_R])
def scene_at(fr,angles):
 t=fr/FPS;items={};di=[]
 for li,l in enumerate(LIMBS):
  w=target(l,t);a=np.interp(fr,np.arange(N),angles[li]);c=circle(l,w)
  mesh,d=RIG[li].pose(l['o'],w,pole(c,a));items[l['name']]=mesh;di.append(d)
  if li==0:items['left palm']=transf(PROPS['left palm'],d['end'])
  elif li==2:items['right palm']=transf(PROPS['right palm'],d['end'])
  else:items[l['name']+' shoe']=transf(PROPS['shoe'],d['end'])
 # Anchor aligns actual solved palm socket and the cup's local base; no teleport at switches.
 cup=attached_translation(np.eye(3),di[0]['end'],-GRIP,np.eye(3),[0,0,0]) if 3.02<=t<=6.30 else CUP0
 bp=ball(t);br=M.rot_axis([1,0,0],(BALL0[1]-bp[1])/BALL_R)
 items['cup']=transf(PROPS['cup'],cup);items['ball']=transf(PROPS['ball'],bp,br)
 return items,di,cup,bp
def verts_box(p,b,tol=1e-5):
 v=((p>b[:3]+tol)&(p<b[3:]-tol)).all(1);d=np.minimum(p-b[:3],b[3:]-p).min(1)
 return int(v.sum()),max(0,float(d.max())-tol)*1000
def geom_check(angles):
 counts={};depths={};frame_hits=0;samples=(N-1)*2+1;min_floor=100.;max_err=0.;cup_lift=0.;griperr=0.;ball_span=0.;mingap=1.;max_contact_gap=0.;cup_pens=0;ball_pens=0;arm_pens=0;leg_pens=0
 frame_rows=[]
 for i in range(samples):
  fr=i/2;t=fr/FPS;items,di,cup,bp=scene_at(fr,angles)
  hits_now=0
  for name,m in items.items():
   p=m[0]
   for bn,b in furniture().items():
    # Cup/table face contact and palm brace are excluded only by strict interior tolerance.
    nv,dep=verts_box(p,b)
    if nv:
     k=name+' | '+bn;counts[k]=counts.get(k,0)+1;depths[k]=max(depths.get(k,0),dep);hits_now+=nv
     if name=='cup':cup_pens+=1
     elif name=='ball':ball_pens+=1
     elif 'arm' in name or 'palm' in name:arm_pens+=1
     else:leg_pens+=1
   min_floor=min(min_floor,float(p[:,2].min()))
  frame_hits+=hits_now>0;frame_rows.append(dict(frame=fr,inside_vertices=hits_now))
  max_err=max(max_err,max(float(np.linalg.norm(d['end']-target(l,t))) for d,l in zip(di,LIMBS)))
  if 3.02<=t<=6.30:griperr=max(griperr,float(np.linalg.norm(di[0]['end']-(cup+GRIP))))
  cup_lift=max(cup_lift,float(cup[2]-CUP0[2]));ball_span=max(ball_span,float(BALL0[1]-bp[1]))
  # Toe/ball contact in y, at central x and z. Flat toe face is at ankle y-TOE.
  gap=(di[1]['end'][1]-TOE)-(bp[1]+BALL_R)
  mingap=min(mingap,float(gap))
  if CONTACT<=t<=RELEASE:max_contact_gap=max(max_contact_gap,abs(float(gap)))
 return dict(samples=samples,penetrating_samples=frame_hits,counts=counts,depths_mm=depths,max_vertex_depth_mm=max(depths.values(),default=0),arm_obstacle_events=arm_pens,leg_obstacle_events=leg_pens,cup_obstacle_events=cup_pens,ball_obstacle_events=ball_pens,min_moving_vertex_z_m=min_floor,max_target_error_mm=1000*max_err,max_cup_anchor_error_mm=griperr*1000,cup_lift_m=cup_lift,ball_travel_m=ball_span,min_toe_ball_axis_gap_mm=mingap*1000,max_kick_contact_axis_gap_mm=max_contact_gap*1000,frame_rows=frame_rows)
# Render: compare exactly matched active quarter view and close above/below scene cameras.
W=640;HH=620;CW=1280;CH=720;RASTER=None
# Camera config (yaw from front, pitch, focus, scale). Two angles plus focused side cut.
VIEWS=[(68,8,[0,-.40,.76],340),(-68,8,[0,-.39,.73],340)]
def draw_view(items,view,show_floor=True,wh=(W,HH)):
 global RASTER
 if RASTER is None:RASTER=Raster()
 yaw,pitch,center,scale=view;w,h=wh
 st=[m for n,m in STAT.items() if show_floor or n!='stage floor'];p,f,n,c=mesh_merge(st+list(items.values()))
 B=basis(yaw,pitch);q=(p-np.array(center))@C.T@B.T;q[:,:2]*=scale;q[:,:2]+=[w/2,h/2]
 keylight=unit(np.array([.2,-.7,.9]));fill=unit(np.array([-.8,.4,.3]));shade=.48+.42*np.maximum(n@keylight,0)+.14*np.maximum(n@fill,0);lit=np.clip(c*shade[:,None],0,255)
 return Image.fromarray(RASTER(q,f,(h,w),lit))
def font(size,bold=False):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
F26=font(26,True);F22=font(22,True);F18=font(18);F15=font(15,True)
def phase(t):
 if t<1.4:return 'SETUP'
 if t<2.75:return 'APPROACH'
 if t<3.36:return 'GRASP + KICK'
 if t<4.65:return 'LIFT + BALL ROLLS'
 if t<6.05:return 'HOLD + RETURN CUP'
 return 'RELEASE + RESET'
def frame_hits(items):
 total=0
 for name,m in items.items():
  for bn,b in furniture().items():total+=verts_box(m[0],b)[0]
 return total
def compare(i,view_idx,plans):
 t=i/FPS;im=Image.new('RGB',(CW,CH),'#15202b');d=ImageDraw.Draw(im)
 d.text((25,14),'SEATED CONTACT TEST',font=F26,fill='#f0f4f5');d.text((1254,19),f'{phase(t)}   |   {t:4.2f} s',font=F18,fill='#b9cbd0',anchor='ra')
 for k in range(2):
  a=plans[k];items,ds,cup,bp=scene_at(i,a);view=VIEWS[view_idx]
  p=draw_view(items,view)
  im.paste(p,(W*k,52))
  d.rectangle((W*k+16,64,W*(k+1)-16,102),fill='#f4f6f7')
  d.text((W*k+28,71),['DIRECT IK','CONSTRAINED PLANNER'][k],font=F22,fill='#233b48')
  h=HITS[k][2*i] if 'HITS' in globals() else frame_hits(items);msg=(f'{h} sampled vertices inside furniture' if h else 'No sampled moving vertices inside furniture')
  d.text((W*k+20,688),msg,font=F15,fill='#ffb0a9' if h else '#a4dfc8')
 d.line((W,52,W,672),fill='#859197',width=2)
 return im
def close_compare(i,plans):
 t=i/FPS;im=Image.new('RGB',(CW,CH),'#15202b');d=ImageDraw.Draw(im)
 d.text((25,14),'CONTACT CLOSE-UPS',font=F26,fill='#f0f4f5');d.text((1254,19),f'{phase(t)}   |   {t:4.2f} s',font=F18,fill='#b9cbd0',anchor='ra')
 for k in range(2):
  items,_,_,_=scene_at(i,plans[k]);x=k*W
  cupview=(-65,17,[.20,-.43,.98],610);kickview=(73,-4,[-.15,-.63,.225],415)
  p=draw_view(items,cupview,False,(W,286));im.paste(p,(x,93))
  p=draw_view(items,kickview,False,(W,290));im.paste(p,(x,384))
  d.rectangle((x+16,55,x+W-16,91),fill='#e0e9e9');d.text((x+28,62),['DIRECT IK','CONSTRAINED PLANNER'][k],font=F22,fill='#233b48')
  # Minimal in-panel labels.
  d.rectangle((x+10,103,x+91,130),fill='#f0f4f5');d.text((x+16,108),'GRASP',font=F15,fill='#233b48')
  d.rectangle((x+10,394,x+83,421),fill='#f0f4f5');d.text((x+16,399),'KICK',font=F15,fill='#233b48')
  h=HITS[k][2*i] if 'HITS' in globals() else frame_hits(items);d.text((x+20,688),f'{h} sampled vertices inside furniture' if h else 'No sampled moving vertices inside furniture',font=F15,fill='#ffb0a9' if h else '#a4dfc8')
 d.line((W,54,W,674),fill='#859197',width=2);d.line((0,381,CW,381),fill='#15202b',width=5)
 return im
def render_frame(i):
 fr=i%N;vi=i//N;im=compare(fr,0,PLANS) if vi==0 else close_compare(fr,PLANS)
 im.save(ROOT/'frames'/f'{i:04d}.jpg',quality=92,subsampling=0);return i
def export_snapshot(fr,plans,path):
 items,*_=scene_at(fr,plans[1]);P.reset()
 for name,m in (STAT|items).items():P.grp(name);P.GROUPS[name].append(m)
 P.export(path)
if __name__=='__main__':
 z=np.load(OUT/'seated-plans.npz');PLANS=[z['direct'],z['planned']]
 r=json.loads((OUT/'seated-results.json').read_text())
 if '--reuse-qc' in sys.argv:g=[r['mesh_validation'][n] for n in ('direct','planned')]
 else:g=[geom_check(a) for a in PLANS]
 HITS=[[x['inside_vertices'] for x in q['frame_rows']] for q in g]
 # Sampled arm-to-active-pillar vertex distance, not continuous exact mesh distance.
 for a,q in zip(PLANS,g):
  b=furniture()['cup pillar outer'];best=(1.,0.)
  for fr in np.arange((N-1)*2+1)/2:
   w=target(LIMBS[0],fr/FPS);c=circle(LIMBS[0],w);mm,_=RIG[0].pose(LIMBS[0]['o'],w,pole(c,np.interp(fr,np.arange(N),a[0])))
   distance=np.linalg.norm(np.maximum(np.maximum(b[:3]-mm[0],mm[0]-b[3:]),0),axis=1).min()
   if distance<best[0]:best=(float(distance),float(fr/FPS))
  q['minimum_sampled_arm_vertex_to_pillar_mm']=1000*best[0];q['minimum_arm_clearance_time_s']=best[1]
 for n,r in zip(('direct','planned'),g):
  print(n,{k:v for k,v in r.items() if k!='frame_rows'},flush=True)
 r=json.loads((OUT/'seated-results.json').read_text());r['mesh_validation']=dict(zip(('direct','planned'),g));(OUT/'seated-results.json').write_text(json.dumps(r,indent=2))
 for i,t in enumerate([0,2.4,3.1,4.0]):
  compare(int(t*FPS),0,PLANS).save(ROOT/f'preview{i}.png')
  close_compare(int(t*FPS),PLANS).save(ROOT/f'close{i}.png')
 if '--preview' in sys.argv:sys.exit()
 (ROOT/'frames').mkdir(exist_ok=True)
 ts=time.perf_counter()
 with mp.get_context('fork').Pool(8) as p:
  for i in p.imap_unordered(render_frame,range(N*2),chunksize=2):
   if i%48==0:print('frame',i,flush=True)
 rendertime=time.perf_counter()-ts
 subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate',str(FPS),'-i',str(ROOT/'frames/%04d.jpg'),'-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p','-threads','8','-movflags','+faststart',str(OUT/'seated-contact-comparison.mp4')],check=True)
 r=json.loads((OUT/'seated-results.json').read_text());r['render_wall_seconds']=rendertime;r['encode_wall_seconds']=time.perf_counter()-ts-rendertime;(OUT/'seated-results.json').write_text(json.dumps(r,indent=2))
 close_compare(85,PLANS).save(OUT/'seated-contact-detail.png')
 compare(int(3.1*FPS),0,PLANS).save(OUT/'seated-contact-overview.png')
 export_snapshot(int(3.1*FPS),PLANS,OUT/'seated-contact-pose.glb')
