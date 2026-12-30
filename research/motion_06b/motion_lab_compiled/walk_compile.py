"""Experiment 04C/D: exact prepared body + constrained cape and offline modal replay.
Runs unchanged original skill using prior technical fixtures. One numerical thread.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VTK_SMP_MAX_THREADS'):os.environ[k]='1'
import sys,time,math,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results';OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT.parent/'motion_lab_cloth'))
import cloth_walk as cw
m=cw.m;FPS=cw.FPS
def key(*args):return b''.join(np.asarray(a,dtype='f8').tobytes() for a in args)
def section(l,theta):
    s=l.s;ll=l.l1
    if theta<1e-7:return None
    h=min(.42*min(l.l1,l.l2),(.09+.025*float(m.smooth((theta-math.pi/2)/math.radians(55))))*(min(l.l1,l.l2)/.27))
    rad=h/math.tan(theta/2);q=np.clip((s-(ll-h))/(2*h),0,1);ang=q*theta
    ctr=np.c_[ll-h+rad*np.sin(ang),np.zeros_like(s),rad*(1-np.cos(ang))]
    pre=s<=ll-h;post=s>=ll+h;ctr[pre]=l.c[pre];pv=np.array([ll,0,0]);ctr[post]=(l.c[post]-pv)@m.rot_axis([0,-1,0],theta).T+pv
    taper=m.smooth(q/.13)*m.smooth((1-q)/.13)
    return ctr,np.sin(ang),np.cos(ang),taper,.82*rad
def expand(l,st,R,root):
    if st is None:rows=l.rest
    else:
        ctr,si,co,taper,rad=st;z=l.off[:,:,2]-taper[:,None]*np.maximum(0,l.off[:,:,2]-rad)
        rows=np.empty_like(l.rest);rows[:,:,0]=ctr[:,0,None]-si[:,None]*z;rows[:,:,1]=l.off[:,:,1];rows[:,:,2]=ctr[:,2,None]+co[:,None]*z
    v=np.vstack([rows.reshape(-1,3),rows[0].mean(0),rows[-1].mean(0)])
    p=(v@R.T+root).astype('f4')
    return p,l.f,m.normals(p,l.f),l.colors
def prep(f,g):
    joints={};ctrl={};clamp=0;err=0.;phase=g['ph'];amp=g['amp']
    for side in [-1,1]:
        name='leg'+str(side);root=cw.tr(f['roots'][name],g['PR'],g)
        target=np.array([side*.115,g['d']-g['foot'][side],.112+g['lift'][side]])
        th,R,w,di,e=m.limb_pose(root,target,.419,.398,[0,-1,0]);ctrl[name]=(section(f['limbs'][name],th),R,root,key(th,R,root));joints[name]=(root,e,w)
        clamp+=int(di['clamped']);err=max(err,m.norm(w-target))
        name='arm'+str(side);root=cw.tr(f['roots'][name],g['CR'],g)
        swing=side*.17*amp*math.sin(phase+math.pi*.5)
        target=cw.tr(np.array([side*.236,-.025+swing,.881+.021*amp*abs(math.sin(phase))]),g['CR'],g)
        th,R,w,di,e=m.limb_pose(root,target,.305,.275,[side*.25,.85,-.12]);ctrl[name]=(section(f['limbs'][name],th),R,root,key(th,R,root))
        axis=m.unit(w-e);handY=-axis;sx=np.array([1.,0.,0.]);sx=m.unit(sx-handY*(sx@handY));sz=np.cross(sx,handY);handR=np.column_stack([sx,handY,sz])
        ctrl['hand'+str(side)]=(handR,w,key(handR,w));joints[name]=(root,e,w)
        clamp+=int(di['clamped']);err=max(err,m.norm(w-target))
    return g,ctrl,dict(clamped=clamp,max_ik_error_mm=1000*err,joints=joints)
class Body:
    def __init__(self,f,dirty):
        self.f=f;self.dirty=dirty;self.last={};self.hits=0;self.misses=0;self.templates={}
        for k,mesh in f['static'].items():
            if k.startswith(('sole_','boot_','boot_lace_')):
                self.templates[k]=('foot',-1 if k.split('_')[-1].startswith('-1') else 1,mesh)
            else:
                p,fa,n,c=mesh;w=m.smooth(np.clip((p[:,2]-1.02)/.32,0,1))[:,None]
                if np.all(w==0) or np.all(w==1):
                    # Baseline recomputes normals; precompute the very same area-weighted local normals.
                    self.templates[k]=('PR' if np.all(w==0) else 'CR',None,(p,fa,m.normals(p,fa),c))
                else:self.templates[k]=('mixed',w,mesh)
    def get(self,n,k,fn):
        if self.dirty and n in self.last and self.last[n][0]==k:self.hits+=1;return self.last[n][1]
        a=fn();self.misses+=1
        if self.dirty:self.last[n]=(k,a)
        return a
    def frame(self,state):
        g,c,ck=state;f=self.f;out={};PR,CR=g['PR'],g['CR'];pel=g['pelvis'];kp=key(PR,pel);kc=key(CR,pel);km=key(PR,CR,pel)
        for n,(kind,w,mesh) in self.templates.items():
            if kind=='foot':
                t=np.array([0,g['d']-g['foot'][w],g['lift'][w]])
                out[n]=self.get(n,key(t),lambda:m.rigid(mesh,np.eye(3),t))
            elif kind in ('PR','CR'):
                R=PR if kind=='PR' else CR
                out[n]=self.get(n,kp if kind=='PR' else kc,lambda:cw.move_mesh(mesh,R,g))
            else:out[n]=self.get(n,km,lambda:cw.mapped_mesh(mesh,cw.tr(mesh[0],PR,g)*(1-w)+cw.tr(mesh[0],CR,g)*w))
        out['head']=self.get('head',kc,lambda:cw.move_mesh(f['head'],CR,g))
        for n,l in f['limbs'].items():
            st,R,rt,k=c[n];out[n]=self.get(n,k,lambda:expand(l,st,R,rt))
        for s in [-1,1]:
            n='hand'+str(s);R,w,k=c[n];out[n]=self.get(n,k,lambda:m.rigid(f['hands'][s],R,w))
        return out,ck

class Net:
    """Baseline follower integration copied from exp03; optional sparse edge projection.
    Constraints affect only positional offsets of the coarse net, not the skeleton."""
    def __init__(self,c,tether=False):
        self.c=c;self.tether=tether;self.x=np.zeros((c.cr,c.cc,3));self.vel=self.x.copy();self.prev_v=0.;self.active=0;self.sleep=0
        self.sample=np.stack(np.meshgrid(np.linspace(0,c.nr-1,c.cr),np.linspace(0,c.nc-1,c.cc),indexing='ij'))
        self.rest=self.coarse(c.rest);idx=np.arange(c.cr*c.cc).reshape(c.cr,c.cc);self.blocks=[]
        # Disjoint edge colors, anchored top row. Allow 2% extension before correction.
        for ax in (0,1):
            for offset in (0,1):
                if ax==0:a,b=idx[offset:-1:2,:].ravel(),idx[offset+1::2,:].ravel()
                else:a,b=idx[:,offset:-1:2].ravel(),idx[:,offset+1::2].ravel()
                self.blocks.append((a,b,np.linalg.norm(self.rest.reshape(-1,3)[a]-self.rest.reshape(-1,3)[b],axis=1), (a>=c.cc).astype(float),(b>=c.cc).astype(float)))
    def coarse(self,grid):
        return np.stack([map_coordinates(grid[...,j],self.sample,order=1,mode='nearest') for j in range(3)],-1)
    def step(self,g):
        c=self.c;v,u=c.vv,c.uu;ph=g['ph'];amp=g['amp'];a=np.clip((g['v']-self.prev_v)*FPS,-3,3);self.prev_v=g['v']
        goal=np.zeros_like(self.x)
        goal[...,0]=v**1.6*(.073*amp*math.sin(ph-.55)+.018*u*amp*math.sin(2*ph))
        goal[...,1]=v**1.5*(.115*g['v']+.017*a+.024*amp*np.cos(ph+1.8*u)+.009*amp*np.sin(2*ph+3*u))
        goal[...,2]=v**1.5*(.016*amp+.045*abs(g['v'])+.012*amp*np.sin(ph+1.5*u));goal[0]=0
        if np.max(np.abs(goal))<1e-9 and np.max(np.abs(self.x))<.00045 and np.max(np.abs(self.vel))<.002:
            self.x.fill(0);self.vel.fill(0);self.sleep+=1;return self.x.copy()
        self.active+=1;dt=1/FPS/3
        for _ in range(3):
            x=self.x;pad=np.pad(x,((1,1),(1,1),(0,0)),mode='edge');lap=pad[:-2,1:-1]+pad[2:,1:-1]+pad[1:-1,:-2]+pad[1:-1,2:]-4*x
            acc=(goal-x)*64-self.vel*14+17*lap
            self.vel+=acc*dt;self.x+=self.vel*dt;self.x[0]=0;self.vel[0]=0
        if self.tether:
            base=self.coarse(c.ring_grid(g));p=(base+self.x).reshape(-1,3).copy()
            for _ in range(3):
                for a,b,L,wa,wb in self.blocks:
                    d=p[b]-p[a];length=np.linalg.norm(d,axis=1);excess=np.maximum(length-1.02*L,0.)
                    q=d*(excess/np.maximum(length,1e-10)/np.maximum(wa+wb,1.))[:,None]
                    p[a]+=q*wa[:,None];p[b]-=q*wb[:,None]
            change=p.reshape(self.x.shape)-base-self.x
            self.x+=change;self.vel+=.35*FPS*change;self.x[0]=0;self.vel[0]=0
        return self.x.copy()
def grid(c,g,x):
    d=np.stack([map_coordinates(x[...,j],c.sample_coords,order=1,mode='nearest') for j in range(3)],-1)
    return c.ring_grid(g)+d
def evaluate(c,gs,tether):
    net=Net(c,tether);t=time.perf_counter();v=[net.step(g) for g in gs];return np.array(v),(time.perf_counter()-t)*1000/len(gs),net
def edges(c,g):
    rr=c.rest;a=np.linalg.norm(np.diff(g,axis=0),axis=-1)/np.linalg.norm(np.diff(rr,axis=0),axis=-1);b=np.linalg.norm(np.diff(g,axis=1),axis=-1)/np.linalg.norm(np.diff(rr,axis=1),axis=-1)
    q=np.r_[a.ravel(),b.ravel()]-1
    return float(q.max()*100),float(-q.min()*100),float(np.percentile(np.abs(q),95)*100)
def body_bench(f,gs,states):
    times={k:[] for k in ('baseline','compiled','compiled_dirty')};counters={}
    for rep in range(3):
        for name in list(times)[rep:]+list(times)[:rep]:
            ev=Body(f,name=='compiled_dirty') if name!='baseline' else None
            t=time.perf_counter()
            for i,g in enumerate(gs):
                a=cw.body(f,g) if ev is None else ev.frame(states[i])
            times[name].append((time.perf_counter()-t)*1000/len(gs))
            if ev:counters[name]=dict(hits=ev.hits,misses=ev.misses)
    ev=Body(f,True);mx=0.;angles=[];min_dot=1.
    for i,g in enumerate(gs):
        a,_=cw.body(f,g);b,_=ev.frame(states[i])
        for n in a:
            p,_,no,_=a[n];q,_,nn,_=b[n];mx=max(mx,float(np.linalg.norm(p-q,axis=1).max()))
            d=np.sum(no*nn,axis=1)/(np.maximum(np.linalg.norm(no,axis=1)*np.linalg.norm(nn,axis=1),1e-15))
            good=(np.linalg.norm(no,axis=1)>.9)&(np.linalg.norm(nn,axis=1)>.9)
            if good.any():min_dot=min(min_dot,float(d[good].min()));angles.extend(np.degrees(np.arccos(np.clip(d[good][::64],-1,1))))
    return dict(median_ms={k:float(np.median(v)) for k,v in times.items()},repeats=times,cache=counters,max_position_error_mm=mx*1000,max_normal_angle_deg=float(np.degrees(np.arccos(np.clip(min_dot,-1,1)))),sample_p95_normal_angle_deg=float(np.percentile(angles,95)))
def main():
    t0=time.perf_counter();f,c=cw.fixture();gs=[cw.gait(i) for i in range(cw.N)]
    t=time.perf_counter();states=[prep(f,g) for g in gs];setup=(time.perf_counter()-t)*1000
    b=body_bench(f,gs,states);b['pose_and_section_compile_ms']=setup
    b['section_bytes']=sum(sum(a.nbytes for a in item[0] if isinstance(a,np.ndarray)) for _,ctrl,_ in states for n,item in ctrl.items() if n.startswith(('leg','arm')) and item[0] is not None)
    print('BODY',json.dumps(b),flush=True)
    nets={};nt={};count={}
    for name,teth in [('Original',False),('Tethered',True)]:
        reps=[]
        for _ in range(3):
            tr,ms,net=evaluate(c,gs,teth);reps.append(ms)
        nets[name]=tr;nt[name]=float(np.median(reps));count[name]=dict(active=net.active,sleep=net.sleep)
    # Baseline equivalence: original source follower, at all frames.
    old=cw.Secondary(c);mx=0.
    for i,g in enumerate(gs):
        old.step(g);mx=max(mx,float(np.max(np.abs(old.x-nets['Original'][i]))))
    # Train on first 4 steps (including initial rest). Hold out remaining strides/stop.
    cut=cw.PRE+4*cw.STEP;shape=nets['Tethered'].shape
    orig=nets['Tethered'].reshape(len(gs),-1)
    t=time.perf_counter();_,s,V=np.linalg.svd(orig[:cut],full_matrices=False);train=(time.perf_counter()-t)*1000
    # New faster driver, never used to build basis; only the cape is evaluated.
    more=[dict(g,v=g['v']*1.45,amp=g['amp']*.85,ph=g['ph']*1.13) for g in gs]
    test,_,_=evaluate(c,more,True);test=test.reshape(len(gs),-1)
    rec={};modal={}
    for k in [2,4,6,8,12]:
        W=V[:k];co=orig@W.T;rr=(co@W).reshape(shape);zz=(test@W.T@W-test).reshape(shape)
        delta=rr-nets['Tethered']
        dr=np.linalg.norm(delta[cut:],axis=-1);dz=np.linalg.norm(zz,axis=-1)
        t=time.perf_counter()
        for _ in range(20):
            for a in co: q=a@W
        dec=(time.perf_counter()-t)*1000/(20*len(co))
        rec[k]=rr
        modal[str(k)]=dict(heldout_max_mm=float(dr.max()*1000),heldout_rms_mm=float(np.sqrt(np.mean(dr**2))*1000),different_driver_max_mm=float(dz.max()*1000),different_driver_rms_mm=float(np.sqrt(np.mean(dz**2))*1000),decode_ms=dec,coeff_bytes=co.nbytes,basis_bytes=W.nbytes)
    chosen=6
    for k in [2,4,6,8,12]:
        if modal[str(k)]['heldout_max_mm']<=3 and modal[str(k)]['different_driver_max_mm']<=5:chosen=k;break
    else:chosen=12
    nets['Modal']=rec[chosen]
    coeff=orig@V[:chosen].T;np.savez_compressed(OUT/'cape_modal_clip.npz',basis=V[:chosen],coefficients=coeff,train_end=cut)
    print('CAPE',nt,modal,chosen,'old_eq',mx,flush=True)
    strain={k:[] for k in nets};diags={k:[] for k in nets};anchors={k:0. for k in nets};maxhem={k:0. for k in nets};snap={};render_ms=[];ev=Body(f,True);r=m.Raster()
    check=[0,29,49,71,87,109,135,163,cw.N-1];tile=(320,400)
    def frames():
        for i,g in enumerate(gs):
            body,ck=ev.frame(states[i]);meshes={};grids={};fl=cw.floor_mesh(g)
            for name,trace in nets.items():
                x=trace[i];grids[name]=grid(c,g,x);meshes[name]=c.mesh_grid(grids[name]);strain[name].append(edges(c,grids[name]));anchors[name]=max(anchors[name],float(np.linalg.norm(grids[name][0]-cw.tr(c.rest[0],g['CR'],g),axis=1).max()*1000));maxhem[name]=max(maxhem[name],float(np.linalg.norm(x[-1],axis=1).max()*1000))
            if i in check:
                for name,mesh in meshes.items():diags[name].append(dict(frame=i,**cw.collision_sample(body,mesh)))
                if i==71:snap.update({n:body|{'cape':mesh} for n,mesh in meshes.items()})
                print('FRAME',i,[diags[k][-1]['inside'] for k in nets],flush=True)
            t=time.perf_counter();im=Image.new('RGB',(960,452),(25,34,43));d=ImageDraw.Draw(im)
            yaw=125+35*math.cos(2*math.pi*i/(cw.N-1))
            for j,name in enumerate(nets):
                image=m.render_scene(r,body|{'cape':meshes[name]}|fl,[0,0,.94],210,yaw,4,tile)
                im.paste(image,(j*320,29));d.text((j*320+8,5),name+(f' ({chosen} modes)' if name=='Modal' else ''),font=m.font(17),fill='white')
            d.text((12,433),f'{i/FPS:05.2f}s | {g["stage"]} | same gait and camera | sparse cape control',font=m.font(13),fill='white');render_ms.append((time.perf_counter()-t)*1000)
            yield im
    m.make_video(OUT/'compiled_walk_comparison.mp4',frames(),(960,452),FPS)
    items=[];exports=[]
    for n,groups in snap.items():
        path=OUT/f'walk_{n.lower()}_071.glb';m.export_scene(path,groups);raw=m.preview.read_glb(str(path));p,no,co,f=raw[:4]
        exports.append(dict(file=path.name,vertices=len(p),triangles=len(f),finite=bool(np.isfinite(p).all() and np.isfinite(no).all()),valid_indices=bool(f.min()>=0 and f.max()<len(p)),degenerate=int((np.linalg.norm(np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]),axis=1)<=2e-12).sum())))
        for yaw in [-45,45,90,145,180,-90]:items.append((f'{n} / {yaw}',m.render(r,raw[:4],[0,0,.94],182,yaw,4,(275,350))))
    m.sheet(items,'Exported GLB mid-stride inspection: matched cameras',cols=6,tile=(275,350)).save(OUT/'compiled_walk_camera.png')
    result=dict(experiment='04C/D',frames=len(gs),fps=FPS,body=b,net_ms=nt,net_counts=count,original_net_max_component_difference_mm=mx*1000,mode_count=chosen,mode_basis_setup_ms=train,modal=modal,training_frames=cut,full_trace_bytes=orig.nbytes,strain={k:dict(max_extension_pct=max(x[0] for x in v),max_compression_pct=max(x[1] for x in v),p95_frame_max_extension_pct=float(np.percentile([x[0] for x in v],95)),p95_edge_abs_strain_pct=float(np.percentile([x[2] for x in v],95))) for k,v in strain.items()},pinned_edge_max_mm=anchors,maximum_hem_control_offset_mm=maxhem,collision=diags,final_offset_mm={k:float(np.max(np.abs(v[-1]))*1000) for k,v in nets.items()},render_3_views_median_ms=float(np.median(render_ms)),exports=exports,elapsed_s=time.perf_counter()-t0,notes=['One CPU numerical thread, actual identical body fixture; no production changes.','Compiled timing excludes skeleton/section compilation but includes mesh expansion and normal evaluation.','Net timing excludes mesh reconstruction. Modal coefficients encoded offline from actual simulation, not an autonomous physics solver.','Driver holdout tests represent a new speed and phase on the same cape, not new garment topology.','Tether constraints limit coarse edge extension, not dense shear or compression; collision is sampled, not certified.'])
    (OUT/'walk_metrics.json').write_text(json.dumps(result,indent=2)+'\n');print('RESULT',json.dumps(result),flush=True)
if __name__=='__main__':main()
