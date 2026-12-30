"""CPU3D Motion Lab 02: exact dirty/rest/held/repeated-pose caches.
Technical full-figure pose fixture; uses unchanged installed CPU3D skill and
experimental motion_lab.py from experiment 01. No renderer or skill changes.
"""
import os
for x in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[x]='1'
import sys,time,json,math,hashlib
from pathlib import Path
from collections import OrderedDict,Counter
import numpy as np
from PIL import Image,ImageDraw
from scipy.interpolate import PchipInterpolator
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results';OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT.parent/'motion_lab'))
from motion_lab import parts,loft,orientation,preview,Raster,basis,solve2,rot_axis,norm,unit,smooth,smoother,box_arrays,render,sheet,font,make_video,opposing_print
FPS=24;CYCLE=144;FRAMES=CYCLE*2
# Original simplified human fixture, dark blue uniform and silver cropped hair;
# colors/proportions only inspired by the earlier user-shared silver-haired uniform figure.
NAVY='314c6a';BLUE='456883';PALE='cad7d8';SKIN='c38d71';HAIR='b9cbd3';DARK='263343'
# Coordinate system: author +Z up, -Y forward, +X own left
def caprod(name,a,b,r,col,n=20):
    parts.grp(name);parts.tube([a,b],[r,r],col,N=n,steps=1)
def ell(name,c,r,col,N=28,M=18,rot=None):
    parts.grp(name);parts.ellipsoid(c,r,col,N=N,M=M,rot=rot)
def box(name,c,size,col):
    parts.grp(name);p,f=box_arrays(c,size);parts.add(p,f,col,flat=True)
def loft_z(name,stations,radii,col,nr=48,na=64,center_y=None):
    """Elliptical cross-section carrier, not reconstruction."""
    z=np.linspace(stations[0],stations[-1],nr);rr=PchipInterpolator(stations,radii,axis=0)(z)
    y=np.zeros_like(z) if center_y is None else PchipInterpolator(stations,center_y)(z)
    a=np.arange(na)*2*np.pi/na
    rows=np.stack([rr[:,0,None]*np.cos(a)[None,:],y[:,None]+rr[:,1,None]*np.sin(a)[None,:],np.broadcast_to(z[:,None],(nr,na))],axis=-1)
    v,f=loft.closed_strip(rows);parts.grp(name);parts.add(v,f,col)
def get_groups():
    # Independent groups for actual exports and motion modules.
    return {k:[tuple(np.array(a,copy=True) for a in x) for x in v] for k,v in parts.GROUPS.items()}
def append_group(name,mesh):
    # mesh = positions, faces, normals, colors; already in author space; no recomputation here.
    parts.GROUPS[name]=[mesh]
def merge_groups(groups):
    p=[];f=[];n=[];c=[];off=0
    for items in groups.values():
        for v,ix,no,co in items:
            p.append(v);f.append(ix+off);n.append(no);c.append(co);off+=len(v)
    return np.concatenate(p),np.concatenate(f),np.concatenate(n),np.concatenate(c)
def frozen(groups):
    return {k:merge_groups({k:v}) for k,v in groups.items()}

def construct_static():
    parts.reset()
    # Athletic stylized adult, 1.76 m; short fitted jacket, trousers, boots.
    loft_z('uniform_torso',[.95,1.02,1.12,1.25,1.37,1.46,1.49],[[.14,.09],[.17,.108],[.129,.086],[.145,.105],[.187,.118],[.178,.087],[.08,.064]],NAVY,72,96,center_y=[.015,.015,.01,-.006,-.008,.002,.006])
    loft_z('trouser_hips',[.83,.88,.95,1.04],[[.14,.088],[.16,.10],[.164,.105],[.148,.085]],DARK,44,84)
    # paneling attached to front carrier; restrained reference-inspired jacket trim.
    for side in [-1,1]:
        parts.grp('jacket_seam_'+str(side))
        parts.tube([[side*.12,-.074,1.46],[side*.126,-.101,1.36],[side*.113,-.099,1.27],[side*.082,-.084,1.14],[side*.091,-.089,1.02]],[.009,.009,.008,.007,.008],PALE,N=12,steps=3)
    parts.grp('jacket_center_zip');parts.tube([[0,-.065,1.49],[0,-.121,1.36],[0,-.112,1.25],[0,-.081,1.13],[0,-.106,1.02]],[.005]*5,'728997',N=10,steps=4)
    loft_z('belt',[.985,.991,1.029,1.035],[[.158,.106],[.169,.112],[.158,.104],[.151,.1]],'233548',12,80)
    box('belt_buckle',[0,-.116,1.01],[.068,.018,.038],'b4a479')
    # Collar / neck fixed; head may turn about neck.
    ell('neck',[0,0,1.49],[.052,.048,.072],SKIN,30,20)
    loft_z('collar',[1.448,1.475,1.513],[[.083,.069],[.066,.059],[.058,.051]],'263e59',20,64)
    for side in [-1,1]:
        # Separate shoulder trim; arms overlap fitted upper sleeve root, no hard joint socket.
        ell('shoulder_'+str(side),[side*.168,.003,1.418],[.067,.084,.069],NAVY,28,18)
        box('epaulette_'+str(side),[side*.145,.004,1.482],[.096,.064,.017],'24364b')
        for a in [-.022,.014]:box('rank_'+str(side)+str(a),[side*.145+a,-.012,1.492],[.009,.049,.004],'bda779')
    # Feet in stable planted pose, exact flat soles using box with rounded above mesh.
    for side in [-1,1]:
        x=side*.115
        box('sole_'+str(side),[x,-.057,.018],[.134,.258,.036],'202c34')
        ell('boot_toe_'+str(side),[x,-.111,.059],[.065,.077,.043],'34434c',32,18)
        ell('boot_ankle_'+str(side),[x,.003,.112],[.064,.074,.104],'35434e',32,22)
        for y,z in [(-.061,.096),(-.041,.117),(-.016,.139)]:caprod('boot_lace_'+str(side)+str(z),[x-.035,y,z],[x+.035,y,z],.003,'84919a',12)
    return frozen(get_groups())

def head_geometry():
    parts.reset()
    # Continuous radial head with modest front nose/mouth relief; short cap hair.
    z=np.linspace(1.527,1.775,84);a=np.arange(96)*2*np.pi/96
    prof=PchipInterpolator([1.527,1.546,1.575,1.61,1.66,1.71,1.749,1.775],
          [[.026,.028],[.051,.044],[.071,.063],[.087,.077],[.092,.084],[.087,.08],[.065,.061],[.003,.003]],axis=0)(z)
    # angle measured from forward -Y
    aa=(a+np.pi)%(2*np.pi)-np.pi
    x=prof[:,0,None]*np.sin(a);y=-prof[:,1,None]*np.cos(a)
    def relief(a0,z0,aw,zw,amp):
        da=(aa-a0+np.pi)%(2*np.pi)-np.pi
        return amp*np.maximum(0,1-(da[None,:]/aw)**2)**2*np.maximum(0,1-((z[:,None]-z0)/zw)**2)**2
    y-=relief(0,1.632,.34,.046,.025)+relief(0,1.588,.48,.013,.006)
    rows=np.stack([x,y,np.broadcast_to(z[:,None],x.shape)],-1);v,f=loft.closed_strip(rows)
    parts.grp('face');parts.add(v,f,SKIN)
    # Stylized eyes and eyebrows inset against head, not photo likeness.
    for side in [-1,1]:
        ell('ear_'+str(side),[side*.086,.001,1.635],[.018,.022,.034],SKIN,24,14)
        ell('eye_'+str(side),[side*.034,-.076,1.663],[.025,.011,.014],'ddd4c5',26,14)
        ell('iris_'+str(side),[side*.034,-.087,1.663],[.011,.005,.011],'4b5d64',20,12)
        ell('pupil_'+str(side),[side*.034,-.092,1.663],[.004,.002,.006],'182a35',18,10)
        parts.grp('brow_'+str(side));parts.tube([[side*.016,-.080,1.687],[side*.035,-.083,1.692],[side*.053,-.075,1.687]],[.004,.0045,.0035],'526472',N=10,steps=3)
    parts.grp('mouth');parts.tube([[-.022,-.067,1.585],[0,-.073,1.582],[.022,-.067,1.585]],[.0027,.003,.0027],'785543',N=12,steps=4)
    # cap shaped to cranium and several broad, close-seated swept locks
    ell('hair_cap',[0,.013,1.713],[.097,.09,.084],HAIR,48,26)
    for i,x in enumerate(np.linspace(-.071,.062,7)):
        pts=[[x,-.058,1.718],[x+.017,-.073,1.752],[x+.035,-.02,1.775],[x+.023,.047,1.765]]
        parts.grp('hair_lock_'+str(i));parts.tube(pts,[.018,.024,.022,.010],['c8d5d8','acbfca','d2dedf'][i%3],N=16,steps=3,aspect=.77)
    return merge_groups(get_groups())

# The limb scaffold: same section identity at all frames; explicit radius profile
# and capped bend transition based on the prior Controlled Ring experiment.
class Limb:
    def __init__(self,name,l1,l2,radius,color,nr=92,na=64):
        self.name=name;self.l1=l1;self.l2=l2;self.color=color
        self.s=np.linspace(0,l1+l2,nr);self.nr=nr;self.na=na
        z=np.array([0,.055,.23,.39,.49,.54,.64,.80,1.])* (l1+l2)
        rr=PchipInterpolator(z,radius,axis=0)(self.s)
        self.rr=rr;ang=np.arange(na)*2*np.pi/na
        self.off=np.stack([np.zeros((nr,na)),rr[:,0,None]*np.cos(ang),rr[:,1,None]*np.sin(ang)],-1)
        self.c=np.c_[self.s,np.zeros((nr,2))]
        self.rest=self.c[:,None,:]+self.off
        p,f=loft.closed_strip(self.rest)
        # determine winding exactly once as production exporter does
        q=p-p.mean(0);a,b,c=q[f.T];fn=np.cross(b-a,c-a)
        self.f=(f[:,[0,2,1]] if (a*fn).sum()<0 else f).astype(np.int32)
        base=parts.col(color);self.colors=np.tile(base,(len(p),1)).astype('f4')
        # Fabric seams subtle color at each angle; no vertex-index/layout changes.
        wave=1+.035*np.cos(ang*3)
        self.colors[:-2]*=np.tile(wave,nr)[:,None]
        self.colors=np.clip(self.colors,0,255)
    def deform(self,theta,R,root):
        theta=float(theta);s=self.s;l1=self.l1;l2=self.l2;off=self.off
        if theta<1e-7:rows=self.rest
        else:
            pivot=np.array([l1,0.,0.]);rt=rot_axis([0,-1,0],theta)
            # Widen modestly relative to limb size, not full-volume preservation at deep flexion.
            h=min(.42*min(l1,l2),(.09+.025*float(smooth((theta-math.pi/2)/math.radians(55))))*(min(l1,l2)/.27))
            rad=h/math.tan(theta/2);q=np.clip((s-(l1-h))/(2*h),0,1);ang=q*theta
            ctr=np.c_[l1-h+rad*np.sin(ang),np.zeros_like(s),rad*(1-np.cos(ang))]
            pre=s<=l1-h;post=s>=l1+h;ctr[pre]=self.c[pre];ctr[post]=(self.c[post]-pivot)@rt.T+pivot
            z=off[:,:,2].copy();taper=smooth(q/.13)*smooth((1-q)/.13);z-=taper[:,None]*np.maximum(0,z-.82*rad)
            x=-np.sin(ang)[:,None]*z;z=np.cos(ang)[:,None]*z
            rows=ctr[:,None,:]+np.stack([x,off[:,:,1],z],-1)
        v=rows.reshape(-1,3);v=np.vstack([v,rows[0].mean(0),rows[-1].mean(0)])
        p=(v@R.T+root).astype('f4')
        n=normals(p,self.f)
        return p,self.f,n,self.colors
def normals(p,f):
    a,b,c=p[f.T];fn=np.cross(b-a,c-a)
    ix=f.ravel();normal=np.stack([np.bincount(ix,weights=np.repeat(fn[:,j],3),minlength=len(p)) for j in range(3)],1).astype('f4')
    ln=np.linalg.norm(normal,axis=1);return normal/np.maximum(ln[:,None],1e-12)
def rigid(mesh,R,t):
    p,f,n,c=mesh
    return (p@R.T+t).astype('f4'),f,(n@R.T).astype('f4'),c
def hand_geometry(side):
    # Hand local: finger axis -Y, palm width X, thickness Z. Index straight, other fingers naturally curved.
    parts.reset()
    ell('palm',[0,-.044,0],[.033,.044,.018],SKIN,28,18)
    for i,(x,l) in enumerate(zip([-.025,-.008,.010,.027],[.063,.073,.080,.059])):
        x*=side
        if i==2:
            pts=[[x,-.071,0],[x,-.105,0],[x,-.145,0]]
        else:
            pts=[[x,-.072,0],[x,-.098,-.010],[x,-(.082+l*.40),-.025]]
        parts.grp('digit_'+str(i));parts.tube(pts,[.010,.008,.004],SKIN,N=16,steps=4)
    parts.grp('thumb');parts.tube([[-.029*side,-.020,-.002],[-.045*side,-.052,-.013],[-.038*side,-.075,-.019]],[.012,.010,.005],SKIN,N=18,steps=4)
    # cuff connector hides neutral wrist transition with slight overlap, no floating gap
    ell('wrist_base',[0,-.008,0],[.025,.025,.020],SKIN,24,14)
    return merge_groups(get_groups())

def build_fixture(nr=92,na=64):
    static=construct_static();head=head_geometry();hands={side:hand_geometry(side) for side in [-1,1]}
    roots={};limbs={}
    armrad=np.array([[.048,.055],[.061,.062],[.052,.053],[.042,.045],[.04,.042],[.043,.043],[.043,.045],[.033,.035],[.026,.024]])
    legrad=np.array([[.072,.087],[.084,.087],[.08,.078],[.065,.065],[.054,.05],[.055,.052],[.062,.058],[.048,.046],[.043,.041]])
    for side in [-1,1]:
        roots['arm'+str(side)]=np.array([side*.188,.005,1.427])
        roots['leg'+str(side)]=np.array([side*.092,.012,.917])
        limbs['arm'+str(side)]=Limb('arm'+str(side),.305,.275,armrad,BLUE,nr,na)
        limbs['leg'+str(side)]=Limb('leg'+str(side),.419,.398,legrad,DARK,nr,na)
    parts.reset()
    box('pedestal_base',[.27,-.645,.035],[.36,.36,.07],'465666')
    box('pedestal_column',[.27,-.645,.59],[.17,.19,1.12],'65798b')
    box('control_housing',[.27,-.645,1.235],[.26,.15,.24],'3d5365')
    caprod('button_bezel',[.27,-.567,1.25],[.27,-.551,1.25],.064,'293c4e',48)
    # face at Y=-.535; button moves inward 12 mm
    caprod('button',[.27,-.558,1.25],[.27,-.535,1.25],.044,'d49a3e',48)
    box('floor',[0,-.22,-.035],[1.75,1.7,.07],'6c7c87')
    env=frozen(get_groups());button=env.pop('button');static_scene=static|env
    return dict(static=static,scene_static=static_scene,head=head,hands=hands,limbs=limbs,roots=roots,button=button)

# One repetitive 6-second action. 1.2 sec rest, approach, depress, hold,
# release, return, then rest. Each repeated cycle uses identical compiled inputs.
def controls(i):
    k=i%CYCLE
    if k<28:u=0.;press=0.;stage='Rest'
    elif k<54:u=float(smoother((k-28)/26));press=0.;stage='Reach'
    elif k<62:u=1.;press=float(smoother((k-54)/8));stage='Press'
    elif k<86:u=1.;press=1.;stage='Hold'
    elif k<94:u=1.;press=float(1-smoother((k-86)/8));stage='Release'
    elif k<120:u=float(1-smoother((k-94)/26));press=0.;stage='Return'
    else:u=0.;press=0.;stage='Rest'
    return k,u,press,stage
def limb_pose(root,target,l1,l2,pole):
    e,w,state,di=solve2(root,target,l1,l2,pole,flex_max=math.radians(145))
    a=unit(e-root);normal=unit(np.cross(state[0],state[1]));z=unit(np.cross(a,normal));normal=np.cross(z,a)
    R=np.column_stack([a,normal,z]);b=unit(w-e)
    theta=math.acos(float(np.clip(np.dot(a,b),-1,1)))
    return theta,R,w,di,e

def pose_at(f,i):
    k,u,press,stage=controls(i);mods={};r=f['roots']
    head_angle=math.radians(18)*u
    hr=rot_axis([0,0,1],head_angle);hp=np.array([0.,0,1.505])
    mods['head']=(hr,hp-hr@hp)
    # stationary legs use a slight fixed knee bend, with foot bottom on floor.
    for side in [-1,1]:
        name='leg'+str(side);th,R,w,di,e=limb_pose(r[name],np.array([side*.115,0,.112]),.419,.398,[0,-1,0]);mods[name]=(th,R,r[name])
    # free arm relaxed, active arm moves with a smooth wrist orientation.
    for side in [-1,1]:
        name='arm'+str(side);root=r[name];rest=np.array([side*.238,-.03,.881])
        # local relaxed direction -Y rotates toward -Z; active hand extends index forward.
        if side==1:
            ang=math.pi/2*(1-u);handR=rot_axis([1,0,0],ang)
            # fingertip exact end-plane position of straight test index (x=.010)
            site=np.array([.010,-.145,0])
            target=np.array([.27,-.535-.012*press,1.25])
            contact_w=target-handR@site
            wt=rest+(contact_w-rest)*u
        else:
            handR=rot_axis([1,0,0],math.pi/2);wt=rest;target=None
        th,R,w,di,e=limb_pose(root,wt,.305,.275,[side*.9,.05,-.25])
        mods[name]=(th,R,root)
        mods['hand'+str(side)]=(handR,w)
        if side==1:
            tip=w+handR@site;err=norm(tip-target) if u==1 else None
            check={'reach_u':u,'press':press,'stage':stage,'grip_error_mm':None if err is None else err*1000,'clamped':di['clamped'],'wrist':w.tolist(),'index_tip':tip.tolist(),'target':target.tolist(),'elbow_flexion_deg':math.degrees(th)}
    mods['button']=(np.eye(3),np.array([0,-.012*press,0]))
    return mods,check
# Exact keys are the actual solved transforms, not approximate target thresholds.
def key(params):
    return b''.join(np.asarray(x,dtype='<f8').tobytes() for x in params)
def compute(f,name,params):
    if name in f['limbs']:return f['limbs'][name].deform(*params)
    m=f['head'] if name=='head' else f['button'] if name=='button' else f['hands'][int(name[4:])]
    return rigid(m,*params)
class Evaluator:
    def __init__(self,f,pose0,mode,budget=64*1024**2):
        self.f=f;self.mode=mode;self.budget=budget
        self.last={};self.bank={};self.lru=OrderedDict();self.bytes=0;self.peak=0
        self.count=Counter();self.per=Counter()
        if mode in ('rest','cycle'):
            for name,p in pose0.items():
                k=key(p);v=compute(f,name,p);self.bank[name]=(k,v);self.count['precomputed']+=1
        self.peak=sum(self.size(v) for _,v in self.bank.values())
    @staticmethod
    def size(v):return v[0].nbytes+v[2].nbytes # only unique cached positions/normals; immutable topology/colors shared
    def evaluate(self,pose):
        out={}
        for name,p in pose.items():
            k=key(p) if self.mode!='always' else None;entry=self.last.get(name)
            if self.mode!='always' and entry is not None and entry[0]==k:
                v=entry[1];self.count['last_hit']+=1
            elif name in self.bank and self.bank[name][0]==k:
                v=self.bank[name][1];self.count['rest_hit']+=1
            elif self.mode=='cycle' and (name,k) in self.lru:
                v=self.lru[(name,k)];self.lru.move_to_end((name,k));self.count['cycle_hit']+=1
            else:
                v=compute(self.f,name,p);self.count['computed']+=1;self.per[name]+=1
                if self.mode=='cycle':
                    size=self.size(v)
                    if size<=self.budget:
                        self.lru[(name,k)]=v;self.bytes+=size
                        while self.bytes>self.budget:
                            _,drop=self.lru.popitem(last=False);self.bytes-=self.size(drop);self.count['evicted']+=1
                        self.peak=max(self.peak,self.bytes+sum(self.size(x) for _,x in self.bank.values()))
            if self.mode!='always':self.last[name]=(k,v)
            out[name]=v
        return out

def assemble(groups):
    p,f,n,c=merge_groups({k:[v] for k,v in groups.items()})
    return (orientation.author_to_gltf(p).astype('f4'),orientation.author_to_gltf(n).astype('f4'),c,f.astype('u4'))
def render_scene(r,groups,center,scale,yaw,pitch,size,clay=False):
    return render(r,assemble(groups),center,scale,yaw,pitch,size,clay)
def export_scene(path,groups):
    parts.reset()
    for name,v in groups.items():append_group(name,v)
    return parts.export(path)
def benchmark(f,poses):
    results={};whole={}
    for mode in ['always','dirty','rest','cycle']:
        timings=[];setup=[];all_counts=[]
        for rep in range(3):
            start=time.perf_counter();ev=Evaluator(f,poses[0],mode);setup.append((time.perf_counter()-start)*1000)
            start=time.perf_counter()
            for p in poses:out=ev.evaluate(p)
            timings.append((time.perf_counter()-start)*1000);all_counts.append(dict(ev.count))
        results[mode]=dict(median_total_ms=float(np.median(timings)),ms_per_frame=float(np.median(timings)/len(poses)),median_setup_ms=float(np.median(setup)),counts=all_counts[-1],computed_by_module=dict(ev.per),pose_bank_peak_mib=ev.peak/1024**2,repeats=3)
        print('bench',mode,results[mode],flush=True)
    # Independent full-frame bit-for-bit check of positions and normals for each method,
    # including the repeated cycle and reset; compare topology/color as well.
    evs={m:Evaluator(f,poses[0],m) for m in results};mismatches={m:0 for m in results};resets=[]
    first=None;last=None
    for i,p in enumerate(poses):
        outs={m:ev.evaluate(p) for m,ev in evs.items()}
        base=outs['always']
        for m,out in outs.items():
            if any(not np.array_equal(a,b) for k in base for a,b in zip(base[k],out[k])):mismatches[m]+=1
        if i==0:first={k:v[0].copy() for k,v in base.items()}
        if controls(i)[3]=='Rest':
            if all(np.array_equal(first[k],v[0]) for k,v in base.items()):resets.append(i)
    return results,mismatches,len(resets)

def main():
    t=time.perf_counter();f=build_fixture();r=Raster()
    ts=time.perf_counter();pc=[pose_at(f,i) for i in range(FRAMES)];compile_s=time.perf_counter()-ts;poses=[x[0] for x in pc];checks=[x[1] for x in pc]
    base=Evaluator(f,poses[0],'always').evaluate(poses[0]);scene=f['scene_static']|base
    stats=export_scene(OUT/'character_scene_rest.glb',scene)
    stats_char=export_scene(OUT/'character_rest.glb',f['static']|{k:v for k,v in base.items() if k!='button'})
    # Inspect actual exported snapshots via original Studio reader.
    pics=[];snap_times=[(0,'rest'),(54,'reach'),(74,'hold'),(110,'return')]
    for idx,lab in snap_times:
        posed=Evaluator(f,poses[0],'always').evaluate(poses[idx]);g=f['scene_static']|posed
        path=OUT/f'{lab}_pose.glb';export_scene(path,g);mesh=preview.read_glb(path)
        for yaw in [-40,40,90]:
            pics.append((lab+' | yaw '+str(yaw),render(r,mesh,[.02,-.20,.90],235,yaw,12,(390,540))))
    sheet(pics,'Actual GLB poses: three camera angles per phase',cols=3,tile=(300,380)).save(OUT/'pose_inspection.png')
    # ContactPrint from actual mesh, opposing depth along author Y (button front), transform to local Z.
    # upper/lower project in a rotated inspection frame z=y, x=x, y=z.
    hold=Evaluator(f,poses[0],'always').evaluate(poses[74]);hand=hold['hand1'];but=hold['button']
    def contact_geom(m):
        v,ix,_,_=m;return v[:,[0,2,1]],ix
    met,im=opposing_print(r,contact_geom(hand),contact_geom(but),[.27,1.25],n=64,span=.115)
    sheet([('Index / button',im)],'ContactPrint at held button',cols=1,tile=(400,320),footer='Green near contact; blue gap; red penetration > 1 mm.').save(OUT/'button_contact.png')
    # First benchmark all four methods, then render; avoid timing contention.
    bench,mismatch,exact_rest_frames=benchmark(f,poses)
    # Separate 100% animated all-limbs workload not included: this action deliberately uses rest/hold intervals.
    ev=Evaluator(f,poses[0],'cycle');render_ms=[];update_ms=[]
    size=(1120,600)
    def frames():
        for i,p in enumerate(poses):
            st=time.perf_counter();out=ev.evaluate(p);update_ms.append((time.perf_counter()-st)*1000);g=f['scene_static']|out
            st=time.perf_counter();mesh=assemble(g)
            # wide / close, both useful to see feet and contact.
            a=render(r,mesh,[.04,-.20,.91],265,-42+6*np.sin(2*np.pi*i/FRAMES),11,(560,540))
            b=render(r,mesh,[.19,-.29,1.28],600,49,11,(560,540))
            im=Image.new('RGB',size,(23,30,39));im.paste(a,(0,35));im.paste(b,(560,35));dr=ImageDraw.Draw(im)
            dr.text((12,7),'MOTION LAB / exact rest + held + repeating pose cache',font=font(19),fill='white')
            stage=checks[i]['stage'];dr.text((12,578),f'{i/FPS:05.2f}s | cycle {i//CYCLE+1} | {stage} | module updates: {ev.count["computed"]} cumulative',font=font(15),fill='white')
            render_ms.append((time.perf_counter()-st)*1000);yield im
    make_video(OUT/'character_rest_cycles.mp4',frames(),size,FPS)
    geo=[]
    for p in OUT.glob('*.glb'):
        v,n,c,ix,names=preview.read_glb(p);a,b,d=v[ix.T];area=np.linalg.norm(np.cross(b-a,d-a),axis=1)*.5
        geo.append(dict(file=p.name,vertices=len(v),triangles=len(ix),groups=len(names),degenerate=int(np.sum(area<1e-12)),finite=bool(np.isfinite(v).all())))
    report=dict(experiment='02 rest + selective pose caching',production_changed=False,frames=FRAMES,fps=FPS,character_stats=stats_char,scene_stats=stats,pose_compile_ms=compile_s*1000,benchmark=bench,bitwise_mismatched_frames=mismatch,exact_rest_frames=exact_rest_frames,contact=met,max_tip_error_mm=max(c['grip_error_mm'] for c in checks if c['grip_error_mm'] is not None),clamped_frames=sum(c['clamped'] for c in checks),max_flexion_deg=max(c['elbow_flexion_deg'] for c in checks),render_compose_median_ms=float(np.median(render_ms)),cached_update_median_ms=float(np.median(update_ms)),cached_update_mean_ms=float(np.mean(update_ms)),geometry=geo,elapsed_seconds=time.perf_counter()-t,notes=['one repeated button-press action, planted feet; not a walk or full rig','only positions/normals counted in pose cache memory; shared topology/colors not counted','per-frame full geometry assembly/render still performed, both variants identical','repeated clip cache assumes already compiled identical full transforms; no interpolation, no approximate key','actual author-space contact check for held index vs button; opposing depth limited to local surfaces'])
    (OUT/'metrics.json').write_text(json.dumps(report,indent=2)+'\n')
    print('RESULT',json.dumps(report),flush=True)
if __name__=='__main__':main()
