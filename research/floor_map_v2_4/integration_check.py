"""Verify packaged optional floor_map.py matches approved candidate on all route fixtures."""
import sys,os,json,time,multiprocessing as mp
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
# Use separately archived research fixtures, not production internals.
LAB=Path(os.environ.get('CPU3D_FLOOR_LAB',ROOT if (ROOT/'test_map.py').exists() else ROOT.parent/'floor_map_lab'))
sys.path.insert(0,str(LAB))
import test_map as t
from floor_map import FloorMap as Production
from floor_map_candidate import FloorMap as Experimental
CA={}
def run(job):
    name,q=job;s=t.SCENES[name];meshes=s.get('map_meshes',[(p['p'],p['f']) for p in s['parts']])
    if name not in CA:
        a=Experimental(meshes,s['bounds'],cell=t.CELL,low=t.LOW,high=t.HIGH)
        b=Production(meshes,s['bounds'],cell=t.CELL,low=t.LOW,high=t.HIGH)
        assert np.array_equal(a.solid,b.solid) and a.signature==b.signature
        CA[name]=(a,b)
    a,b=CA[name]
    x=t.measure(s,q,a.router);y=t.measure(s,q,b.router)
    assert x['found']==y['found'] and x.get('path')==y.get('path') and x.get('valid')==y.get('valid'),(name,q)
    return dict(scene=name,query=q['name'],found=y['found'],valid=y.get('valid'),pid=os.getpid())
if __name__=='__main__':
    v=json.loads((LAB/'validation-results.json').read_text())
    t.SCENES['Tavern precision stress']=dict(t.SCENES['Tavern'],queries=[q['query'] for q in v['tight_probes']])
    jobs=[(name,q) for name,s in t.SCENES.items() for q in s['queries']]
    with mp.get_context('fork').Pool(8) as pool:res=pool.map(run,jobs,chunksize=1)
    print(f'PASS production candidate equivalence: {len(res)} routes; {sum(r["valid"] is True for r in res)} legal paths; {sum(not r["found"] for r in res)} rejects; {len({r["pid"] for r in res})} workers')
    (ROOT/'integration-results.json').write_text(json.dumps(res,indent=2))
