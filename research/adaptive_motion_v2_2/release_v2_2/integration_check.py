"""Run the three approved fixtures using the production tuple cache and route wrapper."""
import sys,os,time,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'adaptive_motion_candidate'))
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import experiment as E
from motion_adaptive import ComponentCache, dependency_key, prepare_route, check_reach
import numpy as np
orig=E.prepare_route
out={}
def adapter(router,start,goal,stage,rounder,radius=.57,clearance=.48):
    return prepare_route(router,start,goal,stage,radius=radius,clearance=clearance,start_heading=0.,end_heading=0.)
def pair(args):
    j,i,fs=args;output={}
    for m in ((0,2) if (i+j)%2==0 else (2,0)):
        output[str(m)]=E.timed((m,fs,False))
    return output

if __name__=='__main__':
    for name in ('open','left_detour','staggered'):
        E.prepare_route=orig;E.configure(name)
        expected=[a.copy() for a in (E.B.RAW,E.B.PTH,E.B.LENS,E.B.YAWS)]
        E.prepare_route=adapter;setup=E.configure(name)
        for a,b in zip(expected,(E.B.RAW,E.B.PTH,E.B.LENS,E.B.YAWS)):
            np.testing.assert_array_equal(a,b)
        E.ComponentCache=ComponentCache;E.dependency_key=dependency_key
        result=E.equality()
        out[name]=dict(route_arrays_exact=True,setup=setup,equality=result)
        print(name,result,flush=True)
    for name in ('blocked','far_mug'):
        try:E.configure(name);raise AssertionError("impossible case accepted")
        except ValueError as ex:out[name]={'rejected':str(ex)};print(name,ex,flush=True)
    # Pair same-worker contiguous chunks of the hardest pose workload.
    E.configure('staggered')
    with E.mp.get_context('fork').Pool(8) as pool:
        jobs=[list(x) for x in np.array_split(E.B.FR,16)]
        trials=[]
        for j in range(3):
            rows=pool.map(pair,[(j,i,fs) for i,fs in enumerate(jobs)],chunksize=1)
            totals={str(m):sum(r[str(m)][0] for r in rows) for m in (0,2)}
            calls={str(m):sum(sum(r[str(m)][1].get(k,0) for k in ['leg_ik','free_arm_ik','cane_arm_ik']) for r in rows) for m in (0,2)}
            print('stable paired pose',j,totals,calls,flush=True)
            if j:trials.append(dict(cpu_s=totals,limb_calls=calls))
    out['production_paired_pose_trials']=trials
    (ROOT/'release_v2_2'/'integration-results.json').write_text(json.dumps(out,indent=2))

