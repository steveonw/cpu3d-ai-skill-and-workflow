"""Optional geometry-based static flat-floor map (CPU3D Hybrid v2.4).
Claude's original triangle raster; steveonw-directed solid fill, exact lookup,
measured clearance and persistence repairs. Existing FootprintRouter A* unchanged.
"""
import hashlib,math
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scene_assembly import FootprintRouter

def mesh_digest(meshes,bounds,cell,low,high):
    h=hashlib.sha256(np.asarray([*bounds,cell,low,high],dtype='<f8').tobytes())
    for p,f in meshes:
        for a,d in [(p,'<f8'),(f,'<i8')]:
            b=np.ascontiguousarray(a,dtype=d)
            h.update(np.asarray(b.shape,dtype='<i8').tobytes());h.update(b.tobytes())
    return h.hexdigest()

def solid_components(p,f):
    # Weld equal positions (loft/hard surface may duplicate seam vertices).
    v,inv=np.unique(np.round(np.asarray(p,float),decimals=8),axis=0,return_inverse=True)
    f=inv[np.asarray(f,int)];f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,2]!=f[:,0])]
    if not len(f):return [],0
    e=np.sort(np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]])),axis=1)
    row,col=e.T;g=coo_matrix((np.ones(len(row)),(row,col)),shape=(len(v),len(v)))
    _,labels=connected_components(g,directed=False)
    closed=[];opened=0
    for lab in np.unique(labels[f[:,0]]):
        ft=f[labels[f[:,0]]==lab]
        edges=np.sort(np.concatenate((ft[:,[0,1]],ft[:,[1,2]],ft[:,[2,0]])),axis=1)
        _,cnt=np.unique(edges,axis=0,return_counts=True)
        if (cnt==2).all():closed.append(v[ft])
        else:opened+=1
    return closed,opened

def fill_slice(g,t,lo,cell,z):
    # An infinitesimal offset avoids exact vertex-plane ambiguity. The slice
    # contributes solid interiors; original surface samples remain unchanged.
    z=float(z)+1e-8
    t=t[(t[:,:,2].min(1)<z)&(t[:,:,2].max(1)>z)]
    if not len(t):return
    seg=[]
    for tri in t:
        pts=[]
        for a,b in zip(tri,np.roll(tri,-1,axis=0)):
            if (a[2]<=z<b[2]) or (b[2]<=z<a[2]):
                u=(z-a[2])/(b[2]-a[2]);pts.append((a+(b-a)*u)[:2])
        if len(pts)==2:seg.append(pts)
    if not seg:return
    a,b=np.asarray(seg).transpose(1,0,2)
    ymin,ymax=min(a[:,1].min(),b[:,1].min()),max(a[:,1].max(),b[:,1].max())
    # Rows at cell centers, half-open edge rule; parity retains real holes.
    for j in range(max(0,int(np.floor((ymin-lo[1])/cell))),min(g.shape[1],int(np.ceil((ymax-lo[1])/cell)))):
        y=lo[1]+(j+.5)*cell
        m=((a[:,1]<=y)&(y<b[:,1]))|((b[:,1]<=y)&(y<a[:,1]))
        if not m.any():continue
        aa,bb=a[m],b[m];xs=np.sort(aa[:,0]+(y-aa[:,1])*(bb[:,0]-aa[:,0])/(bb[:,1]-aa[:,1]))
        if len(xs)%2:raise ValueError('odd slice crossings on closed component')
        for a0,b0 in zip(xs[::2],xs[1::2]):
            i=max(0,int(np.ceil((a0-lo[0])/cell-.5)));k=min(g.shape[0],int(np.ceil((b0-lo[0])/cell-.5)))
            if k>i:g[i:k,j]=True

class FastGridRouter(FootprintRouter):
    """Same planner, exact occupied-cell AABB fallback where bounds are uncertain."""
    def __init__(self,domain,solid,cell,rects):
        super().__init__(domain,.4);self._sealed=False;self.solid=np.asarray(solid,bool);self.cell=float(cell)
        self.lo=self.domain[:2];self.n=self.solid.shape;self.diag=math.sqrt(2)*self.cell
        self.dist=distance_transform_edt(~self.solid)*self.cell if self.solid.any() else np.full(self.n,np.inf)
        for i,(a,b,c,d) in enumerate(rects):self.add_box(f'floor {i}',np.r_[self.lo,self.lo]+np.array([a,b,c,d])*cell)
        self.quick_clear=0;self.quick_hit=0;self.exact_queries=0;self._sealed=True
        self.dist.setflags(write=False)
    def add_box(self,name,bounds):
        if getattr(self,'_sealed',False):raise ValueError('immutable floor map; rebuild when geometry changes')
        return super().add_box(name,bounds)
    def add_circle(self,name,center,radius):
        if getattr(self,'_sealed',False):raise ValueError('immutable floor map; rebuild when geometry changes')
        return super().add_circle(name,center,radius)
    def blocked(self,p,radius,method='hash'):
        # For a cell center, EDT gives distance to the nearest occupied cell
        # center. Arbitrary query point differs by at most half a diagonal;
        # nearest cell square differs by at most another half diagonal.
        try:x,y=p;r=float(radius)
        except Exception:return super().blocked(p,radius,method)
        if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(r) and r>=0):return super().blocked(p,radius,method)
        xa,ya,xb,yb=self.domain
        if x-r<xa or y-r<ya or x+r>xb or y+r>yb:return True
        i=int(math.floor((x-xa)/self.cell));j=int(math.floor((y-ya)/self.cell))
        if not(0<=i<self.n[0] and 0<=j<self.n[1]):return super().blocked(p,radius,method)
        d=self.dist[i,j]
        # Roundoff slack keeps comparisons conservative.
        if d>r+self.diag+1e-10:
            self.quick_clear+=1;return False
        if d+self.diag*.5<r-1e-10:
            self.quick_hit+=1;return True
        self.exact_queries+=1
        return super().blocked(p,radius,method)

class FloorMap:
    def __init__(self,meshes,bounds,cell=.05,low=.10,high=1.75,fast=True):
        bounds=np.asarray(bounds,float)
        if bounds.shape!=(4,) or not np.isfinite(bounds).all() or not math.isfinite(low) or not math.isfinite(high):raise ValueError('bad bounds or height band')
        self.cell=float(cell);self.lo=np.asarray(bounds[:2],float);size=np.asarray(bounds[2:],float)-self.lo
        if not np.isfinite(size).all() or (size<=0).any() or not math.isfinite(cell) or cell<=0 or not low<high:raise ValueError('bad bounds/cell/height band')
        self.n=np.maximum(1,np.ceil(size/cell-1e-10).astype(int));self.bounds=np.asarray(bounds,float);self.low=low;self.high=high
        # Enforce exact tiling to prevent map bounds extending outside room.
        if not np.allclose(size,self.n*cell,atol=1e-8,rtol=0):raise ValueError('candidate requires bounds aligned with cell size')
        meshes=list(meshes)
        for p,f in meshes:
            p,f=np.asarray(p),np.asarray(f)
            if p.ndim!=2 or p.shape[1]!=3 or f.ndim!=2 or f.shape[1]!=3 or not np.isfinite(p).all() or not np.issubdtype(f.dtype,np.integer) or (f.size and (f.min()<0 or f.max()>=len(p))):raise ValueError('expected finite XYZ vertices and integer triangle indices')
        self.signature=mesh_digest(meshes,bounds,cell,low,high)
        g=np.zeros(self.n,bool);self.closed_components=0;self.open_components=0
        for p,f in meshes:
            t=np.asarray(p,float)[np.asarray(f)];t=t[(t[:,:,2].max(1)>low)&(t[:,:,2].min(1)<high)]
            if not len(t):continue
            # Original surface sampling; chunk long triangles to bound temporary memory.
            k=np.maximum(1,np.ceil(np.linalg.norm(t-np.roll(t,1,1),axis=2).max(1)/(cell*.6)).astype(int))
            for m in np.unique(k):
                u,v=np.meshgrid(np.arange(m+1),np.arange(m+1));w=u+v<=m
                u=u[w][None,:,None]/m;v=v[w][None,:,None]/m;qs=t[k==m]
                batch=max(1,150000//len(u[0]))
                for j in range(0,len(qs),batch):
                    q=qs[j:j+batch];s=(q[:,:1]+u*(q[:,1]-q[:,0])[:,None]+v*(q[:,2]-q[:,0])[:,None]).reshape(-1,3)
                    s=s[(s[:,2]>low)&(s[:,2]<high)]
                    i=np.floor((s[:,:2]-self.lo)/cell).astype(int);i=i[((i>=0)&(i<self.n)).all(1)];g[i[:,0],i[:,1]]=True
            # Fill solid cross-sections at the height band faces for each closed component.
            solids,opened=solid_components(p,f);self.closed_components+=len(solids);self.open_components+=opened
            for closed in solids:
                fill_slice(g,closed,self.lo,cell,low);fill_slice(g,closed,self.lo,cell,high)
        self._finish(g,fast)
    def _rects(self,g):
        # Original deterministic merge of adjacent occupied squares.
        g=g.copy();out=[]
        for i,j in np.argwhere(g):
            if not g[i,j]:continue
            b=j+1;a=i+1
            while b<self.n[1] and g[i,b]:b+=1
            while a<self.n[0] and g[a,j:b].all():a+=1
            g[i:a,j:b]=False;out.append((i,j,a,b))
        return out
    def square(self,xy):
        return tuple(np.clip(np.floor((np.asarray(xy,float)[:2]-self.lo)/self.cell).astype(int),0,self.n-1))
    def space(self,xy):
        """Approximate grid-center distance; use router.blocked for actual clearance."""
        return float(self.room[self.square(xy)])
    def _finish(self,g,fast):
        self.solid=np.asarray(g,bool).copy();self.solid.setflags(write=False)
        self.room=distance_transform_edt(~np.pad(self.solid,1,constant_values=True))[1:-1,1:-1]*self.cell
        self.room.setflags(write=False);self.boxes=self._rects(self.solid)
        self.router=FastGridRouter(self.bounds,self.solid,self.cell,self.boxes) if fast else FootprintRouter(self.bounds,.4)
        if not fast:
            for k,(a,b,c,d) in enumerate(self.boxes):self.router.add_box(f'floor {k}',np.r_[self.lo,self.lo]+np.array([a,b,c,d])*self.cell)
    def save(self,path):
        np.savez_compressed(path,solid=self.solid,bounds=self.bounds,cell=self.cell,low=self.low,high=self.high,signature=self.signature,closed=self.closed_components,opened=self.open_components,format_version=1)
    @classmethod
    def load(cls,path,expected_signature,fast=True):
        with np.load(path,allow_pickle=False) as data:
            if int(data['format_version'])!=1 or str(data['signature'])!=expected_signature:raise ValueError('stale or incompatible floor map: rebuild')
            obj=object.__new__(cls);obj.bounds=data['bounds'];obj.lo=obj.bounds[:2];obj.cell=float(data['cell']);obj.low=float(data['low']);obj.high=float(data['high'])
            obj.signature=str(data['signature']);obj.closed_components=int(data['closed']);obj.open_components=int(data['opened']);g=data['solid'];obj.n=np.array(g.shape)
            if g.ndim!=2 or g.dtype!=np.bool_ or obj.bounds.shape!=(4,) or not np.isfinite(obj.bounds).all() or not math.isfinite(obj.cell) or obj.cell<=0 or not np.allclose(obj.bounds[2:]-obj.lo,obj.n*obj.cell,atol=1e-8,rtol=0):raise ValueError('invalid map bounds or cells')
        obj._finish(g,fast);return obj

    def route(self,start,goal,*,radius=.29,step=.14,sample=.035,corner=.08,snap_goal=False,max_nodes=16000):
        """Measured actor radius, exact endpoint by default; optional bounded
        closest-reachable approximation, with explicit short_by. No silent
        start movement or automatic body shrinkage."""
        from scipy.ndimage import label
        from motion_adaptive import round_path
        a,b=np.asarray(start,float),np.asarray(goal,float)
        if a.shape!=(2,) or b.shape!=(2,) or not np.isfinite([a,b]).all() or not math.isfinite(radius) or radius<=0:raise ValueError('invalid route inputs')
        if self.router.blocked(a,radius):raise ValueError('start is blocked: reposition actor explicitly')
        def attempt(q):
            if self.router.blocked(q,radius):return None
            if np.linalg.norm(a-q)<1e-9:
                raw=np.array([a,q]);out=raw.copy()
            else:
                raw,info=self.router.plan(a,q,radius=radius,step=step,sample=sample,max_nodes=max_nodes)
                if raw is None:return None
                out=round_path(raw,corner)
                if not all(self.router.line_clear(x,y,radius,sample=min(sample,.025)) for x,y in zip(out[:-1],out[1:])):
                    out=raw
                    if not all(self.router.line_clear(x,y,radius,sample=min(sample,.025)) for x,y in zip(out[:-1],out[1:])):return None
            d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(out,axis=0),axis=1))]
            return dict(start=a,goal=q,path=out,dist=d,length=float(d[-1]),body=radius,short_by=float(np.linalg.norm(q-b)),snapped=bool(np.linalg.norm(q-b)>1e-8))
        exact=attempt(b)
        if exact is not None:return exact
        if not snap_goal:raise ValueError('exact destination unreachable')
        # Restrict candidate goals to a conservative connected component if
        # available; final router check is authoritative. Cap to 14 actual
        # attempts and report approximation instead of claiming exact nearest.
        lab,_=label(self.room>radius);k=lab[self.square(a)];allowed=(lab==k) if k else (lab>0)
        xs=self.lo+(np.argwhere(allowed)+.5)*self.cell
        tried=[]
        for q in xs[np.argsort(np.linalg.norm(xs-b,axis=1))]:
            if self.router.blocked(q,radius) or any(np.linalg.norm(q-v)<.15 for v in tried):continue
            tried.append(q);out=attempt(q)
            if out is not None:return out
            if len(tried)>=14:break
        raise ValueError('no reachable candidate near destination')
