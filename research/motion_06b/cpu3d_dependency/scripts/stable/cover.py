"""Cover: a layer with real thickness over any closed shape. Clothes, armour, a cushion, a tarp, barrel hoops, snow, a boot.

  body=Carrier([(p,f),(p2,f2)],step=.002)             # one or more closed meshes, what is being covered
  p,f=body.cover(where,gap=.002,thick=.006)           # where(x,y,z) > 0, in metres: the area that is covered
  body2=body.add((p,f))                               # the next layer lies on top of both, with conservative clearance; inspect for residual intersections

gap, thick: metres, a number or a function of (x,y,z): use a function for folds, quilting, padding, rivets.
bridge: metres; how wide a hollow the cover spans instead of following it (0 = skin tight, larger = stiffer or looser).
edge: extra thickness along every cut edge, like a hem, as (metres, width).
Loose cloth (tarp, cape, blanket, hanging skirt) is a different job: it falls. See drop(). """
import sys;import numpy as np
from scipy.ndimage import distance_transform_edt,gaussian_filter
import skin_join as SJ

def grid_shape(lo,hi,step):return np.maximum(np.ceil((hi-lo)/step).astype(int)+1,4)

class Carrier:
    def __init__(s,meshes,step=.002,band=.03,box=None,pad=None):
        """box: ((x0,y0,z0),(x1,y1,z1)) to work on one region only, faster and finer"""
        s.meshes=[SJ._solid(p,f,f'mesh {i+1}') for i,(p,f) in enumerate(meshes)];s.step=float(step);s.band=float(band);s.layer_count=0
        if not s.meshes or not np.isfinite([s.step,s.band]).all() or s.step<=0 or s.band<=0:raise ValueError('positive finite step and band and at least one closed carrier are required')
        pad=s.band+4*step if pad is None else pad
        if not np.isfinite(pad) or pad<=0:raise ValueError('positive finite padding required')
        A=np.concatenate([p for p,_ in s.meshes]);lo,hi=A.min(0)-pad,A.max(0)+pad
        if box is not None:lo=np.maximum(lo,box[0]);hi=np.minimum(hi,box[1])
        if not np.isfinite([lo,hi]).all() or np.any(hi<=lo):raise ValueError('invalid or empty carrier box')
        s.lo=lo;s.shape=grid_shape(lo,hi,step)
        if np.prod(s.shape.astype(float))>3.6e7:raise ValueError(f'Grid of {np.prod(s.shape.astype(float))/1e6:.0f} million cells is too big for ordinary memory: use a larger step, or a box around the part that gets covered')
        s.d=np.full(s.shape,s.band,'f4')
        for m in s.meshes:s._put(m)
    def _put(s,m):
        p,f=m;hi=s.lo+(s.shape-1)*s.step;t=p[f];near=((t.max(1)>s.lo-s.band)&(t.min(1)<hi+s.band)).all(1)                       # only triangles close to the box are measured
        inside=SJ._inside(p,f,s.lo,s.step,s.shape)
        if near.any():
            use,k=np.unique(f[near],return_inverse=True);e=int(np.ceil(s.band/s.step))+2;big=s.shape+2*e;v=np.full(s.shape,s.band,'f4')      # measured with a margin, otherwise the rim of the box is wrong
            box,d=SJ._distance(p[use],k.reshape(-1,3),s.lo-e*s.step,s.step,big,s.band);d=np.abs(d);a0=[max(q.start,e) for q in box];a1=[min(q.stop,e+n) for q,n in zip(box,s.shape)]
            if all(x<y for x,y in zip(a0,a1)):v[tuple(slice(x-e,y-e) for x,y in zip(a0,a1))]=d[tuple(slice(x-q.start,y-q.start) for x,y,q in zip(a0,a1,box))]
            del d
        else:v=np.full(s.shape,s.band,'f4')
        v[inside]*=-1;np.minimum(s.d,v,out=s.d)
    def add(s,*meshes):
        c=object.__new__(Carrier);c.__dict__.update(s.__dict__);c.d=s.d.copy();c.meshes=list(s.meshes)
        for m in meshes:m=SJ._solid(*m,'layer');c.meshes.append(m);c._put(m);c.layer_count+=1
        return c
    def axes(s):return [s.lo[i]+np.arange(s.shape[i])*s.step for i in range(3)]
    def xyz(s):
        a=[q.astype('f4') for q in s.axes()];return a[0][:,None,None],a[1][None,:,None],a[2][None,None,:]
    def bridged(s,w):
        """distance to the shape after hollows narrower than about 2*w are filled"""
        if not w:return s.d
        n=int(np.ceil(w/s.step))+1;D=np.pad(s.d,n,mode='edge');out=distance_transform_edt(D<w,sampling=s.step).astype('f4')  # how deep inside the shape grown by w
        sl=(slice(n,-n),)*3;e=w-out[sl];e=np.where(out[sl]<=0,np.maximum(s.d,w),e);return np.minimum(gaussian_filter(e,1.2),s.d+s.step*.0)
    def cover(s,where,gap=.001,thick=.003,bridge=0.,edge=None,round=.5,triangles=None,smooth=.8):
        X=s.xyz();val=lambda g:np.asarray(g(*X) if callable(g) else g,'f4');d=s.bridged(bridge);k=np.broadcast_to(val(where),tuple(s.shape)).astype('f4');t=np.broadcast_to(val(thick),tuple(s.shape));g=np.broadcast_to(val(gap),tuple(s.shape))
        if not np.isfinite(k).all() or not np.isfinite(t).all() or not np.isfinite(g).all() or np.any(g<0) or np.any(t<=0):raise ValueError('finite region, nonnegative gap and positive thickness required')
        # The sampled and smoothed surface may intrude by a fraction of a voxel.
        # A new cover over a previously generated layer must have a resolvable clearance.
        # Keep ordinary first-layer contact unchanged; explicit effective gap is recorded.
        requested=float(np.min(g));g=np.maximum(g,.75*s.step) if s.layer_count else g
        s.last_clearance={'requested_min_gap':requested,'effective_min_gap':float(np.min(g)),'layer_count':s.layer_count}
        if edge:
            if len(edge)!=2 or not np.isfinite(edge).all() or edge[0]<0 or edge[1]<=0:raise ValueError('positive hem width and nonnegative extra thickness required')
            t=t+edge[0]*np.exp(-(np.clip(k,0,None)/edge[1])**2)
        active=(k>0)&(np.abs(d)<s.band*.9)
        if np.any(active & ((g+t)>s.band-1.5*s.step)):raise ValueError('cover exceeds measured distance band; enlarge carrier band')
        if float(np.min(t[(k>0)&(np.abs(d)<s.band*.9)],initial=9))<1.9*s.step:raise ValueError(f'Cover thinner than the grid can show: thick must be at least {1.9*s.step:.4f} m, or use a smaller step')
        r=np.minimum(t*.5*round*2,t*.5);h=np.abs(d-g-t*.5)-t*.5+r;w=-k+r;del k,t,g,d;V=np.hypot(np.maximum(h,0),np.maximum(w,0))-r;V+=np.minimum(np.maximum(h,w),0);del h,w       # a slab with rounded edges
        return s._mesh(gaussian_filter(V,.55),triangles,smooth)
    def _mesh(s,V,triangles,smooth):
        import vtk;from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
        V=np.asarray(V,'f4')
        for a in range(3):
            v=np.moveaxis(V,a,0)
            for q in(0,1,-1,-2):v[q]=np.maximum(v[q],s.step)                                                                                              # closed where the box ends
        if not (V<0).any():raise ValueError('Nothing is covered: where() is never positive close to the shape')
        q=np.abs(V)<.02*s.step;V[q]=np.where(V[q]<0,-.02,.02)*s.step;im=vtk.vtkImageData();im.SetDimensions(*[int(i) for i in s.shape]);im.SetOrigin(*s.lo);im.SetSpacing(*(s.step,)*3);im.GetPointData().SetScalars(numpy_to_vtk(V.transpose(2,1,0).ravel(),deep=1))
        def take(o):return vtk_to_numpy(o.GetPoints().GetData()).astype(float),vtk_to_numpy(o.GetPolys().GetConnectivityArray()).reshape(-1,3).astype(np.int64)
        m=vtk.vtkFlyingEdges3D();m.SetInputData(im);m.SetValue(0,0.);m.ComputeNormalsOff();c=vtk.vtkCleanPolyData();c.SetInputConnection(m.GetOutputPort());c.PointMergingOff();k=vtk.vtkPolyDataConnectivityFilter();k.SetInputConnection(m.GetOutputPort());k.SetExtractionModeToAllRegions();k.Update();n=vtk_to_numpy(k.GetRegionSizes());keep=np.flatnonzero(n>.02*n.max());s.crumbs=len(n)-len(keep)
        k.SetExtractionModeToSpecifiedRegions();[k.AddSpecifiedRegion(int(q)) for q in keep];c=vtk.vtkCleanPolyData();c.SetInputConnection(k.GetOutputPort());c.PointMergingOff();c.Update();raw=c.GetOutput()
        w=vtk.vtkWindowedSincPolyDataFilter();w.SetInputData(raw);w.SetNumberOfIterations(int(12*smooth)+1);w.SetPassBand(.12);w.NonManifoldSmoothingOn();w.NormalizeCoordinatesOn();w.Update();full=w.GetOutput();cand=[]
        if triangles and full.GetNumberOfPolys()>triangles:q=vtk.vtkDecimatePro();q.SetInputData(full);q.PreserveTopologyOn();q.SplittingOff();q.BoundaryVertexDeletionOff();q.SetTargetReduction(1-triangles/full.GetNumberOfPolys());q.Update();cand.append(q.GetOutput());q=vtk.vtkQuadricDecimation();q.SetInputData(full);q.SetTargetReduction(1-triangles/full.GetNumberOfPolys());q.Update();cand.append(q.GetOutput())
        for o in cand+[full,raw]:                                                                                                                             # never hand back a torn cover: rather more triangles, rather less smoothing
            p,f=take(o);u,i=np.unique(np.round(p,6),axis=0,return_inverse=True);g=i.ravel()[f];g=g[(g[:,0]!=g[:,1])&(g[:,1]!=g[:,2])&(g[:,0]!=g[:,2])]
            if SJ.valid_surface(u,g):break
        else:raise ValueError('The cover is torn: it is too thin or too close to itself for this grid. Use a smaller step or more thickness')
        p,f=u,g;t=p[f]
        if (t[:,0]*np.cross(t[:,1],t[:,2])).sum()<0:f=f[:,::-1]
        return p,f
    def depth(s,p):
        """how far points are outside (+) or inside (-) the shape, metres, limited to the band"""
        from scipy.ndimage import map_coordinates
        return map_coordinates(s.d,((np.asarray(p,float)-s.lo)/s.step).T,order=1,mode='nearest')

def drop(carrier,sheet,pinned=None,thick=.004,steps=260,floor=0.,rub=.6,stiff=.25,settle=3,film=None,small=8):
    """Loose cloth: a sheet that falls on the carrier under gravity and stays where it is pinned.
    sheet: rows x columns x 3 points, at rest size (a flat sheet above the thing, or a cape hanging from the shoulders). pinned: True where it is held.
    stiff: 0 silk .. 1 heavy canvas. rub: 0 slides off .. 1 grips. The carrier's band should be at least 3 x thick. steps: sixtieths of a second. small: tiny steps inside each one; more keeps thin things from being jumped over and cloth from stretching. film: a list that gets the cloth after every 1/60 second. Returns a closed mesh with thickness and the fallen points."""
    from scipy.ndimage import map_coordinates
    x=np.array(sheet,float)
    if x.ndim!=3 or x.shape[2]!=3 or min(x.shape[:2])<2 or not np.isfinite(x).all():raise ValueError('sheet must be a finite grid of at least 2x2 points')
    if not np.isfinite([thick,floor,rub,stiff]).all() or thick<=0 or not 0<=rub<=1 or not 0<=stiff<=1 or not isinstance(steps,int) or steps<1 or not isinstance(small,int) or small<1 or not isinstance(settle,int) or settle<1:raise ValueError('invalid cloth parameters')
    m,n=x.shape[:2];hold=np.zeros((m,n),bool) if pinned is None else np.asarray(pinned,bool)
    if hold.shape!=(m,n):raise ValueError('pin mask must match sheet grid')
    w=(~hold).astype(float)[...,None];old=x.copy();home=x.copy();links=[]
    for (a,b),k in (((1,0),1.),((0,1),1.),((1,1),.7),((1,-1),.7),((2,0),stiff),((0,2),stiff)):
        for par in range(2 if max(abs(a),abs(b))==1 else 4):                                                     # neighbours in turns, so that no point is moved twice at once
            I,J=np.meshgrid(np.arange(m-a),np.arange(max(0,-b),n-max(0,b)),indexing='ij');q=((I if a else J)//(1 if max(abs(a),abs(b))==1 else 1))%(2 if max(abs(a),abs(b))==1 else 4)==par;I,J=I[q],J[q]
            if len(I):links.append((I,J,I+a,J+b,np.linalg.norm(home[I,J]-home[I+a,J+b],axis=1),k))
    g=np.array([0,0,-9.8])*(1/60./small)**2;lo=carrier.lo;st=carrier.step;hi=np.array(carrier.shape)-1.001;gap=thick*.5+max(st*.6,.0035);grad=[np.gradient(carrier.d,axis=a).astype('f4') for a in range(3)]
    def near(y):
        c=(y-lo)/st;ok=((c>=0)&(c<=hi)).all(1);d=np.full(len(c),9.);d[ok]=map_coordinates(carrier.d,c[ok].T,order=1);h=np.flatnonzero(ok&(d<gap));N=np.stack([map_coordinates(q,c[h].T,order=1) for q in grad],1);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9);return h,N*(gap-d[h])[:,None]
    def inner(x):
        I=slice(None,-1);O=slice(1,None);corner=((I,I),(O,I),(I,O),(O,O));bad=np.zeros(x.shape[:2],bool)
        for ws in ((.25,.25,.25,.25),(.5,.5,0,0),(.5,0,.5,0),(1,0,0,0),(0,0,0,1),(.6,.15,.15,.1),(.1,.15,.15,.6),(.15,.6,.1,.15),(.15,.1,.6,.15)):
            y=sum(k*x[q] for k,q in zip(ws,corner));c=(y.reshape(-1,3)-lo)/st;ok=((c>=0)&(c<=hi)).all(1);d=np.full(len(c),9.);d[ok]=map_coordinates(carrier.d,c[ok].T,order=1);h=(d<gap*.25).reshape(y.shape[:2])
            for q in corner:bad[q]|=h
        return bad
    def push(x):
        I=slice(None,-1);O=slice(1,None);corner=((I,I),(O,I),(I,O),(O,O))
        for ws in ((.25,.25,.25,.25),(.6,.15,.15,.1),(.1,.15,.15,.6),(.15,.6,.1,.15),(.15,.1,.6,.15)):                       # also inside every square, so that sharp corners can not slip between the points
            y=sum(k*x[q] for k,q in zip(ws,corner));h,D=near(y.reshape(-1,3))
            if len(h):
                M=np.zeros((y.shape[0]*y.shape[1],3));M[h]=D;M=M.reshape(y.shape);ss=sum(k*k for k in ws)
                for k,q in zip(ws,corner):x[q]+=M*k/ss*.5
        c=(x.reshape(-1,3)-lo)/st;ok=((c>=0)&(c<=hi)).all(1);d=np.full(len(c),9.);d[ok]=map_coordinates(carrier.d,c[ok].T,order=1);h=ok&(d<gap)
        touch=ok&(d<gap+st*.8)                                                                                          # a hair above still counts as touching, otherwise the grip is lost and the cloth creeps off
        if h.any():
            N=np.stack([map_coordinates(q,c[h].T,order=1) for q in grad],1);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9);y=x.reshape(-1,3);y[h]+=N*(gap-d[h])[:,None];x=y.reshape(x.shape)
        low=x[...,2]<floor+thick*.5;x[...,2]=np.where(low,floor+thick*.5,x[...,2]);return x,touch.reshape(m,n)|low
    held=np.zeros((m,n),bool);spot=x.copy()
    for tick in range(steps*small):
        t=tick//small;v=(x-old)*(.985 if t<steps*.7 else .92)**(1/small);l=np.linalg.norm(v,axis=2,keepdims=True);v=v*np.minimum(1,.9*gap/np.maximum(l,1e-9)) if tick else v;old=x.copy();x=x+(v+g)*w
        for _ in range(settle):
            for I,J,K,L,r,k in links:
                e=x[K,L]-x[I,J];l=np.linalg.norm(e,axis=1);wa,wb=w[I,J,0],w[K,L,0];q=(k*(l-r)/np.maximum(l*(wa+wb),1e-9)*((wa+wb)>0))[:,None]*e;x[I,J]+=q*wa[:,None];x[K,L]-=q*wb[:,None]
            x,hit=push(x);x,hit=push(x);held&=hit;spot=np.where((hit&~held)[...,None],x,spot);held|=hit                    # canvas grips: a touching point stays on its spot until it is pulled hard
            e=x-spot;l=np.linalg.norm(e,axis=2,keepdims=True);slip=.02*rub/small;spot=np.where(held[...,None]&(l>slip),x-e/np.maximum(l,1e-9)*slip,spot);x=np.where(held[...,None]&(l<=slip),spot+e*.05,x)
        for _ in range(4):                                                                                       # nothing may stay inside: such a square goes back to where it was, so a thin post can not slip through
            back=inner(x)
            if not back.any():break
            x=np.where(back[...,None],old,x)
        x=np.where(hold[...,None],home,x);old=np.where(hit[...,None],x,old)
        if film is not None and (tick+1)%small==0:film.append(x.copy())
    return (*shell(x,thick),x)

def shell(x,thick):
    """a sheet of points made into a closed mesh with thickness"""
    m,n=x.shape[:2]
    N=np.cross(np.gradient(x,axis=0),np.gradient(x,axis=1));N/=np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-9);a=(x+N*thick/2).reshape(-1,3);b=(x-N*thick/2).reshape(-1,3);i,j=(q.ravel() for q in np.meshgrid(np.arange(m-1),np.arange(n-1),indexing='ij'));k=i*n+j;f=np.r_[np.c_[k,k+n,k+n+1],np.c_[k,k+n+1,k+1]];M=m*n
    rim=np.r_[np.arange(n),np.arange(1,m)*n+n-1,(m-1)*n+np.arange(n-2,-1,-1),np.arange(m-2,0,-1)*n];r2=np.roll(rim,-1);f=np.r_[f,f[:,::-1]+M,np.c_[rim,r2,r2+M],np.c_[rim,r2+M,rim+M]];p=np.r_[a,b];q=p[f]
    if (q[:,0]*np.cross(q[:,1],q[:,2])).sum()<0:f=f[:,::-1]
    return p,f

def covered(thing,cover,above=True):
    """share of the thing's upward facing points that have the cover over them. pokes() alone is not enough: a tarp lying on the floor pokes nowhere"""
    import vtk;from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
    p,f=SJ._solid(*thing,'thing');n=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]);A=np.linalg.norm(n,axis=1);k=n[:,2]>.7*A;c=p[f[k]].mean(1);r=np.random.default_rng(0)
    if len(c)>0:i=r.choice(np.flatnonzero(k),600,p=A[k]/A[k].sum());u=np.sort(r.random((600,2)),1);w=np.c_[u[:,0],u[:,1]-u[:,0],1-u[:,1]];c=(p[f[i]]*w[:,:,None]).sum(1)
    q,g=cover;d=vtk.vtkPolyData();a=vtk.vtkPoints();a.SetData(numpy_to_vtk(np.asarray(q,float),deep=1));d.SetPoints(a);e=vtk.vtkCellArray();e.SetCells(len(g),numpy_to_vtkIdTypeArray(np.c_[np.full(len(g),3),g].astype(np.int64).ravel(),deep=1));d.SetPolys(e);T=vtk.vtkOBBTree();T.SetDataSet(d);T.BuildLocator();o=vtk.vtkPoints();h=0
    for x in c:o.Reset();T.IntersectWithLine(x,x+[0,0,max(.5,float(np.max(q[:,2])-x[2]+.01))],o,None);h+=o.GetNumberOfPoints()>0
    return h/max(len(c),1)

def pokes(inner,outer,base=None,limit=.0005,look=.03):
    """Does a lower layer stick out through a higher one? Shoots from each inner point outwards: it should meet the outer layer, not start beyond it.
    base: the Carrier both lie on; needed when the inner one is itself a cover.
    Returns (number of points outside, worst metres, their middle)."""
    import vtk;from vtk.util.numpy_support import numpy_to_vtk
    from textured import smooth_normals
    p,f=SJ._solid(*inner,'inner');n=smooth_normals(p,f);q,g=SJ._solid(*outer,'outer')
    if base is not None:                                                                    # outwards means away from what is underneath, not the cloth's own two faces
        G=np.stack([base.depth(p+np.eye(3)[k]*base.step*2)-base.depth(p-np.eye(3)[k]*base.step*2) for k in range(3)],1);n=G/np.maximum(np.linalg.norm(G,axis=1,keepdims=True),1e-9)
    d=vtk.vtkPolyData();a=vtk.vtkPoints();a.SetData(numpy_to_vtk(q,deep=1));d.SetPoints(a);c=vtk.vtkCellArray();from_=np.c_[np.full(len(g),3),g].astype(np.int64);from vtk.util.numpy_support import numpy_to_vtkIdTypeArray;c.SetCells(len(g),numpy_to_vtkIdTypeArray(from_.ravel(),deep=1));d.SetPolys(c);T=vtk.vtkOBBTree();T.SetDataSet(d);T.BuildLocator();bad=[];o=vtk.vtkPoints()
    lo,hi=q.min(0)-look,q.max(0)+look;idx=np.flatnonzero(((p>lo)&(p<hi)).all(1))
    if len(idx)>40000:idx=idx[::len(idx)//40000+1]
    for i in idx:
        o.Reset();T.IntersectWithLine(p[i],p[i]-n[i]*look,o,None);b=o.GetNumberOfPoints()
        if not b:continue
        e=np.linalg.norm(np.array(o.GetPoint(0))-p[i]);o.Reset();T.IntersectWithLine(p[i]+n[i]*1e-5,p[i]+n[i]*look,o,None)
        if o.GetNumberOfPoints()==0 and e>limit:bad.append((i,e))
    if not bad:return 0,0.,None
    b=np.array(bad);return len(b),float(b[:,1].max()),p[b[:,0].astype(int)].mean(0)
