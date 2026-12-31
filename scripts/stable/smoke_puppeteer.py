"""Deterministic acting-layer primitives; no renderer or external scene required."""
import math
import numpy as np
import motion_puppeteer as p
from motion_math import rot_axis

def main():
    I=np.eye(3); eye=np.array([1.,2.,3.])
    assert p.target_angles(eye,eye+[0,-1,0],I)==(0.,0.)
    assert np.allclose(p.target_angles(eye,eye+[1,0,0],I),[math.radians(55),0])
    assert np.allclose(p.target_angles(eye,eye+[0,-.01,1],I),[0,-math.radians(13)])
    R=rot_axis([0,0,1],.4)
    assert np.allclose(p.target_angles(eye,eye+R@[0,-2,0],R),[0,0])
    assert np.isclose(p.blend_angles((math.radians(179),0),(-math.radians(179),.2),.5)[0],math.pi)
    assert p.breath_cycle(0,3)==0 and p.breath_cycle(1.5,3)==1
    sc=p.chest_scale(1); assert np.array_equal(sc,[1.012,1.034,1.])
    verts=np.array([[0.,0.,0.],[1.,1.,1.],[1.,0.,0.]])
    faces=np.array([[0,1,2]]); normals=np.tile([1.,1.,0.],(3,1))/math.sqrt(2)
    colors=np.ones((3,3)); out=p.breathe_mesh_local((verts,faces,normals,colors),[0,0,0],sc)
    assert out[1] is faces and out[3] is colors
    assert np.array_equal(out[0][0],verts[0]) and np.allclose(out[0][1],sc)
    assert np.allclose(np.linalg.norm(out[2],axis=1),1)
    assert np.allclose(out[2][0], (normals[0]/sc)/np.linalg.norm(normals[0]/sc))
    assert np.array_equal(verts,[[0,0,0],[1,1,1],[1,0,0]])
    assert [p.posture_window(t,(1,2,3,4)) for t in [0,1,1.5,2,3,3.5,4,5]]==[0,0,.5,1,1,.5,0,0]
    for power in [.78,.85,.88,1,1.12,1.18,1.45]:
        u=np.linspace(0,1,1001); v=np.array([p.effort_progress(x,power) for x in u])
        assert v[0]==0 and v[-1]==1 and np.all(np.diff(v)>=0)
    print("PASS puppeteer: bounded focus, local chest/matching normals, fixed endpoints, monotone effort")
if __name__=='__main__': main()
