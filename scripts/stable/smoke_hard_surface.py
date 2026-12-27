"""Technical regression fixture for v1.9.1 helpers; not an artistic build."""
import argparse,json,math
from pathlib import Path
import numpy as np
from PIL import Image
import parts,carve
import hard_surface_kit as kit
from smoke_four_methods import closed
from multi_camera import Camera,Raster,sha
from reference_fit import fit_overlay,Perspective,solve_camera

def verify(p,f):
    closed(p,f)
    area=np.linalg.norm(np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]),axis=1)
    assert (area>0).all(), 'Zero area triangle'

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',required=True,type=Path);a=ap.parse_args()
    out=a.out;out.mkdir(parents=True,exist_ok=True);parts.reset()
    p,f=kit.box_geo([0,0,.4],[.6,.8,.3],kit.rotation('z',.2));verify(p,f);parts.grp('box');parts.add(p,f,'bf672c','box',True)
    p,f=kit.lathe_geo([(0,-.12),(.16,-.12),(.19,0),(.11,.1),(0,.1)],[0,-.5,.35],(0,-1,0));verify(p,f);parts.grp('turned cup');parts.add(p,f,'a7afbd')
    p,f=kit.ring_geo([0,-.56,.35],[0,-1,0],.19,.025);verify(p,f);parts.grp('ring');parts.add(p,f,'888888')
    outer=kit.rounded_rect(0,.4,.4,.25,.04);hole=kit.rounded_rect(0,.4,.18,.12,.025)
    for i,plane in enumerate(['xz','yz','xy']):
        p,f=kit.prism_geo(outer,-.04,.04,plane,[([hole],None)]);verify(p,f);parts.grp('cut '+plane);parts.add(p+[.85,i*.32,.2],f,'647a81','cut',True)
    p,f=kit.section_loft_geo([(-.4,.24,.28,.5,.68,.74,.04),(.4,.23,.27,.5,.67,.73,.04)])
    verify(p,f);parts.grp('faceted hull');parts.add(p,f,'d2cbb6','loft',True)
    template=kit.wheel_template(.26,.16,segments=32,lugs=18)
    for p,f,*_ in template:verify(p,f)
    original=np.concatenate([p.ravel() for p,*_ in template]).copy()
    kit.place_template(template,'wheel +X',[.52,-.1,.26])
    kit.place_template(template,'wheel -X',[-.52,-.1,.26],kit.rotation('z',math.pi))
    assert np.array_equal(original,np.concatenate([p.ravel() for p,*_ in template]))
    axes,xyz=kit.padded_grid([(-.12,.12)]*3,.012);stock=carve.ellipsoid(xyz,(0,0,0),(.12,.12,.12));cut=carve.ellipsoid(xyz,(0,-.08,0),(.06,.09,.06))
    p,f,c=carve.carve(stock,[cut],axes);verify(p,f);parts.grp('SDF recess');parts.add(p+[0,0,.91],f,'bdb7a0')
    parts.grp('crisp helpers');kit.add_box((0,1,.2),(.3,.3,.3),'96693c');kit.add_prism(outer,1.3,1.34,'647a81');kit.add_hull([(1.4,.24,.28,.5,.68,.74,.04),(1.7,.23,.27,.5,.67,.73,.04)],'d2cbb6')
    for p,f,n,_ in parts.GROUPS['crisp helpers']:
        assert np.allclose(n[f[:,0]],n[f[:,1]]) and np.allclose(n[f[:,0]],n[f[:,2]]), 'Helper is not flat shaded'
    model=out/'fixture.glb';report=parts.export(model);before=sha(model)
    raster=Raster();cam=Camera(model,raster);stats=cam.stats()
    assert stats['finite'] and stats['indices_valid'] and stats['zero_area_triangles']==0 and stats['zero_normals']==0
    size=(480,320);center=cam.center;scale=cam.fit_scale(size);yaw,pitch=45,16
    photo=out/'fixture_reference.png';cam.draw(yaw,pitch,scale,center,size).save(photo)
    mask=out/'fixture_mask.png';Image.fromarray((cam.draw(yaw,pitch,scale,center,size,'mask')*255).astype('u1')).save(mask)
    point=cam.p[0];px=cam.project(point[None],yaw,pitch,scale,center,size)[0,:2]
    cfg=dict(yaw=yaw,pitch=pitch,pixels_per_unit=scale,center_glTF=center.tolist(),landmarks=[dict(name='fixture vertex',model_glTF=point.tolist(),reference_px=px.tolist())])
    result=fit_overlay(model,photo,cfg,out/'fit',mask)
    assert result['silhouette_iou']==1 and result['landmark_rmse_px']<1e-7
    # photo camera: make a perspective picture, find its camera from points, then reuse it unchanged
    true=Perspective(center,(size[0]/2,size[1]/2),40,14,1,620,4.2,(.05,-.03))
    shot=true.draw(cam,size).convert('RGBA');shot.putalpha(Image.fromarray((true.draw(cam,size,'mask')*255).astype('u1')))
    snap=out/'fixture_photo.png';shot.save(snap)
    lo,hi=cam.p.min(0),cam.p.max(0);marks=np.array([[x,y,z] for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])])
    cfg=dict(projection='perspective',estimate_mask=True,landmarks=[dict(name='corner %d'%i,model_glTF=m.tolist(),reference_px=u.tolist()) for i,(m,u) in enumerate(zip(marks,true.project(marks)[:,:2]))])
    photo_fit=fit_overlay(model,snap,cfg,out/'photo_fit')
    assert photo_fit['silhouette_iou']>.98 and photo_fit['landmark_rmse_px']<.5, photo_fit['landmark_rmse_px']
    locked=fit_overlay(model,snap,json.loads((out/'photo_fit/camera_solved.json').read_text()),out/'photo_locked')
    assert locked['landmarks_used_to_solve_camera'] is None and abs(locked['silhouette_iou']-photo_fit['silhouette_iou'])<1e-9
    flat=marks.copy();flat[:,2]=0
    try:solve_camera(flat,true.project(marks)[:,:2],size,center,3.)
    except ValueError:pass
    else:raise AssertionError('Flat landmarks must be refused')
    assert sha(model)==before
    print(json.dumps(dict(status='passed',geometry=report,inspection=stats,identity_fixture_fit=result['silhouette_iou'],identity_landmark_error=result['landmark_rmse_px'],photo_camera_fit=photo_fit['silhouette_iou'],photo_camera_error_px=photo_fit['landmark_rmse_px']),indent=2))
if __name__=='__main__':main()
