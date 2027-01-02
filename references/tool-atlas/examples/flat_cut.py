"""Technical fixture: a 0.2 x 0.1 m plate with a real round through-hole.
Author XZ profile, Y depth; GEOS required. Writes GLB, tests watertight edge counts.
Run via PYTHONPATH=<skill>/scripts/stable python flat_cut.py <output-directory>.
"""
import sys
from pathlib import Path
import numpy as np
import fastcut,parts
from hard_surface_kit import prism_geo
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
p,f=prism_geo(fastcut.rectangle(-.1,.1,0,.1),-.01,.01,plane='xz',
              cuts=[([fastcut.circle(0,.05,.027,32)],None)])
# Faces refer to actual indices; every edge has two incident triangles.
e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
assert (np.unique(e,axis=0,return_counts=True)[1]==2).all()
parts.reset();parts.grp('pierced_plate');parts.add(p,f,(190,140,75),flat=True)
parts.export(out/'plate.glb')
print('plate:',len(p),'vertices',len(f),'triangles; cut is through stock')
