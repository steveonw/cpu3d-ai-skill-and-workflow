"""Paired rerun: each of eight workers evaluates all three variants on the same window."""
import experiment as E
import multiprocessing as mp,time,json,numpy as np
from pathlib import Path
def worker(args):
    j,idx,frames=args
    # Across chunks and trials distribute first/second/third orders.
    ords=((0,1,2),(1,2,0),(2,0,1),(2,1,0),(1,0,2),(0,2,1))
    order=ords[(idx+j)%len(ords)]
    rows=[]
    for mode in order:
        cpu,_,ck,pid=E.timed((mode,frames,True));rows.append(dict(mode=mode,cpu_s=cpu,checksum=ck,pid=pid))
    return dict(chunk=idx,trial=j,order=order,rows=rows)
if __name__=='__main__':
    E.configure('staggered');chunks=[list(range(round(x*E.B.FPS),round(x*E.B.FPS)+16)) for x in [2.7,12,15.4,19,23,26,29.2,34]]
    results=[]
    with mp.get_context('fork').Pool(8) as pool:
        for j in range(4):
            rows=pool.map(worker,[(j,i,fs) for i,fs in enumerate(chunks)],chunksize=1)
            totals={str(m):sum(v['cpu_s'] for row in rows for v in row['rows'] if v['mode']==m) for m in range(3)}
            print(j,totals,flush=True)
            if j:results.append(dict(trial=j,totals_cpu_s=totals,chunks=rows))
    agg={str(m):sum(r['totals_cpu_s'][str(m)] for r in results) for m in range(3)}
    med={str(m):float(np.median([r['totals_cpu_s'][str(m)] for r in results])) for m in range(3)}
    v=dict(frames_per_mode=384,aggregate_cpu_s=agg,medians_cpu_s=med,trials=results,scope='Each paired worker runs three variants with rotated order; excludes setup and encoding, worker-only CPU.')
    p=Path(E.ROOT/'results.json');r=json.loads(p.read_text());r['staggered']['paired_raster']=v;p.write_text(json.dumps(r,indent=2))
