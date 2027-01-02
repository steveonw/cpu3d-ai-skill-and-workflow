"""Technical fixture: smoothly sampled rounded rectangular enclosure.
An XZ rounded rectangle is lofted along Y with independent end-fillet radius.
Metres / author Z-up; flat face support rings. Not hollow and not a print-ready shell.
Use PYTHONPATH=<skill>/scripts/stable python smooth_enclosure.py <output-directory>.
"""
import sys
from pathlib import Path
import numpy as np
import parts
from hard_surface_kit import rounded_rect
from multi_camera import Camera
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
width,height,depth=.18,.12,.06
corner,fillet=.020,.009
assert 0<fillet<min(corner,depth/2) and corner<min(width,height)/2
rows=[]
def contour(y,inset):
    # rounded_rect's second coordinate is Z for this chosen XZ section.
    q=np.array(rounded_rect(0,height/2,width-2*inset,height-2*inset,corner-inset,8))
    return np.c_[q[:,0],np.full(len(q),y),q[:,1]]
for side in (-1,1):
    angles=np.linspace(0,np.pi/2,7) if side==-1 else np.linspace(np.pi/2,0,7)
    for a in angles:
        y=side*(depth/2-fillet*(1-np.cos(a)))
        rows.append(contour(y,fillet*(1-np.sin(a))))
# Coplanar inset loops produce clean broad cap normals. Do not duplicate a ring.
rows=[contour(-depth/2,fillet+.002),*rows,contour(depth/2,fillet+.002)]
p,f=parts.lathe_rows(np.asarray(rows),len(rows[0]))
parts.reset();parts.grp('smooth_rounded_enclosure');parts.add(p,f,(115,172,150))
parts.export(out/'enclosure.glb')
c=Camera(out/'enclosure.glb');s=c.stats()
assert s['finite'] and s['indices_valid'] and s['zero_area_triangles']==0
# GLB X width/Y height/Z depth after one standard export.
assert np.allclose(c.p.max(0)-c.p.min(0),[width,height,depth],atol=2e-6)
c.draw(35,18,c.fit_scale((560,440)),size=(560,440)).save(out/'enclosure.png')
print('sampled smooth bevel:',s['triangles'],'triangles; verified bounds')
