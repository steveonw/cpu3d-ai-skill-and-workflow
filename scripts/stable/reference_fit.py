"""Optional camera overlay of an actual GLB on a master-reference image.
Two cameras: orthographic (side/front drawings, set by hand) and perspective (real photos and
three-quarter pictures, solved from matched landmarks, then reusable unchanged for later exports).
Artistic design-fit diagnostic only. No acceptance threshold or camera calibration claim.
See references/hard-surface-and-inspection.md for JSON schema and examples.
"""
import argparse,json,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import binary_erosion,binary_fill_holes
from scipy.optimize import least_squares
from multi_camera import Camera,sha,contact_sheet

SOLVED=('yaw','pitch','roll','focal_px','distance','offset')

def _view(yaw,pitch,roll):
    """Same yaw/pitch signs as multi_camera (+90 sees +X), plus roll; rows are screen right, screen down, toward camera."""
    t,p,r=np.radians([-yaw,pitch,roll]);c,s,b,h=np.cos(t),np.sin(t),np.cos(p),np.sin(p)
    B=np.array([[c,0,s],[-s*h,-b,c*h],[-s*b,h,c*b]])
    return np.array([[np.cos(r),-np.sin(r),0],[np.sin(r),np.cos(r),0],[0,0,1]])@B

class Perspective:
    """Pinhole camera without lens distortion. Lengths are in model units, pixels are crop-local."""
    def __init__(self,center,principal,yaw,pitch,roll,focal_px,distance,offset):
        self.center=np.asarray(center,float);self.principal=np.asarray(principal,float)
        self.yaw,self.pitch,self.roll,self.focal,self.distance=map(float,(yaw,pitch,roll,focal_px,distance))
        self.offset=np.asarray(offset,float)
        if self.center.shape!=(3,) or self.principal.shape!=(2,) or self.offset.shape!=(2,) or not np.isfinite(np.r_[self.center,self.principal,self.offset,self.yaw,self.pitch,self.roll,self.focal,self.distance]).all() or min(self.focal,self.distance)<=0:
            raise ValueError('Invalid perspective camera')
        self.R=_view(self.yaw,self.pitch,self.roll)
    def project(self,points):
        """Pixel x, pixel y, and a depth value that is larger when closer (linear on screen, so the original raster can use it)."""
        q=(np.asarray(points,float)-self.center)@self.R.T;d=self.distance-q[:,2]
        if (d<=.02*self.distance).any():raise ValueError('Part of the model is at or behind the camera; check landmarks and units')
        return np.c_[self.principal+self.focal*(q[:,:2]+self.offset)/d[:,None],self.distance/d]
    def draw(self,cam,size,mode='shaded'):
        q=self.project(cam.p);shape=(size[1],size[0])
        if mode=='mask':return np.isfinite(cam.r(q,cam.f,shape))
        a=np.array([-.5,-.7,.8]);light=(a/np.linalg.norm(a)@self.R).astype('f4')
        return Image.fromarray(cam.r(q,cam.f,shape,cam.c*(.64+.36*np.maximum(cam.n@light,0))[:,None]))
    def record(self):
        return dict(projection='perspective',yaw=self.yaw,pitch=self.pitch,roll=self.roll,focal_px=self.focal,distance=self.distance,
                    offset=self.offset.tolist(),center_glTF=self.center.tolist(),principal_px=self.principal.tolist())

def solve_camera(model_points,pixels,size,center,extent,principal=None,focal_px=None,yaw=None,weights=None,tolerance=4.):
    """Find a photo camera from matched points: >=4 not in one plane, 6-12 well spread ones recommended.
    Tries many starting directions. Mild preferences keep roll near level and the lens ordinary when points are few.
    tolerance: pixels of error treated as ordinary; raise it for a rough model so a few good points do not decide everything.
    Returns (Perspective, error in pixels per landmark). The model is not changed.
    """
    P=np.asarray(model_points,float);U=np.asarray(pixels,float);n=len(P)
    if P.ndim!=2 or P.shape[1]!=3 or U.shape!=(n,2) or not np.isfinite(np.c_[P,U]).all():raise ValueError('Landmarks need matching finite 3D points and pixels')
    if n<4:raise ValueError('Perspective camera needs at least 4 landmarks; 6 to 12 are recommended')
    sv=np.linalg.svd(P-P.mean(0),compute_uv=False)
    if sv[2]<.02*sv[0]:raise ValueError('Landmarks lie almost in one plane; add points on another side or depth')
    if np.ptp(U,axis=0).max()<.15*max(size):raise ValueError('Landmarks cover too little of the picture; spread them out')
    w=np.ones(n) if weights is None else np.asarray(weights,float)
    if w.shape!=(n,) or not np.isfinite(w).all() or (w<=0).any():raise ValueError('Landmark weights must be positive')
    L=float(max(size));pp=np.asarray(principal if principal is not None else (size[0]/2,size[1]/2),float);ext=float(extent);c=np.asarray(center,float)
    if focal_px is not None and not (np.isfinite(focal_px) and focal_px>0):raise ValueError('focal_px must be positive')
    def unpack(v):
        f=float(focal_px) if focal_px else L*np.exp(v[0])
        # v[5] is log(picture scale), which stays well defined when the lens is long
        return f,v[1]*60,v[2]*60,v[3]*60,v[4:6]*ext,ext*np.exp(v[6])*f/L
    def residual(v):
        f,y,p,r,o,D=unpack(v);q=(P-c)@_view(y,p,r).T;d=np.maximum(D-q[:,2],.02*D)
        e=((pp+f*(q[:,:2]+o)/d[:,None]-U)*w[:,None]).ravel()
        return np.r_[e,v[3]*60/8*(tolerance/4)**2,(0 if focal_px else (v[0]-np.log(1.3))/.7*(tolerance/4)**2)]
    span=np.linalg.norm(np.ptp(U,axis=0));best=None
    yaws=np.arange(-180,180,30) if yaw is None else float(yaw)+np.array([-20.,0,20.])
    for y in yaws:
        for p in (5.,28.):
            for f0 in ((1.3,) if focal_px else (.9,2.2)):
                R=_view(y,p,0);q=(P-c)@R.T;px=np.linalg.norm(np.ptp(q[:,:2],axis=0));scale=span/max(px,1e-9)
                o=(U.mean(0)-pp)/scale-q[:,:2].mean(0)
                v=np.r_[np.log(f0),y/60,p/60,0,o/ext,np.log(L/scale/ext)]
                r=least_squares(residual,v,loss='soft_l1',f_scale=tolerance,max_nfev=60)
                if best is None or r.cost<best.cost:best=r
    best=least_squares(residual,best.x,loss='soft_l1',f_scale=tolerance,max_nfev=500)
    f,y,p,r,o,D=unpack(best.x);y=(y+180)%360-180
    view=Perspective(c,pp,y,p,r,f,D,o)
    return view,np.linalg.norm(view.project(P)[:,:2]-U,axis=1)

def reference_mask(image,threshold=None):
    """Optional approximate light/dark background segmentation, not general matting."""
    a=np.asarray(image.convert('RGB'),float)
    edge=np.concatenate([a[0],a[-1],a[:,0],a[:,-1]])
    bg=np.median(edge,axis=0)
    return binary_fill_holes(np.linalg.norm(a-bg,axis=2)>float(35 if threshold is None else threshold))

def fit_overlay(source,image,config,out,mask_path=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);config=dict(config)
    source_image=Image.open(image);original_size=source_image.size;alpha=None
    if 'A' in source_image.getbands() or 'transparency' in source_image.info:
        rgba=source_image.convert('RGBA');a=np.asarray(rgba)[...,3]
        im=Image.alpha_composite(Image.new('RGBA',rgba.size,'white'),rgba).convert('RGB')
        if (a<128).mean()>.01 and (a>=128).any():alpha=Image.fromarray(a)
    else:im=source_image.convert('RGB')
    crop=config.get('crop')
    if crop is not None:
        x0,y0,x1,y1=map(int,crop)
        if not (0<=x0<x1<=im.width and 0<=y0<y1<=im.height):raise ValueError('Crop must be inside reference image')
        im=im.crop((x0,y0,x1,y1))
        if alpha is not None:alpha=alpha.crop((x0,y0,x1,y1))
    else:x0=y0=0
    size=im.size;cam=Camera(source);kind=config.get('projection','orthographic');marks=[];solved=None;notes=[]
    for lm in config.get('landmarks',[]):
        point=np.asarray(lm['model_glTF'],float);ref=np.asarray(lm['reference_px'],float)
        if point.shape!=(3,) or ref.shape!=(2,) or not np.isfinite(np.r_[point,ref]).all():raise ValueError('Invalid landmark')
        marks.append((lm.get('name','landmark'),point,ref,float(lm.get('weight',1))))
    if kind=='perspective':
        # the optical centre belongs to the full picture, so a crop moves it
        principal=config.get('principal_px',[original_size[0]/2-x0,original_size[1]/2-y0])
        center=np.asarray(config.get('center_glTF',cam.center),float);have=[k in config for k in SOLVED]
        if all(have) and not config.get('solve',False):
            view=Perspective(center,principal,*[config[k] for k in SOLVED]);notes.append('Camera reused unchanged')
        else:
            view,_=solve_camera([m[1] for m in marks],[m[2] for m in marks],size,center,np.linalg.norm(np.ptp(cam.p,axis=0)),principal,
                                config.get('focal_px'),config.get('yaw'),[m[3] for m in marks])
            solved=len(marks);notes.append('Camera solved from landmarks on this export')
            if solved<6:notes.append('Fewer than 6 landmarks: camera is weakly constrained')
        shot=view.draw(cam,size);actual=view.draw(cam,size,'mask');locate=lambda q:view.project(q)[:,:2]
        used={k:v for k,v in config.items() if k!='solve'}|view.record()
    elif kind=='orthographic':
        yaw=float(config['yaw']);pitch=float(config.get('pitch',0));scale=float(config['pixels_per_unit'])
        center=np.asarray(config.get('center_glTF',[0,0,0]),float)
        origin=np.asarray(config.get('pixel_origin',[size[0]/2,size[1]/2]),float)
        shot=cam.draw(yaw,pitch,scale,center,size,'shaded',origin)
        actual=cam.draw(yaw,pitch,scale,center,size,'mask',origin)
        locate=lambda q:cam.project(q,yaw,pitch,scale,center,size,origin)[:,:2];used=config
        notes.append('Orthographic camera: for a photo or three-quarter picture use "projection": "perspective", or correct proportions will look wrong')
    else:raise ValueError('projection must be orthographic or perspective')
    mask_method=None;target=None
    if mask_path:
        m=Image.open(mask_path).convert('L')
        if crop is not None and m.size==original_size:m=m.crop(tuple(map(int,crop)))
        if m.size!=size:raise ValueError('Reference mask must match original image or cropped dimensions')
        target=np.asarray(m)>127;mask_method='supplied binary mask'
    elif config.get('estimate_mask',False) and alpha is not None:
        target=np.asarray(alpha)>127;mask_method='transparency of the reference picture'
    elif config.get('estimate_mask',False):
        target=reference_mask(im,config.get('background_distance_threshold'));mask_method='approximate border-color threshold; inspect shadow/background errors'
    overlay=np.array(im).copy()
    edge=actual&~binary_erosion(actual,iterations=2)
    if target is not None:
        te=target&~binary_erosion(target,iterations=2);overlay[te]=(242,112,32)
    overlay[edge]=(30,207,228)
    if target is not None:overlay[edge&te]=(96,218,126)
    over=Image.fromarray(overlay);d=ImageDraw.Draw(over);results=[]
    for name,point,ref,_ in marks:
        pred=locate(point[None])[0]
        err=float(np.linalg.norm(pred-ref))
        d.line([tuple(ref),tuple(pred)],fill=(255,240,0),width=2)
        x,y=ref;d.ellipse((x-4,y-4,x+4,y+4),outline=(250,125,39),width=2)
        x,y=pred;d.ellipse((x-3,y-3,x+3,y+3),fill=(30,207,228))
        results.append(dict(name=name,model_glTF=point.tolist(),reference_px=ref.tolist(),projected_px=pred.tolist(),error_px=err))
    iou=None
    if target is not None and (actual|target).any():iou=float((actual&target).sum()/(actual|target).sum())
    im.save(out/'reference_crop.png');shot.save(out/'matched_model.png');over.save(out/'overlay.png')
    Image.fromarray((actual*255).astype('u1')).save(out/'model_mask.png')
    if target is not None:Image.fromarray((target*255).astype('u1')).save(out/'reference_mask.png')
    contact_sheet([('Master reference',im),('Actual exported model',shot),('Cyan: model / orange: reference',over)],title='Fixed-camera artistic fit').save(out/'sheet.png')
    if kind=='perspective':
        (out/'camera_solved.json').write_text(json.dumps(used,indent=2)+'\n')
    if results:notes.append('Largest landmark errors: '+', '.join('%s %.1f px'%(r['name'],r['error_px']) for r in sorted(results,key=lambda r:-r['error_px'])[:3]))
    if sha(source)!=cam.source_sha256:raise RuntimeError('Input model changed')
    report=dict(source_sha256=cam.source_sha256,reference_sha256=sha(image),projection=kind,camera=used,landmarks_used_to_solve_camera=solved,notes=notes,mask_method=mask_method,
                silhouette_iou=iou,landmarks=results,landmark_rmse_px=float(np.sqrt(np.mean([r['error_px']**2 for r in results]))) if results else None,
                limitation='Annotations are manual; a camera solved from the model\'s own landmarks can hide part of a shape error, so read the errors together. Generated artwork may be inconsistent or perspective; silhouette and landmark fit are design-target agreement, not independent metric reconstruction. No numerical acceptance gate.')
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');return report

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path);ap.add_argument('reference',type=Path);ap.add_argument('camera_json',type=Path)
    ap.add_argument('--out',required=True,type=Path);ap.add_argument('--mask',type=Path)
    a=ap.parse_args();print(json.dumps(fit_overlay(a.source,a.reference,json.loads(a.camera_json.read_text()),a.out,a.mask),indent=2))
if __name__=='__main__':main()
