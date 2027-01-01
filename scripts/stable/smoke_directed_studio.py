"""Repeatable trusted-bundle integrity, regional samples, graph and step endpoints."""
import json
import numpy as np
import motion_recipes as R
import motion_primitives as P
from contact_steps import Steps

def main():
    lib=R.load()
    names=R.names(lib)
    assert len(names)==39 and len(lib)==34 and "talk.offer" not in names
    assert set(R.KNEE_FORWARD)==set(json.loads((R.DATA/"selection.json").read_text())["overrides"])
    for name in names:
        for t in (0.,.17,.8,1.3,3.7):
            v=R.guidance(lib,name,t)
            assert set(v)==set(R.WIDTH)
            for part,w in R.WIDTH.items():
                assert v[part].shape==(w,) and np.isfinite(v[part]).all()
    for mode in ("B","C"):
        tracks=P.load(mode)
        assert len(tracks)==10
        for k,v in tracks.items():
            assert len(v)==129 and np.isfinite(v).all()
            for t in (0.,.3,1.):
                assert np.isfinite(P.sample(tracks,k,t)).all()
    flags={g:True for *_,g in P.GRAPH}
    assert P.graph_path("stand","touch",flags)==["reach.begin","reach.contact"]
    assert P.graph_path("seated","touch",flags)==["sit.rise","reach.begin","reach.contact"]
    assert P.graph_path("stand","touch",{**flags,"free_hand":False}) is None
    assert P.graph_path("stand","seated",{**flags,"seat_available":False}) is None
    class Straight:
        def at(self,s):return np.array([0.,-s]),0.
    for phases,swing in [([0,.5],.46),([0,.25,.5,.75],.23),([0,.5,.5,0],.46)]:
        offsets=np.array([[(-1)**i*.12,0,.05] for i in range(len(phases))])
        step=Steps(Straight(),0.,2.1,offsets,.54,phases,swing,.075)
        for i in range(len(phases)):
            prev=step.state(0,i)
            for d in np.linspace(0,2.1,301)[1:]:
                pos,yaw,plant=cur=step.state(d,i)
                assert np.isfinite(pos).all() and pos[2]>=.05-1e-12
                if plant and prev[2]:
                    # Adjacent planted samples must not slide on this dense test.
                    assert np.array_equal(pos,prev[0])
                prev=cur
            assert prev[2] and np.allclose(prev[0],offsets[i]+[0,-2.1,0])
    print("PASS: 39 choices, 10 B/C tracks, guarded graph, finite two/four-leg anchors")
if __name__=="__main__":main()
