"""Technical fixture: reuse one local box, move the second without rebuilding.
Author metres, Z-up; proper 3x3 rotations. Static RGB output, not textured.
Run via PYTHONPATH=<skill>/scripts/stable python local_reuse.py <output-directory>.
"""
import sys
from pathlib import Path
import numpy as np
import parts,hard_surface_kit as H
from construction_plan import ConstructionPlan
from construction_reuse import Mesh,ReuseBank,export_shared
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
I=np.eye(3)
def plan(x):
    return ConstructionPlan([dict(id=k,kind='block',parameters={'w':.1},
        origin=[loc,0,.05],rotation=I.tolist(),anchors={}) for k,loc in [('a',0),('b',x)]],
        recipe_revision='example-1')
def build():
    p,f=H.box_geo((0,0,0),(.1,.1,.1))
    parts.reset();parts.grp('template');parts.add(p,f,(255,255,255),flat=True)
    p,f,n,_=parts.GROUPS['template'][0];return Mesh(p,f,n)
bank=ReuseBank();counts={}
def instances(g):
    return [bank.instance(g,k,build,color=(90,170,125),counts=counts) for k in g.order]
a=instances(plan(.15));b=instances(plan(.25))
assert counts['templates']==1 and all(x.mesh is a[0].mesh for x in a+b)
assert np.array_equal(a[0].translation,b[0].translation)
assert not np.array_equal(a[1].translation,b[1].translation)
export_shared(out/'blocks.glb',b)
print('one template, two independent placements; moved b without rebuilding')
