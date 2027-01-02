"""Technical fixture: two-triangle label with readable actual texture.
Author front -Y, X across, Z up, metres. Clamp UVs; pixel preview sees actual texture.
Run via PYTHONPATH=<skill>/scripts/stable python texture_label.py <output-directory>.
"""
import sys
from pathlib import Path
import parts,lettering,textured,preview_uv
from hard_surface_kit import add_box
out=Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
parts.reset();parts.grp('plate');add_box((0,0,.04),(.18,.014,.08),(180,145,80))
t=textured.Textured();im=lettering.label_image('A7',.16,.06,(32,35,32),(235,219,170),
                                             pixels_per_unit=3000,margin=.06)
key=t.image('marking',im,'clamp')
p,f,uv,n=lettering.quad(.16,.06,(0,-.007,.04),offset=.0005,side='front')
t.add('marking',p,f,uv,key,n=n);t.export(out/'label.glb',parts.GROUPS)
scene=preview_uv.Scene(out/'label.glb');scene.draw(0,0,480,360).save(out/'label.png')
assert len(f)==2
print('two label triangles; view label.png and actual exported texture')
