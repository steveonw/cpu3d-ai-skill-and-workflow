"""Small deterministic tests for reference masks, occlusion, geometry and portable atlas."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os,json
import numpy as np
from PIL import Image
import texture_multiview as M
from textured import Textured
from fit_points import project

def smoke(root):
    root=Path(root);T=Textured()
    T.image('base',Image.new('RGB',(64,64),(100,100,100)),'clamp')
    T.image('block',Image.new('RGB',(16,16),(80,80,80)),'clamp')
    P=np.array([[-.5,0,.5],[.5,0,.5],[.5,0,-.5],[-.5,0,-.5]])
    F=np.array([[0,2,1],[0,3,2]]);uv=np.array([[0,0],[1,0],[1,1],[0,1]]);N=np.tile([0,-1,0],(4,1))
    T.add('target',P,F,uv,'base',N)
    Q=P.copy();Q[:,0]=Q[:,0]*.24-.26;Q[:,1]=-.2;Q[:,2]*=.55
    T.add('occluder',Q,F,uv,'block',N);src=root/'base.glb';T.export(src)
    im=np.full((128,128,3),[220,40,30],np.uint8);Image.fromarray(im).save(root/'ref.png')
    camera=[0,0,0,float(np.log(100)),0,0,0,0]
    p=np.concatenate([P,[[0,0,0],[-.4,0,0],[.4,0,0],[0,0,.35],[0,0,-.35]]]);names=[str(i) for i in range(len(p))]
    pts=dict(zip(names,p.tolist()));px=dict(zip(names,project(camera,p,(128,128),True).tolist()))
    view=dict(name='front',image='ref.png',yaw=0,camera=camera,model_points=pts,pixels=px,hold=['6','7','8'],masks={'red':{'include':[[[14,14],[113,14],[113,113],[14,113]]],'exclude':[[[75,50],[97,50],[97,80],[75,80]]]}})
    cfg=dict(views=[view],modules={'target':'red'},depth_tol=.003,mask_feather=2,weight_full=.20,max_blend=1,match_color=0,remove_light=0)
    plan=root/'plan.json';plan.write_text(json.dumps(cfg));out=root/'textured.glb'
    report=M.run(src,plan,out,True);assert report['geometry_unchanged'] and report['changed_materials']==1
    assert report['camera_stats']['front']['applied_strength']==0
    d,b=M.info(out);prim=d['meshes'][0]['primitives'][0];rgb=np.asarray(M.texture(d,b,prim))
    # Left occluder, right excluded source mask, unaffected colored top area.
    assert np.array_equal(rgb[32,15],[100]*3),rgb[32,15]
    assert np.array_equal(rgb[32,45],[100]*3),rgb[32,45]
    assert rgb[12,35,0]>190 and rgb[12,35,1]<70,rgb[12,35]
    assert np.array_equal(np.asarray(M.texture(d,b,d['meshes'][1]['primitives'][0])),np.full((16,16,3),80,np.uint8))
    pdata=np.r_[P,P+[0,.25,0]];n=np.r_[N,N];uv2=np.r_[uv,uv];f=np.r_[F,F+4]
    _,good,overlap=M.atlas_samples(pdata,n,uv2,f,16,16);assert overlap>200 and not good.any(),(overlap,good.sum())
    try:M.run(src,plan,src)
    except ValueError:pass
    else:raise AssertionError('source overwrite permitted')
    print('PASS: original geometry, material ownership, visible texture, source mask, occlusion, overlapping charts, reserved-point fallback, no overwrite')
if __name__=='__main__':
    with TemporaryDirectory() as d:smoke(d)
