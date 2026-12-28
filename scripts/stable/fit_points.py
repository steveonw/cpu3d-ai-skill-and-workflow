"""Match by points: move a model's own settings until named points on it land on the same points in one or more pictures.
Works with named parameterized points: for example a chair, car or face. The cameras are found at the same time. Validate with reserved points and locked cameras; this is not metric reconstruction. lift(), bend() and fit_slow() are experimental.

  def points(s): return {'leg':(s['width']/2,0,0), ...}         # named 3D points made from the settings
  views=[View('photo',(w,h),{'leg':(412,880),...},yaw=35)]      # the same names in the picture; use None for a coordinate you can not see
  r=fit(points,start,limits,views,fixed={'height':.8})          # fix ONE real size, a picture has no scale
  r.settings; r.cameras; print(r.report())

report() says how far each point is off, and which settings the pictures did NOT decide (they just stayed near the start value).
Author axes: Z up, front -Y, +X = the subject's own left. yaw 0 sees the front, +90 sees the subject's left side."""
import numpy as np
from scipy.optimize import least_squares

class View:
    def __init__(s,name,size,pixels,yaw=0.,pitch=5.,yaw_free=25.,flat=False,weight=1.,pitch_free=12.):
        """flat: no perspective (drawings, very long lens). yaw_free: how wrong the given yaw usually is, degrees (never more than twice this)"""
        s.name,s.size,s.px=name,size,{k:tuple(np.nan if c is None else float(c) for c in v) for k,v in pixels.items()};s.yaw,s.pitch,s.yaw_free,s.flat,s.weight,s.pitch_free=yaw,pitch,yaw_free,flat,weight,pitch_free
        # Unobserved landmarks are not observations; partially visible coordinates remain usable.
        if any(len(p)!=2 or np.isinf(p).any() for p in s.px.values()):raise ValueError("pixel pairs must be finite or None")
        s.px={k:p for k,p in s.px.items() if np.isfinite(p).any()}
        if not np.isfinite([yaw,pitch,yaw_free,pitch_free,weight,*size]).all() or yaw_free<=0 or pitch_free<=0 or weight<=0 or min(size)<=0:raise ValueError("invalid camera/weight/size")

def camera(c,P,flat=False):
    """c: yaw, pitch, roll (degrees), log focal (pixels), log distance, middle x, y, z of the look-at point"""
    y,p,r=np.radians(c[:3]);cy,sy,cp,sp=np.cos(y),np.sin(y),np.cos(p),np.sin(p)
    right=np.array([cy,sy,0]);back=np.array([sy*cp,-cy*cp,sp]);up=np.cross(back,right);q=(np.asarray(P,float)-c[5:8]);u,v,d=q@right,q@up,q@back
    k=np.exp(c[3]-c[4]) if flat else np.exp(c[3])/np.maximum(np.exp(c[4])-d,1e-3);u,v=u*k,v*k
    return np.stack([u*np.cos(r)-v*np.sin(r),-(u*np.sin(r)+v*np.cos(r))],-1)
def project(c,P,size,flat=False):return camera(c,P,flat)+np.asarray(size,float)/2

class Result:
    def report(s):
        o=[]
        for v,c in zip(s.views,s.cameras):
            e=s.errors[v.name];m=np.median(list(e.values()));bad=[k for k in e if e[k]>max(6,4*m)]
            if bad:o.append(f'CHECK these points, they do not agree with the rest: '+', '.join(bad))
            if abs(c[0]-v.yaw)>1.8*v.yaw_free:o.append(f'CHECK {v.name}: the camera angle is at its limit; wrong yaw or wrong points')
            o.append(f'{v.name}: yaw {c[0]:.0f}, pitch {c[1]:.0f}, average miss {np.mean(list(e.values())):.1f} px; worst '+', '.join(f'{k} {e[k]:.1f}' for k in sorted(e,key=e.get)[::-1][:3]))
        weak=[k for k in s.settings if s.unsure.get(k,0)>.6];o.append('weakly constrained by observations (heuristic, not confidence bounds): '+(', '.join(weak) or 'none'));return '\n'.join(o)

def fit(points,start,limits,views,fixed=None,loose=.35,tolerance=2.,tries=5,seed=1,focal=1.6,extra=None):
    """limits: {setting:(low,high)}. loose: how far a setting may usually move from the start, as a share of its range.
    tolerance: ordinary picking error in pixels. extra(settings) -> list of soft wishes that should be 0."""
    if not views:raise ValueError("at least one view is required")
    if not np.isfinite(tolerance) or tolerance<=0 or not np.isfinite(loose) or loose<=0 or tries<1:raise ValueError("positive tolerance, regularization and number of trials required")
    S=dict(start);S.update(fixed or {});names=[k for k in start if k not in (fixed or {})];lo=np.array([limits[k][0] for k in names],float);hi=np.array([limits[k][1] for k in names],float);x0=np.array([S[k] for k in names],float)
    if not (np.isfinite(lo).all() and np.isfinite(hi).all() and np.isfinite(x0).all()) or (hi<=lo).any():raise ValueError("free setting ranges must be finite and nonzero; use fixed for exact values")
    if (x0<lo).any() or (x0>hi).any():raise ValueError('start outside limits: '+str([k for k,a,l,h in zip(names,x0,lo,hi) if not l<=a<=h]))
    n=len(names);P0=points(S)
    for v in views:
        miss=set(v.px)-set(P0)
        if miss:raise ValueError(f'{v.name}: points() has no {sorted(miss)}')
        if len(v.px)<4 or sum(np.isfinite(q).sum() for q in v.px.values())<6:raise ValueError(f'{v.name}: needs at least 4 points')
    keys=[list(v.px) for v in views];Q=[np.array([v.px[k] for k in ks]) for v,ks in zip(views,keys)];al=np.array(list(P0.values()),float);mid=(al.min(0)+al.max(0))/2;big=float(np.linalg.norm(np.ptp(al,axis=0)))
    def cam0(v,q,ks,dy):
        L=max(v.size);f=np.log(L*focal);p=np.array([P0[k] for k in ks],float);c=np.array([v.yaw+dy,v.pitch,0,f,0,*p.mean(0)]);s=np.nanmax(np.nanstd(q,axis=0))/max(np.std(camera(np.r_[c[:3],0,0,c[5:]],p,True),axis=0).max(),1e-6);c[4]=f-np.log(max(s,1e-6));return c
    def unpack(x):s=dict(S);s.update(zip(names,lo+(hi-lo)*x[:n]));return s,x[n:].reshape(len(views),8)
    u0=(x0-lo)/(hi-lo)
    def res(x,C0):
        s,C=unpack(x);P=points(s);o=[(x[:n]-u0)/loose]
        for v,q,ks,c,c0 in zip(views,Q,keys,C,C0):
            e=(project(c,[P[k] for k in ks],v.size,v.flat)-q)/tolerance*v.weight;e=np.where(np.isnan(e),0,e).ravel();o.append(np.sign(e)*np.sqrt(2*(np.sqrt(1+e*e/9)-1))*3)       # far misses count less: one bad pick should not bend everything
            o.append([(c[0]-v.yaw)/v.yaw_free,(c[1]-v.pitch)/v.pitch_free,c[2]/2.,(c[3]-c0[3])/.45,*((c[5:]-c0[5:])/big*.5)])
        if extra is not None:o.append(np.atleast_1d(extra(s)))
        return np.concatenate([np.ravel(a) for a in o])
    best=None;r=np.random.default_rng(seed)
    for t in range(tries):
        C0=np.array([cam0(v,q,ks,0 if t==0 else r.uniform(-1,1)*v.yaw_free) for v,q,ks in zip(views,Q,keys)]);xs=np.r_[u0,C0.ravel()];sc=np.r_[np.full(n,.2),np.tile([10,10,3,.3,.3,big*.2,big*.2,big*.2],len(views))]
        lc=np.full(8*len(views),-np.inf);hc=-lc
        for i,v in enumerate(views):lc[8*i],hc[8*i]=v.yaw-2*v.yaw_free-1e-6,v.yaw+2*v.yaw_free+1e-6;lc[8*i+1],hc[8*i+1]=v.pitch-2*v.pitch_free-1e-6,v.pitch+2*v.pitch_free+1e-6                                    # the camera may not run away to excuse a bad point
        g=least_squares(res,xs,args=(C0,),x_scale=sc,bounds=(np.r_[np.zeros(n),lc],np.r_[np.ones(n),hc]),max_nfev=300)
        if best is None or g.cost<best.cost:best=g
    R=Result();R.settings,R.cameras=unpack(best.x);R.views=views;P=points(R.settings);R.points=P;R.errors={v.name:{k:float(np.sqrt(np.nansum((a-b)**2))) for k,a,b in zip(ks,project(c,[P[k] for k in ks],v.size,v.flat),q)} for v,q,ks,c in zip(views,Q,keys,R.cameras)}
    try:cov=np.linalg.pinv(best.jac.T@best.jac)*max(1.,2*best.cost/max(sum(np.isfinite(q).sum() for q in Q)-n,1));q_=max(1.,2*best.cost/max(sum(np.isfinite(q).sum() for q in Q)-n,1));R.unsure={k:float(np.sqrt(cov[i,i]/q_)/loose) for i,k in enumerate(names)};R.plusminus={k:float(np.sqrt(cov[i,i])*(hi[i]-lo[i])) for i,k in enumerate(names)}      # near 1: no better known than before
    except np.linalg.LinAlgError:R.unsure={};R.plusminus={}
    return R

def look(points3d,view,pitch_free=True):
    """camera for a picture when the shape is already known (for checking against a picture that was not used)"""
    r=fit(lambda s:points3d,{},{},[view]);return r.cameras[0],r.errors[view.name]

def lift(names,result,views=None,keep=.02):
    """3D place of points seen in two or more pictures. Starts from the model; keep: metres a point may lie from it before it costs as much as one pixel error"""
    out={}
    for k in names:
        vs=[(v,c) for v,c in zip(result.views,result.cameras) if k in v.px];p0=np.array(result.points[k],float)
        g=least_squares(lambda p:np.r_[(p-p0)/keep,np.concatenate([np.nan_to_num((project(c,p[None],v.size,v.flat)[0]-v.px[k])) for v,c in vs])],p0);out[k]=g.x
    return out

def bend(p,source,target,reach=None,stiff=0.):
    """Second step, for soft shapes: carry named points exactly to their new place and let the surface follow smoothly.
    reach: metres after which nothing moves any more (None: whole model)."""
    from scipy.interpolate import RBFInterpolator
    a=np.asarray(source,float);d=np.asarray(target,float)-a;p=np.asarray(p,float);m=RBFInterpolator(a,d,kernel='thin_plate_spline' if a.shape[1]<3 else 'linear',smoothing=stiff,degree=1 if len(a)>4 else 0)(p)
    if reach:
        from scipy.spatial import cKDTree
        t=np.clip(cKDTree(a).query(p)[0]/reach,0,1);m=m*(1-t*t*(3-2*t))[:,None]
    return p+m

def fit_slow(points,start,limits,views,rounds=3,workers=1,step=.08,**k):
    """fit() for models that take long to build: learns once per round how every setting moves the points, then solves on that.
    points must be a function at the top level of a file when workers > 1."""
    from multiprocessing import Pool
    s=dict(start);fx=k.get('fixed') or {};full=lambda q:dict(q,**fx);r=None
    for n in range(rounds):
        jobs=[full(s)];ks=[a for a in start if a not in fx];hs=[]
        for a in ks:
            lo,hi=limits[a];h=(hi-lo)*step*(1 if s[a]+(hi-lo)*step<=hi else -1);hs.append(h);jobs.append(full(dict(s,**{a:s[a]+h})))
        if workers>1:
            with Pool(workers) as p:R=p.map(points,jobs)
        else:R=[points(j) for j in jobs]
        names=list(R[0]);B=np.array([R[0][q] for q in names],float);J=np.array([(np.array([x[q] for q in names],float)-B)/h for x,h in zip(R[1:],hs)]);at=np.array([s[a] for a in ks])
        quick=lambda q:dict(zip(names,B+np.tensordot(np.array([q[a] for a in ks])-at,J,1)))
        w=.35/(n+1);near={a:(max(limits[a][0],s[a]-w*(limits[a][1]-limits[a][0])),min(limits[a][1],s[a]+w*(limits[a][1]-limits[a][0]))) for a in ks}
        r=fit(quick,s,near,views,**dict(k,fixed=fx));s={a:r.settings[a] for a in ks}
    P=points(full(s));r.settings=full(s);r.points=P
    for v,c in zip(views,r.cameras):r.errors[v.name]={a:float(np.sqrt(np.nansum((project(c,np.array(P[a])[None],v.size,v.flat)[0]-q)**2))) for a,q in v.px.items()}
    return r
