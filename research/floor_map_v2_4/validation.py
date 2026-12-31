"""Additional independent tests: exact accelerator parity, persist/reload, stale cache,
endpoint semantics, spot stress. Uses same 8 worker harness for route timings."""
from test_map import *
import hashlib
from scipy.ndimage import distance_transform_edt
def exact_tests():
 results={}
 rng=np.random.default_rng(1701)
 for name,s in SCENES.items():
  c,fc=build(s,'C');d,fd=build(s,'D')
  assert np.array_equal(fc.solid,fd.solid)
  pos=rng.uniform(s['bounds'][:2]-.05,s['bounds'][2:]+.05,(5000,2));rs=rng.choice([0,.05,.18,.255,.29,.33,.5],len(pos))
  mismatches=sum(c.blocked(p,float(r))!=d.blocked(p,float(r)) for p,r in zip(pos,rs))
  # Add exact cell-boundary points and obstacle/boundary checks.
  cells=np.argwhere(fd.solid);tests=1000
  if len(cells):
   ids=rng.integers(0,len(cells),tests);pos=fd.lo+cells[ids]*fd.cell
   rs=rng.choice([0,.05,.18,.29,.5],len(pos))
   mismatches+=sum(c.blocked(p,float(r))!=d.blocked(p,float(r)) for p,r in zip(pos,rs))
  results[name]=dict(clearance_queries=5000+(tests if len(cells) else 0),mismatches=int(mismatches),quick_clear=d.quick_clear,quick_hit=d.quick_hit,exact_fallback=d.exact_queries)
  assert mismatches==0,(name,mismatches)
 return results
def persist_tests():
 s=SCENES['Tavern'];meshes=[(p['p'],p['f']) for p in s['parts']]
 t=time.process_time();fm=Candidate(meshes,s['bounds']);build_t=time.process_time()-t
 out=OUT/'tavern-floor-map.npz';t=time.process_time();fm.save(out);save_t=time.process_time()-t
 t=time.process_time();loaded=Candidate.load(out,fm.signature);load_t=time.process_time()-t
 assert np.array_equal(fm.solid,loaded.solid);assert fm.signature==loaded.signature
 a,b=way[0],way[5]
 p1,info=fm.router.plan(a,b,radius=R,step=STEP,sample=SAMPLE,max_nodes=MAX_NODES)
 p2,info=loaded.router.plan(a,b,radius=R,step=STEP,sample=SAMPLE,max_nodes=MAX_NODES)
 assert np.array_equal(p1,p2)
 altered=meshes.copy();altered[0]=(altered[0][0]+[.20,0,0],altered[0][1])
 sig=mesh_digest(altered,s['bounds'],CELL,LOW,HIGH)
 try:Candidate.load(out,sig);raise AssertionError('stale map accepted')
 except ValueError:pass
 return dict(map_bytes=out.stat().st_size,build_cpu_s=build_t,save_cpu_s=save_t,load_cpu_s=load_t,path_bitwise_identical=True,stale_map_rejected=True,geometry_signature=fm.signature)
def api_tests():
 res={}
 for name in ['Closed wall','Solid and invalid endpoint','Diagonal corridor','Hollow solid frame']:
  s=SCENES[name];r,fm=build(s,'D');rows=[]
  for query in s['queries']:
   a,b=query['a'],query['b']
   for snap in [False,True]:
    if query['expect']=='exact' and snap:continue
    t=time.process_time()
    try:
     p=fm.route(a,b,radius=R,snap_goal=snap);cc=clearance(s,densify(p['path']));assert cc.min()>=R-.002,(name,query['name'],cc.min())
     rows.append(dict(query=query['name'],snap_allowed=snap,found=True,snapped=p['snapped'],short_by_m=p['short_by'],goal=p['goal'].tolist(),min_clearance_m=float(cc.min()),cpu_s=time.process_time()-t))
     if query['expect']=='blocked':assert snap and p['snapped'] and p['short_by']>0
    except ValueError as e:
     rows.append(dict(query=query['name'],snap_allowed=snap,found=False,reason=str(e),cpu_s=time.process_time()-t))
     if query['expect']=='exact':raise
  res[name]=rows
 return res
def tight_tests():
 s=SCENES['Tavern'];a,_=build(s,'A');p,_=build(s,'P');d,_=build(s,'D')
 # Deliberately select legal destinations whose actual clearance is at least
 # 34 cm but the coarse AABB declares blocked. These are separate adversarial probes.
 x=np.arange(s['bounds'][0]+.35,s['bounds'][2]-.35,.08);y=np.arange(s['bounds'][1]+.35,s['bounds'][3]-.35,.08)
 pts=np.stack(np.meshgrid(x,y),-1).reshape(-1,2);exact=clearance(s,pts);pts=pts[exact>=.34]
 pool=[v for v in pts if a.blocked(v,R)];chosen=[]
 for v in pool:
  if all(np.linalg.norm(v-u)>.60 for u in chosen):chosen.append(v)
  if len(chosen)>=8:break
 print('tight probes',len(chosen),flush=True)
 # Use a route known to be free, not choose by candidate success.
 probes=[q(f'precision {i+1}',way[0],v) for i,v in enumerate(chosen)]
 # Same scene geometry, worker builds cached maps per process.
 SCENES['Tavern precision stress']=dict(s,name='Tavern precision stress',queries=probes)
 with mp.get_context('fork').Pool(8) as pool:
  rows=list(pool.imap_unordered(worker,[(0,'Tavern precision stress',i) for i in range(len(probes))],chunksize=1))
 return rows
if __name__=='__main__':
 r=dict(parity=exact_tests());print('parity',r['parity'],flush=True)
 r['persistence']=persist_tests();print('persistence',r['persistence'],flush=True)
 r['route_api']=api_tests();print('API passed',flush=True)
 r['tight_probes']=tight_tests();print('tight passed',[(x['query']['name'],[(m,v['found'],v.get('valid')) for m,v in x['mode'].items()]) for x in r['tight_probes']],flush=True)
 (ROOT/'validation-results.json').write_text(json.dumps(r,indent=2))
