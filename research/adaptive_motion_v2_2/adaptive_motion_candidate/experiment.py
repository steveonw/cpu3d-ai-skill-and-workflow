import os,sys,time,math,json,multiprocessing as mp,subprocess
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'combined_motion_lab'))
import combined as B
from adaptive_motion import ComponentCache,dependency_key,prepare_route
import numpy as np
from PIL import Image,ImageDraw
R,S=B.R,B.S
ORIGINAL_KEY,ORIGINAL_USE=B.arrkey,B.use
BASE_FURN={k:v.copy() for k,v in B.FURN.items() if k!='bench'}
BASE_ROWS=list(B.MROWS);BASE_MUG0=B.MUG0.copy();BASE_MUG1=B.MUG1.copy()
# Packed layouts frozen before test. Existing chair and docking recipe unchanged;
# target offsets are small and declared, not adjusted to avoid validation failure.
CASES={
 'open':dict(obstacles=[],mug_delta=[.025,-.025,0],table_delta=[-.015,-.03,0]),
 'left_detour':dict(obstacles=[['storage chest',[1.65,1.64,.34],[.62,.68,.68]]],mug_delta=[0,.04,0],table_delta=[.025,-.025,0]),
 'staggered':dict(obstacles=[['cabinet',[.93,1.82,.47],[.55,.62,.94]],['stool',[1.80,.92,.225],[.46,.45,.45]]],mug_delta=[-.025,0,0],table_delta=[-.025,.02,0]),
 'blocked':dict(obstacles=[['wall',[1.75,1.45,.7],[4.5,.3,1.4]]],mug_delta=[0,0,0],table_delta=[0,0,0]),
 'far_mug':dict(obstacles=[],mug_delta=[-2.,0,0],table_delta=[0,0,0])
}
def configure(name):
    global CASE
    CASE=name;cfg=CASES[name];B.FURN={k:v.copy() for k,v in BASE_FURN.items()}
    for k,c,s in cfg['obstacles']:B.FURN[k]=S.box(c,s)
    router=B.FootprintRouter([-.05,-3.6,3.5,3.7],.4)
    for k,b in B.FURN.items():router.add_box(k,b[[0,1,3,4]])
    # Entire chair footprint matters; use bounding proxy for narrow chair elements.
    b=S.box([0,.20,.4],[.49,.31,.8]);router.add_box('chair footprint',b[[0,1,3,4]])
    t=time.process_time()
    B.RAW,B.PTH,B.LENS,B.YAWS,info=prepare_route(router,B.START,np.array([B.A,.22]),B.STAGE,B.rounded)
    B.DIST=float(B.LENS[-1]);B.NEAR_CYC=max(6,int(math.ceil(B.DIST/.54)))
    # Same fixed duration for matched benchmarking, not model-driven autonomous timing.
    B.MUG0=BASE_MUG0+np.array(cfg['mug_delta']);B.MUG1=BASE_MUG1+np.array(cfg['table_delta'])
    B.LOW=B.MUG0+B.GRIP;B.HIGH=B.MUG1+B.GRIP
    # Parameterized known motion recipe, not unrestricted arm planning.
    # Blend location changes into approach, grasp, lift, placement and retreat.
    rows=[]
    for row in BASE_ROWS:
        t0=row[0];xyz=np.array(row[1:4],float)
        low=float(np.interp(t0,[0,1.2,2.6,3.55,4.85,9],[0,0,1,1,0,0]))
        high=float(np.interp(t0,[0,5.2,6.45,6.78,8.15,9],[0,0,1,1,0,0]))
        xyz+=low*np.array(cfg['mug_delta'])+high*np.array(cfg['table_delta'])
        rows.append((t0,*xyz,row[4]))
    B.MROWS=rows
    # Cheap reach rejection at intended grasp before generating 888 meshes.
    st=B.state(B.T[3]+2.70);o=B.torso_t(st)+st['rt']@S.LIMBS[2]['o']
    length=np.linalg.norm(st['wrist']-o);limit=S.LIMBS[2]['l1']+S.LIMBS[2]['l2']
    if length>limit+1e-5:raise ValueError(f"Floor mug outside recipe reach ({length:.3f} > {limit:.3f} m)")
    R.P.reset();R.P.grp('studio floor');R.H.add_box([.95,-.02,-.035],[5.5,7.0,.07],'c6cbd0')
    for k,b in B.FURN.items():
        R.P.grp(k);col='87664e' if k=='table top' else '496c82' if 'chair' in k or k=='seat' else 'b28d5f' if k in [o[0] for o in cfg['obstacles']] else '455d69'
        R.H.add_box((b[:3]+b[3:])/2,b[3:]-b[:3],col,bevel=0.)
    for i,v in enumerate(np.linspace(0,1,31)):
        p,_=B.at_path(v);R.P.grp('route marker %02d'%i);R.H.add_box([*p,.001],[.045,.045,.002],'7e9ca5',bevel=0.)
    B.ENV=R.built();R.STAT=B.ENV
    return dict(path=B.RAW.tolist(),distance_m=B.DIST,route=info,cycles=B.NEAR_CYC,setup_cpu_s=time.process_time()-t,config=cfg)
def use(cache,key,values,make,mode,counts,ct):
    if mode==2:return cache.evaluate(key,values,make,counts,ct)
    return ORIGINAL_USE(cache,key,values,make,mode,counts,ct)
def select(mode):
    B.arrkey=dependency_key if mode==2 else ORIGINAL_KEY
    B.use=use
def new_cache(mode):return ComponentCache(CASE) if mode==2 else {}
def pose(f,mode,cache,counts=None):
    return B.pose(f/B.FPS,mode,cache,counts)
def timed(args):
    mode,frames,raster=args;select(mode);cache=new_cache(mode);counts={};s=time.process_time();ck=0.
    for f in frames:
        if raster:
            im=B.panel(f,mode=mode,cache=cache);ck+=im.getpixel((640,400))[0]
        else:
            it,*_=pose(f,mode,cache,counts);ck+=sum(float(m[0][0,0]) for m in it.values())
    return time.process_time()-s,counts,ck,os.getpid()
def bench(raster=False):
    starts=[2.7,12,15.4,19,23,26,29.2,34]
    chunks=[list(range(round(x*B.FPS),round(x*B.FPS)+16)) for x in starts] if raster else [list(x) for x in np.array_split(B.FR,16)]
    rows=[]
    with mp.get_context('fork').Pool(8) as pool:
        for j in range(4):
            for mode in ([0,1,2] if j%2==0 else [2,1,0]):
                c=time.process_time();w=time.perf_counter();rr=pool.map(timed,[(mode,fs,raster) for fs in chunks],chunksize=1)
                keys=set().union(*(r[1] for r in rr));v=dict(mode=mode,trial=j,cpu_s=time.process_time()-c+sum(r[0] for r in rr),wall_s=time.perf_counter()-w,counts={k:sum(r[1].get(k,0) for r in rr) for k in sorted(keys)},workers=len({r[3] for r in rr}),checksum=sum(r[2] for r in rr))
                if j:rows.append(v)
                print(CASE,'raster' if raster else 'pose',v,flush=True)
    med={}
    for mode in range(3):
        a=[r for r in rows if r['mode']==mode];med[str(mode)]={k:float(np.median([r[k] for r in a])) for k in ('cpu_s','wall_s','workers')};med[str(mode)]['counts']=a[0]['counts']
    return dict(medians=med,trials=rows,frames=sum(map(len,chunks)))
def equality_chunk(frames):
    cache=new_cache(2);checks=0
    for f in frames:
        select(0);a,*_=pose(f,0,{})
        select(2);b,*_=pose(f,2,cache)
        assert a.keys()==b.keys()
        for k in a:
            for x,y in zip(a[k],b[k]):
                assert np.array_equal(x,y),(CASE,f,k);checks+=1
    return checks
def equality():
    with mp.get_context('fork').Pool(8) as pool:
        checks=sum(pool.map(equality_chunk,[list(x) for x in np.array_split(B.FR,16)]))
    cache=new_cache(2);pixel=0
    for x in [2.7,12,15.4,19,23,26,29.2,34]:
        f=round(x*B.FPS);select(0);a=np.array(B.panel(f,mode=0,cache={}))
        select(2);b=np.array(B.panel(f,mode=2,cache=cache));assert np.array_equal(a,b);pixel+=1
    return dict(mesh_arrays=checks,pixel_exact_frames=pixel)
def preview():
    # Actual native camera, 16 sample frames per layout, also render alternate closeups.
    select(2);cache=new_cache(2);folder=ROOT/CASE;folder.mkdir(exist_ok=True)
    for t in [1,4,7,10,12,14.5,16,17,19.45,21,23.45,25.8,27.4,30,34,36]:
        B.panel(round(t*B.FPS),mode=2,cache=cache).save(folder/f'{t:05.2f}.png')
def render_chunk(fs):
    select(2);cache=new_cache(2);folder=ROOT/CASE/'frames'
    for f in fs:
        im=B.panel(f,mode=2,cache=cache)
        im.save(folder/f'{f:04d}.jpg',quality=88,subsampling=0)
def render():
    folder=ROOT/CASE/'frames';folder.mkdir(exist_ok=True)
    # Full-rate technical review, no slow-motion or speed changes.
    with mp.get_context('fork').Pool(8) as pool:pool.map(render_chunk,[list(range(i,min(i+48,B.N))) for i in range(0,B.N,48)])
    subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate','24','-pattern_type','glob','-i',str(folder/'*.jpg'),'-c:v','libx264','-preset','fast','-crf','21','-pix_fmt','yuv420p','-threads','8','-movflags','+faststart',str(ROOT/CASE/'motion.mp4')],check=True)
if __name__=='__main__':
    out=ROOT/'results.json'
    rows=json.loads(out.read_text()) if out.exists() else {}
    for name in sys.argv[2:]:
        print('CASE',name,flush=True)
        try:setup=configure(name)
        except ValueError as e:
            rows[name]={'rejected':str(e)};print('REJECTED',e,flush=True);out.write_text(json.dumps(rows,indent=2));continue
        if sys.argv[1]=='qc':
            select(1);qc=B.validate();preview();rows[name]={'setup':setup,'qc':qc}
        elif sys.argv[1]=='bench':
            rows[name]['equality']=equality();rows[name]['pose']=bench();out.write_text(json.dumps(rows,indent=2))
            if name=='staggered':rows[name]['raster']=bench(True)
        elif sys.argv[1]=='render':render()
        out.write_text(json.dumps(rows,indent=2))
