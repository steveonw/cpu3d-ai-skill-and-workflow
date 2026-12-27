"""Technical test for photo_check.py on a small made-up cart; not an artistic build and not a required check."""
import argparse,contextlib,io,json,shutil
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import parts,textured
import hard_surface_kit as kit
import photo_check as pc
from multi_camera import Camera

def cart(path,stretch=1.,mirror=False,text='KX 407'):
    """Front along -Y. The mast stands on the cart's own left, so swapped sides must show up."""
    s=-1 if mirror else 1;parts.reset()
    for n,x,y in (('Wheel front left',.5,-.8),('Wheel front right',-.5,-.8),('Wheel rear left',.5,.8),('Wheel rear right',-.5,.8)):
        parts.grp(n);parts.add(*kit.lathe_geo([(.0,-.06),(.25,-.06),(.25,.06),(.0,.06)],(x,y*stretch,.25),'x',32),(40,40,42))
    parts.grp('Body');kit.add_box((0,0,.55),(.9,2.*stretch,.35),(150,90,50));parts.grp('Mast');kit.add_box((.3*s,.5*stretch,1.1),(.08,.08,.8),(190,190,180))
    parts.grp('Lamp');kit.add_box((-.25*s,-1.04*stretch,.62),(.12,.08,.12),(235,230,190))
    T=textured.Textured();im=Image.new('RGB',(512,160),(20,20,20));ImageDraw.Draw(im).text((30,20),text,fill='white',font=pc._font(115));T.image('plate',im,'clamp')
    x=.452;y0,y1=-.5*stretch,.1*stretch;p=np.array([[x,y0,.45],[x,y1,.45],[x,y1,.64],[x,y0,.64]]);T.add('Plate',p,np.array([[0,1,2],[0,2,3]]),np.array([[0,1],[1,1],[1,0],[0,0]],float),'plate',np.tile([1.,0,0],(4,1)))
    T.export(path,parts.GROUPS)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',required=True,type=Path);out=ap.parse_args().out;shutil.rmtree(out/'check',ignore_errors=True);out.mkdir(parents=True,exist_ok=True)
    good=out/'cart.glb';cart(good);cam=Camera(good);size=(900,640);true=pc.Perspective(cam.center,(450,320),38,14,.8,1150,5.2,(.05,-.04))
    im=pc.Shots(good).draw(true,(0,0,*size),size).convert('RGBA');im.putalpha(Image.fromarray((true.draw(cam,size,'mask')*255).astype('u1')));photo=out/'photo.png';im.save(photo)
    P=pc.part_points(good,cam.p);items=[dict(part='wheel front left',at='left'),dict(part='Wheel rear left',at='left'),dict(part='Body',at='top left front'),dict(part='Body',at='top right front'),dict(part='Body',at='top left back'),dict(part='Mast',at='top'),dict(part='Lamp',at='front')]
    px=lambda q:true.project(np.atleast_2d(q))[:,:2]
    for i in items:i['photo_px']=px(pc.model_point(i,P)[0])[0].tolist()
    b=px(P['Plate']);mark=dict(text='KX 407',sure=True,photo_box=[*b.min(0).tolist(),*b.max(0).tolist()],read_photo='',read_model='')
    plan=dict(real_size=dict(length=2.12,height=1.5),points=items,markings=[mark]);f=out/'plan.json'
    def go(model,final=False,**new):
        f.write_text(json.dumps(plan|new));r=pc.run(model,photo,f,out/'check',final);return {l['check']:l['result'] for l in r['lines']},r
    first,r=go(good);assert first['SIZE']=='OK' and first['PHOTO']=='OK' and first['TEXT']=='LOOK' and r['outline_overlap']>.97 and (out/'check/camera_locked.json').exists(),(first,r)
    long=out/'long.glb';cart(long,1.12);a,r=go(long);assert a['SIZE']=='FIX' and a['PHOTO']=='FIX' and 'locked' in r['lines'][1]['detail'],r['lines']
    flip=out/'flip.glb';cart(flip,mirror=True);a,_=go(flip);assert a['PHOTO']=='FIX'
    assert go(good,True)[0]['TEXT']=='FIX'
    assert go(good,True,markings=[mark|dict(read_photo='kx407',read_model='KX 407')])[0]['TEXT']=='OK'
    assert go(good,True,markings=[mark|dict(read_photo='KX 407',read_model='KX 401')])[0]['TEXT']=='FIX'
    assert go(good,markings=[],no_markings=True)[0]['TEXT']=='OK' and go(good,real_size={})[0]['SIZE']=='FIX' and go(good,real_size={},size_unknown_reason='invented')[0]['SIZE']=='SKIP'
    for bad in (dict(points=items[:5]),dict(points=[dict(part='Wheel',photo_px=[1,1])]*6),dict(points=[i|dict(at='upper') for i in items]),dict(markings=[mark|dict(photo_box=[0,0,9999,9])])):
        try:go(good,**bad)
        except pc.PlanError:pass
        else:raise AssertionError('A wrong plan must be refused')
    pc.grid(photo,out);pc.grid(photo,out,(100,100,300,260));assert len(json.loads((out/'check/history.json').read_text()))>=8
    print('photo_check: size, photo match, locked camera, swapped sides, lettering and plan mistakes: passed')
if __name__=='__main__':main()
