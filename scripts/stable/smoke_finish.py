"""Technical test for finish.py and rounded edges; not an artistic build and not a required check."""
import argparse,json
from pathlib import Path
import numpy as np
import parts
import hard_surface_kit as kit
import finish
from smoke_four_methods import closed

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',required=True,type=Path);out=ap.parse_args().out;out.mkdir(parents=True,exist_ok=True)
    def refuse(f):
        try:f()
        except ValueError:return
        raise AssertionError('Should have been refused')
    # rounded solids: closed, facing outward, slightly smaller than the sharp one, same outer size
    def volume(p,f):t=p[f];return (t[:,0]*np.cross(t[:,1],t[:,2])).sum()/6
    sq=kit.rounded_rect(0,0,1,.6,.1);el=[(0,0),(1,0),(1,1),(.4,1),(.4,.4),(0,.4)];hole=[([kit.rounded_rect(.7,.7,.2,.2,.04)],None)]
    for a,b in ((kit.box_geo((1,2,3),(1,.6,.3)),kit.rounded_box_geo((1,2,3),(1,.6,.3),.03)),*[(kit.prism_geo(o,0,.1,pl,c),kit.rounded_prism_geo(o,0,.1,.02,pl,c)) for pl in('xy','xz','yz') for o,c in((sq,()),(el,()),(el,hole))]):
        closed(*b);assert np.allclose(a[0].min(0),b[0].min(0)) and np.allclose(a[0].max(0),b[0].max(0));assert .9*volume(*a)<volume(*b)<volume(*a)
    for f in (lambda:kit.rounded_box_geo((0,0,0),(1,1,.1),.05),lambda:kit.rounded_prism_geo(sq,0,.1,.06),lambda:kit.rounded_prism_geo([(0,0),(1,0),(1,.05),(0,.05)],0,.2,.04),lambda:kit.rounded_prism_geo(sq,0,.1,.02,cuts=[([el],.05)])):refuse(f)
    # the same flat plate without GEOS; overlapping holes are refused, never built wrong
    for o,c in ((sq,()),(el,()),(el,[[(.6,.6),(.8,.6),(.8,.8)]])):
        a=kit.prism_geo(o,0,.1,'xz',[(c,None)] if c else ());b=kit._plain_plate(o,c,0,.1);closed(*b);assert np.isclose(volume(*a),volume(*kit._orient(*b)))
    refuse(lambda:kit._plain_plate(el,[[(.6,.6),(.8,.6),(.8,.8)],[(.7,.6),(.9,.6),(.9,.8)]],0,.1));refuse(lambda:kit.rounded_prism_geo(sq,0,.1,.01,cuts=[([[(.4,.0),(.7,.0),(.7,.1)]],None)]))
    # a jar on a table; the ball inside must show through the glass, and nothing floats
    def scene(lift=0.,lamp=False):
        parts.reset();parts.grp('Table');kit.add_prism(sq,.5,.54,(150,98,58),'xy',bevel=.01)
        for x in(-.4,.4):
            for y in(-.2,.2):kit.add_box((x,y,.25),(.06,.06,.5),(150,98,58),bevel=.006)
        parts.grp('Jar glass');parts.add(*kit.lathe_geo([(0,.54),(.14,.54),(.14,.8),(.13,.8),(.13,.55),(0,.55)],(0,0,0),'z',40),(170,205,210),'jar')
        parts.grp('Ball');parts.ellipsoid((0,0,.62+lift),(.07,.07,.07),(210,30,30))
        parts.grp('Wheel');kit.place_template(kit.wheel_template(.2,.1),'Wheel',(1,0,.2))
        if lamp:parts.grp('Hanging lamp');parts.ellipsoid((0,0,1.2),(.08,.08,.08),(240,240,200))
        return finish.export(out/'scene.glb',{'Table':'wood','Ball':'plastic'})['materials']
    m=scene();assert m['Jar glass']=='glass' and m['Table']=='wood' and 'rubber' in m['Wheel'],m
    doc,_=finish._read(out/'scene.glb');mats=[{doc['materials'][q['material']]['name'] for q in doc['meshes'][n['mesh']]['primitives']} for n in doc['nodes'] if n['name']=='Wheel'][0];assert len(mats)==2,mats
    glass=[x for x in doc['materials'] if x['name']=='glass'];assert len(glass)==1 and glass[0]['alphaMode']=='BLEND' and glass[0]['pbrMetallicRoughness']['baseColorFactor'][3]<1
    k=finish.Look(out/'scene.glb');im=k.draw(20,12,(640,480));im.save(out/'scene.png');red=lambda i:int(((np.asarray(i).astype(int)@[2,-1,-1])>170).sum());assert red(im)>300,red(im);k.alpha[:]=1;k.clear[:]=False;assert red(k.draw(20,12,(640,480)))<red(im)/3
    r=finish.loose(out/'scene.glb');assert not r['loose'],r
    scene(.08);r=finish.loose(out/'scene.glb');assert len(r['loose'])==1 and r['loose'][0]['parts']==['Ball'] and r['loose'][0]['nearest']=='Jar glass',r
    scene(0,True);r=finish.loose(out/'scene.glb');assert r['loose'][0]['parts']==['Hanging lamp'] and r['loose'][0]['move']=='down',r;assert not finish.loose(out/'scene.glb',['lamp'])['loose']
    # regressions: glass back to opaque metal and a floating largest component above a grounded base
    finish.apply(out/'scene.glb',{'Jar glass':'metal'})
    d,_=finish._read(out/'scene.glb');n=next(n for n in d['nodes'] if n['name']=='Jar glass')
    m2=d['materials'][d['meshes'][n['mesh']]['primitives'][0]['material']]
    assert m2['alphaMode']=='OPAQUE' and m2['pbrMetallicRoughness']['baseColorFactor'][3]==1 and m2['pbrMetallicRoughness']['metallicFactor']==1,m2
    parts.reset();parts.grp('Grounded base');kit.add_box((0,0,.05),(1,1,.1),(120,120,120));parts.grp('Floating main body');kit.add_box((0,0,1.5),(2,2,1),(200,200,200));parts.export(out/'floating-main.glb')
    r=finish.loose(out/'floating-main.glb');assert len(r['loose'])==1 and r['loose'][0]['parts']==['Floating main body'] and r['loose'][0]['move']=='down',r
    r=finish.loose(out/'floating-main.glb',anchor='largest',ignore=['Grounded base']);assert not r['loose'],r
    refuse(lambda:finish.apply(out/'scene.glb',{'Tabel':'wood'}));refuse(lambda:finish.apply(out/'scene.glb',{'Table':'woood'}))
    # the compiled and the NumPy drawing engine must agree, and slivers must still get a unit normal
    from native import Raster
    from soft_raster import draw
    rng=np.random.default_rng(1);q=(rng.random((900,3))*[320,240,50]).astype('f4');f=rng.integers(0,900,(600,3)).astype('u4');c=(rng.random((900,3))*255).astype('f4');d=abs(Raster()(q,f,(240,320),c).astype(int)-draw(q,f,(240,320),c));assert (d.max(2)>1).mean()<.001
    for flat in (True,False):parts.reset();parts.grp('Sliver');parts.add([(0,0,0),(1,0,0),(.5,1e-10,0),(.5,.5,1)],[(0,1,2),(0,1,3),(1,2,3),(2,0,3)],(9,9,9),'x',flat);assert np.allclose(np.linalg.norm(parts.GROUPS['Sliver'][0][2],axis=1),1,atol=1e-3)
    (out/'report.json').write_text(json.dumps(dict(passed=True,materials=m),indent=2)+'\n');print('Finish smoke passed')
if __name__=='__main__':main()
