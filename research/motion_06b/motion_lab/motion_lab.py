"""CPU3D Motion Lab experimental fixtures. Does not modify installed skill.
Run with: OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python motion_lab.py
Uses unchanged CPU3D Hybrid v1.9.9 parts/loft/orientation and Studio CPU rasterizer.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'): os.environ[k]='1'
import sys, math, time, json, subprocess, multiprocessing as mp
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results'; OUT.mkdir(exist_ok=True)
SKILL=Path(os.environ.get('CPU3D_SKILL',str(Path.home()/'.codex/skills/remote-skills/skill-6b263889898c8191a8ebe1cc16e93fe0')))
sys.path.insert(0,str(SKILL/'scripts/stable'))
import parts, loft, orientation, preview
from native import Raster,basis
from scipy.interpolate import PchipInterpolator

def norm(a): return float(np.linalg.norm(a))
def unit(a):
    a=np.asarray(a,float);m=norm(a)
    if m<1e-12: raise ValueError('zero axis')
    return a/m
def smooth(x):
    x=np.clip(x,0,1); return x*x*(3-2*x)
def smoother(x):
    x=np.clip(x,0,1);return x**3*(10+x*(-15+6*x))
def perp(u):
    a=np.eye(3)[np.argmin(np.abs(u))];return unit(a-u*np.dot(a,u))
def rot_axis(axis,theta):
    a=unit(axis);x,y,z=a
    K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    return np.eye(3)+np.sin(theta)*K+(1-np.cos(theta))*(K@K)
def solve2(o,t,l1,l2,pole,state=None,dt=1/30,flex_max=np.pi):
    """Stateful analytic triangle. Pole is preferred bend direction in world after parent transform.
    flexion is 0 at straight. Geometric and joint-limit clamp distinguished."""
    o,t,pole=map(lambda a:np.asarray(a,float),(o,t,pole))
    d=t-o;raw=norm(d)
    u=d/raw if raw>1e-12 else (state[0] if state is not None else np.array([1.,0,0]))
    rmin=math.sqrt(max(0,l1*l1+l2*l2+2*l1*l2*math.cos(flex_max)))
    r=float(np.clip(raw,max(rmin,1e-12),l1+l2))
    w=o+r*u
    x=(l1*l1-l2*l2+r*r)/(2*r);h=math.sqrt(max(0,l1*l1-x*x))
    cand=pole-u*np.dot(pole,u);s=norm(cand)
    if state is not None:
        prev_u,prev_b=state
        # Rotation-minimizing transport where direction change isn't antipodal.
        m=prev_u+u
        prev=prev_b-2*np.dot(prev_b,m)/np.dot(m,m)*m if np.dot(m,m)>1e-10 else prev_b
        prev=prev-u*np.dot(prev,u);prev=unit(prev) if norm(prev)>1e-10 else perp(u)
    else: prev=unit(cand) if s>1e-10 else perp(u)
    b=prev.copy()
    if s>1e-10 and h>0.003:
        c=cand/s
        phi=math.atan2(np.dot(u,np.cross(prev,c)),np.clip(np.dot(prev,c),-1,1))
        blend=float(smooth(s/max(norm(pole),1e-12)/.15))*float(smooth((h-.003)/.012))
        b=rot_axis(u,float(np.clip(phi*blend,-8*dt,8*dt)))@prev
    e=o+x*u+h*b
    return e,w,(u,b),{'distance':raw,'residual':norm(w-t),'clamped':abs(r-raw)>1e-9}

def batch2(o,targets,l1,l2,pole):
    """Vectorized offline fast path for a healthy pole; reject ambiguous/near-straight clips.
    Stateful solve2 remains the fallback for unsafe intervals."""
    delta=targets-o;raw=np.linalg.norm(delta,axis=1)
    if np.any(raw<1e-12): raise ValueError('zero direction: use stateful')
    u=delta/raw[:,None]
    r=np.clip(raw,abs(l1-l2),l1+l2)
    x=(l1*l1-l2*l2+r*r)/(2*np.maximum(r,1e-12));h=np.sqrt(np.maximum(0,l1*l1-x*x))
    b=pole-u*(u@pole)[:,None];bn=np.linalg.norm(b,axis=1)
    if np.any(bn<.15*norm(pole)) or np.any(h<.015):raise ValueError('weak pole: use stateful')
    b/=bn[:,None]
    if np.any(np.sum(b[1:]*b[:-1],axis=1)<.95):raise ValueError('rapid pole changes: use stateful')
    return o+x[:,None]*u+h[:,None]*b,o+r[:,None]*u

def fabrik(o,t,lens,p,its=12,tol=1e-4):
    """Position-only comparison; unrestrained bend (not equivalent pole/limits)."""
    p=p.copy()
    if norm(t-o)>=sum(lens):
        u=unit(t-o)
        return np.vstack([o,o+lens[0]*u,o+sum(lens)*u]),0
    for k in range(its):
        p[-1]=t
        for i in range(len(lens)-1,-1,-1):
            p[i]=p[i+1]+lens[i]*unit(p[i]-p[i+1])
        p[0]=o
        for i in range(len(lens)):
            p[i+1]=p[i]+lens[i]*unit(p[i+1]-p[i])
        if norm(p[-1]-t)<=tol:break
    return p,k+1

def solver_bench():
    f=np.arange(300)/299*2*np.pi
    targets=np.stack([.35+.09*np.sin(f),-.16+.06*np.cos(f),-.12+.05*np.sin(2*f)],1)
    origin=np.zeros(3);pole=np.array([0.,0.,-1.]);l1,l2=.31,.27
    def a():
        state=None;errs=[];bones=[]
        for t in targets:
            e,w,state,diag=solve2(origin,t,l1,l2,pole,state)
            errs.append(norm(w-t));bones.append(max(abs(norm(e)-l1),abs(norm(w-e)-l2)))
        return max(errs),max(bones)
    def b():
        p=np.array([[0.,0.,0.],[.22,0.,-.2184],[.44,-.12,-.12]])
        errs=[];iters=[];bones=[]
        for t in targets:
            p,k=fabrik(origin,t,[l1,l2],p)
            errs.append(norm(p[-1]-t));iters.append(k);bones.append(max(abs(norm(p[1]-p[0])-l1),abs(norm(p[2]-p[1])-l2)))
        return max(errs),max(bones),float(np.mean(iters))
    def timeit(fn,n=5):
        fn();ts=[]
        for _ in range(n):
            t=time.perf_counter();x=fn();ts.append(time.perf_counter()-t)
        return float(np.median(ts))*1000/len(targets),x
    t1,ar=timeit(a);t2,br=timeit(b)
    def bat(): return batch2(origin,targets,l1,l2,pole)
    ts=[]
    for _ in range(40):
        tt=time.perf_counter();be,bw=bat();ts.append(time.perf_counter()-tt)
    tb=1000*float(np.median(ts))/len(targets)
    bat_err=float(np.max(np.linalg.norm(bw-targets,axis=1)))*1000
    bat_bone=float(max(np.max(abs(np.linalg.norm(be-origin,axis=1)-l1)),np.max(abs(np.linalg.norm(bw-be,axis=1)-l2))))*1000
    probes=[]
    for d in [.041,.30,.579,.68,0.]:
        t=np.array([d,0.,0.]);e,w,s,di=solve2(origin,t,l1,l2,pole)
        probes.append(dict(target_m=d,error_mm=1000*norm(w-t),max_length_error_mm=1000*max(abs(norm(e)-l1),abs(norm(w-e)-l2)),finite=bool(np.isfinite([e,w]).all())))
    # deliberately cross pole parallel, sweep near straight; measure frame-to-frame bend-axis change
    st=None;prev=None;fl=0;ma=0.
    for v in np.linspace(-.2,.2,240):
        t=.579*unit([1.,v,0.])
        e,w,st,di=solve2(origin,t,l1,l2,[1.,0.,0.],st)
        if prev is not None:
            dot=np.clip(np.dot(prev,st[1]),-1,1);ma=max(ma,float(np.degrees(np.arccos(dot))));fl+=dot<0
        prev=st[1]
    # planted feet: independent solve, analytic locks, not a gait validation
    drift=[];bl=[]
    for i in range(300):
        q=i/299*2*np.pi
        for side in [-1,1]:
            h=np.array([side*.09+.04*np.sin(q),.035*np.cos(q),.85+.02*np.sin(2*q)])
            ankle=np.array([side*.12,-.12,.08])
            e,w,_,di=solve2(h,ankle,.45,.43,[0,-1,0])
            drift.append(norm(w-ankle));bl.append(max(abs(norm(h-e)-.45),abs(norm(w-e)-.43)))
    return dict(frames=300,analytic_ms_per_chain=t1,batch_analytic_ms_per_chain=tb,batch_analytic_max_endpoint_mm=bat_err,batch_analytic_max_bone_mm=bat_bone,fabrik_ms_per_chain=t2,analytic_max_endpoint_mm=ar[0]*1000,analytic_max_bone_mm=ar[1]*1000,fabrik_max_endpoint_mm=br[0]*1000,fabrik_max_bone_mm=br[1]*1000,fabrik_mean_iterations=br[2],speed_ratio_fabrik_over_analytic=t2/t1,probes=probes,pole_sweep_max_change_deg=ma,pole_sweep_flips=int(fl),stance_max_ankle_error_mm=max(drift)*1000,stance_max_length_error_mm=max(bl)*1000)

# Arm: technical fixture with identical ring identity, topology, colors and rest endpoints.
L1=.31;L2=.27
def arm_rest(nr=97,na=64):
    s=np.linspace(0,L1+L2,nr)
    prof=PchipInterpolator([0,.035,.10,.19,.27,.31,.35,.41,.49,.58],np.array([[.042,.046],[.058,.055],[.066,.060],[.056,.05],[.044,.04],[.041,.043],[.046,.048],[.047,.042],[.033,.029],[.023,.025]]),axis=0)
    radii=prof(s)
    a=np.arange(na)*2*np.pi/na
    off=np.stack([np.zeros((nr,na)),radii[:,0,None]*np.cos(a),radii[:,1,None]*np.sin(a)],-1)
    centers=np.c_[s,np.zeros((nr,2))]
    rows=centers[:,None,:]+off
    p,f=loft.closed_strip(rows)
    # closed_strip orientation computed by parts.add. retain in author coordinates.
    return s,off,centers,rows,p,f

def posed_rows(theta,mode,data):
    s,off,c,rows,_,_=data; theta=float(theta)
    pvt=np.array([L1,0.,0.]);R=rot_axis([0,-1,0],theta)
    # common bone transforms and transition for LBS & simple rings
    w=smooth((s-(L1-.09))/.18)
    if mode=='LBS':
        t=(rows-pvt)@R.T+pvt
        return (1-w[:,None,None])*rows+w[:,None,None]*t
    if mode=='Ring':
        centers=(1-w[:,None])*c+w[:,None]*((c-pvt)@R.T+pvt)
        angle=w*theta
    elif mode in ('Adaptive ring','Controlled ring'):
        if abs(theta)<1e-8:return rows.copy()
        # tangent circular fillet. Adapt trim to avoid local pinching; cap width to keep wrist/shoulder rigid.
        # same bone pivots and endpoints; curved visible flesh centerline cuts the skeletal corner.
        h=min(.225,max(.09,1.30*.044*math.tan(theta/2))) if mode=='Adaptive ring' else .09+.025*float(smooth((theta-math.radians(90))/math.radians(55)))
        rad=h/math.tan(theta/2)
        q=np.clip((s-(L1-h))/(2*h),0,1);angle=q*theta
        centers=np.c_[L1-h+rad*np.sin(angle),np.zeros_like(s),rad*(1-np.cos(angle))]
        before=s<=L1-h;after=s>=L1+h
        centers[before]=c[before];centers[after]=(c[after]-pvt)@R.T+pvt
    else: raise ValueError(mode)
    co=np.cos(angle)[:,None];si=np.sin(angle)[:,None]
    # rotate every preserved ring in XZ bend plane, keeping section shape/area unchanged.
    out=off.copy()
    z=off[:,:,2].copy()
    if mode=='Controlled ring':
        # Local inner-crease compression instead of widening the whole bend to preserve all areas.
        # Smooth influence at station boundaries. Outer arc and transverse width stay unchanged.
        taper=smooth(q/.13)*smooth((1-q)/.13)
        cap=.82*rad
        z-=taper[:,None]*np.maximum(0,z-cap)
    out[:,:,0]=-si*z;out[:,:,2]=co*z
    return centers[:,None,:]+out

def angle_metrics(rows,data):
    s,off,c,rest,p,faces=data
    # Area of each ring, using 3D polygon area vector; valid for planar loft rings.
    def area(r): return .5*np.linalg.norm(np.cross(r,np.roll(r,-1,axis=1)).sum(axis=1),axis=1)
    ar=area(rows)/area(rest)
    old=np.linalg.norm(np.diff(rest,axis=0),axis=2)
    stretch=np.linalg.norm(np.diff(rows,axis=0),axis=2)/old
    ctr=rows.mean(axis=1);d=np.diff(ctr,axis=0)
    dot=(np.diff(rows,axis=0)*d[:,None,:]).sum(axis=-1)
    vertices,_=loft.closed_strip(rows)
    def volume(v):
        tri=v[faces];return abs(float(np.einsum('ij,ij->i',tri[:,0],np.cross(tri[:,1],tri[:,2])).sum()/6))
    return dict(min_section_area_pct=float(ar.min()*100),volume_pct=100*volume(vertices)/volume(p),max_axial_stretch=float(stretch.max()),p95_axial_stretch=float(np.percentile(stretch,95)),min_axial_stretch=float(stretch.min()),backward_edges_pct=float(100*np.mean(dot<0)))

def arm_metrics():
    d=arm_rest()
    return {str(a):{m:angle_metrics(posed_rows(math.radians(a),m,d),d) for m in ('LBS','Ring','Adaptive ring','Controlled ring')} for a in (0,30,60,90,120,145)}

# Low-cost contact print (plane fixture): signed bottom-object vs top-support depth maps.
def box_arrays(center,size):
    c=np.asarray(center);s=np.asarray(size)/2
    p=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])*s+c
    f=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
    return p,f
def contact_print(r,p,f,ground,n=48,span=.12):
    # View from underside for object lower envelope, from above for support plane.
    q=p.copy();q[:,:2]=(q[:,:2]/span+.5)*n;q[:,2]*=-1
    z=r(q,f,(n,n));valid=np.isfinite(z)
    gap=np.full(z.shape,np.nan,np.float32);gap[valid]=-z[valid]-ground
    return gap,valid
def contact_test(r):
    cases=[('Hover',.008,0),('Touch',0.,0),('Penetration',-.006,0),('Tilt',0.,12)]
    results={};images=[]
    for name,gap,deg in cases:
        p,f=box_arrays([0,0,.012],[.084,.055,.024])
        p=(p-[0,0,0])@rot_axis([1,0,0],math.radians(deg)).T+[0,0,gap]
        # actual analytic lower-surface extrema are bottom vertices for these tilts
        ts=[]
        for _ in range(35):
            t=time.perf_counter();a,v=contact_print(r,p,f,0);ts.append(time.perf_counter()-t)
        mask=np.zeros(a.shape+(3,),np.uint8)+25
        mask[v&(a>.001)]=[67,142,226];mask[v&(abs(a)<=.001)]=[48,207,132];mask[v&(a<-.001)]=[240,78,69]
        im=Image.fromarray(mask).resize((220,220),Image.Resampling.NEAREST)
        images.append((name,im))
        results[name]=dict(known_min_mm=1000*float(p[:,2].min()),raster_min_mm=1000*float(np.nanmin(a)),median_ms=float(np.median(ts)*1000),contact_pct=float(100*np.mean(abs(a[v])<=.001)),penetration_pct=float(100*np.mean(a[v]<-.001)))
    return results,images

def addbox(name,c,s,color):
    parts.grp(name);p,f=box_arrays(c,s);parts.add(p,f,color,flat=True)
def rod(name,a,b,r,color,N=20):
    parts.grp(name);parts.tube([a,b],[r,r],color,N,1)
def ell(name,c,rr,color,N=24,M=14):parts.grp(name);parts.ellipsoid(c,rr,color,N=N,M=M)
def add_arm_model(rows,data,hand_theta):
    parts.grp('arm_skin_continuous')
    p,f=loft.closed_strip(rows);parts.add(p,f,'c9896a')
    # neutral glove fingertips are separate rigid parts, same across method. Hand extends from wrist in +X.
    R=rot_axis([0,-1,0],hand_theta);pivot=np.array([L1,0,0])
    def xf(p):return (np.array(p)-pivot)@R.T+pivot
    # Thin cuff lets connection quality be inspected; not dynamic finger skinning.
    parts.grp('palm')
    parts.ellipsoid(xf([.615,0,0]),[.047,.036,.019],'cc9476',rot=R)
    for i,(y,le) in enumerate(zip([-.026,-.009,.009,.026],[.046,.063,.068,.052])):
        pts=[xf([.638,y,0]),xf([.638+le*.6,y*1.16,0]),xf([.638+le,y*1.19,-.003])]
        parts.grp('finger_'+str(i));parts.tube(pts,[.011,.0085,.004],'c98c6e',16,3)
    parts.grp('thumb');parts.tube([xf([.59,-.027,-.003]),xf([.617,-.053,-.005]),xf([.644,-.051,-.008])],[.013,.010,.005],'c98c6e',20,3)
def glb(path):
    return parts.export(path)
def collect():
    pp=[];nn=[];cc=[];ff=[];k=0
    for items in parts.GROUPS.values():
        for p,f,n,c in items:
            pp.append(p);nn.append(n);cc.append(c);ff.append(f+k);k+=len(p)
    return orientation.author_to_gltf(np.concatenate(pp)).astype('f4'),orientation.author_to_gltf(np.concatenate(nn)).astype('f4'),np.concatenate(cc),np.concatenate(ff).astype('u4')
def render(r,mesh,center,scale,yaw,pitch,size=(640,480),clay=False):
    p,n,c,f=mesh[:4];R=basis(-yaw,pitch)
    q=(p-orientation.author_to_gltf(center))@R.T
    q[:,:2]=q[:,:2]*scale+[size[0]/2,size[1]/2]
    light=np.array([-.5,-.7,.8]);light=light/np.linalg.norm(light)@R
    c=np.tile((153+73*(n@light))[:,None],(1,3)) if clay else c*(.64+.36*np.maximum(n@light,0))[:,None]
    return Image.fromarray(r(q,f,(size[1],size[0]),c))
def font(size):
    return ImageFont.truetype('DejaVuSans.ttf',size)
def sheet(items,title,cols=3,tile=(420,300),footer=None):
    w,h=tile;nr=math.ceil(len(items)/cols)
    im=Image.new('RGB',(cols*w,50+nr*(h+27)+(32 if footer else 0)),(24,30,39));d=ImageDraw.Draw(im)
    d.text((12,9),title,font=font(24),fill='white')
    for k,(label,pic) in enumerate(items):
        x=k%cols*w;y=50+k//cols*(h+27);pic=pic.copy();pic.thumbnail((w,h))
        im.paste(pic,(x+(w-pic.width)//2,y+(h-pic.height)//2))
        d.text((x+8,y+h+3),label,font=font(15),fill='white')
    if footer:d.text((12,im.height-25),footer,font=font(13),fill=(197,213,225))
    return im

# Rigid robot: pose has planted base, shoulder, actual offset grip and scripted attach/release.
S=np.array([.19,0,1.13]); OFF=np.array([0,-.085,0])
HOME=np.array([.35,-.20,1.045]); TARGET=np.array([.28,-.56,1.105]); LIFT=np.array([.28,-.47,1.30])
def motion(t):
    # 0-1 approach, 1-1.3 close, 1.3-2.2 lift, 2.2-3 hold, 3-4 lower, 4-4.3 open, 4.3-5 retreat.
    calc=lambda a,b,u:a+(b-a)*smoother(u)
    if t<1:g=calc(HOME,TARGET,t);jaw=.035
    elif t<1.3:g=TARGET;jaw=float(.035+(.011-.035)*smoother((t-1)/.3))
    elif t<2.2:g=calc(TARGET,LIFT,(t-1.3)/.9);jaw=.011
    elif t<3:g=LIFT;jaw=.011
    elif t<4:g=calc(LIFT,TARGET,(t-3)/1);jaw=.011
    elif t<4.3:g=TARGET;jaw=float(.011+(.035-.011)*smoother((t-4)/.3))
    else:g=calc(TARGET,HOME,(t-4.3)/.7);jaw=.035
    prop=(g-TARGET) if 1.3<=t<4 else np.zeros(3)
    return g,jaw,prop
def robot_scene(t,st=None,naive=False):
    grip,jaw,offset=motion(t)
    wrist_t=grip if naive else grip-OFF
    e,w,st,di=solve2(S,wrist_t,.31,.27,[1,0,-.12],st,flex_max=math.radians(150))
    actual=w+OFF
    if 1.3<=t<4: offset=actual-TARGET  # carry from solved contact, not independent path
    # geometry uses author Z-up. Static fixture pieces, intentional mechanical overlaps.
    parts.reset()
    addbox('floor',[0,-.23,-.035],[1.65,1.65,.07],'748797')
    # sturdy robot, separate torso and shoulders
    addbox('robot_chassis',[0,0,.24],[.32,.30,.22],'334b65')
    for x in [-.12,.12]:
        addbox('robot_foot_'+str(x),[x,-.045,.06],[.14,.25,.12],'243747')
        rod('leg_'+str(x),[x,0,.15],[x,0,.62],.048,'526e83')
        ell('knee_'+str(x),[x,0,.38],[.06,.06,.06],'2b4358')
    addbox('hip',[0,0,.65],[.29,.20,.16],'324e69')
    rod('spine',[0,0,.66],[0,0,1.0],.065,'526b86')
    addbox('torso',[0,0,1.00],[.32,.23,.25],'759fb4')
    addbox('chest_panel',[0,-.126,1.01],[.20,.03,.12],'263d54')
    for x in [-.065,0,.065]:ell('status_lights',[x,-.147,1.02],[.012,.007,.012],'e2bf64',12,8)
    rod('neck',[0,0,1.11],[0,0,1.22],.038,'304a60')
    addbox('robot_head',[0,-.012,1.28],[.24,.19,.16],'739db0')
    addbox('visor',[0,-.117,1.29],[.185,.025,.055],'1a3144')
    for x in [-.056,.056]:ell('eye_'+str(x),[x,-.134,1.29],[.023,.009,.019],'75dbdb',16,8)
    # inactive opposite arm
    rod('right_upper',[-.19,0,1.13],[-.24,0,.85],.045,'62869e')
    rod('right_forearm',[-.24,0,.85],[-.23,-.04,.61],.039,'8ca9b8')
    ell('right_hand',[-.23,-.04,.58],[.046,.035,.054],'344e63')
    ell('left_shoulder',S,[.062,.062,.062],'324c60')
    rod('left_upper',S,e,.046,'7fa6b9')
    ell('left_elbow',e,[.053,.053,.053],'364b5f')
    rod('left_forearm',e,w,.038,'a5bac4')
    ell('left_wrist',w,[.042,.039,.041],'384e60')
    # Gripper: fingers approach in -Y, close vertically around cylindrical bar (radius .011).
    addbox('gripper_palm',w+[0,-.036,0],[.071,.048,.057],'394e63')
    for s in [-1,1]:
        addbox('jaw_'+str(s),actual+[0,.012,s*(jaw+.006)],[.059,.052,.012],'bbc6ce')
        addbox('grip_pad_'+str(s),actual+[0,-.008,s*(jaw+.002)],[.053,.028,.004],'273747')
    # table and lantern (opaque diagnostic colored inserts, not real emissive glass).
    top=.83
    addbox('tabletop',[.28,-.59,top-.035],[.53,.49,.07],'93714e')
    for x in [.07,.49]:
        for y in [-.40,-.78]:addbox('table_leg_'+str(x)+str(y),[x,y,(top-.07)/2],[.065,.065,top-.07],'715336')
    pc=TARGET+offset
    # handle top/grip cylinder from x - .067 to x + .067.
    rod('lantern_grip',pc+[-.061,0,0],pc+[.061,0,0],.011,'ab843c')
    for x in [-.061,.061]:rod('lantern_handle_support',pc+[x,0,0],pc+[x,0,-.052],.010,'ab843c')
    base=pc+[0,0,-.275]
    rod('lantern_base',base,base+[0,0,.035],.071,'37464d')
    rod('lantern_light_core',base+[0,0,.037],base+[0,0,.205],.051,'e7bd65')
    rod('lantern_cap',base+[0,0,.205],base+[0,0,.222],.072,'46555c')
    for i,a in enumerate(np.linspace(0,2*np.pi,6,endpoint=False)):
        v=np.array([np.cos(a)*.061,np.sin(a)*.061,0]);rod('lantern_cage_'+str(i),base+v+[0,0,.025],base+v+[0,0,.211],.006,'52616a',12)
    # grip position and prop attachment geometry (ideal cylindrical contact, not force closure).
    metrics=dict(grip_error_mm=1000*norm(actual-grip),bone_error_mm=1000*max(abs(norm(S-e)-.31),abs(norm(w-e)-.27)),prop_base_mm=1000*float(base[2]),jaw_gap_mm=1000*(jaw-.011),wrist_clamped=bool(di['clamped']))
    return st,metrics
def named_geometry(name):
    p=[];f=[];off=0
    for v,ix,_,_ in parts.GROUPS[name]:
        p.append(v);f.append(ix+off);off+=len(v)
    return np.concatenate(p),np.concatenate(f)

def opposing_print(r,upper,lower,center,n=64,span=.085):
    def depth(obj,sign):
        p,f=obj;q=p.astype(float);q[:,:2]=((p[:,:2]-center)/span+.5)*n;q[:,2]*=sign
        return r(q,f,(n,n))
    a=depth(upper,-1);b=depth(lower,1);v=np.isfinite(a)&np.isfinite(b)
    gap=np.full(a.shape,np.nan,np.float32);gap[v]=-a[v]-b[v]
    im=np.zeros(gap.shape+(3,),np.uint8)+25
    im[v&(gap>.001)]=[67,142,226];im[v&(abs(gap)<=.001)]=[48,207,132];im[v&(gap<-.001)]=[240,78,69]
    return {'samples':int(v.sum()),'min_gap_mm':float(1000*np.nanmin(gap)),'contact_pct':float(100*np.mean(abs(gap[v])<=.001)),'penetration_pct':float(100*np.mean(gap[v]<-.001))},Image.fromarray(im).resize((240,240),Image.Resampling.NEAREST)

def real_contact_test(r):
    robot_scene(1.3)
    upper=opposing_print(r,named_geometry('grip_pad_1'),named_geometry('lantern_grip'),TARGET[:2])
    lower=opposing_print(r,named_geometry('lantern_grip'),named_geometry('grip_pad_-1'),TARGET[:2])
    foot=opposing_print(r,named_geometry('robot_foot_0.12'),named_geometry('floor'),[.12,-.045],span=.30)
    base=opposing_print(r,named_geometry('lantern_base'),named_geometry('tabletop'),TARGET[:2],span=.16)
    pairs=[('Upper pad / handle',upper),('Handle / lower pad',lower),('Foot / floor',foot),('Lantern / table',base)]
    sheet([(n,im) for n,(met,im) in pairs],'ContactPrint — actual robot geometry',cols=4,tile=(260,240),footer='Blue = gap > 1 mm  |  Green = near contact  |  Red = penetration > 1 mm').save(OUT/'robot_contact_print.png')
    return {n:met for n,(met,im) in pairs}

def make_video(path,frames,size,fps=24):
    import subprocess
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{size[0]}x{size[1]}','-framerate',str(fps),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-threads','4',str(path)],stdin=subprocess.PIPE)
    try:
        for im in frames:p.stdin.write(im.convert('RGB').tobytes())
    finally:p.stdin.close()
    if p.wait():raise RuntimeError('ffmpeg failed')

def robot_run(r):
    items=[];st=None;frame_metrics=[];timing=[]
    # Export pose snapshots first; render actual GLB at matched scale.
    for i,(t,lab) in enumerate([(0,'Rest'),(1.3,'Grip'),(2.25,'Lift'),(4,'Set down')]):
        st,met=robot_scene(t,st);path=OUT/('robot_'+lab.lower().replace(' ','_')+'.glb');glb(path)
        mesh=preview.read_glb(path)
        for y,view in [(38,'front 3/4'),(-52,'other side')]:
            items.append((lab+' | '+view,render(r,mesh,[.04,-.32,.72],230,y,15,(500,430))))
    sheet(items,'Robot reach, grip and lift — actual static GLB exports',cols=4,tile=(350,300)).save(OUT/'robot_inspection.png')
    # compare wrong wrist target versus offset-aware position at grasp
    c=[]
    for naive in [True,False]:
        _,met=robot_scene(1.3,None,naive);c.append(met)
        name='naive' if naive else 'offset'
        glb(OUT/f'robot_{name}_comparison.glb')
    st=None
    def frames():
        nonlocal st
        for i,t in enumerate(np.linspace(0,5,121)):
            start=time.perf_counter();st,met=robot_scene(t,st);mesh=collect();prep=time.perf_counter()-start
            start=time.perf_counter()
            a=render(r,mesh,[.04,-.32,.72],270,38,16,(560,480));b=render(r,mesh,[.23,-.40,1.03],600,-50,13,(560,480))
            im=Image.new('RGB',(1120,532),(24,30,39));im.paste(a,(0,38));im.paste(b,(560,38));d=ImageDraw.Draw(im)
            d.text((12,8),'CPU3D MOTION LAB / Robot contact test',font=font(18),fill='white')
            label='Reach' if t<1 else 'Close grip' if t<1.3 else 'Lift / hold' if t<3 else 'Lower' if t<4 else 'Release / retreat'
            d.text((12,515),f'{t:0.2f}s  {label}    grip residual {met["grip_error_mm"]:.3f} mm',font=font(13),fill='white')
            timing.append([prep,time.perf_counter()-start]);frame_metrics.append(met)
            yield im
    make_video(OUT/'robot_grasp.mp4',frames(),(1120,532))
    return dict(naive_grip_error_mm=c[0]['grip_error_mm'],offset_grip_error_mm=c[1]['grip_error_mm'],max_grip_residual_mm=max(m['grip_error_mm'] for m in frame_metrics),max_bone_error_mm=max(m['bone_error_mm'] for m in frame_metrics),clamped_frames=sum(m['wrist_clamped'] for m in frame_metrics),frames=len(frame_metrics),median_fixture_rebuild_ms=float(1000*np.median(np.array(timing)[:,0])),median_two_view_render_ms=float(1000*np.median(np.array(timing)[:,1])),note='Rebuilds small test geometry per frame for isolated demo; production should cache rest meshes. Prop attached to achieved grip during carry; static orientation grip, not dynamic grasp physics.')

def arm_run(r,metrics):
    d=arm_rest();items=[];views=[]
    for a in [60,90,120,145]:
        for m in ['LBS','Ring','Adaptive ring','Controlled ring']:
            rows=posed_rows(math.radians(a),m,d)
            parts.reset();add_arm_model(rows,d,math.radians(a));path=OUT/(m.lower().replace(' ','_')+f'_{a}.glb');glb(path)
            mesh=preview.read_glb(path)
            label=f'{a}° | {m} | {metrics[str(a)][m]["min_section_area_pct"]:.0f}% min section'
            items.append((label,render(r,mesh,[.32,0,.15],485,0,0,(410,280),clay=True)))
            if a in [90,145]:
                views.append((f'{a}° {m} / oblique',render(r,mesh,[.30,0,.15],475,40,18,(410,280),clay=True)))
    sheet(items,'Elbow flexion — identical rest mesh, different deformation',cols=4,tile=(400,270),footer='Minimum section area relative to rest; area preservation alone does not establish plausible anatomy.').save(OUT/'arm_comparison.png')
    sheet(views,'Oblique inspection of the actual arm GLBs',cols=4,tile=(400,270)).save(OUT/'arm_oblique.png')
    def frames():
        for i in range(97):
            th=math.radians(145)*float(.5-.5*np.cos(2*np.pi*i/96)); ims=[]
            for m in ['LBS','Ring','Adaptive ring','Controlled ring']:
                parts.reset();add_arm_model(posed_rows(th,m,d),d,th)
                # slightly rotate viewing camera as bend unfolds; same matched camera across variants
                view=12+12*np.sin(2*np.pi*i/96)
                ims.append(render(r,collect(),[.31,0,.15],420,view,8,(376,320),clay=True))
            im=Image.new('RGB',(1504,382),(24,30,39))
            for k,(m,pic) in enumerate(zip(['LBS','Ring','Adaptive ring','Controlled ring'],ims)):
                im.paste(pic,(k*376,38));ImageDraw.Draw(im).text((k*376+12,10),m,font=font(19),fill='white')
            ImageDraw.Draw(im).text((12,362),f'Flexion {math.degrees(th):.1f}°   |   Same mesh topology; same hinge and wrist.',font=font(14),fill='white')
            yield im
    make_video(OUT/'arm_motion_comparison.mp4',frames(),(1504,382))

# Throughput benchmark: independent sequences, positions only. Use fixed angle lists and compute checksum.
BENCH_DATA=None
def skin_task(arg):
    mode,angles=arg;d=BENCH_DATA;s=0.;t=time.perf_counter()
    for a in angles:
        p=posed_rows(math.radians(a),mode,d);s+=float(p[0,0,0]+p[-1,0,0])
    return time.perf_counter()-t,s
def scale_bench():
    global BENCH_DATA
    out=[]
    # Shared read-only rest arrays initialized before fork. Timings include process scheduling,
    # position output allocation, but not mesh setup, normals, GLB, rendering, or pool startup.
    for nr,na,frames in [(312,320,48),(936,640,24)]:
        BENCH_DATA=arm_rest(nr,na)
        angles=np.linspace(10,145,frames).tolist()
        records={m:dict(vertices=nr*na,frames=frames,mode=m,repeats=3) for m in ('LBS','Ring','Adaptive ring','Controlled ring')}
        for workers in [1,4,8]:
            pool=mp.get_context('fork').Pool(workers) if workers>1 else None
            try:
                for mode,record in records.items():
                    tasks=[(mode,a.tolist()) for a in np.array_split(angles,workers)]
                    run=lambda:pool.map(skin_task,tasks) if pool else [skin_task(tasks[0])]
                    run();times=[]
                    for _ in range(3):
                        start=time.perf_counter();result=run();times.append((time.perf_counter()-start)*1000)
                    record[f'wall_ms_{workers}']=float(np.median(times))
                    record[f'checksum_{workers}']=sum(v[1] for v in result)
            finally:
                if pool:pool.close();pool.join()
        out.extend(records.values())
    return out

def main():
    t=time.perf_counter();report={'status':'MEASURED','fixture':'Controlled geometry; not full character','production_changed':False,'renderer':'Original Studio CPU rasterizer','cpu_affinity':sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None}
    r=Raster();report['native_raster']=bool(r.draw)
    report['solver']=solver_bench();print('solver',json.dumps(report['solver']),flush=True)
    report['arm']=arm_metrics();print('arm metrics',json.dumps(report['arm']['120']),flush=True)
    report['contact'],images=contact_test(r)
    sheet(images,'ContactPrint — local 48 × 48 depth diagnosis',cols=4,tile=(240,220),footer='Blue = gap > 1 mm  |  Green = within 1 mm  |  Red = penetration > 1 mm').save(OUT/'contact_print.png')
    print('contact',json.dumps(report['contact']),flush=True)
    report['robot_contact']=real_contact_test(r);print('real contact',json.dumps(report['robot_contact']),flush=True)
    report['robot']=robot_run(r);print('robot',json.dumps(report['robot']),flush=True)
    arm_run(r,report['arm']);print('arm views/videos done',flush=True)
    report['scaling']=scale_bench();print('scaling',json.dumps(report['scaling']),flush=True)
    report['elapsed_s']=time.perf_counter()-t
    (OUT/'metrics.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
