"""Joins overlapping closed parts into one smooth closed skin: a body, an animal, a glove, a soft toy. No Blender needed; uses VTK like carve.py.

  parts.grp('Skin'); parts.add(...); parts.add(...)          # torso, arms, legs, fingers: closed parts that overlap a little
  import skin_join
  skin_join.join_group('Skin',(205,170,150),blend={'finger':.001,'toe':.001,'*':.012}, source_path='skin-source.npz')

blend is how softly a part flows into the rest, in metres. Look-up is by the category given to parts.add. Use a small value for fingers and toes
so that they stay apart, a larger one for shoulders and hips. Only the joined group changes; everything else keeps its exact geometry.
"""
from pathlib import Path
import json
import numpy as np
from scipy.ndimage import binary_fill_holes,distance_transform_edt
from scipy.spatial import cKDTree
import parts

def _solid(p,f,label):
    p=np.asarray(p,float);f=np.asarray(f)
    if p.ndim!=2 or p.shape[1]!=3 or not len(p) or not np.isfinite(p).all():raise ValueError(f'{label}: invalid vertices')
    if f.ndim!=2 or f.shape[1]!=3 or not len(f) or f.dtype.kind not in 'iu' or f.min()<0 or f.max()>=len(p):raise ValueError(f'{label}: invalid triangle indices')
    u,i=np.unique(np.round(p,6),axis=0,return_inverse=True);f=i.ravel()[f]
    f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
    if not closed(f):raise ValueError(f'{label}: expected exactly two faces per edge after welding; cap open ends and remove duplicate/non-manifold faces.')
    if len(np.unique(np.sort(f,axis=1),axis=0))!=len(f):raise ValueError(f'{label}: duplicate triangles')
    q=u[f]
    if (np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)==0).any():raise ValueError(f'{label}: zero-area triangles')
    return u,f

def _inside(p,f,o,step,n):
    """Which grid points lie inside, by counting surface crossings with their direction along Z. Parts that fold over themselves stay solid."""
    q=(p-o)/step-[.5e-4*np.pi,.5e-4*np.e,0];t=q[f];a,b,c=t[:,0],t[:,1],t[:,2];D=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]);lo=np.maximum(np.ceil(t[:,:,:2].min(1)),0).astype(int);hi=np.minimum(np.floor(t[:,:,:2].max(1)),n[:2]-1).astype(int);m=np.maximum(hi-lo+1,0);z=np.where(np.abs(D)<1e-14,0,m[:,0]*m[:,1]);T=np.repeat(np.arange(len(f)),z);r=np.arange(len(T))-np.repeat(np.cumsum(z)-z,z);x=lo[T,0]+r%np.maximum(m[T,0],1);y=lo[T,1]+r//np.maximum(m[T,0],1)
    u=((x-a[T,0])*(c[T,1]-a[T,1])-(y-a[T,1])*(c[T,0]-a[T,0]))/D[T];v=((b[T,0]-a[T,0])*(y-a[T,1])-(b[T,1]-a[T,1])*(x-a[T,0]))/D[T];k=(u>=0)&(v>=0)&(u+v<=1);T,x,y,u,v=T[k],x[k],y[k],u[k],v[k];h=np.clip(np.ceil(a[T,2]+u*(b[T,2]-a[T,2])+v*(c[T,2]-a[T,2])),0,n[2]).astype(int);W=np.zeros((n[0],n[1],n[2]+1),np.int16);np.add.at(W,(x,y,h),np.where(D[T]>0,-1,1).astype(np.int16));return W.cumsum(2)[:,:,:-1]!=0

def _to_triangle(x,a,b,c):
    """Distance from points to one triangle each (Ericson, Real-Time Collision Detection)."""
    ab,ac,ap=b-a,c-a,x-a;dot=lambda u,v:(u*v).sum(1);d1,d2=dot(ab,ap),dot(ac,ap);bp=x-b;d3,d4=dot(ab,bp),dot(ac,bp);cp=x-c;d5,d6=dot(ab,cp),dot(ac,cp);va,vb,vc=d3*d6-d5*d4,d5*d2-d1*d6,d1*d4-d3*d2
    s=np.where(np.abs(va+vb+vc)<1e-30,1e-30,va+vb+vc);q=a+ab*(vb/s)[:,None]+ac*(vc/s)[:,None];safe=lambda n,m:(n/np.where(np.abs(m)<1e-30,1e-30,m))[:,None]
    for k,y in ((( va<=0)&(d4-d3>=0)&(d5-d6>=0),b+(c-b)*safe(d4-d3,(d4-d3)+(d5-d6))),((vb<=0)&(d2>=0)&(d6<=0),a+ac*safe(d2,d2-d6)),((vc<=0)&(d1>=0)&(d3<=0),a+ab*safe(d1,d1-d3)),((d6>=0)&(d5<=d6),c),((d3>=0)&(d4<=d3),b),((d1<=0)&(d2<=0),a)):q=np.where(k[:,None],y,q)
    return np.linalg.norm(x-q,axis=1)

def _distance(p,f,lo,step,shape,band):
    """Signed distance to one closed part on its own piece of the grid: slices and values, negative inside, cut off at the band."""
    a=np.maximum(np.floor((p.min(0)-lo-band)/step).astype(int)-1,0);b=np.minimum(np.ceil((p.max(0)-lo+band)/step).astype(int)+2,shape);n=b-a;o=lo+a*step
    inside=_inside(p,f,o,step,n)
    t=p[f];k=np.maximum(1,np.ceil(np.linalg.norm(np.stack([t[:,1]-t[:,0],t[:,2]-t[:,1],t[:,0]-t[:,2]],1),axis=2).max(1)/step).astype(int));P=[];F=[]
    for m in np.unique(k):
        j=np.nonzero(k==m)[0];u,v=np.meshgrid(np.arange(m+1),np.arange(m+1));g=u+v<=m;w=np.c_[u[g],v[g]]/m;P.append((t[j,0,None]+w[None,:,:1]*(t[j,1]-t[j,0])[:,None]+w[None,:,1:]*(t[j,2]-t[j,0])[:,None]).reshape(-1,3));F.append(np.repeat(j,len(w)))
    P=np.concatenate(P);F=np.concatenate(F);d=np.full(n,band,'f4');seed=np.full(n,-1);seed[tuple(np.clip(np.round((P-o)/step).astype(int),0,n-1).T)]=F
    e,g=distance_transform_edt(seed<0,return_indices=True);I=np.nonzero(e<=band/step+1);x=o+np.stack(I,1)*step;first=seed[tuple(g[(slice(None),*I)])];q=t[first];best=_to_triangle(x,q[:,0],q[:,1],q[:,2]);c=best<2*step;i=cKDTree(P).query(x[c],k=3,workers=-1)[1]   # exact close to the surface, nearly exact further out
    for j in range(3):q=t[F[i[:,j]]];best[c]=np.minimum(best[c],_to_triangle(x[c],q[:,0],q[:,1],q[:,2]))
    d[I]=np.minimum(best,band);return tuple(slice(*s) for s in zip(a,b)),np.where(inside,-d,d)

def join(pieces,blend=.006,step=None,triangles=60000):
    """pieces: closed (points, faces). blend: one value, or one per piece. step: detail size, default 1/700 of the largest side.
    Returns points and faces of one closed surface."""
    try:import vtk
    except ImportError:raise RuntimeError('Joining needs VTK: python -m pip install vtk') from None
    from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
    S=[_solid(p,f,f'Piece {i+1}') for i,(p,f) in enumerate(pieces)]
    if not S:raise ValueError('Select at least one closed part')
    if not isinstance(triangles,(int,np.integer)) or triangles<4:raise ValueError('triangles must be an integer >= 4')
    K=np.broadcast_to(np.asarray(blend,float),len(S))
    if (K<0).any() or not np.isfinite(K).all():raise ValueError('blend must be 0 or more')
    A=np.concatenate([p for p,_ in S]);step=float(np.ptp(A,axis=0).max()/700 if step is None else step)
    if not np.isfinite(step) or step<=0:raise ValueError('step must be finite and positive')
    pad=K.max()+4*step;lo=A.min(0)-pad;dims=np.ceil((A.max(0)+pad-lo)/step)+1
    if not np.isfinite(dims).all() or np.prod(dims)>1.2e8:raise ValueError('Grid too large; use a coarser step or join smaller local groups')
    shape=dims.astype(int)
    V=np.full(shape,pad,'f4')
    for i,((p,f),k) in enumerate(zip(S,K)):
        reach=K[i:].max()+3*step   # a later part may blend more widely than this one
        box,d=_distance(p,f,lo,step,shape,reach);far=d>=reach-1e-9;d=np.where(far,pad,d);old=V[box]
        V[box]=np.minimum(old,d)-(np.maximum(k-np.abs(old-d),0)**2/(4*k) if k>0 else 0)
    V[binary_fill_holes(V<0)&(V>=0)]=-step;V=np.where(np.abs(V)<.02*step,np.where(V<0,-.02,.02)*step,V)   # no hidden bubbles inside, no surface exactly on a grid point
    im=vtk.vtkImageData();im.SetDimensions(*[int(i) for i in shape]);im.SetOrigin(*lo);im.SetSpacing(step,step,step);im.GetPointData().SetScalars(numpy_to_vtk(V.transpose(2,1,0).ravel(),deep=1));m=vtk.vtkFlyingEdges3D();m.SetInputData(im);m.SetValue(0,0.);m.ComputeNormalsOff();w=vtk.vtkWindowedSincPolyDataFilter();w.SetInputConnection(m.GetOutputPort());w.SetNumberOfIterations(12);w.SetPassBand(.12);w.NonManifoldSmoothingOn();w.NormalizeCoordinatesOn();w.Update();full=w.GetOutput();n=full.GetNumberOfPolys()
    def take(o):return vtk_to_numpy(o.GetPoints().GetData()).astype(float),vtk_to_numpy(o.GetPolys().GetConnectivityArray()).reshape(-1,3).astype(np.int64)
    p,f=take(full)
    if not valid_surface(p,f):raise ValueError('Joining did not produce a valid closed surface; original parts retained')
    if n>triangles:
        for q in (vtk.vtkQuadricDecimation(),vtk.vtkDecimatePro()):              # the first is smoother, the second never opens the skin
            q.SetInputData(full);q.SetTargetReduction(1-triangles/n)
            if hasattr(q,'PreserveTopologyOn'):q.PreserveTopologyOn();q.SplittingOff();q.BoundaryVertexDeletionOff()
            q.Update();p,f=take(q.GetOutput())
            if valid_surface(p,f):break
        else:p,f=take(full)  # prefer intact mesh over a strict triangle budget
    if not valid_surface(p,f):raise ValueError('Joined result invalid; original parts retained')
    t=p[f]
    if (t[:,0]*np.cross(t[:,1],t[:,2])).sum()<0:f=f[:,::-1]
    return p,f

def closed(f):
    """True when every edge has exactly two triangles."""
    return bool(len(f) and (np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1),axis=0,return_counts=True)[1]==2).all())

def bodies(p,f):
    """How many separate skins the result has. More than one means that some parts do not overlap."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    return connected_components(coo_matrix((np.ones(2*len(f)),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),shape=(len(p),len(p))),False)[0]

def valid_surface(p,f):
    """Check finite indexed, nondegenerate, edge-closed output at export precision."""
    p=np.asarray(p,dtype=np.float32);f=np.asarray(f)
    if p.ndim!=2 or p.shape[1]!=3 or not np.isfinite(p).all() or f.ndim!=2 or f.shape[1]!=3 or not len(f) or f.min()<0 or f.max()>=len(p):return False
    q=p[f].astype(float)
    return bool(closed(f) and (np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)>0).all())

def join_group(name,color,blend=.006,step=None,triangles=60000,*,source_path):
    """Join one explicit group. Save exact original part arrays to a new NPZ before committing.
    source_path must not exist. Other groups are untouched. Use join() for a pure preview.
    """
    if not parts.GROUPS.get(name):raise ValueError(f'No parts in group "{name}"')
    source=Path(source_path)
    if source.suffix.lower()!='.npz':raise ValueError('source_path must end in .npz')
    if source.exists():raise FileExistsError(source)
    old=list(parts.GROUPS[name]);cats=list(parts.CATS[name])
    look=lambda c:next((v for w,v in blend.items() if w!='*' and w.lower() in c.lower()),blend.get('*',.006))
    p,f=join([(q[0],q[1]) for q in old],[look(c) for c in cats] if isinstance(blend,dict) else blend,step,triangles)
    n=bodies(p,f)
    color=np.asarray(color,float)
    if color.shape!=(3,) or not np.isfinite(color).all():raise ValueError('color must be a finite RGB triple')
    # Write exact per-part buffers, with no pickle; never overwrite the user's original backup.
    arrays={'metadata':np.array(json.dumps({'group':name,'categories':cats,'coordinates':'author Z up'}))}
    for i,part in enumerate(old):
        for label,arr in zip(('positions','faces','normals','colors'),part):arrays[f'{label}_{i}']=arr
    with source.open('xb') as handle:np.savez_compressed(handle,**arrays)
    # Stage the new part before replacing anything in the source scene.
    keep=parts.group;temp=name+'__skin_stage'
    while temp in parts.GROUPS:temp+='_'
    parts.grp(temp)
    try:
        parts.add(p,f,color,'joined skin')
        new=parts.GROUPS[temp][0]
        if not valid_surface(*new[:2]):raise ValueError('Joined part invalid at export precision')
    except Exception:
        if parts.GROUPS[temp]:
            parts.part_count-=1;parts.counts['joined skin']-=1
        raise
    finally:
        parts.GROUPS.pop(temp,None);parts.CATS.pop(temp,None);parts.group=keep
    parts.GROUPS[name][:]=[new];parts.CATS[name][:]=['joined skin'];parts.part_count-=len(cats)
    for c in cats:parts.counts[c]-=1
    return dict(pieces=len(cats),bodies=n,triangles=len(f),source_path=str(source))
