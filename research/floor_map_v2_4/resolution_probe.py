"""Known-width doorway sensitivity vs 5 cm and 2.5 cm map resolutions."""
from test_map import *
def main():
 rows=[];bounds=[-2,-1.5,2,1.5]
 for width in [.56,.58,.60,.62,.66,.70,.76,.88]:
  for shift in [0,.023]:
   a,b=shift-width/2,shift+width/2
   parts=[part('low wall','low',[0,(-1.5+a)/2],[.18,a+1.5,2.4],1.2),part('upper wall','high',[0,(1.5+b)/2],[.18,1.5-b,2.4],1.2)]
   meshes=[(p['p'],p['f']) for p in parts]
   start=[-1.45,shift];end=[1.45,shift];valid=width/2>=R-1e-10
   for cell in [.05,.025]:
    t=time.process_time();fm=Candidate(meshes,bounds,cell=cell);dt=time.process_time()-t
    got=fm.router.line_clear(start,end,R,sample=.012)
    rows.append(dict(width_m=width,center_shift_m=shift,cell_m=cell,geometric_fit=valid,map_fit=bool(got),build_cpu_s=dt))
    assert not got or valid
 (ROOT/'resolution-results.json').write_text(json.dumps(rows,indent=2));print([(w,[(c,sum(r['map_fit'] for r in rows if r['cell_m']==c and r['width_m']==w)) for c in [.05,.025]]) for w in [.56,.58,.60,.62,.66,.70,.76,.88]])
if __name__=='__main__':main()
