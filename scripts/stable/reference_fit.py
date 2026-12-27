"""Optional fixed-camera overlay of an actual GLB on a master-reference image.
Artistic design-fit diagnostic only. No acceptance threshold or camera calibration claim.
See references/hard-surface-and-inspection.md for JSON schema and examples.
"""
import argparse,json,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import binary_erosion,binary_fill_holes
from multi_camera import Camera,sha,contact_sheet

def reference_mask(image,threshold=None):
    """Optional approximate light/dark background segmentation, not general matting."""
    a=np.asarray(image.convert('RGB'),float)
    edge=np.concatenate([a[0],a[-1],a[:,0],a[:,-1]])
    bg=np.median(edge,axis=0)
    return binary_fill_holes(np.linalg.norm(a-bg,axis=2)>float(35 if threshold is None else threshold))

def fit_overlay(source,image,config,out,mask_path=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);config=dict(config)
    im=Image.open(image).convert('RGB');original_size=im.size
    crop=config.get('crop')
    if crop is not None:
        x0,y0,x1,y1=map(int,crop)
        if not (0<=x0<x1<=im.width and 0<=y0<y1<=im.height):raise ValueError('Crop must be inside reference image')
        im=im.crop((x0,y0,x1,y1))
    size=im.size
    cam=Camera(source);yaw=float(config['yaw']);pitch=float(config.get('pitch',0));scale=float(config['pixels_per_unit'])
    center=np.asarray(config.get('center_glTF',[0,0,0]),float)
    origin=np.asarray(config.get('pixel_origin',[size[0]/2,size[1]/2]),float)
    shot=cam.draw(yaw,pitch,scale,center,size,'shaded',origin)
    actual=cam.draw(yaw,pitch,scale,center,size,'mask',origin)
    mask_method=None;target=None
    if mask_path:
        m=Image.open(mask_path).convert('L')
        if crop is not None and m.size==original_size:m=m.crop(tuple(map(int,crop)))
        if m.size!=size:raise ValueError('Reference mask must match original image or cropped dimensions')
        target=np.asarray(m)>127;mask_method='supplied binary mask'
    elif config.get('estimate_mask',False):
        target=reference_mask(im,config.get('background_distance_threshold'));mask_method='approximate border-color threshold; inspect shadow/background errors'
    overlay=np.array(im).copy()
    edge=actual&~binary_erosion(actual,iterations=2)
    if target is not None:
        te=target&~binary_erosion(target,iterations=2);overlay[te]=(242,112,32)
    overlay[edge]=(30,207,228)
    if target is not None:overlay[edge&te]=(96,218,126)
    over=Image.fromarray(overlay);d=ImageDraw.Draw(over);results=[]
    for lm in config.get('landmarks',[]):
        point=np.asarray(lm['model_glTF'],float);ref=np.asarray(lm['reference_px'],float)
        if point.shape!=(3,) or ref.shape!=(2,) or not np.isfinite(np.r_[point,ref]).all():raise ValueError('Invalid landmark')
        pred=cam.project(point[None],yaw,pitch,scale,center,size,origin)[0,:2]
        err=float(np.linalg.norm(pred-ref))
        d.line([tuple(ref),tuple(pred)],fill=(255,240,0),width=2)
        x,y=ref;d.ellipse((x-4,y-4,x+4,y+4),outline=(250,125,39),width=2)
        x,y=pred;d.ellipse((x-3,y-3,x+3,y+3),fill=(30,207,228))
        results.append(dict(name=lm.get('name','landmark'),model_glTF=point.tolist(),reference_px=ref.tolist(),projected_px=pred.tolist(),error_px=err))
    iou=None
    if target is not None and (actual|target).any():iou=float((actual&target).sum()/(actual|target).sum())
    im.save(out/'reference_crop.png');shot.save(out/'matched_model.png');over.save(out/'overlay.png')
    Image.fromarray((actual*255).astype('u1')).save(out/'model_mask.png')
    if target is not None:Image.fromarray((target*255).astype('u1')).save(out/'reference_mask.png')
    contact_sheet([('Master reference',im),('Actual exported model',shot),('Cyan: model / orange: reference',over)],title='Fixed-camera artistic fit').save(out/'sheet.png')
    if sha(source)!=cam.source_sha256:raise RuntimeError('Input model changed')
    report=dict(source_sha256=cam.source_sha256,reference_sha256=sha(image),camera=config,mask_method=mask_method,
                silhouette_iou=iou,landmarks=results,landmark_rmse_px=float(np.sqrt(np.mean([r['error_px']**2 for r in results]))) if results else None,
                limitation='Manually specified orthographic camera and annotations; generated artwork may be inconsistent or perspective; silhouette and landmark fit are design-target agreement, not independent metric reconstruction. No numerical acceptance gate.')
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');return report

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path);ap.add_argument('reference',type=Path);ap.add_argument('camera_json',type=Path)
    ap.add_argument('--out',required=True,type=Path);ap.add_argument('--mask',type=Path)
    a=ap.parse_args();print(json.dumps(fit_overlay(a.source,a.reference,json.loads(a.camera_json.read_text()),a.out,a.mask),indent=2))
if __name__=='__main__':main()
