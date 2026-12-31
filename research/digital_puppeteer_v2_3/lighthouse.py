"""Keep the Light: scene fixture, cameras, verification and 8-worker comparison."""
from cue_player import *
DOC=json.loads((ROOT/'cues.json').read_text());FPS=DOC['format']['fps'];N=round(DOC['format']['duration']*FPS);W,HH=DOC['format']['size'];FR=np.arange(N)
FURN={}
def solid(name,c,s,col,b=0.):
    box(name,c,s,col,b);FURN[name]=np.r_[np.asarray(c)-np.asarray(s)/2,np.asarray(c)+np.asarray(s)/2]
def rod(name,a,b,r,col):capsule(name,a,b,r,r,col)
P.reset()
# A cutaway technical stage, lighthouse workshop with sea-facing glazing.
box('slate floor',[0,0,-.065],[6.6,4.55,.13],'65747b',.025)
for i in range(1,11):
    box('tile joint '+str(i),[-3.30+i*.60,0,.001],[.008,4.45,.003],'53646c')
for i in range(1,7):
    box('tile joint row '+str(i),[0,-2.25+i*.64,.001],[6.55,.008,.003],'53646c')
box('rear wall base',[0,2.12,.43],[6.55,.18,.86],'b7ae94')
box('rear sill',[0,2.10,.86],[6.55,.25,.09],'d0c4a3',.021)
for i,x in enumerate([-3.1,-1.6,0,1.6,3.1]):
    box('window pier '+str(i),[x,2.15,1.54],[.14,.16,1.36],'908b7c',.025)
box('window lintel',[0,2.15,2.24],[6.55,.17,.16],'a7a089',.025)
# Ocean seen through rear opening; simple actual geometry for context.
box('distant ocean',[0,3.4,-.19],[13,2.5,.12],'315e78')
box('distant horizon',[0,4.52,.62],[13,.045,1.68],'779cae')
for i in range(9):
    box('far wave '+str(i),[-4.6+1.1*i,3.4+(i%2)*.19,-.114],[.62,.03,.014],'789ca6')
# Left shelf and centered crate, obstacle within route corridor. Pedestal top exact.
solid('spare stand',[-2.05,1.31,.43],[.60,.50,.86],'84684c',.035)
solid('stand cap',[-2.05,1.31,.885],[.625,.52,.05],'a88c60',.016)
solid('crate',[-.94,.12,.32],[.61,.89,.64],'8f704b',.028)
for x in [-1.17,-.71]:
    box('crate timber '+str(x),[x,.12,.665],[.10,.91,.05],'c2a174',.015)
for y in [-.30,.54]:
    box('crate metal strap '+str(y),[-.94,y,.67],[.64,.06,.027],'53646b',.008)
solid('signal pedestal',[1.17,.52,.39],[.46,.38,.78],'4e6164',.025)
solid('pedestal cap',[1.17,.52,.80],[.49,.41,.04],'8b9d96',.012)
box('pedestal panel',[1.17,.322,.47],[.28,.025,.26],'304447',.006)
for i,x in enumerate([1.10,1.24]):ell('pedestal screw '+str(i),[x,.30,.51],[.019,.011,.019],'ad9a77',12,9)
# Behind the stage only; no fake 2-D image insert.
box('workbench',[2.56,1.58,.43],[1.04,.71,.86],'9e8058',.04)
box('bench top',[2.56,1.58,.89],[1.1,.77,.08],'ba9b69',.025)
for i in range(3):box('tool drawer '+str(i),[2.56,1.213,.17+i*.24],[.92,.025,.19],'775f46',.007)
for i,x in enumerate([2.25,2.52,2.79]):box('tool case '+str(i),[x,1.6,1.00],[.22,.27,.14],'455456',.018)
ENV=built();STATIC=mesh_merge(list(ENV.values()))
# Upright portable signal lamp, anchor sockets on top handle. The lowest vertex is z=0.
P.reset()
box('bronze lantern foot',[0,0,.035],[.23,.225,.07],'826c4e',.02)
box('lantern crown',[0,0,.175],[.236,.225,.055],'9c8255',.012)
for i,x in enumerate([-.092,.092]):
    for j,y in enumerate([-.087,.087]):
        rod('frame upright %d %d'%(i,j),[x,y,.055],[x,y,.16],.014,'aa9364')
ell('lens',[0,0,.109],[.084,.084,.075],'586e6c',24,16)
for x in [-.105,.105]:rod('handle riser '+str(x),[x,0,.184],[x,0,.235],.012,'7d735b')
rod('handle crossbar',[-.137,0,.235],[.137,0,.235],.015,'aa9364')
LAMP=built()
router=FootprintRouter([-3.15,-2.15,3.15,1.92],.27)
for k,b in FURN.items():
    if k not in ("stand cap","pedestal cap"):router.add_box(k,b[[0,1,3,4]])
PLAYER=Player(DOC,router,{'sea':np.array([0,4,1.25])})
print('routes',PLAYER.routes,flush=True)
CAM=np.array([[1,0,0],[0,0,1],[0,-1,0]],float);RASTER=None
def pose(t,mode=1,cache=None,counts=None):
    items,roots,pp,diag=PLAYER.pose(t,mode,cache,counts)
    pos,h,owner=pp['lantern'];lit=any(e['verb']=='switch_on' and t>=e['time'] and owner==e['requires_owner'] for e in DOC['events'])
    for k,m in LAMP.items():
        if k=='lens' and lit:
            m=m[:3]+(np.broadcast_to(np.array([255.,220.,102.]),m[3].shape).copy(),)
        items['lantern/'+k]=trans(m,pos,rz(h))
    return items,roots,pp,diag,lit
def frame(f,mode=1,cache=None,alt=False):
    global RASTER
    if RASTER is None:RASTER=Raster()
    t=f/FPS;items,roots,pp,diag,lit=pose(t,mode,cache)
    shot=next((s for s in DOC['shots'] if s['start']<=t<s['end']),DOC['shots'][-1])
    if alt:shot=dict(yaw=130,pitch=27,center=[.52,.10,.85],scale=405)
    p,faces,n,c=mesh_merge([STATIC]+list(items.values()))
    q=(p-np.array(shot['center']))@CAM.T@basis(shot['yaw'],shot['pitch']).T
    q[:,:2]*=shot['scale'];q[:,:2]+=[W/2,HH/2]
    light=unit(np.array([-.4,-.65,.9]));fill=unit(np.array([.6,.4,.8]));shade=.59+.37*np.maximum(n@light,0)+.10*np.maximum(n@fill,0)
    rgb=c*shade[:,None]
    # Cheap analytic local amber illumination (no cast shadows or PBR).
    if lit:
        a=pp['lantern'][0]+[0,0,.12];v=a-p;dist=np.linalg.norm(v,axis=1);atten=.76/(1+5*dist**2)
        facing=np.maximum(0,np.sum(n*v,axis=1)/np.maximum(dist,1e-8))
        rgb+=atten[:,None]*(.24+.76*facing[:,None])*np.array([117,74,15])
    return Image.fromarray(RASTER(q,faces,(HH,W),np.clip(rgb,0,255)))
def cache():return {n:ComponentCache(n) for n in PLAYER.rigs}
def qcchunk(fs):
    ca=cache();hits={};clamps=[];grips=[];floor=0;exact=0;support=[]
    for f in fs:
        t=f/FPS;items,roots,pp,diag,lit=pose(t,1,ca);p,h,owner=pp['lantern']
        for n,d in diag.items():
            for k,v in d.items():
                if v['residual']>1e-5:clamps.append([round(t,5),n,k,float(v['residual'])])
        for c in DOC['contacts']:
            if c['acquire']<=t<=c['release']:
                resid=norm(diag[c['actor']]['arm '+str(c['arm'])]['end']-PLAYER.world_anchor(c,pp))
                grips.append(resid)
        for k,m in items.items():
            v=m[0];bb=np.r_[v.min(0),v.max(0)];floor+=int(bb[2]<-.006)
            for fn,b in FURN.items():
                if np.all(bb[3:]>b[:3]+.004) and np.all(bb[:3]<b[3:]-.004):
                    ins=((v>b[:3]+.004)&(v<b[3:]-.004)).all(1)
                    if ins.any():hits[k+' | '+fn]=hits.get(k+' | '+fn,0)+1
        if owner in ('stand','pedestal'):support.append(abs(float(p[2])-(.91 if owner=='stand' else .82)))
        if float(f).is_integer():
            base,*_=pose(t,0);assert base.keys()==items.keys()
            for k in base:
                for a,b in zip(base[k],items[k]):assert np.array_equal(a,b),(f,k);exact+=1
    return dict(collisions=hits,clamps=clamps,grip_max=max(grips,default=0),floor_hits=floor,exact_arrays=exact,static_support_residual=max(support,default=0))
def validation():
    fs=np.arange(0,(N-1)*2+1)/2
    with mp.get_context('fork').Pool(8) as pool:r=pool.map(qcchunk,[list(a) for a in np.array_split(fs,16)])
    h={};cl=[]
    for a in r:
        cl+=a['clamps']
        for k,v in a['collisions'].items():h[k]=h.get(k,0)+v
    last=None;plantworst=0.;plantcount=0
    for f in fs:
        st,_=PLAYER.state(f/FPS)
        if last:
            for n,s in st.items():
                for a,b in zip(s['feet'],last[n]['feet']):
                    if a[2] and b[2]:plantcount+=1;plantworst=max(plantworst,norm(a[0]-b[0]))
        last=st
    q=dict(samples=len(fs),collisions=h,clamps=cl,max_grip_residual_m=max(a['grip_max'] for a in r),floor_hits=sum(a['floor_hits'] for a in r),exact_arrays=sum(a['exact_arrays'] for a in r),static_support_residual_m=max(a['static_support_residual'] for a in r),planted_pairs=plantcount,max_plant_drift=plantworst)
    print('QC',json.dumps(q),flush=True);return q
def timed(fs,mode,raster):
    ca=cache();counts={};tm=time.process_time();ck=0.
    for f in fs:
        if raster:ck+=frame(f,mode,ca).getpixel((W//2,HH//2))[0]
        else:
            items,*_=pose(f/FPS,mode,ca,counts);ck+=sum(float(m[0][0,0]) for m in items.values())
    return time.process_time()-tm,counts,ck,os.getpid()
def pair(a):
    i,j,fs,raster=a;d={}
    for m in ((0,1) if (i+j)%2==0 else (1,0)):d[str(m)]=timed(fs,m,raster)
    return d
def bench(raster):
    fs=[list(a) for a in np.array_split(FR,16)] if not raster else [list(range(round(x*FPS),round(x*FPS)+8)) for x in [.3,1.3,2.7,4.1,6.2,7.4,8.7,10.5]]
    rows=[]
    with mp.get_context('fork').Pool(8) as pool:
        for i in range(4):
            t=time.perf_counter();rr=pool.map(pair,[(i,j,f,raster) for j,f in enumerate(fs)],chunksize=1);v={}
            for m in ('0','1'):
                a=[r[m] for r in rr];cnt={}
                for x in a:
                    for k,y in x[1].items():cnt[k]=cnt.get(k,0)+y
                v[m]=dict(cpu_s=sum(x[0] for x in a),counts=cnt,checksum=sum(x[2] for x in a),workers=len({x[3] for x in a}))
            v['wall_s']=time.perf_counter()-t;print('BENCH',raster,i,v,flush=True)
            if i:rows.append(v)
    return dict(frames=sum(map(len,fs)),trials=rows,aggregate_cpu_s={m:sum(x[m]['cpu_s'] for x in rows) for m in ('0','1')},calls=rows[0]['1']['counts'],uncached_calls=rows[0]['0']['counts'])
def renderchunk(fs):
    ca=cache()
    for f in fs:frame(f,cache=ca).save(ROOT/'frames'/f'{f:04d}.jpg',quality=90,subsampling=0)
if __name__=='__main__':
    path=OUT/'lighthouse-results.json'
    if 'preview' in sys.argv:
        for t in [0,.7,1.25,2.02,2.8,3.8,4.9,5.82,6.3,6.55,6.8,7.15,7.8,8.3,8.8,9.15,10,11.25]:
            frame(round(t*FPS)).save(ROOT/f'check-{t:05.2f}.png')
        for t in [6.55,7.8,9.15]:frame(round(t*FPS),alt=True).save(ROOT/f'alt-{t:.2f}.png')
        v=validation();path.write_text(json.dumps({'qc':v,'routes':PLAYER.routes,'frame_count':N},indent=2))
    else:
        v=json.loads(path.read_text());v['pose_bench']=bench(False);v['render_bench']=bench(True)
        for t in [.7,2.8,5.82,6.55,7.8,9.15,11.0]:
            f=round(t*FPS);assert np.array_equal(np.array(frame(f,0)),np.array(frame(f,1)))
        v['pixel_checks']=7;path.write_text(json.dumps(v,indent=2))
        (ROOT/'frames').mkdir(exist_ok=True)
        with mp.get_context('fork').Pool(8) as pool:pool.map(renderchunk,[list(range(i,min(i+24,N))) for i in range(0,N,24)])
        subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate',str(FPS),'-i',str(ROOT/'frames/%04d.jpg'),'-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-threads','8','-movflags','+faststart',str(OUT/'Keep-the-Light.mp4')],check=True)
        frame(round(6.65*FPS)).save(OUT/'Keep-the-Light-handoff.png')
        frame(round(10.1*FPS)).save(OUT/'Keep-the-Light-restored.png')
