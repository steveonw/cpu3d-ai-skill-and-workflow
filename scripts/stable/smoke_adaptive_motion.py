"""Small regression of optional adaptive helpers, with actual ring mesh equality."""
import math
import numpy as np
from motion_adaptive import ComponentCache, dependency_key, check_reach, prepare_route, sample_route
from scene_assembly import FootprintRouter
from motion_rings import ControlledLimb


def main():
    cache = ComponentCache("rig-a")
    limb = ControlledLimb(.305,.275,[[0,.04,.04],[.5,.045,.04],[1,.025,.023]],"506e90",nr=32,na=24)
    counts={}; pose_calls=0
    for root,target,pole in [
        ([0,0,0],[.42,.1,0],[0,0,1]),
        ([0,0,0],[.42,.1,0],[0,0,1]),
        ([.01,0,0],[.42,.1,0],[0,0,1]),
        ([.01,0,0],[.42,.1,0],[0,1,0]),
        ([.01,0,0],[.4,.1,0],[0,1,0]),
        ([.01,0,0],[.4,.1,0],[0,1,0]),
    ]:
        args=(root,target,pole)
        got=cache.evaluate("arm",dependency_key(*args),lambda:limb.pose(*args),counts)
        exact=limb.pose(*args)
        for a,b in zip(got[0],exact[0]):
            np.testing.assert_array_equal(a,b)
        pose_calls+=1
    assert counts["arm"]==4 and pose_calls==6
    assert dependency_key(np.arange(9.).reshape(3,3)) != dependency_key(np.arange(9.))
    assert dependency_key([1,2],[3]) != dependency_key([1],[2,3])
    cache.reset("rig-b")
    got=cache.evaluate("arm",dependency_key(*args),lambda:limb.pose(*args),counts)
    assert counts["arm"]==5
    assert ComponentCache("other").evaluate("arm",dependency_key(*args),lambda:limb.pose(*args)) is not got
    for a,b,c in [([0,0,0],[.45,0,0],True),([0,0,0],[1,0,0],False),([0,0,0],[.01,0,0],False)]:
        assert check_reach(a,b,.305,.275,math.radians(145))["reachable"]==c
    router=FootprintRouter([-2,-2,2,2],.3)
    router.add_box("cabinet",[-.3,-.4,.3,.4])
    raw,path,lens,yaw,info=prepare_route(router,[0,1.5],[0,-1.2],[0,-1.5],radius=.28,clearance=.24)
    assert info["reason"]=="detour" and lens[-1]>3.
    np.testing.assert_allclose(sample_route(path,lens,yaw,0)[0],[0,1.5])
    np.testing.assert_allclose(sample_route(path,lens,yaw,1)[0],[0,-1.5])
    router.add_box("wall",[-2,-.1,2,.1])
    try:prepare_route(router,[0,1.5],[0,-1.5],radius=.28);raise AssertionError("blocked route accepted")
    except ValueError:pass
    print("adaptive motion smoke: exact ring meshes, 4/6 evaluations, invalidation, reach and detour/rejection PASS")


if __name__=="__main__":
    main()
