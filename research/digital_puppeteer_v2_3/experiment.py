"""Equal-scene experiment A/B/C: 8 workers, 3 rotated paired trials.
Pose/raster times exclude setup, validation, encoding and AI authoring."""
from puppet import *
from itertools import permutations
MODES='ABC'
def ccache(v):return {n:ComponentCache(n) for n in MODELS[v].rigs}
def preview_job(x):
    v,f=x;frame_v(v,f).save(ROOT/f'preview-{v}-{f:04d}.png')
def qc(v):
    select(v);q=L.validation()
    # Verify fixed owner/anchor intervals and same feet/route. Track maximum displacement
    # between baseline and candidate, as intentional motion difference not cache error.
    owner_mismatch=0;feet_mismatch=0
    for f in np.arange(0,(N-1)*2+1)/2:
        t=f/FPS;aa,pa=MODELS['A'].state(t);bb,pb=MODELS[v].state(t)
        owner_mismatch+=int(pa['lantern'][2]!=pb['lantern'][2])
        for n in aa:
            for a,b in zip(aa[n]['feet'],bb[n]['feet']):
                feet_mismatch+=int(not np.array_equal(a[0],b[0]) or a[2]!=b[2])
    q['owner_mismatch_vs_A']=owner_mismatch;q['foot_targets_changed_vs_A']=feet_mismatch
    return q
def timing(v,fs,raster):
    ca=ccache(v);cnt={};tm=time.process_time();checksum=0.
    for f in fs:
        if raster:checksum+=frame_v(v,f,cache=ca).getpixel((W//2,HH//2))[0]
        else:
            it,*_=pose_v(v,f/FPS,cache=ca,counts=cnt);checksum+=sum(float(m[0][0,0]) for m in it.values())
    return dict(cpu_s=time.process_time()-tm,counts=cnt,checksum=checksum,worker=os.getpid())
def task(x):
    trial,i,fs,raster=x;order=list(permutations(MODES))[(trial+i)%6];return {v:timing(v,fs,raster) for v in order}
def benchmark(raster):
    # Full pose timeline; contiguous 6-frame bursts cover all shots for raster.
    fs=[list(a) for a in np.array_split(FR,16)] if not raster else [list(range(round(x*FPS),round(x*FPS)+6)) for x in [.32,1.32,2.7,4.2,6.35,7.6,8.73,10.1]]
    trials=[]
    with mp.get_context('fork').Pool(8) as pool:
        for j in range(4):
            w=time.perf_counter();r=pool.map(task,[(j,i,f,raster) for i,f in enumerate(fs)],chunksize=1)
            row={}
            for v in MODES:
                x=[d[v] for d in r];counts={}
                for z in x:
                    for k,n in z['counts'].items():counts[k]=counts.get(k,0)+n
                row[v]=dict(cpu_s=sum(a['cpu_s'] for a in x),counts=counts,workers=len(set(a['worker'] for a in x)),checksum=sum(a['checksum'] for a in x))
            row['wall_s']=time.perf_counter()-w;print('BENCH',raster,j,json.dumps(row),flush=True)
            if j:trials.append(row)
    return dict(frames_per_trial=sum(map(len,fs)),trials=trials,aggregate_cpu_s={v:sum(t[v]['cpu_s'] for t in trials) for v in MODES},counts_per_run={v:trials[0][v]['counts'] for v in MODES})
def render_job(x):
    v,fs=x;ca=ccache(v);d=ROOT/f'frames-{v}'
    for f in fs:frame_v(v,f,cache=ca).save(d/f'{f:04d}.jpg',quality=90,subsampling=0)
if __name__=='__main__':
    result=OUT/'puppeteer-results.json'
    if 'preview' in sys.argv:
        times=[.0,.25,.65,1.32,2.8,4.35,5.6,6.4,6.67,7.05,7.9,8.8,9.35,9.8,10.55,11.4]
        with mp.get_context('fork').Pool(8) as pool:pool.map(preview_job,[(v,round(t*FPS)) for v in MODES for t in times])
        rr={v:qc(v) for v in MODES}
        # Compare the original previous scene's independently rendered raw image samples.
        before=ROOT.parent/'lantern_director_lab'
        exact=0
        for t in [0,.7,1.25,2.8,6.55,7.8,9.15,10.0]:
            file=before/f'check-{t:05.2f}.png'
            if file.exists():
                assert np.array_equal(np.array(frame_v('A',round(t*FPS))),np.array(Image.open(file))),str(file);exact+=1
        print('A source matches',exact,flush=True)
        result.write_text(json.dumps(dict(qc=rr,original_A_pixel_checks=exact,frames=N,workers=8),indent=2))
    else:
        r=json.loads(result.read_text());r['pose_bench']=benchmark(False);r['raster_bench']=benchmark(True)
        r['cache_pixel_checks']={}
        for v in MODES:
            for t in [.25,.65,2.8,6.55,7.9,9.15,10.55]:
                f=round(t*FPS);assert np.array_equal(np.array(frame_v(v,f,0)),np.array(frame_v(v,f,1)))
            r['cache_pixel_checks'][v]=7
        result.write_text(json.dumps(r,indent=2))
        # Original A was already rendered at the same cadence, geometry and camera.
        # Rerender only B/C; use A's exact previous movie in the synchronized comparison.
        for v in 'BC':(ROOT/f'frames-{v}').mkdir(exist_ok=True)
        with mp.get_context('fork').Pool(8) as pool:pool.map(render_job,[(v,list(range(i,min(i+24,N)))) for v in 'BC' for i in range(0,N,24)])
        for v in 'BC':
            subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate',str(FPS),'-i',str(ROOT/f'frames-{v}/%04d.jpg'),'-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-threads','8','-movflags','+faststart',str(OUT/f'Puppeteer-{v}.mp4')],check=True)
