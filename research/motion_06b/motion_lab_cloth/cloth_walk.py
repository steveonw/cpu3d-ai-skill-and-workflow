"""CPU3D motion lab 03: three cape followers on one walking ring character.
No installed skill/renderer changes. Technical fixture; no conventional GLB rig.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VTK_SMP_MAX_THREADS'):os.environ[k]='1'
import sys,time,math,json
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results';OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT.parent/'motion_lab_rest'))
import rest_pose_lab as m
from garment_drape import RadialSupport,build_drape
from cover import shell
FPS=24
# A second of standing, six steps, a catch-up step, and a settled stop.
PRE=24;STEP=18;STEPS=6;CATCH=18;POST=48;N=PRE+STEPS*STEP+CATCH+POST
MODES=['Rigid','Ring','Secondary']
DUR=STEP/FPS;STRIDE=.27
def ease(x):return float(m.smooth(np.clip(x,0,1)))
def gait(i):
    t=(i-PRE)/STEP
    if t<0:
        stage='Rest';d=0.;v=0.;amp=0.;ph=0.
    elif t<STEPS:
        stage='Walk';ramp=.5;total=STEPS-ramp
        integral=t*t/(2*ramp) if t<ramp else total-(STEPS-t)**2/(2*ramp) if t>STEPS-ramp else t-ramp/2
        d=STRIDE*STEPS*integral/total;v=STRIDE*STEPS/(total*DUR)*min(t/ramp,(STEPS-t)/ramp,1.)
        amp=min(ease(t/.7),ease((STEPS-t)/.7));ph=math.pi*t
    elif t<STEPS+1:
        stage='Catch-up';d=STRIDE*STEPS;v=0.;amp=0.;ph=math.pi*STEPS
    else:
        stage='Rest';d=STRIDE*STEPS;v=0.;amp=0.;ph=0.
    # Foot trajectories in world coords; exact immobile stance, no sliding.
    pos={-1:0.,1:0.};lift={-1:0.,1:0.}
    for j in range(STEPS+1):
        a=-1 if j%2==0 else 1
        dest=STRIDE*(j+1)+.10 if j<STEPS-1 else STRIDE*STEPS
        q=np.clip((t-j-.10)/.80,0,1)
        pos[a]+=(dest-pos[a])*ease(q)
        if 0<q<1:lift[a]=.079*math.sin(math.pi*q)**2
    # Stationary leg geometry uses fixed ankle targets; move feet with local world offsets.
    zoff=-.020*amp-.035*amp*(.5+.5*math.cos(2*ph))
    sway=.014*amp*math.sin(ph)
    pelvis=np.array([sway,0,zoff])
    PR=m.rot_axis([0,0,1],.055*amp*math.sin(ph))
    CR=m.rot_axis([0,0,1],-.085*amp*math.sin(ph))@m.rot_axis([1,0,0],.055*amp)
    return dict(stage=stage,d=d,v=v,amp=amp,ph=ph,foot=pos,lift=lift,pelvis=pelvis,PR=PR,CR=CR)
PIV=np.array([0,0,1.025])
def tr(p,R,g):return (p-PIV)@R.T+PIV+g['pelvis']
def torus_follow(p,g):
    # Cross-section frame interpolation by original Z. Same map drives garment trim.
    w=m.smooth(np.clip((p[...,2]-1.02)/.32,0,1))[...,None]
    return tr(p,g['PR'],g)*(1-w)+tr(p,g['CR'],g)*w
def mapped_mesh(mesh,p):
    _,f,_,c=mesh;p=p.astype('f4')
    return p,f,m.normals(p,f),c
def move_mesh(mesh,R,g):return m.rigid(mesh,R,PIV+g['pelvis']-R@PIV)
def body(f,g):
    out={};phase=g['ph'];amp=g['amp'];clamp=0;err=0.;joints={}
    for k,mesh in f['static'].items():
        if k.startswith(('sole_','boot_','boot_lace_')):
            side=int(k.split('_')[-1]) if k.startswith(('sole_','boot_toe_','boot_ankle_')) else None
            if side is None:side=-1 if k.split('_')[-1].startswith('-1') else 1
            dy=g['d']-g['foot'][side];dz=g['lift'][side]
            out[k]=m.rigid(mesh,np.eye(3),np.array([0,dy,dz]))
        else:out[k]=mapped_mesh(mesh,torus_follow(mesh[0],g))
    out['head']=move_mesh(f['head'],g['CR'],g)
    for side in [-1,1]:
        name='leg'+str(side);root=tr(f['roots'][name],g['PR'],g)
        target=np.array([side*.115,g['d']-g['foot'][side],.112+g['lift'][side]])
        th,R,w,di,e=m.limb_pose(root,target,.419,.398,[0,-1,0]);out[name]=f['limbs'][name].deform(th,R,root)
        joints[name]=(root,e,w)
        clamp+=int(di['clamped']);err=max(err,m.norm(w-target))
        name='arm'+str(side);root=tr(f['roots'][name],g['CR'],g)
        swing=side*.17*amp*math.sin(phase+math.pi*.5)
        target=tr(np.array([side*.236,-.025+swing,.881+.021*amp*abs(math.sin(phase))]),g['CR'],g)
        th,R,w,di,e=m.limb_pose(root,target,.305,.275,[side*.25,.85,-.12]);out[name]=f['limbs'][name].deform(th,R,root)
        axis=m.unit(w-e);handY=-axis;sx=np.array([1.,0.,0.]);sx=m.unit(sx-handY*(sx@handY));sz=np.cross(sx,handY);handR=np.column_stack([sx,handY,sz])
        out['hand'+str(side)]=m.rigid(f['hands'][side],handR,w)
        joints[name]=(root,e,w)
        clamp+=int(di['clamped']);err=max(err,m.norm(w-target))
    return out,dict(clamped=clamp,max_ik_error_mm=1000*err,joints=joints)

class Cape:
    def __init__(self,f):
        # Existing garment_drape: rear-only open panel fitted once to actual closed torso/hips.
        groups={k:f['static'][k] for k in ('uniform_torso','trouser_hips','shoulder_-1','shoulder_1')}
        p,faces,*_=m.merge_groups({k:[v] for k,v in groups.items()})
        t=time.perf_counter();support=RadialSupport(p,faces)
        self.nr,self.nc=36,49
        u,v=np.meshgrid(np.linspace(-1,1,self.nc),np.linspace(0,1,self.nr))
        half=1.06-.39*v
        theta=math.pi+half*u
        hem=.68+.025*u*u
        z=1.456+(hem-1.456)*v
        minr=(.089+.067*u*u)*(1-v)+(.30+.014*np.cos(u*math.pi))*v
        pp,ff,uv,outer,inner=build_drape(support,theta,z,minr,clearance=.013,thickness=.004,fold_amplitude=.017,fold_count=11,inward_relax=.01)
        self.rest=(outer+inner)*.5
        # Same immutable shell topology for all modes. Pin the entire top edge.
        p,f=shell(self.rest,.004);self.faces=f.astype(np.int32)
        self.color=np.tile(m.parts.col('9c3d49'),(len(p),1)).astype('f4')
        # contrasting hem strip on both sides; shared colors across candidates
        c=self.color.reshape(2,self.nr,self.nc,3)
        c[:,-2:,:,:]=m.parts.col('c69a70');c[:,:,:1,:]=m.parts.col('c69a70');c[:,:,-1:,:]=m.parts.col('c69a70')
        self.mesh=(p.astype('f4'),self.faces,m.normals(p.astype('f4'),self.faces),self.color)
        self.setup_ms=(time.perf_counter()-t)*1000
        # Very coarse 9x7 control net, sample into the full-resolution fixed garment.
        self.cr,self.cc=9,7
        vv,uu=np.meshgrid(np.linspace(0,1,self.cr),np.linspace(-1,1,self.cc),indexing='ij');self.vv=vv;self.uu=uu
        self.sample_coords=np.stack(np.meshgrid(np.linspace(0,self.cr-1,self.nr),np.linspace(0,self.cc-1,self.nc),indexing='ij'))
    def mesh_grid(self,grid):
        N=np.cross(np.gradient(grid,axis=0),np.gradient(grid,axis=1))
        N/=np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-10)
        p=np.concatenate([(grid+N*.002).reshape(-1,3),(grid-N*.002).reshape(-1,3)]).astype('f4')
        return p,self.faces,m.normals(p,self.faces),self.color
    def ring_grid(self,g):
        return torus_follow(self.rest,g)
    def simple(self,g,mode):
        if mode=='Rigid':return move_mesh(self.mesh,g['CR'],g)
        return self.mesh_grid(self.ring_grid(g))

class Secondary:
    def __init__(self,cape):
        self.c=cape;self.x=np.zeros((cape.cr,cape.cc,3));self.vel=self.x.copy();self.prev_v=0.;self.active=0;self.sleep=0
        self.last=None;self.last_key=None
    def step(self,g):
        c=self.c;v,u=c.vv,c.uu;ph=g['ph'];amp=g['amp']
        a=np.clip((g['v']-self.prev_v)*FPS,-3,3);self.prev_v=g['v']
        # Cheap damped follower in a coarse control net (not full cloth physics).
        # Trailing motion with acceleration and side sway; pinned shoulder row.
        goal=np.zeros_like(self.x)
        goal[...,0]=v**1.6*(.073*amp*math.sin(ph-.55)+.018*u*amp*math.sin(2*ph))
        goal[...,1]=v**1.5*(.115*g['v']+.017*a+.024*amp*np.cos(ph+1.8*u)+.009*amp*np.sin(2*ph+3*u))
        # Positive Z on billow (approximate hanging length preservation)
        goal[...,2]=v**1.5*(.016*amp+.045*abs(g['v'])+.012*amp*np.sin(ph+1.5*u))
        goal[0]=0
        if np.max(np.abs(goal))<1e-9 and np.max(np.abs(self.x))<.00045 and np.max(np.abs(self.vel))<.002:
            self.x.fill(0);self.vel.fill(0);self.sleep+=1
            k=tuple(g['pelvis'])+tuple(g['PR'].ravel())+tuple(g['CR'].ravel())
            if k!=self.last_key or self.last is None:self.last=c.simple(g,'Ring');self.last_key=k
            return self.last
        self.active+=1;self.last_key=None
        dt=1/FPS/3
        for _ in range(3):
            # Smooth neighbor coupling, spring toward target, critical-ish damping.
            x=self.x;pad=np.pad(x,((1,1),(1,1),(0,0)),mode='edge')
            lap=pad[:-2,1:-1]+pad[2:,1:-1]+pad[1:-1,:-2]+pad[1:-1,2:]-4*x
            acc=(goal-x)*64-self.vel*14+17*lap
            self.vel+=acc*dt;self.x+=self.vel*dt;self.x[0]=0;self.vel[0]=0
        d=np.stack([map_coordinates(self.x[...,j],c.sample_coords,order=1,mode='nearest') for j in range(3)],-1)
        grid=c.ring_grid(g)+d
        self.last=c.mesh_grid(grid)
        return self.last

def fixture():
    f=m.build_fixture();return f,Cape(f)
def compile_walk(f):
    gs=[gait(i) for i in range(N)];return gs
class SimpleFollower:
    def __init__(self,c,mode):
        self.c=c;self.mode=mode;self.key=None;self.mesh=None;self.hits=0
    def step(self,g):
        k=tuple(g['pelvis'])+tuple(g['CR'].ravel())+(tuple(g['PR'].ravel()) if self.mode=='Ring' else ())
        if k==self.key:self.hits+=1;return self.mesh
        self.key=k;self.mesh=self.c.simple(g,self.mode);return self.mesh
def bench(f,c,gs):
    values={k:[] for k in MODES};cpu={k:[] for k in MODES};active={k:[] for k in MODES};counts={};btime=[]
    for rep in range(3):
        t=time.perf_counter()
        for g in gs:body(f,g)
        btime.append((time.perf_counter()-t)*1000/N)
    for rep in range(5):
        order=rep%len(MODES)
        for mode in MODES[order:]+MODES[:order]:
            follower=Secondary(c) if mode=='Secondary' else SimpleFollower(c,mode)
            t=time.perf_counter();pc=time.process_time();wt=[]
            for g in gs:
                a=time.perf_counter()
                mesh=follower.step(g)
                if g['stage']=='Walk':wt.append((time.perf_counter()-a)*1000)
            values[mode].append((time.perf_counter()-t)*1000/N);cpu[mode].append((time.process_time()-pc)*1000/N);active[mode].append(float(np.mean(wt)))
            counts[mode]=dict(active=follower.active,sleep=follower.sleep) if mode=='Secondary' else dict(last_pose_hits=follower.hits)
    return dict(cape_ms_per_frame={k:float(np.median(v)) for k,v in values.items()},cape_cpu_ms_per_frame={k:float(np.median(v)) for k,v in cpu.items()},walking_only_ms_per_frame={k:float(np.median(v)) for k,v in active.items()},repeats=values,body_ms_per_frame=float(np.median(btime)),body_repeats=btime,counts=counts)
def collision_sample(body_groups,cape_mesh):
    # VTK point-in-closed-mesh diagnostic against individual actual exported body meshes.
    # Uses cape vertices and triangle centroids, excludes first two pinned rows.
    import vtk
    from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray,vtk_to_numpy
    p,f,*_=cape_mesh
    # Full shell points and sampled centroids; pinned edge included separately in metrics.
    test=np.vstack([p,p[f[::3]].mean(1)]);cloud=vtk.vtkPolyData();pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(test.astype('f4'),deep=True));cloud.SetPoints(pts)
    hit=np.zeros(len(test),bool);counts={}
    for name,mesh in body_groups.items():
        if not name.startswith(('uniform_torso','trouser_hips','arm','leg','shoulder','boot','hand','belt','epaulette','collar','neck','head','jacket','rank','sole')):continue
        q,ix,*_=mesh
        if np.any(q.max(0)<test.min(0)) or np.any(q.min(0)>test.max(0)):continue
        surf=vtk.vtkPolyData();v=vtk.vtkPoints();v.SetData(numpy_to_vtk(q.astype('f4'),deep=True));surf.SetPoints(v)
        cells=vtk.vtkCellArray();cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*(len(ix)+1),3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(ix.astype(np.int64).ravel(),deep=True));surf.SetPolys(cells)
        s=vtk.vtkSelectEnclosedPoints();s.SetInputData(cloud);s.SetSurfaceData(surf);s.SetTolerance(1e-6);s.Update()
        h=vtk_to_numpy(s.GetOutput().GetPointData().GetArray('SelectedPoints')).astype(bool)
        if h.any():counts[name]=int(h.sum());hit|=h
    return dict(samples=len(test),inside=int(hit.sum()),groups=counts)
def floor_mesh(g):
    # Moving markings establish world motion while the camera tracks the character.
    m.parts.reset();m.box('platform',[0,0,-.035],[1.7,2.0,.07],'747e89')
    for j in range(-6,14):
        y=g['d']-j*.28
        if abs(y)<.96:m.box('stripe'+str(j),[0,y,.001],[1.4,.009,.002],'afb6b9')
    return m.frozen(m.get_groups())
def load_actual(path):
    p,n,c,f=m.preview.read_glb(str(path))[:4] # known reader verified below
    return p,n,c,f
def main():
    start=time.perf_counter();f,c=fixture();r=m.Raster();gs=compile_walk(f)
    print('fixture',c.setup_ms,N,flush=True)
    b=bench(f,c,gs);print('benchmark',b,flush=True)
    check_frames=[0,PRE+5,PRE+13,PRE+STEP+7,PRE+2*STEP+11,PRE+3*STEP+8,PRE+4*STEP+9,PRE+5*STEP+10,PRE+STEPS*STEP+8,N-1]
    snapshots={};diags={k:[] for k in MODES};sec=Secondary(c);followers={mode:SimpleFollower(c,mode) for mode in MODES if mode!='Secondary'};moves=[];footerr=[];stepd=[];ground_min=100.;clamps=0;ikerr=0;last_foot=None;last_capes=None;lengths={k:[] for k in MODES};anchor={k:0. for k in MODES};rest0=None;finalm=None;render_times=[]
    def images():
        nonlocal last_foot,ground_min,clamps,ikerr,last_capes,rest0,finalm
        for i,g in enumerate(gs):
            body_groups,ck=body(f,g);clamps+=ck['clamped'];ikerr=max(ikerr,ck['max_ik_error_mm'])
            fl=floor_mesh(g);meshes={mode:sec.step(g) if mode=='Secondary' else followers[mode].step(g) for mode in MODES}
            if i==0:rest0={k:v[0].copy() for k,v in meshes.items()}
            finalm=meshes
            # Exact planted contact and sole clearance against world zero.
            for side in [-1,1]:
                p=body_groups['sole_'+str(side)][0];ground_min=min(ground_min,float(p[:,2].min()))
                if g['lift'][side]<1e-7:footerr.append(abs(float(p[:,2].min())))
                if i and gs[i-1]['lift'][side]<1e-7 and g['lift'][side]<1e-7:
                    stepd.append(abs(g['foot'][side]-gs[i-1]['foot'][side]))
            for mode,mesh in meshes.items():
                p=mesh[0];mid=(p[:c.nr*c.nc]+p[c.nr*c.nc:])*.5;mid=mid.reshape(c.nr,c.nc,3)
                rr=c.rest
                a=np.linalg.norm(np.diff(mid,axis=0),axis=-1)/np.linalg.norm(np.diff(rr,axis=0),axis=-1)
                bb=np.linalg.norm(np.diff(mid,axis=1),axis=-1)/np.linalg.norm(np.diff(rr,axis=1),axis=-1)
                lengths[mode].append(float(max(np.max(np.abs(a-1)),np.max(np.abs(bb-1)))))
                expected=tr(c.rest[0],g['CR'],g)
                anchor[mode]=max(anchor[mode],float(np.linalg.norm(mid[0]-expected,axis=1).max()*1000))
            moves.append(dict(frame=i,stage=g['stage'],travel_m=g['d'],secondary_vs_ring_hem_mm=float(np.linalg.norm(meshes['Secondary'][0].reshape(2,c.nr,c.nc,3)[:,-1]-meshes['Ring'][0].reshape(2,c.nr,c.nc,3)[:,-1],axis=-1).mean()*1000)))
            if i in check_frames:
                for mode,mesh in meshes.items():diags[mode].append(dict(frame=i,**collision_sample(body_groups,mesh)))
                if i in [0,PRE+2*STEP+11,PRE+5*STEP+10,N-1]:
                    snapshots[i]={mode:body_groups|{'cape':mesh} for mode,mesh in meshes.items()}
                print('checked',i,[(mode,diags[mode][-1]['inside']) for mode in MODES],flush=True)
            t=time.perf_counter();im=Image.new('RGB',(1200,510),(25,34,43));d=ImageDraw.Draw(im)
            for j,mode in enumerate(MODES):
                # synchronized rear three-quarter, tracking center and stable heading.
                yaw=120+23*math.cos(2*math.pi*i/(N-1))
                image=m.render_scene(r,body_groups|{'cape':meshes[mode]}|fl,[0,0,.94],238,yaw,5,(400,454))
                im.paste(image,(j*400,31));d.text((j*400+12,6),mode,font=m.font(19),fill='white')
            d.text((14,488),f'{i/FPS:05.2f}s  |  {g["stage"]}  |  same skeletal gait, moving floor  |  secondary hem offset {moves[-1]["secondary_vs_ring_hem_mm"]:.1f} mm',font=m.font(14),fill='white')
            render_times.append((time.perf_counter()-t)*1000)
            yield im
    m.make_video(OUT/'cape_walk_comparison.mp4',images(),(1200,510),FPS)
    # Actual GLB snapshots, then reopen through original renderer helper.
    items=[];gltfs=[]
    for idx in snapshots:
        if idx not in (PRE+2*STEP+11,0,N-1):continue
        for mode in MODES:
            if idx!=PRE+2*STEP+11 and mode!='Secondary':continue
            path=OUT/f'cape_{mode.lower()}_frame_{idx:03d}.glb';groups=snapshots[idx][mode]
            m.export_scene(path,groups)
            # complete GLB positions/index validation using production loader
            raw=m.preview.read_glb(str(path))
            p,n,col,faces=raw[:4]
            finite=bool(np.isfinite(p).all() and np.isfinite(n).all())
            tri=p[faces];area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
            gltfs.append(dict(file=path.name,vertices=len(p),triangles=len(faces),finite=finite,degenerate=int(np.sum(area<=2e-12)),valid_indices=bool(faces.min()>=0 and faces.max()<len(p))))
            if idx==PRE+2*STEP+11:
                for yaw in [-45,45,90,142,180,-90]:
                    items.append((f'{mode} / yaw {yaw}',m.render(r,raw[:4],[0,0,.98],180,yaw,4,(270,350))))
    m.sheet(items,'Actual exported mid-stride GLBs: matched views',cols=6,tile=(270,350)).save(OUT/'cape_camera_inspection.png')
    # Comparison of cape end vs baseline; all runs share the same starting pose.
    final_offsets={k:float(np.max(np.abs(finalm[k][0]-rest0[k]))*1000) for k in MODES}
    result=dict(experiment='03 skeleton / rings / secondary cape',production_changed=False,frames=N,fps=FPS,walk_distance_m=gs[-1]['d'],cloth_setup_ms=c.setup_ms,cloth_vertices=len(c.mesh[0]),cloth_triangles=len(c.faces),body_vertices=sum(len(q[0]) for q in f['static'].values())+len(f['head'][0])+sum(len(l.rest.reshape(-1,3))+2 for l in f['limbs'].values())+sum(len(h[0]) for h in f['hands'].values()),benchmark=b,collision=diags,anchor_max_mm=anchor,max_edge_length_fraction={k:max(v) for k,v in lengths.items()},edge_p95_of_frame_max={k:float(np.percentile(v,95)) for k,v in lengths.items()},minimum_sole_z_mm=ground_min*1000,max_stance_sole_gap_mm=max(footerr)*1000,max_consecutive_stance_motion_mm=max(stepd)*1000,clamped=clamps,max_ik_error_mm=ikerr,max_secondary_hem_offset_mm=max(x['secondary_vs_ring_hem_mm'] for x in moves),final_pose_max_component_difference_mm=final_offsets,render_three_views_median_ms=float(np.median(render_times)),exports=gltfs,elapsed_seconds=time.perf_counter()-start,notes=['Skeleton local-to-world travel follows a moving floor, stance foot positions anchored in world space.','Cloth built once using garment_drape with supports; secondary follower is a damped control-net approximation, not full cloth simulation.','Collision diagnostic sampled real meshes; no self-collision or whole-triangle certificate.','Timing excludes rendering, pose compilation and static garment build. No native animated GLB tracks; snapshots and procedural source.'])
    (OUT/'metrics.json').write_text(json.dumps(result,indent=2)+'\n');(OUT/'motion_trace.json').write_text(json.dumps(moves,indent=2)+'\n')
    print('RESULT',json.dumps(result),flush=True)
if __name__=='__main__':main()
