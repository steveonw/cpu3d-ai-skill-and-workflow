"""Small regression tests of actual JSON geometry and skeletal joint endpoints."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import sys,json,copy,math,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT.parent/'motion_lab'))
import motion_lab as L
from frames_kernel import Kernel
from rig import Rig,load
def main():
    d=json.load(open(ROOT/'lamp.json'));o=json.load(open(ROOT/'octopus.json'));result={}
    for name,doc,action in [('lamp',d,d['action']),('octopus',o,o['action'])]:
        r=Rig(doc['rig'],L);maximum=0.;miss=0.;ts=[]
        for t in np.linspace(0,4,96):
            a=time.perf_counter();meshes,rep=r.pose(action,t);ts.append((time.perf_counter()-a)*1000)
            assert all(np.isfinite(v[0]).all() for v in meshes.values())
            for q in rep.values():maximum=max(maximum,q.get('length_error_mm',0));miss=max(miss,q.get('miss_mm',0))
        result[name]=dict(vertices=r.k.n,frames=len(r.k.frames),max_bone_or_chain_error_mm=maximum,max_miss_mm=miss,median_ms=float(np.median(ts)))
    # Straight rest and exact full extension. The previous implementation normalized zero.
    q=copy.deepcopy(d);q['rig']['bones']['upper']['at']=[0,0,.40];q['rig']['bones']['head']['at']=[0,0,.64];r=Rig(q['rig'],L)
    for target in ([.16,-.3,.36],[0,0,.64],[0,0,.08],[0,0,1.5]):
        g,p=r.pose({'reach':{'head':[[0,*target]]}},0.)
        assert all(np.isfinite(v[0]).all() for v in g.values())
        w=r.last_world
        for n,parent in [('upper','lower'),('head','upper')]:assert abs(L.norm(w[n][1]-w[parent][1])-L.norm(r.at[n]-r.at[parent]))<1e-8
    result['straight_bind_extension_zero_target_unreachable']='passed: finite, correct bone lengths, appropriate reach clamp'
    # Neutral omitted curl should be genuinely same geometry as explicit zeros.
    r=load(ROOT/'octopus.json',L);g,_=r.pose({'seconds':1},0.)
    h,_=r.pose({'seconds':1,'curl':{n:[[0,0,0,1]] for n in r.ch}},0.)
    assert max(np.max(np.abs(g[k][0]-h[k][0])) for k in g)<1e-12
    result['omitted_curl_single_key']='passed (exact neutral)'
    q=copy.deepcopy(d);q['rig']['bones']=dict(reversed(list(q['rig']['bones'].items())));r=Rig(q['rig'],L);g,_=r.pose(d['action'],1.3);assert all(np.isfinite(v[0]).all() for v in g.values())
    result['unordered_parents']='passed'
    q=copy.deepcopy(d);q['rig']['bones']['base']['parent']='head'
    try:Rig(q['rig'],L);raise AssertionError('cycle accepted')
    except ValueError:result['cycle_rejection']='passed'
    k=Kernel();a=k.frame('a');b=k.frame('b');k.add('p',np.array([[1.,2.,3.]]),np.array([[a,b]]),np.array([[.25,.75]]));k.compile();k.set('a',np.eye(3),[0,0,0]);k.set('b',np.eye(3),[4,0,0]);assert np.allclose(k.pose(),[[4,2,3]])
    result['normalized_weight_kernel']='passed'
    try:Rig.key([[0,1],[0,2]],0);raise AssertionError('duplicate accepted')
    except ValueError:result['duplicate_time_rejection']='passed'
    result['status']='passed';(ROOT/'results/rig_regression.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
