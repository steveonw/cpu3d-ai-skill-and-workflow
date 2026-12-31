"""Deterministic independent spatial/contact regression, no renderer needed."""
import numpy as np
from scene_assembly import BoxIndex,FootprintRouter,attached_translation,support_translation

def main():
    rng=np.random.default_rng(19); idx=BoxIndex(.65)
    # include negative coordinates and huge broad phase proxy
    idx.add('large',[-200,-200,-1,200,200,-.5])
    for i in range(220):
        p=rng.uniform(-8,8,3); s=rng.uniform(.01,1.1,3); b=np.r_[p,p+s]
        got,n=idx.conflicts(b); exp,m=idx.conflicts(b,'all')
        assert got==exp, (got,exp)
        idx.add(str(i),b)
    # deterministic placements and truthful unresolved results
    res=[]
    for method in ['all','hash']:
        a=BoxIndex();a.add('table',[-1,-1,0,1,1,1])
        t,d=a.place_near('chair',[-.2,-.2,0,.2,.2,.8],[0,0,0],[-3,-3,0,3,3,2],step=.2,maxring=10,method=method)
        assert t is not None; assert a.place_near('blocked',[-2,-2,0,2,2,1],[0,0,0],[-1,-1,0,1,1,2],maxring=1)[0] is None
        res.append(t)
    np.testing.assert_array_equal(*res)
    r=FootprintRouter([-4,-3,4,3]);r.add_circle('round table',[0,0],.9); r.add_box('chair',[.5,-1.3,1.3,-.45])
    p,a=r.plan([-3,0],[3,0],method='all');q,b=r.plan([-3,0],[3,0],method='hash')
    np.testing.assert_array_equal(p,q); assert len(q)>2
    assert all(r.line_clear(x,y,.3,sample=.01) for x,y in zip(q[:-1],q[1:]))
    assert r.plan([-3,0],[0,0])[0] is None
    I=np.eye(3);R=np.array([[0,-1,0],[1,0,0],[0,0,1]])
    t=attached_translation(R,[2,3,0],[.1,.2,.3],I,[.2,0,0])
    np.testing.assert_allclose(t+np.array([.2,0,0]),R@np.array([.1,.2,.3])+[2,3,0])
    t=support_translation([[0,0,-.4],[1,1,.2]],I,[2,3],.8);np.testing.assert_allclose(t,[2,3,1.2])
    print('Scene assembly: hash/exhaustive, placement, route, failed endpoint, anchor and support checks passed.',a,b)
if __name__=='__main__':main()
