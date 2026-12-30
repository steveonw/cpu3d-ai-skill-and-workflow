"""Smoke test for a fresh unpacked bundle, without relying on installed skill.
Use CPU3D_SKILL=.../cpu3d_dependency and unset PYTHONPATH."""
from engine import *
from dog_candidate import Dog
from optimizations import RingNormals
import garment_drape,cover,skin_join
def main():
    f=M.enrich();ps=M.panels(f);e=Engine(f,ps)
    g=M.signals([M.action('Deep crouch',i) for i in range(120)])[60]
    q=np.zeros(e.cut[-1]);prep=e.prep(g,True)
    a=e.unified(g,prep,q);b=e.unified(g,prep,q,fast_limbs=True)
    delta,angle,flips=compare(a,b,e.ring_normals)
    assert delta.max()==0 and angle.max()<.1 and not flips
    dog=Dog();p=dog.prepare(4,adaptive=True);c=dog.pose(p,fast=True)
    assert all(np.isfinite(mesh[0]).all() for mesh in c.values())
    l=f['limbs']['arm1'];x=a['arm1'][0]
    rev=l.f[:,[0,2,1]];rn=RingNormals(l.nr,l.na,rev,m.loft,m.normals)
    np.testing.assert_allclose(rn(x),m.normals(x,rev),atol=2e-6)
    alt=l.f[::-1];rn=RingNormals(l.nr,l.na,alt,m.loft,m.normals)
    assert rn.sign==0;np.testing.assert_array_equal(rn(x),m.normals(x,alt))
    print('Smoke passed: human, dog, normal winding, unknown topology fallback.')
    for mod in (garment_drape,cover,skin_join):print(mod.__file__)
if __name__=='__main__':main()
