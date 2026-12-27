"""Single-load orthographic inspection using the unchanged Studio CPU rasterizer.
No separate CPU3D engine required. Use inspect_views.py for perspective/interiors.
"""
import argparse,hashlib,json,os,re,time
from pathlib import Path
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from native import Raster,basis,unit
from preview import read_glb

VIEWS=[('front',0,0),('front_plus45',45,16),('front_minus45',-45,16),
       ('profile_plus90',90,0),('profile_minus90',-90,0),('rear',180,0),
       ('rear_plus135',135,16),('rear_minus135',-135,16)]

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

class Camera:
    def __init__(self,model,raster=None):
        t=time.perf_counter()
        self.path=Path(model);self.source_sha256=sha(self.path)
        self.p,self.n,self.c,self.f,self.modules=read_glb(self.path)
        self.load_seconds=time.perf_counter()-t
        self.r=raster if raster is not None else Raster()
        self.center=(self.p.min(0)+self.p.max(0))*.5
    def stats(self):
        a,b,c=self.p[self.f].transpose(1,0,2)
        area=np.linalg.norm(np.cross(b-a,c-a),axis=1)
        return dict(vertices=len(self.p),triangles=len(self.f),modules=len(self.modules),
                    module_names=self.modules,bounds=[self.p.min(0).tolist(),self.p.max(0).tolist()],
                    finite=bool(np.isfinite(self.p).all() and np.isfinite(self.n).all()),
                    indices_valid=bool(self.f.min()>=0 and self.f.max()<len(self.p)),
                    zero_area_triangles=int((area==0).sum()),tiny_area_vectors=int((area<1e-10).sum()),
                    zero_normals=int((np.linalg.norm(self.n,axis=1)==0).sum()))
    def fit_scale(self,size,views=VIEWS,center=None):
        w,h=size;center=self.center if center is None else np.asarray(center)
        p=self.p-center
        hx=hy=1e-9
        for _,yaw,pitch in views:
            R=basis(-yaw,pitch);q=p@R[:2].T
            hx=max(hx,float(np.abs(q[:,0]).max()));hy=max(hy,float(np.abs(q[:,1]).max()))
        return .45*min(w/hx,h/hy)
    def project(self,points,yaw,pitch,scale,center=None,size=(960,640),pixel_origin=None):
        center=self.center if center is None else np.asarray(center,float)
        origin=np.asarray((size[0]/2,size[1]/2) if pixel_origin is None else pixel_origin,float)
        angles=np.asarray([yaw,pitch,scale,*center,*origin],float)
        if not np.isfinite(angles).all() or not -89<=pitch<=89 or scale<=0:raise ValueError("Invalid camera or scale")
        q=(np.asarray(points,float)-center)@basis(-yaw,pitch).T
        q[:,:2]=q[:,:2]*scale+origin
        return q
    def draw(self,yaw,pitch,scale,center=None,size=(960,640),mode='shaded',pixel_origin=None):
        if len(size)!=2 or min(size)<16 or max(size)>8192:raise ValueError("Invalid render size")
        q=self.project(self.p,yaw,pitch,scale,center,size,pixel_origin)
        shape=(size[1],size[0])
        if mode=='mask':return np.isfinite(self.r(q,self.f,shape))
        light=unit(np.array([-.5,-.7,.8],np.float32))@basis(-yaw,pitch)
        if mode=='clay':rgb=np.tile((153+73*(self.n@light))[:,None],(1,3))
        elif mode=='shaded':rgb=self.c*(.64+.36*np.maximum(self.n@light,0))[:,None]
        elif mode=='unlit':rgb=self.c
        else:raise ValueError("Unknown render mode")
        return Image.fromarray(self.r(q,self.f,shape,rgb))

def _font(size):
    try:return ImageFont.truetype('DejaVuSans.ttf',size)
    except OSError:return ImageFont.load_default()

def contact_sheet(images,title='Studio CPU inspection',tile=(420,280),cols=3):
    w,h=tile;rows=(len(images)+cols-1)//cols
    im=Image.new('RGB',(cols*w,46+rows*(h+30)),(25,30,35));d=ImageDraw.Draw(im)
    d.text((14,9),title,font=_font(24),fill='white')
    for i,(label,pic) in enumerate(images):
        x=i%cols*w;y=46+i//cols*(h+30)
        copy=pic.copy();copy.thumbnail((w,h),Image.Resampling.LANCZOS)
        im.paste(copy,(x+(w-copy.width)//2,y+(h-copy.height)//2))
        d.text((x+8,y+h+3),label,font=_font(15),fill='white')
    return im

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source',type=Path);ap.add_argument('--out',type=Path,required=True)
    ap.add_argument('--width',type=int,default=960);ap.add_argument('--height',type=int,default=640)
    ap.add_argument('--focus',type=float,nargs=3,help='glTF world x y z, Y up')
    ap.add_argument('--zoom',type=float,default=1.);ap.add_argument('--scale',type=float,help='explicit pixels per world unit')
    ap.add_argument('--camera',action='append',nargs=3,metavar=('NAME','YAW','PITCH'),default=[])
    ap.add_argument('--only-custom',action='store_true');ap.add_argument('--no-clay',action='store_true')
    ap.add_argument('--mode',choices=['shaded','unlit','clay'],default='shaded')
    args=ap.parse_args()
    if min(args.width,args.height)<64 or args.zoom<=0 or (args.scale is not None and args.scale<=0):ap.error('Invalid size/zoom/scale')
    views=[] if args.only_custom else list(VIEWS)
    for name,yaw,pitch in args.camera:
        if not re.fullmatch(r'[A-Za-z0-9_-]+',name):ap.error('Use safe camera names: letters, digits, underscores or hyphens')
        views.append((name,float(yaw),float(pitch)))
    if not views or len({v[0] for v in views})!=len(views):ap.error('Provide unique camera names')
    if any(not np.isfinite([y,p]).all() or not -89<=p<=89 for _,y,p in views):ap.error('Invalid camera angles')
    t=time.perf_counter();args.out.mkdir(parents=True,exist_ok=True)
    cam=Camera(args.source);size=(args.width,args.height)
    center=cam.center if args.focus is None else np.asarray(args.focus,float)
    scale=(cam.fit_scale(size,views) if args.scale is None else args.scale)*args.zoom
    images=[];records=[]
    for name,y,p in views:
        pic=cam.draw(y,p,scale,center,size,args.mode)
        pic.save(args.out/(name+'.png'));images.append((name,pic));records.append(dict(name=name,yaw=y,pitch=p,mode=args.mode))
    if not args.no_clay and args.mode!='clay':
        name,y,p=next((x for x in views if x[0]=='front_plus45'),views[0]);name='clay_'+name
        if name in {v[0] for v in views}:raise ValueError('Clay name conflicts with custom camera')
        pic=cam.draw(y,p,scale,center,size,'clay');pic.save(args.out/(name+'.png'));images.append((name,pic));records.append(dict(name=name,yaw=y,pitch=p,mode='clay'))
    contact_sheet(images).save(args.out/'sheet.png')
    if sha(args.source)!=cam.source_sha256:raise RuntimeError('Input GLB changed during inspection')
    report=cam.stats()|dict(source_sha256=cam.source_sha256,source_unchanged=True,load_seconds=cam.load_seconds,
        elapsed_seconds=time.perf_counter()-t,camera_center_glTF=center.tolist(),pixels_per_unit=scale,resolution=size,views=records,
        renderer=('Original Studio C++' if cam.r.draw else 'NumPy fallback (Studio rules)')+', orthographic; base colors / vertex normals; vertex-sampled textures; no PBR, shadows, transparency or interior perspective')
    (args.out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':main()
