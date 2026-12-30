"""End-to-end CPU geometry + normals benchmarks. No production edits.
Live includes analytic pose solving and sparse cloth steps; replay includes neither,
but its setup is measured separately. Identical preauthored control input."""
from engine import *
from dog_candidate import Dog,render_dog,CYCLE,STRIDE
from collections import defaultdict

def normal_error(a,b,names):
    d,ang,fl=compare(a,b,names)
    return float(d.max()),float(ang.max()),fl

def main():
    t0=time.perf_counter();f=M.enrich();ps=M.panels(f);t=time.perf_counter();E=Engine(f,ps);bind=time.perf_counter()-t
    gs={n:M.signals([M.action(n,i) for i in range(M.N)]) for n in M.TEST};clips={};clstats={}
    # Fixed width vs adaptive uses identical input. Exact generic cloth normals in all modes.
    setup_t=time.perf_counter()
    for name,glist in gs.items():
        d,_=M.solve(ps,glist);_,_,vt=np.linalg.svd(d,full_matrices=False)
        for rank in (2,4,6,8,10,12,16,24,32,64,120):
            V=vt[:rank];coeff=d@V.T;rec=coeff@V;err=M.error(d,rec,ps,E.cut)
            if err['rms_mm']<=1 and err['max_mm']<=3:break
        W=E.dense_modes(V);prep=[E.prep(g,True) for g in glist]
        clips[name]=(d,coeff,W,prep,rec,{})
        clstats[name]=dict(rank=rank,coarse_error=err,bytes=int(coeff.nbytes+W.nbytes+sum(p[0].nbytes for p in prep)))
    setup=time.perf_counter()-setup_t
    # Keep only normals safety fallback in optional replay, not sampled collision guard.
    check_t=time.perf_counter();normal_events=[];cloth_max=0.;norm_flips=0
    for n,(d,co,W,prep,rec,fb) in clips.items():
        for i,g in enumerate(gs[n]):
            for j,p in enumerate(ps):
                a=p.mesh(p.expand(g,d[i,E.cut[j]:E.cut[j+1]].reshape(p.cr,p.cc,3)))
                b=p.mesh(p.expand(g,rec[i,E.cut[j]:E.cut[j+1]].reshape(p.cr,p.cc,3)))
                good=(np.linalg.norm(a[2],axis=1)>.9)&(np.linalg.norm(b[2],axis=1)>.9)
                z=np.sum(a[2][good]*b[2][good],axis=1)
                flips=int((z<0).sum())
                if flips:fb.setdefault(i,{})[j]=d[i,E.cut[j]:E.cut[j+1]].copy();normal_events.append([n,i,p.name,flips]);norm_flips+=flips
                else:cloth_max=max(cloth_max,float(np.linalg.norm(a[0]-b[0],axis=1).max()*1000))
    check=time.perf_counter()-check_t
    print('REPLAY SETUP',setup,'normal checks',check,'events',len(normal_events),flush=True)
    def replay(n,i,g):
        d,co,W,prep,rec,fb=clips[n];a=E.unified(g,prep[i],co[i]@W,True,fast_limbs=True)
        for j,q in fb.get(i,{}).items():
            p=ps[j];a[p.name]=p.mesh(p.expand(g,q.reshape(p.cr,p.cc,3)))
        return a
    modes=['original_live','kernel_live','new_live','new_replay'];times={n:[] for n in modes}
    for rep in range(2):
        for mode in modes[rep:]+modes[:rep]:
            t=time.perf_counter()
            for n,glist in gs.items():
                nets=[M.Net(p) for p in ps]
                for i,g in enumerate(glist):
                    if mode=='new_replay':out=replay(n,i,g);continue
                    q=np.concatenate([a.step(g).ravel() for a in nets])
                    if mode=='original_live':out=original(f,ps,g,q,E.cut)
                    else:out=E.unified(g,E.prep(g,mode=='new_live'),q,fast_limbs=mode=='new_live')
            times[mode].append((time.perf_counter()-t)*1000/(M.N*len(gs)))
            print('HUMAN',rep,mode,times[mode][-1],flush=True)
    # Independent sample geometry/normals and actual export checks, with full clip same-frame contact visual checks.
    max_normal=0.;normal_delta=0.;flips=0;max_old=0.;max_motion=0.;max_unchanged=0.;exports=[];items=[];r=m.Raster();renders=[]
    render_t=time.perf_counter()
    for n,glist in gs.items():
        d,co,W,prep,rec,fb=clips[n]
        for i,g in enumerate(glist):
            a=E.unified(g,prep[i],d[i]);b=E.unified(g,prep[i],d[i],fast_limbs=True)
            delta,ang,fl=normal_error(a,b,E.ring_normals);normal_delta=max(normal_delta,delta);max_normal=max(max_normal,ang);flips+=fl
            if i%8==0 or i==M.N-1:
                old=original(f,ps,g,d[i],E.cut);oldk=E.unified(g,E.prep(g),d[i])
                max_old=max(max_old,normal_error(old,oldk,E.meta)[0])
                max_motion=max(max_motion,normal_error(oldk,b,E.ring_normals)[0])
                max_unchanged=max(max_unchanged,normal_error(oldk,b,[k for k in oldk if k not in E.ring_normals])[0])
            if i==60:
                for label,x in [('original',E.unified(g,E.prep(g),d[i])),('new',b)]:
                    path=OUT/(n.lower().replace(' ','_')+'_'+label+'.glb');m.export_scene(path,x);raw=m.preview.read_glb(str(path));p,no,c,fa=raw[:4]
                    area=np.linalg.norm(np.cross(p[fa[:,1]]-p[fa[:,0]],p[fa[:,2]]-p[fa[:,0]]),axis=1)
                    exports.append(dict(file=path.name,vertices=len(p),triangles=len(fa),finite=bool(np.isfinite(p).all() and np.isfinite(no).all()),degenerate=int((area<=2e-12).sum()),index_valid=bool(fa.min()>=0 and fa.max()<len(p))))
                    for yaw in (45,90,135):
                        items.append((f'{n} | {label} | {yaw}',m.render(r,raw[:4],[.08,0,.99],160,yaw,5,(245,325))))
    m.sheet(items,'Human: four actions, matched actual-export cameras',cols=6,tile=(245,325)).save(OUT/'Human-comparison.png')
    human=dict(frames_per_pass=480,repeats=times,ms_per_frame={n:float(np.median(t)) for n,t in times.items()},bind_s=bind,replay_setup_s=setup,replay_normal_validation_s=check,replay_normal_events=normal_events,replay_normal_flip_count_before_fallback=norm_flips,replay_cloth_max_mm=cloth_max,clips=clstats,max_shading_position_difference_mm=normal_delta,max_shading_normal_angle_deg=max_normal,shading_flips=flips,original_vs_kernel_same_width_mm=max_old,adaptive_intentional_limb_max_mm=max_motion,nonlimb_change_mm=max_unchanged,exports=exports)
    (OUT/'human_metrics.json').write_text(json.dumps(human,indent=2));print('HUMAN VALIDATED',json.dumps({k:v for k,v in human.items() if k not in ('exports','clips','replay_normal_events')}),flush=True)
    # Dog: new live solver plus same normal specialization; phase replay only exact periodic input.
    dog=Dog();p0=[dog.prepare(i) for i in range(CYCLE)];t=time.perf_counter();p1=[dog.prepare(i,adaptive=True) for i in range(CYCLE)];dogsetup=time.perf_counter()-t
    dtimes={k:[] for k in ('original_live','new_live','new_replay')}
    for rep in range(3):
        for mode in list(dtimes)[rep:]+list(dtimes)[:rep]:
            t=time.perf_counter()
            for i in range(120):
                q=dog.prepare(i%CYCLE) if mode=='original_live' else dog.prepare(i%CYCLE,adaptive=True) if mode=='new_live' else p1[i%CYCLE]
                z=dog.pose(q,fast=mode!='original_live')
            dtimes[mode].append((time.perf_counter()-t)*1000/120)
            print('DOG',rep,mode,dtimes[mode][-1],flush=True)
    items=[];dm={k:0. for k in ('normal_max_deg','normal_position_mm','changed_limb_mm','ground_error_mm','baseline_ground_error_mm','stance_drift_mm','baseline_stance_drift_mm','max_ik_error_mm','new_backward_edges','old_backward_edges')};last=[{},{}];dogexports=[]
    for i in range(2*CYCLE):
        pa,pb=p0[i%CYCLE],p1[i%CYCLE];a=dog.pose(pa);b=dog.pose(pb,fast=True);ref=dog.pose(pb)
        de,an,fl=normal_error(ref,b,dog.ring_normals);dm['normal_max_deg']=max(dm['normal_max_deg'],an);dm['normal_position_mm']=max(dm['normal_position_mm'],de);assert fl==0
        dm['changed_limb_mm']=max(dm['changed_limb_mm'],normal_error(a,b,dog.rings)[0])
        for mode,groups,prep in [(0,a,pa),(1,b,pb)]:
            for n,st in prep[2].items():
                gmin=min(float(groups[k][0][:,2].min()) for k in dog.pawnames[n]);world=np.array(st['actual'])+[0,-i/CYCLE*STRIDE,0]
                if st['stance']:
                    k='ground_error_mm' if mode else 'baseline_ground_error_mm';dm[k]=max(dm[k],abs(gmin)*1000)
                    if n in last[mode] and last[mode][n][0]:
                        k='stance_drift_mm' if mode else 'baseline_stance_drift_mm';dm[k]=max(dm[k],1000*float(np.linalg.norm(world-last[mode][n][1])))
                last[mode][n]=(st['stance'],world)
                dm['max_ik_error_mm']=max(dm['max_ik_error_mm'],st['ik_error']*1000)
            for name,rr in dog.rings.items():
                pts=groups[name][0][:-2].reshape(rr.nr,rr.na,3);d=np.diff(pts.mean(1),axis=0);count=int(((np.diff(pts,axis=0)*d[:,None,:]).sum(-1)<0).sum())
                k='new_backward_edges' if mode else 'old_backward_edges';dm[k]+=count
        if i in (3,9,15,21):
            for label,x in [('original',a),('new',b)]:
                path=OUT/f'Dog-{i}-{label}.glb';m.export_scene(path,x);raw=m.preview.read_glb(str(path));p,no,c,fa=raw[:4];area=np.linalg.norm(np.cross(p[fa[:,1]]-p[fa[:,0]],p[fa[:,2]]-p[fa[:,0]]),axis=1)
                dogexports.append(dict(file=path.name,vertices=len(p),triangles=len(fa),finite=bool(np.isfinite(p).all() and np.isfinite(no).all()),degenerate=int((area<=2e-12).sum()),index_valid=bool(fa.min()>=0 and fa.max()<len(p))))
                for yaw in (90,45):items.append((f'Phase {i} | {label} | {yaw}',m.render(r,raw[:4],[0,-.04,.43],260,yaw,5,(420,300))))
    m.sheet(items,'Dog walk: actual posed exports, profile and oblique',cols=4,tile=(420,300)).save(OUT/'Dog-comparison.png')
    dm.update(repeats=dtimes,ms_per_frame={k:float(np.median(v)) for k,v in dtimes.items()},replay_setup_s=dogsetup,frames_per_pass=120,exports=dogexports)
    (OUT/'dog_metrics.json').write_text(json.dumps(dm,indent=2));print('DOG VALIDATED',json.dumps({k:v for k,v in dm.items() if k!='exports'}),flush=True)
    # Actual comparison across four actions and a 4-second tracked dog walk at 12fps.
    def frames():
        tile=(440,400)
        for n,glist in gs.items():
            d,co,W,prep,rec,fb=clips[n]
            for i in range(0,M.N,3):
                g=glist[i];a=E.unified(g,E.prep(g),d[i]);b=E.unified(g,prep[i],d[i],fast_limbs=True);fl=cw.floor_mesh(dict(d=g['travel']))
                yaw=90+55*math.sin(2*math.pi*i/(M.N-1));tt=time.perf_counter()
                im=Image.new('RGB',(880,440),(23,29,34));dr=ImageDraw.Draw(im)
                for j,(label,x) in enumerate([('Original width',a),('Adaptive width / exact fast normals',b)]):
                    im.paste(m.render_scene(r,x|fl,[.08,0,.99],170,yaw,6,tile),(j*440,24));dr.text((j*440+10,3),label,font=m.font(15),fill='white')
                dr.text((10,426),n+' | matched camera',font=m.font(12),fill='white');renders.append((time.perf_counter()-tt)*1000);yield im
        for i in range(0,96,3):
            yaw=90-50*float(m.smooth(i/95));im=Image.new('RGB',(880,440),(23,29,34));dr=ImageDraw.Draw(im)
            for j,(label,q) in enumerate([('Original width',p0[i%CYCLE]),('Adaptive width / exact fast normals',p1[i%CYCLE])]):
                x=dog.pose(q,fast=j==1);im.paste(render_dog(r,x,i/CYCLE*STRIDE,yaw,8,(440,400),scale=215),(j*440,24));dr.text((j*440+10,3),label,font=m.font(15),fill='white')
            dr.text((10,426),'Dog walk | matched camera',font=m.font(12),fill='white');yield im
    m.make_video(OUT/'Motion-06b.mp4',frames(),(880,440),8)
    human['two_view_render_ms_median']=float(np.median(renders));human['total_duration_s']=time.perf_counter()-t0
    (OUT/'human_metrics.json').write_text(json.dumps(human,indent=2));print('DONE',flush=True)
if __name__=='__main__':main()
