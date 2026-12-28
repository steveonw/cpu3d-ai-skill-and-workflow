"""Technical test for skin_join.py; not an artistic build and not a required check. Needs VTK."""
import argparse,json
from pathlib import Path
import numpy as np
import parts,skin_join as S

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',required=True,type=Path);out=ap.parse_args().out;out.mkdir(parents=True,exist_ok=True)
    def refuse(f):
        try:f()
        except ValueError:return
        raise AssertionError('Should have been refused')
    vol=lambda p,f:(p[f[:,0]]*np.cross(p[f[:,1]],p[f[:,2]])).sum()/6
    def ball(c,r):parts.reset();parts.grp('x');parts.ellipsoid(c,(r,r,r),(200,170,150),N=48,M=32);return parts.GROUPS['x'][0][:2]
    # one ball comes back as the same ball; two overlapping balls become one skin; two apart stay two
    a,b,c=ball((0,0,0),.1),ball((.13,0,0),.07),ball((.4,0,0),.05);p,f=S.join([a],0,.004);assert S.closed(f) and abs(vol(p,f)/vol(*S._solid(*a,'a'))-1)<.02 and abs(np.linalg.norm(p,axis=1)-.1).max()<.0015
    p,f=S.join([a,b],0,.004);q,g=S.join([a,b],.03,.004);assert S.closed(f) and S.closed(g) and S.bodies(p,f)==S.bodies(q,g)==1 and vol(q,g)>vol(p,f)*1.003;p,f=S.join([a,c],.01,.004);assert S.bodies(p,f)==2 and S.closed(f)
    # a wide blend after a narrow one: the first part's own blend must not change or roughen the join
    def bend(p,f):
        n=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]);n/=np.linalg.norm(n,axis=1)[:,None];e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1);t=np.tile(np.arange(len(f)),3)[np.lexsort(e.T)].reshape(-1,2);return np.percentile(np.degrees(np.arccos(np.clip((n[t[:,0]]*n[t[:,1]]).sum(1),-1,1))),99.9)
    p,f=S.join([a,b],[.004,.05],.004,10**7);q,g=S.join([a,b],[.05,.05],.004,10**7);assert abs(vol(p,f)/vol(q,g)-1)<.002 and bend(p,f)<bend(q,g)*1.25,'wide blend after a narrow one is cut off'
    # a paw: toes stay apart from each other with a small blend, and only the joined group changes
    parts.reset();parts.grp('Collar');parts.tube([(-.1,0,.3),(.1,0,.3)],[.01,.01],(200,40,40));before=parts.GROUPS['Collar'][0][0].copy();parts.grp('Paw');parts.ellipsoid((0,0,.06),(.08,.09,.05),(190,150,110),'pad')
    for i in range(4):parts.ellipsoid((-.057+.038*i,-.085,.035),(.0165,.045,.022),(190,150,110),'toe')
    original=list(parts.GROUPS['Paw']);r=S.join_group('Paw',(190,150,110),{'toe':.001,'*':.012},.003,20000,source_path=out/'paw-source.npz');assert r['pieces']==5 and r['bodies']==1 and len(parts.GROUPS['Paw'])==1 and np.array_equal(before,parts.GROUPS['Collar'][0][0]);v=np.asarray(parts.GROUPS['Paw'][0][0]);front=v[v[:,1]<-.115];assert all((abs(front[:,0]-x)>.0005).all() for x in(-.038,0,.038)),'toes merged'
    with np.load(out/'paw-source.npz',allow_pickle=False) as backup:
        for i,part in enumerate(original):
            for label,arr in zip(('positions','faces','normals','colors'),part):assert np.array_equal(backup[f'{label}_{i}'],arr)
    pp,ff=ball_like()
    refuse(lambda:S.join([(pp,np.vstack([ff,ff]))],0,.004));refuse(lambda:S.join([(pp,ff)],0,-.004));refuse(lambda:S.join([(pp,ff)],0,float('nan')));refuse(lambda:S.join([],0,.004))
    assert not S.closed(np.empty((0,3),int))
    # An error cannot clear original parts, and a backup must never be overwritten.
    old=parts.GROUPS['Paw'][0]
    try:S.join_group('Paw',(190,150,110),source_path=out/'paw-source.npz')
    except FileExistsError:pass
    else:raise AssertionError('Source backup overwrite allowed')
    assert parts.GROUPS['Paw'][0] is old
    parts.grp('Collar');parts.add(*ball_like(),(9,9,9),'later');m=parts.export(out/'paw.glb');assert m['parts']==3
    refuse(lambda:S.join([(np.array([(0,0,0),(1,0,0),(0,1,0)],float),np.array([(0,1,2)]))]));refuse(lambda:S.join([a],-.1));refuse(lambda:S.join([a],0,.0002))
    (out/'report.json').write_text(json.dumps(dict(passed=True,**r),indent=2)+'\n');print('Skin join smoke passed')

def ball_like():
    p=np.array([(0,0,.5),(.02,0,.5),(0,.02,.5),(0,0,.52)]);return p,np.array([(0,2,1),(0,1,3),(1,2,3),(2,0,3)])
if __name__=='__main__':main()
