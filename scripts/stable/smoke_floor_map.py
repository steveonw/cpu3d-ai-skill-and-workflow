"""Optional deterministic floor map regression; no new mandatory acceptance gate."""
import math,tempfile
from pathlib import Path
import numpy as np
from floor_map import FloorMap,mesh_digest
from motion_math import box_arrays
def box(xy,size,z=1.2,angle=0.):
    p,f=box_arrays([0,0,z],size);c,s=math.cos(angle),math.sin(angle)
    p[:,:2]=p[:,:2]@np.array([[c,s],[-s,c]])+xy;return p,f
def refuse(f):
    try:f()
    except ValueError:return
    raise AssertionError('expected explicit refusal')
def main():
    bounds=[-3.5,-3.5,3.5,3.5];n=np.array([-1.,1.])/np.sqrt(2);d=np.array([1.,1.])/np.sqrt(2)
    meshes=[box(i*.52*n,[4.5,.18,2.4],angle=math.pi/4) for i in [-1,1]]
    fm=FloorMap(meshes,bounds);slow=FloorMap(meshes,bounds,fast=False)
    a,b=-3.5*d,3.5*d
    p=fm.route(a,b,radius=.29);assert abs(p['length']-7)<1e-7 and not p['snapped']
    q=slow.route(a,b,radius=.29);assert np.array_equal(p['path'],q['path'])
    rng=np.random.default_rng(41);xy=rng.uniform(-3.6,3.6,(6000,2));rs=rng.choice([0.,.05,.255,.29,.33,.50],len(xy))
    assert all(fm.router.blocked(x,float(r))==slow.router.blocked(x,float(r)) for x,r in zip(xy,rs))
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'map.npz';fm.save(path)
        sig=mesh_digest(meshes,bounds,.05,.1,1.75)
        loaded=FloorMap.load(path,sig);assert np.array_equal(loaded.solid,fm.solid)
        assert np.array_equal(loaded.route(a,b,radius=.29)['path'],p['path'])
        shifted=[(meshes[0][0]+[.2,0,0],meshes[0][1]),meshes[1]]
        refuse(lambda:FloorMap.load(path,mesh_digest(shifted,bounds,.05,.1,1.75)))
    refuse(lambda:fm.router.add_box('untracked',[-.1,-.1,.1,.1]))
    refuse(lambda:fm.router.add_circle('untracked',[0.,0.],.1))
    assert not fm.solid.flags.writeable
    # Closed tall block: surface-only raster used to allow this impossible route.
    solid=FloorMap([box([0,0],[1.6,1.8,2.4])],[-3,-3,3,3])
    assert solid.router.blocked([0.,0.],.29)
    refuse(lambda:solid.route([-.32,0],[.32,0],radius=.29))
    refuse(lambda:solid.route([-2,0],[0,0],radius=.29))
    out=solid.route([-2,0],[0,0],radius=.29,snap_goal=True);assert out['snapped'] and out['short_by']>0
    # Genuine courtyard: four closed components leave free center.
    walls=[box([0,1.15],[3.,.5,2.4]),box([0,-1.15],[3.,.5,2.4]),box([-1.25,0],[.5,1.8,2.4]),box([1.25,0],[.5,1.8,2.4])]
    # Join them as disconnected indexed components to exercise component detection.
    p=np.concatenate([x[0] for x in walls]);f=np.concatenate([x[1]+8*i for i,x in enumerate(walls)])
    court=FloorMap([(p,f)],[-3,-3,3,3]);assert abs(court.route([-.5,0],[.5,0],radius=.29)['length']-1)<1e-8
    refuse(lambda:court.route([-2.4,0],[0,0],radius=.29))
    wall=FloorMap([box([0,0],[.18,6.,2.4])],[-3,-3,3,3]);refuse(lambda:wall.route([-1.8,0],[1.8,0],radius=.29))
    stop=wall.route([-1.8,0],[1.8,0],radius=.29,snap_goal=True);assert stop['goal'][0]<0 and stop['short_by']>0
    empty=FloorMap([],[-1,-1,1,1]);assert empty.route([-.5,0],[.5,0],radius=.29)['length']==1
    print('PASS floor maps: diagonal, 6000 exact parity queries, reload/stale/mutation, solid/courtyard, blocked/snap, empty')
if __name__=='__main__':main()
