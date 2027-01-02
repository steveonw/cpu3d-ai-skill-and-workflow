"""Static construction reuse regression; same export, independent edits, fallback, immutable data."""
import tempfile
from pathlib import Path
import numpy as np
import parts,hard_surface_kit as H
from construction_plan import ConstructionPlan
from construction_reuse import Mesh,Instance,ReuseBank,export_shared
from multi_camera import Camera
I=np.eye(3)
def plan(width=1.,length=1.,pose=0.,revision='fixture-v1',extra=False):
    p=dict(width=width,length=length)
    if extra:p['unknown']=True
    return ConstructionPlan([
      dict(id='shaft',kind='shaft',parameters=p,rotation=I.tolist(),origin=[pose,0,0],anchors={'end':[0,0,length]},interfaces={'fit':dict(version='1',known_inputs=['width','length'],value=width)}),
      dict(id='collar',kind='collar',parameters={},rotation=I.tolist(),anchors={'seat':[0,0,0]},parent='shaft',parent_anchor='end',own_anchor='seat',build_dependencies=['shaft'],dependency_scopes={'shaft':'fit'})
    ],recipe_revision=revision)
def build(p,k):
    w=p.by_id['shaft']['parameters']['width'];l=p.by_id['shaft']['parameters']['length'];parts.reset();parts.grp('mesh')
    if k=='shaft':v,f=H.box_geo((0,0,l/2),(w,w,l))
    else:v,f=H.box_geo((0,0,.06),(w+.12,w+.12,.12))
    parts.add(v,f,(255,255,255),flat=True);v,f,n,c=parts.GROUPS['mesh'][0]
    m=Mesh(v,f,n);v[:]=99 # original constructor buffer may be mutated
    assert np.max(m.p)<10
    parts.reset();return m
def build_all(bank,p,counts,colors=None):
    q=p.signatures();fr=p.solve()
    return [bank.instance(p,k,lambda k=k:build(p,k),signatures=q,frames=fr,color=(colors or {}).get(k,(120,170,95)),counts=counts) for k in p.order]
def rejects(fn):
    try:fn()
    except (ValueError,TypeError):return
    raise AssertionError('unexpectedly accepted invalid input')
def main():
    b=ReuseBank();a=plan();counts={};base=build_all(b,a,counts);other=build_all(b,plan(pose=2),counts)
    assert counts['templates']==2 and all(x.mesh is y.mesh for x,y in zip(base,other))
    assert base[0].mesh.p.flags.writeable is False;rejects(lambda:base[0].mesh.p.setflags(write=True))
    for x in base:b.bake('A',x,counts)
    first=b.bake('A',base[0],counts);second=b.bake('B',other[0],counts)
    assert first is b.bake('A',base[0],counts) and first is not second
    revised=build_all(b,plan(length=1.5),counts)
    assert counts['templates']==3 and revised[1].mesh is base[1].mesh and revised[1].translation[2]==1.5
    wide=build_all(b,plan(width=1.2),counts);assert counts['templates']==5 and wide[1].mesh is not base[1].mesh
    old=counts['templates'];build_all(b,plan(extra=True),counts);assert counts['templates']==old+2
    old=counts['templates'];build_all(b,plan(revision='fixture-v2'),counts);assert counts['templates']==old+2
    recolored=build_all(b,a,counts,{'shaft':(200,50,20)});assert recolored[0].mesh is base[0].mesh
    assert not np.array_equal(b.bake('A',recolored[0])[3],first[3])
    b.prune('A',['collar']);assert ('A','shaft') not in b.world.entries and ('B','shaft') in b.world.entries
    rejects(lambda:b.instance(a,'shaft',lambda:build(a,'shaft'),signatures=plan().signatures()))
    m=base[0].mesh
    rejects(lambda:Mesh(m.p,np.array([[0,1,99999]],dtype=int),m.n))
    rejects(lambda:Mesh(m.p,m.f,m.n*0))
    rejects(lambda:Instance('x',m,I,[0,0,0],scale=(1,0,1)))
    rejects(lambda:Instance('x',m,np.diag([1,1,-1]),[0,0,0]))
    iv=[Instance('a',m,I,[0,0,0],scale=(1,2,.5),color=(214,77,32)),Instance('b',m,H.rotation('y',.7),[2,0,.22],color=(36,142,201))]
    baked=Mesh(m.p,m.f,m.n,np.tile([50,100,200],(len(m.p),1)));iv.append(Instance('baked RGB',baked,I,[0,2,0]))
    rejects(lambda:Instance('bad',baked,I,[0,0,0],color=(99,99,99)))
    with tempfile.TemporaryDirectory() as td:
        td=Path(td);p=td/'shared.glb';q=td/'duplicate.glb';r=td/'legacy.glb'
        s=export_shared(p,iv);d=export_shared(q,iv,share=False);assert s['geometry_sets']==2 and d['geometry_sets']==3
        rejects(lambda:export_shared(td/'bad.glb',[iv[0],iv[0]]))
        x=Camera(p);y=Camera(q,raster=x.r)
        for u,v in zip((x.p,x.n,x.c,x.f),(y.p,y.n,y.c,y.f)):assert np.array_equal(u,v)
        assert x.modules==y.modules
        for yaw in (0,45,90,180):
            assert np.array_equal(np.asarray(x.draw(yaw,15,100,size=(400,300))),np.asarray(y.draw(yaw,15,100,size=(400,300))))
        parts.reset()
        for it in iv:
            parts.grp(it.name);parts.GROUPS[it.name].append(b.bake('legacy',it));parts.part_count+=1
        parts.export(r);z=Camera(r,raster=x.r)
        for u,v in zip((x.p,x.n,x.c,x.f),(z.p,z.n,z.c,z.f)):assert np.allclose(u,v,rtol=0,atol=4e-5)
        assert not x.stats()['zero_area_triangles']
    b.clear();assert not b.local.entries and not b.world.entries
    print('construction reuse: immutable buffers, independent namespaces, scopes, invalidation, variation, shared GLB exact RGB, legacy parity OK')
if __name__=='__main__':main()
