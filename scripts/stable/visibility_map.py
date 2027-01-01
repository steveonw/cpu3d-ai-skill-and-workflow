"""Optional Virtual Film Set: conservative perspective submission for the Studio direct opaque RGB raster.
Keep all world/animation/contact state; use only to decide which geometry to submit to a particular view.
No change to the original raster, renderer, solver, or exported model.
"""
import hashlib
import numpy as np

_CORNERS=np.array([[x,y,z] for x in (-1,1) for y in (-1,1) for z in (-1,1)],float)
_ID=np.eye(3)
_ZERO=np.zeros(3)

def _vec(a):
    a=np.asarray(a,float)
    if a.shape!=(3,) or not np.isfinite(a).all():raise ValueError("finite 3-vector required")
    return a

def _unit(a):
    n=np.linalg.norm(a)
    if not n>1e-9:raise ValueError("degenerate camera basis")
    return a/n

def bounds(vertices):
    """Return (center, half extents) in an object's own frame; use actual enclosing geometry."""
    p=np.asarray(vertices,float)
    if p.ndim!=2 or p.shape[1]!=3 or not len(p) or not np.isfinite(p).all():
        raise ValueError("finite nonempty Nx3 vertices required")
    lo,hi=p.min(0),p.max(0)
    return (lo+hi)*.5,(hi-lo)*.5

def relative_frame(owner_R,owner_t,object_R,object_t):
    """Object -> rigid owner coordinates. Only use for proper rigid transforms."""
    a,b=np.asarray(owner_R,float),np.asarray(object_R,float)
    for r in (a,b):
        if r.shape!=(3,3) or not np.isfinite(r).all() or not np.allclose(r.T@r,_ID,rtol=0,atol=1e-8) or np.linalg.det(r)<0:
            raise ValueError("proper rigid frames required")
    return a.T@b,a.T@(_vec(object_t)-_vec(owner_t))

def _box(b,R,t):
    try:
        c,h=map(_vec,b);r=np.asarray(R,float);t=_vec(t)
        if r.shape!=(3,3) or not np.isfinite(r).all() or (h<0).any():return None
        return c,h,r,t
    except (TypeError,ValueError):return None

class Camera:
    """Perspective, Z-up, reciprocal-depth camera compatible with Studio's perspective raster path.
    FOV is vertical; near triangles are retained only if all three z > near.
    """
    def __init__(self,eye,target,fov,width,height,near=.075):
        e=_vec(eye).copy();target=_vec(target)
        if not (1<float(fov)<175 and int(width)==width and int(height)==height and 1<=width<=16384 and 1<=height<=16384 and np.isfinite(near) and near>0):
            raise ValueError("invalid camera dimensions, FOV or near plane")
        self.eye=e;self.fw=_unit(target-e);self.rt=_unit(np.cross(self.fw,[0.,0.,1.]));self.up=np.cross(self.rt,self.fw)
        self.width,self.height,self.near=int(width),int(height),float(near)
        self.foc=self.height/(2*np.tan(np.radians(float(fov))/2))
        kx=(self.width/2+5.01)/self.foc;ky=(self.height/2+5.01)/self.foc
        self.planes=np.array([self.fw,kx*self.fw+self.rt,kx*self.fw-self.rt,ky*self.fw+self.up,ky*self.fw-self.up])
        self.offsets=np.array([self.near,0.,0.,0.,0.])
        self.signature=(tuple(e),tuple(target),float(fov),self.width,self.height,self.near)
        for a in (self.eye,self.fw,self.rt,self.up,self.planes,self.offsets):a.setflags(write=False)
    def project(self,p):
        d=np.asarray(p,float)-self.eye;z=d@self.fw;s=np.maximum(z,self.near)
        q=np.c_[self.width/2+self.foc*(d@self.rt)/s,self.height/2-self.foc*(d@self.up)/s,1/s]
        return q,z
    def may_see(self,b,R=_ID,t=_ZERO):
        """Conservative frustum query. Unknown/invalid bounds remain eligible."""
        v=_box(b,R,t)
        if v is None:return True
        c,h,R,t=v;p=R@c+t;v=self.planes@(p-self.eye)+np.abs(self.planes@R)@h
        return not (np.isfinite(v).all() and (v<self.offsets-1e-8).any())
    def screen_bound(self,b,R=_ID,t=_ZERO):
        """Padded pixel rectangle (inclusive) and nearest possible inverse depth.
        Return None near the clipping plane or on uncertain/invalid bounds.
        """
        v=_box(b,R,t)
        if v is None:return None
        c,h,R,t=v;p=(c+_CORNERS*h)@R.T+t;q,z=self.project(p)
        if not np.isfinite(q).all() or z.min()<=self.near+max(.001,self.near*.01):return None
        # Clip in floating point first: avoid integer overflow on extreme coordinates.
        lo=np.maximum(np.floor(q[:,:2].min(0)-2),[0,0]);hi=np.minimum(np.ceil(q[:,:2].max(0)+2),[self.width-1,self.height-1])
        if (lo>hi).any():return None
        return (*map(int,lo),*map(int,hi),float(q[:,2].max()))

def geometry_key(vertices, faces, visibility_state):
    """Hash exact opaque source geometry plus caller-supplied visibility/geometry revision.
    Recompute after any blocker edit, door movement or wall visibility change, not per object.
    """
    p=np.ascontiguousarray(vertices,dtype='<f8');f=np.ascontiguousarray(faces,dtype='<i8')
    if not isinstance(visibility_state,str) or not visibility_state:raise ValueError("explicit nonempty opaque visibility state required")
    if p.ndim!=2 or p.shape[1]!=3 or f.ndim!=2 or f.shape[1]!=3 or not np.isfinite(p).all() or (len(f) and (f.min()<0 or f.max()>=len(p))):
        raise ValueError("invalid opaque mesh")
    h=hashlib.sha256()
    for a in (p,f):
        h.update(np.array(a.shape,dtype='<i8').tobytes());h.update(a.tobytes())
    h.update(visibility_state.encode('utf-8'));return h.hexdigest()

class VisibilityMap:
    """One conservative local depth mask; invalidation is explicit and fail-open.
    Use only for direct opaque rendering with matching projection/depth/near rules.
    """
    def __init__(self,camera_signature,key,depth):
        self.camera_signature=camera_signature;self.key=key;self.depth=np.ascontiguousarray(depth,np.float32);self.depth.setflags(write=False)
    @classmethod
    def build(cls,camera,vertices,faces,*,visibility_state,raster=None):
        """Rasterize only actual retained opaque triangles. Use the existing native depth-only path."""
        key=geometry_key(vertices,faces,visibility_state)
        p=np.asarray(vertices,float);f=np.asarray(faces,np.int64);q,z=camera.project(p)
        f=f[np.all(z[f]>camera.near,axis=1)]
        if len(f):
            sf=q[f];f=f[(sf[:,:,0].max(1)>=-5)&(sf[:,:,0].min(1)<=camera.width+5)&(sf[:,:,1].max(1)>=-5)&(sf[:,:,1].min(1)<=camera.height+5)]
        shape=(camera.height,camera.width)
        if not len(f):depth=np.full(shape,-np.inf,np.float32)
        else:
            if raster is None:
                from native import Raster
                raster=Raster()
            depth=np.asarray(raster(q,f,shape),np.float32)
            if depth.shape!=shape:raise ValueError("depth-only raster returned unexpected shape")
        # Erode one pixel, never enlarge blockers. Keep depth farther away than observed.
        depth=np.where(np.isfinite(depth),depth,-np.inf)
        pad=np.pad(depth,1,constant_values=-np.inf);h,w=shape
        dep=np.minimum.reduce([pad[y:y+h,x:x+w] for y in range(3) for x in range(3)])
        ok=np.isfinite(dep);dep[ok]-=np.maximum(1e-5,np.abs(dep[ok])*2e-4)
        return cls(camera.signature,key,dep)
    def valid_for(self,camera,current_key):
        return isinstance(current_key,str) and bool(current_key) and current_key==self.key and camera.signature==self.camera_signature and self.depth.shape==(camera.height,camera.width)
    def occluded(self,camera,b,*,current_key,R=_ID,t=_ZERO,direct_opaque=False):
        """True only for a fully blocked padded rectangle, with strict depth separation.
        Uncertain, near-plane, stale or unsupported requests are never rejected.
        """
        if not direct_opaque or not self.valid_for(camera,current_key):return False
        rect=camera.screen_bound(b,R,t)
        if rect is None:return False
        x0,y0,x1,y1,near=rect;margin=max(1e-5,near*2e-4)
        return bool(np.min(self.depth[y0:y1+1,x0:x1+1])>near+margin)

def submission(camera,b,R=_ID,t=_ZERO,*,visibility=None,current_key=None,direct_opaque=False):
    """Return 'submit', 'outside', or 'occluded' before expensive mesh construction.
    Pass direct_opaque=True only for a compatible direct camera pass; not shadow/reflection passes.
    """
    if not direct_opaque:return 'submit'
    if not camera.may_see(b,R,t):return 'outside'
    if visibility is not None and visibility.occluded(camera,b,current_key=current_key,R=R,t=t,direct_opaque=True):return 'occluded'
    return 'submit'
