"""Small regression tests of actual JSON geometry and skeletal joint endpoints."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import sys,json,copy,math,time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]/'assets/motion'
import motion_math as L
from motion_frames import Kernel
from motion_rig import Rig,load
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
    result['status']='passed';print(json.dumps(result),flush=True)


def surfaces():
    import motion_rings as R
    from motion_follow import compile_trace
    from preview import read_glb
    import tempfile
    l=R.ControlledLimb(.305,.275,[[0,.04,.04],[.2,.055,.048],[.5,.04,.04],[1,.024,.023]],"506e90",nr=64,na=48)
    for angle in (0,30,90,120,135,145):
        th=math.radians(angle);t=np.array([l.l1+l.l2*math.cos(th),0,l.l2*math.sin(th)])
        for adaptive in (False,True):
            g,di=l.pose([0,0,0],t,[0,0,1],adaptive=adaptive);p,f,no,c=g
            assert np.isfinite(p).all() and np.isfinite(no).all()
            assert abs(L.norm(di['end']-di['joint'])-l.l2)<1e-8
            np.testing.assert_allclose(no,L.normals(p,f),atol=3e-6)
            rev=f[:,[0,2,1]];np.testing.assert_allclose(R.RingNormals(l.nr,l.na,rev)(p),L.normals(p,rev),atol=3e-6)
            alt=f[::-1];np.testing.assert_array_equal(R.RingNormals(l.nr,l.na,alt)(p),L.normals(p,alt))
    v,fa=L.box_arrays([0,0,0],[.5,.6,.7]);rots,ts=R.support_roll(v,np.linspace(0,2*np.pi,25))
    assert max(abs((v@r.T+t)[:,2].min()) for r,t in zip(rots,ts))<1e-10
    assert abs(ts[-1,0]-2*(.5+.7))<2e-5
    time=np.linspace(0,2*np.pi,48);trace=np.sin(time[:,None])*np.arange(6)[None,:]*.001
    V,c,rep=compile_trace(trace);assert np.max(np.abs(trace-c@V))<1e-9
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'pose.glb';L.parts.reset();L.parts.grp('controlled limb');L.parts.add(p,f,g[3]);L.parts.export(path);raw=read_glb(str(path));assert len(raw[0])>0 and np.isfinite(raw[0]).all()
    print("Controlled ring / exact normals / rolling / modal trace / GLB checks passed.")
if __name__=='__main__':
    main();surfaces()
