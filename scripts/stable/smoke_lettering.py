"""Technical test for lettering.py; not an artistic build and not a required check."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import parts
import hard_surface_kit as kit
import lettering as L
from smoke_four_methods import closed
from multi_camera import Camera
from reference_fit import Perspective

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',required=True,type=Path);out=ap.parse_args().out;out.mkdir(parents=True,exist_ok=True)
    def refuse(f):
        try:f()
        except ValueError:return
        raise AssertionError('Should have been refused')
    # every keyboard character and symbol, plain and stencil: closed solids with the right volume
    for stencil in (False,True):
        for c in [chr(i) for i in range(33,127)]+list('½¼¾★☆▲△●○✪■'):
            G,i=L.text_geo(c,height=1,side='front',stencil=stencil,unknown='draw');S,_=L.layout(c,height=1,stencil=stencil,unknown='draw')
            for (p,f),(o,hs) in zip(G,S):
                closed(p,f);t=p[f];v=(t[:,0]*np.cross(t[:,1],t[:,2])).sum()/6;a=L._area(o)+sum(L._area(h) for h in hs);assert abs(v/(a*2*i['depth'])-1)<.002,(c,stencil)
    # presets: real fonts found, closed letters; look-alike characters are reported or refused, never swapped in silence
    for style in L.STYLES:
        G,i=L.text_geo('Abg 4568 QR&½',height=1,side='front',style=style);assert 'font_note' not in i,i
        for p,f in G:closed(p,f)
    assert L.layout('3Δ—8',1)[1]['replaced']==['Δ drawn as △','— drawn as -'];assert 'replaced' not in L.layout('3△-8',1)[1];refuse(lambda:L.layout('3Δ',1,exact=True));refuse(lambda:L.layout('A',1,style='fancy'))
    # reads the right way round on every side: compare the render with the wanted letters and with their mirror image
    views=dict(front=(0,0),back=(180,0),left=(90,0),right=(-90,0),top=(0,89))
    for side,(yaw,pitch) in views.items():
        parts.reset();parts.grp('Block');kit.add_box((0,0,0),(1,1,1),(20,20,20));parts.grp('Text');at={'front':(0,-.5,0),'back':(0,.5,0),'left':(.5,0,0),'right':(-.5,0,0),'top':(0,0,.5)}[side]
        i=L.add_text('FR7',(255,255,255),width=.8,center=at,side=side,surface='Block');g=out/f'{side}.glb';parts.export(g);cam=Camera(g);n=300;im=np.asarray(cam.draw(yaw,pitch,n/1.2,(0,0,0),(n,n),'unlit').convert('L'))>128
        im&=np.hypot(*(np.mgrid[:n,:n]-n/2))<n*.4;want=Image.new('L',(n,n));d=ImageDraw.Draw(want)
        for o,hs in L.layout('FR7',width=.8)[0]:
            d.polygon([(n/2+x*n/1.2,n/2-y*n/1.2) for x,y in o],fill=255)
            for h in hs:d.polygon([(n/2+x*n/1.2,n/2-y*n/1.2) for x,y in h],fill=0)
        w=np.asarray(want)>128;iou=lambda a,b:(a&b).sum()/(a|b).sum();assert iou(im,w)>.8 and iou(im,w[:,::-1])<.6,(side,iou(im,w),iou(im,w[:,::-1]))
    # cylinder, both ways round, and arcs
    cyl=dict(base=(0,0,0),axis='z',radius=.3)
    for k in (dict(side='front'),dict(right=(0,0,1),up=(1,0,0))):
        G,i=L.text_geo('OIL 55',height=.08,center=(0,-.3,.4),cylinder=cyl,depth=.002,**k);q=np.concatenate([p[:len(p)//2] for p,_ in G]);R=np.hypot(q[:,0],q[:,1]);assert abs(R-.302).max()<1e-6
        for p,f in G:closed(p,f)
    G,_=L.text_geo('ROUND',height=.05,center=(0,0,0),side='top',arc=.2);R=np.hypot(*np.concatenate([p for p,_ in G])[:,:2].T);assert R.min()>.174 and R.max()<.226
    # drape over a crease: stays on the surface, closed
    parts.reset();parts.grp('Hull');kit.add_hull([(-1,.4,.5,.2,.7,.9,.15),(1,.4,.5,.2,.7,.9,.15)],(90,90,60));G,i=L.text_geo('USA',height=.2,center=(.5,0,.72),side='left',surface='Hull',depth=.004);assert i['steepest_degrees']>20
    for p,f in G:closed(p,f)
    # refusals: never invent, never float, never swap a missing letter for a box
    for f in (lambda:L.layout('3?-83',1),lambda:L.layout('日',1),lambda:L.layout('',1),lambda:L.layout('A'),lambda:L.text_geo('WIDE TEXT',height=.3,center=(.5,.9,.45),side='left',surface='Hull'),lambda:L.text_geo('X',height=.1,side='front',surface='Nothing'),lambda:L.text_geo('LONG TEXT',height=1,side='front',center=(0,-.3,0),cylinder=cyl)):refuse(f)
    a,b=L.layout('A?B',1,unknown='gap')[1],L.layout('AB',1)[1];assert a['width']>b['width']+.3
    p,f,_=L.engraved_panel('BRASS 80',1,.4,.05,.02,height=.15,side='front');closed(p,f);assert abs(np.ptp(p[:,1])-.05)<1e-6
    # place from a photo box: recover a known size and position, then keep clear of a part in the way
    def scene():parts.reset();parts.grp('Body');kit.add_box((0,0,.5),(1,2,.8),(80,90,60))
    scene();V=Perspective((0,.5,0),(450,320),38,12,.6,1200,5.,(.03,-.02));cam=out/'camera_locked.json';cam.write_text(json.dumps(V.record()));true=dict(height=.12,width=.55,center=(.5,-.3,.6),side='left',surface='Body');gl=lambda q:np.stack([q[:,0],q[:,2],-q[:,1]],1)
    q=V.project(gl(np.concatenate([p[:len(p)//2] for p,_ in L.text_geo('KX 407',**true)[0]])))[:,:2];box=[*q.min(0),*q.max(0)];got=L.from_photo('KX 407',box,out,'Body','left');assert got['note'] is None and abs(got['height']-.12)<.004 and abs(got['width']-.55)<.01 and np.linalg.norm(np.array(got['center'])-true['center'])<.01,got
    # a loose or wrong box gives a warning, never a sliver
    for t,bx in (('★',[box[0],box[1],box[0]+200,box[1]+25]),('KX 407',[box[0],box[1],box[0]+30,box[3]+40])):
        g=L.from_photo(t,bx,out,'Body','left');w=L.layout(t,1)[1]['width'];assert .55<g['width']/g['height']/w<1.75 and 'box' in g['note'],g
    parts.grp('Plate');kit.add_box((.52,-.1,.6),(.04,.2,.3),(0,0,0));moved=L.from_photo('KX 407',box,out,'Body','left');assert 'clear of other parts' in moved['note'];parts.grp('Marking');L.add_text('KX 407',(255,255,255),**moved)
    refuse(lambda:L.from_photo('KX 407',box,out,'Body','left',strict=True));refuse(lambda:L.from_photo('A',box,out/'none','Body','left'));parts.export(out/'photo.glb')
    # no locked camera: use the last solved one and say so; no camera at all: by hand, never blocked
    un=out/'unlocked';un.mkdir(exist_ok=True);(un/'report.json').write_text(json.dumps(dict(camera=V.record())));scene();u=L.from_photo('KX 407',box,un,'Body','left');assert 'not locked' in u['note'] and abs(u['width']-.55)<.01
    hand=L.from_photo('KX 407',box,out/'none','Body','left',style='military',fallback=dict(center=(.5,0,.6),height=.1));assert 'by hand' in hand['note'];parts.grp('By hand');assert 'by hand' in L.add_text('KX 407',(255,255,255),**hand)['note'];refuse(lambda:L.from_photo('K? 407',box,out/'none','Body','left',fallback=dict(center=(.5,0,.6),height=.1)))
    im=L.label_image('MENU\nTea 2.50',.4,.3,(250,250,250),(30,30,30),border=.01);assert im.size==(240,180) and np.asarray(im).max()>200;L.quad(.4,.3,(0,0,0),side='front')
    print('lettering: all characters closed, never mirrored, cylinder, arc, crease, engraving, photo placing, presets, manual fallback and refusals: passed')
if __name__=='__main__':main()
