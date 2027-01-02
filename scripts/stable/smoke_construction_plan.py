"""Regression: exact region keys, placement-only repair, conservative fallback, real GLB parity."""
import copy, tempfile
from pathlib import Path
import numpy as np
import parts, hard_surface_kit as H
from construction_plan import ConstructionPlan
from motion_adaptive import ComponentCache

I=np.eye(3).tolist()
def records(width=1.,trim=0.1,pose=0.,extra=False,scope='fit'):
    p={'width':width,'trim':trim}
    if extra:p['new_field']=True
    return [
        dict(id='carrier',kind='carrier',parameters=p,rotation=I,origin=[pose,0,0],anchors={'mount':[0,0,0],'rim':[0,0,1]},interfaces={'fit':dict(version='1',known_inputs=['width','trim'],value={'width':width})}),
        dict(id='cover',kind='cover',parameters={},rotation=I,parent='carrier',parent_anchor='rim',own_anchor='mount',anchors={'mount':[0,0,0],'tip':[0,0,.1]},build_dependencies=['carrier'],dependency_scopes={'carrier':scope}),
        dict(id='trim',kind='trim',parameters={},rotation=I,parent='cover',parent_anchor='tip',own_anchor='mount',anchors={'mount':[0,0,0]},build_dependencies=['cover']),
    ]
def plan(**kw):return ConstructionPlan(records(**kw),{'master':'fixture','questions':['rim fit']})
def export(p,mode,path,cache=None):
    parts.reset();sig=p.signatures(mode);calls={};frames=p.solve()
    for k in p.order:
        r=p.by_id[k];parts.grp(k)
        def make():
            if k=='carrier':
                x=r['parameters']['width'];h=r['parameters']['trim'];return [H.box_geo((0,0,.5),(x,.4,1)),H.box_geo((0,0,.6),(x*.5,.42,h))]
            if k=='cover':
                x=p.by_id['carrier']['interfaces']['fit']['value']['width'];return [H.box_geo((0,0,.05),(x+.1,.5,.1))]
            return [H.box_geo((0,0,.05),(.18,.18,.1))]
        g=cache.evaluate(k,sig.key(k),make,calls) if cache else make()
        R,t=frames[k]
        for v,f in g:parts.add(v@R.T+t,f,[90,130,160],flat=True)
    parts.export(path);return calls
def rejects(rr):
    try:ConstructionPlan(rr)
    except (ValueError,TypeError,KeyError):return
    raise AssertionError('accepted invalid plan')
def main():
    a=plan();b=plan(trim=.2);c=plan(width=1.2);d=plan(pose=.2)
    assert b.changes(a)['regenerate']==['carrier']
    assert b.changes(a,'whole')['regenerate']==['carrier','cover','trim']
    assert c.changes(a)['regenerate']==['carrier','cover','trim']
    assert d.changes(a)['regenerate']==[] and d.changes(a)['repose']==['carrier','cover','trim']
    assert plan(width=1+1e-12).changes(a)['regenerate']==['carrier','cover','trim']
    assert plan(extra=True).changes(a)['regenerate']==['carrier','cover','trim']
    assert plan(scope='missing').changes(a)['regenerate']==['cover','trim']
    q=records();q[0]['interfaces']['fit']['value']={'bad':float('nan')};p=ConstructionPlan(q);assert p.changes(a)['regenerate']==['cover','trim']
    q=records();q[1]['interfaces']={'downstream':dict(version='1',known_inputs=[],value=1)};q[2]['dependency_scopes']={'cover':'downstream'}
    p=ConstructionPlan(q);s=p.signatures();s.key('trim');assert any('upstream' in e[-1] for e in s.events)
    assert ConstructionPlan(records(),recipe_revision='2').changes(a)['regenerate']==a.order
    assert ConstructionPlan(records(pose=.2)).audit(d.solve())[0]['status']=='PASS'
    bad=d.solve();R,t=bad['cover'];bad['cover']=(R,t+[0,0,.01]);assert d.audit(bad)[0]['status']=='FAIL'
    rejects(records()+[records()[0]])
    rr=records();rr[0]['parent']='trim';rr[0].update(parent_anchor='mount',own_anchor='mount');rejects(rr)
    rr=records();rr[0]['build_dependencies']=['trim'];rejects(rr)
    rr=records();rr[1]['parent_anchor']='missing';rejects(rr)
    rr=records();rr[1]['dependency_scopes']={'trim':'bad'};rejects(rr)
    rr=records();rr[0]['rotation']=[[1,0,0],[0,-1,0],[0,0,1]];rejects(rr)
    rr=records();p=ConstructionPlan(rr);rr[0]['parameters']['width']=99;assert p.by_id['carrier']['parameters']['width']==1.
    assert a.sidecar()['storyboard']['master']=='fixture'
    with tempfile.TemporaryDirectory() as td:
        td=Path(td);cc=ComponentCache();export(a,'scoped',td/'base.glb',cc)
        calls=export(b,'scoped',td/'selective.glb',cc);export(b,'whole',td/'full.glb')
        assert list(calls)==['carrier'];assert (td/'selective.glb').read_bytes()==(td/'full.glb').read_bytes()
        calls=export(c,'scoped',td/'wide.glb',cc);export(c,'whole',td/'wide-full.glb')
        assert len(calls)==3;assert (td/'wide.glb').read_bytes()==(td/'wide-full.glb').read_bytes()
    print('construction plan: metadata / anchor / invalid graphs / exact keys / fallback / revision / pose / real GLB parity OK')
if __name__=='__main__':main()
