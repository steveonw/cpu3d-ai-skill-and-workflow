"""Optional hard-surface templates over the original four methods.
Adapted from DeepSeek's independent vehicle helpers and the v1.9 truck test.
Z-up author space, -Y forward, so +X is the subject's own left (driver's left). Geometry is local and reusable, not a fifth engine.
"""
import math
import numpy as np
import parts
import fastcut
import carve
from loft import closed_strip

def _finite(a,shape=None):
    a=np.asarray(a,dtype=float)
    if (shape is not None and a.shape!=shape) or not np.isfinite(a).all():
        raise ValueError("Invalid dimensions or nonfinite geometry")
    return a

def rotation(axis, angle):
    """Right-handed rotation in radians."""
    a=_axis(axis);x,y,z=a
    k=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    return np.eye(3)+math.sin(angle)*k+(1-math.cos(angle))*(k@k)

def _axis(axis):
    if isinstance(axis,str):
        if axis not in ('x','y','z'):raise ValueError("Axis must be x, y, z or a nonzero 3-vector")
        axis=np.eye(3)['xyz'.index(axis)]
    a=_finite(axis,(3,));d=np.linalg.norm(a)
    if d<1e-12:raise ValueError("Zero axis")
    return a/d

def _rotation(rot):
    r=np.eye(3) if rot is None else _finite(rot,(3,3))
    if not np.allclose(r.T@r,np.eye(3),atol=1e-6) or np.linalg.det(r)<.999:
        raise ValueError("Use a proper rigid rotation, not a mirror or scale")
    return r

def _orient(p,f):
    p=np.asarray(p,float);f=np.asarray(f,np.int32)
    a,b,c=(p-p.mean(0))[f.T]
    if np.sum(a*np.cross(b-a,c-a))<0:f=f[:,::-1].copy()
    return p,f

def box_geo(center,size,rot=None):
    c=_finite(center,(3,));s=_finite(size,(3,))
    if (s<=0).any():raise ValueError("Positive box size required")
    p=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])*s/2
    f=[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]]
    return _orient(p@_rotation(rot).T+c,f)

def lathe_geo(profile, center=(0,0,0), axis='x', segments=40, closed=False):
    """Revolve (radius, axial position). Close ends with exact poles/caps, or loop closed nonzero profile.
    Supply a simple non-self-intersecting profile; does not validate arbitrary 3D self-intersections.
    """
    pr=_finite(profile);n=int(segments)
    if pr.ndim!=2 or pr.shape[1]!=2 or len(pr)<2 or n<3 or (pr[:,0]<0).any():raise ValueError("Invalid lathe profile")
    if closed and (len(pr)<3 or (pr[:,0]<=0).any()):raise ValueError("Closed profile requires >=3 positive radii")
    if not closed and (pr[1:-1,0]==0).any():raise ValueError("Use separate lathe pieces for internal poles")
    if np.any(np.linalg.norm(np.diff(pr,axis=0),axis=1)<1e-12) or (closed and np.linalg.norm(pr[-1]-pr[0])<1e-12):raise ValueError("Duplicate profile vertices")
    a=_axis(axis);u=np.eye(3)[np.argmin(abs(a))];u-=a*np.dot(a,u);u/=np.linalg.norm(u);v=np.cross(a,u)
    t=np.arange(n)*2*np.pi/n;rad=np.cos(t)[:,None]*u+np.sin(t)[:,None]*v
    p=[];rings=[];c=_finite(center,(3,))
    for r,d in pr:
        row=c+a*d+rad*r if r>0 else (c+a*d)[None,:]
        rings.append(np.arange(len(p),len(p)+len(row)));p.extend(row)
    f=[]
    for i in range(len(rings) if closed else len(rings)-1):
        a0,b0=rings[i],rings[(i+1)%len(rings)]
        if len(a0)==1 and len(b0)==1:raise ValueError("Adjacent axis poles")
        for j in range(n):
            k=(j+1)%n
            if len(a0)==1:f.append((a0[0],b0[k],b0[j]))
            elif len(b0)==1:f.append((a0[j],a0[k],b0[0]))
            else:f.extend(((a0[j],a0[k],b0[k]),(a0[j],b0[k],b0[j])))
    if not closed:
        for end,flip in [(rings[0],True),(rings[-1],False)]:
            if len(end)>1:
                for j in range(1,n-1):
                    f.append((end[0],end[j+1],end[j]) if flip else (end[0],end[j],end[j+1]))
    return _orient(p,f)

def ring_geo(center,normal,major_radius,minor_radius,segments=40,section_segments=12):
    """True torus; a closed revolved profile around an arbitrary axis."""
    R,r=float(major_radius),float(minor_radius)
    if not 0<r<R or section_segments<3:raise ValueError("Require 0 < minor < major radius and >=3 section samples")
    th=np.arange(section_segments)*2*np.pi/section_segments
    return lathe_geo(np.c_[R+r*np.cos(th),r*np.sin(th)],center,normal,segments,True)

def rounded_rect(cx,cy,width,height,radius,arc_segments=4):
    w,h,r=map(float,(width,height,radius))
    if not np.isfinite([cx,cy,w,h,r]).all() or min(w,h)<=0 or r<0 or arc_segments<2:raise ValueError("Invalid rounded rectangle")
    if r==0:return fastcut.rectangle(cx-w/2,cx+w/2,cy-h/2,cy+h/2)
    r=min(r,.5*min(w,h)*(1-1e-7));out=[]
    for sx,sy,t in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for a in np.radians(np.linspace(t,t+90,arc_segments)):
            out.append((cx+sx*(w/2-r)+r*np.cos(a),cy+sy*(h/2-r)+r*np.sin(a)))
    return out

def _plate_cap(loops):
    """Triangles of an outline with separate holes. Refuses holes that touch each other or the edge."""
    from lettering import _cap,_area
    bad='Holes must lie inside the outline and not touch each other or its edge'
    try:p,t=_cap(loops[0],loops[1:])
    except RuntimeError:raise ValueError(bad) from None
    d=p[t];area=np.abs(np.cross(np.c_[d[:,1]-d[:,0],np.zeros(len(d))],np.c_[d[:,2]-d[:,0],np.zeros(len(d))])[:,2]).sum()/2;want=abs(_area(loops[0]))-sum(abs(_area(h)) for h in loops[1:])
    if abs(area-want)>1e-6*abs(_area(loops[0])):raise ValueError(bad)
    return p,t

def _turned(q,sign):
    from lettering import _area
    q=np.asarray(q,float);return q if _area(q)*sign>0 else q[::-1]

def _plain_plate(outer,holes,low,high):
    """Flat plate with through-holes, for machines without GEOS."""
    loops=[_turned(outer,1)]+[_turned(h,-1) for h in holes];q,t=_plate_cap(loops);N=len(q);p=np.concatenate([np.c_[q[:,0],np.full(N,h),q[:,1]] for h in (low,high)]);f=[t,t[:,::-1]+N];k=0
    for o in loops:i=np.arange(len(o))+k;j=np.roll(i,-1);k+=len(o);f+=[np.c_[j,i,i+N],np.c_[j,i+N,j+N]]
    return p,np.concatenate(f)

def prism_geo(outer,low,high,plane='xz',cuts=()):
    """FastCut via local plane (x,z), (y,z), or (x,y); depth along remaining axis."""
    if not np.isfinite([low,high]).all() or high<=low or plane not in ('xz','yz','xy'):raise ValueError("Invalid prism plane/depth")
    cuts=list(cuts);simple=all(level is None for _,level in cuts)
    try:p,f=fastcut.layered_profiles(outer,cuts,low,high)
    except fastcut.NoGeos:
        if not simple:raise
        p,f=_plain_plate(outer,[h for shapes,_ in cuts for h in shapes],low,high)
    if plane=='yz':p=p[:,[1,0,2]]
    if plane=='xy':p=p[:,[0,2,1]]
    return _orient(p,f)

def section_loft_geo(stations):
    """Angular bevel hull: rows (y, halfwidth_bottom, halfwidth_shoulder, zbase, zshoulder, zroof, bevel).
    Cross-section loft, piecewise planar. Use flat normals when adding faceted hulls.
    """
    st=_finite(stations)
    if st.ndim!=2 or st.shape[1]!=7 or len(st)<2 or (np.diff(st[:,0])<=0).any():raise ValueError("Ordered hull stations required")
    rings=[]
    for y,l,h,z0,z1,z2,b in st:
        if not 0<l<=h or not 0<b<min(h,z1-z0) or z2<=z1:raise ValueError("Invalid beveled section")
        rings.append([[-l,y,z0],[-h,y,z0+b],[-h,y,z1],[-h+b,y,z2],[h-b,y,z2],[h,y,z1],[h,y,z0+b],[l,y,z0]])
    return _orient(*closed_strip(np.asarray(rings)))

def _inset(loop,d):
    """Move a closed outline inward by d (counter-clockwise loops shrink, clockwise holes grow). Refuses if it would fold over."""
    q=np.asarray(loop,float);q=q[np.linalg.norm(q-np.roll(q,1,0),axis=1)>1e-9];a=q-np.roll(q,1,0);b=np.roll(q,-1,0)-q;a/=np.linalg.norm(a,axis=1,keepdims=True);b/=np.linalg.norm(b,axis=1,keepdims=True)
    na,nb=np.c_[-a[:,1],a[:,0]],np.c_[-b[:,1],b[:,0]];m=na+nb;k=np.maximum((m*na).sum(1),.35);out=q+m*(d/k)[:,None];e0,e1=np.roll(q,-1,0)-q,np.roll(out,-1,0)-out
    if ((e0*e1).sum(1)<=0).any():raise ValueError(f'Rounded edge {d:g} is too large for this outline')
    return q,out

def rounded_box_geo(center,size,bevel,rot=None):
    """Box with small beveled edges and corners, 44 triangles. Add it with smooth shading: the big faces stay flat and only the edges catch the light."""
    c=_finite(center,(3,));s=_finite(size,(3,))/2;b=float(bevel)
    if (s<=0).any():raise ValueError("Positive box size required")
    if not 0<b<s.min():raise ValueError(f"bevel must be more than 0 and less than half the thinnest side ({s.min():g})")
    p=[];idx={}
    for sx in(-1,1):
        for sy in(-1,1):
            for sz in(-1,1):
                g=np.array([sx,sy,sz])
                for k in range(3):v=g*(s-b);v[k]=g[k]*s[k];idx[sx,sy,sz,k]=len(p);p.append(v)
    f=[]
    def face(q):f.extend([(q[0],q[i],q[i+1]) for i in range(1,len(q)-1)])
    for k in range(3):
        i,j=[(1,2),(2,0),(0,1)][k]
        for sg in(-1,1):
            q=[]
            for u,v in((-1,-1),(1,-1),(1,1),(-1,1)):g=[0,0,0];g[k]=sg;g[i]=u;g[j]=v;q.append(idx[(*g,k)])
            face(q)
        for u in(-1,1):
            for v in(-1,1):                                # the bevel strip along axis k
                g=[0,0,0];g[i]=u;g[j]=v;g[k]=-1;a=tuple(g);g[k]=1;d=tuple(g);face([idx[(*a,i)],idx[(*d,i)],idx[(*d,j)],idx[(*a,j)]])
    for sx in(-1,1):
        for sy in(-1,1):
            for sz in(-1,1):f.append([idx[sx,sy,sz,k] for k in range(3)])
    p=np.array(p);f=np.array(f,np.int32);t=p[f];out=(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])*t.mean(1)).sum(1)<0;f[out]=f[out][:,::-1]
    return p@_rotation(rot).T+c,f

def rounded_prism_geo(outer,low,high,bevel,plane='xz',cuts=()):
    """Plate, tabletop or panel with beveled front and back edges, around the outline and every through-hole. No GEOS needed."""
    b=float(bevel)
    if not np.isfinite([low,high,b]).all() or high<=low or plane not in ('xz','yz','xy'):raise ValueError("Invalid prism plane/depth")
    if not 0<b<(high-low)/2:raise ValueError(f"bevel must be more than 0 and less than half the thickness ({(high-low)/2:g})")
    holes=[]
    for shapes,level in cuts:
        if level is not None:raise ValueError("Rounded edges work with through-holes only (floor None). Use bevel=0 for recesses.")
        holes+=list(shapes)
    loops=[_inset(_turned(outer,1),b)]+[_inset(_turned(h,-1),b) for h in holes];inner,T=_plate_cap([i for _,i in loops]);N=len(inner);wide=np.concatenate([o for o,_ in loops])
    ring=[(inner,low),(wide,low+b),(wide,high-b),(inner,high)];p=np.concatenate([np.c_[q[:,0],np.full(N,h),q[:,1]] for q,h in ring]);f=[T,T[:,::-1]+3*N];k=0
    for o,_ in loops:
        i=np.arange(len(o))+k;j=np.roll(i,-1);k+=len(o)
        for r in range(3):f+=[np.c_[j+r*N,i+r*N,i+(r+1)*N],np.c_[j+r*N,i+(r+1)*N,j+(r+1)*N]]
    f=np.concatenate(f)
    if plane=='yz':p=p[:,[1,0,2]]
    if plane=='xy':p=p[:,[0,2,1]]
    return _orient(p,f)

def add_box(center,size,color,cat='box',rot=None,bevel=0.):
    """Crisp-edged box in the current parts group. bevel: small rounded edge, for example .005 on a table leg or .02 on a crate."""
    if bevel:parts.add(*rounded_box_geo(center,size,bevel,rot),color,cat,False)
    else:parts.add(*box_geo(center,size,rot),color,cat,True)

def add_prism(outer,low,high,color,plane='xz',cuts=(),cat='panel',bevel=0.):
    """Crisp-edged panel, plate, grille or tabletop in the current parts group. bevel: small rounded edge all round, also in through-holes."""
    if bevel:parts.add(*rounded_prism_geo(outer,low,high,bevel,plane,cuts),color,cat,False)
    else:parts.add(*prism_geo(outer,low,high,plane,cuts),color,cat,True)

def add_hull(stations,color,cat='loft'):
    """Crisp-edged angular hull in the current parts group."""
    parts.add(*section_loft_geo(stations),color,cat,True)

def padded_grid(stock_bounds,step,border_voxels=3):
    """Conservative padding of known stock bounds; still rely on original carve boundary check."""
    b=_finite(stock_bounds,(3,2));step=float(step)
    if not np.isfinite(step) or step<=0 or (b[:,1]<=b[:,0]).any() or border_voxels<2:raise ValueError("Invalid stock bounds, padding or step")
    m=step*border_voxels
    return carve.grid([(lo-m,hi+m) for lo,hi in b],step)

WHEEL_COLORS={'tire':(27,29,31),'tread':(39,42,43),'rim':(155,162,165),'hub':(63,72,77),'nut':(187,192,193)}
def wheel_template(radius,width,segments=44,lugs=28,lug_count=6,colors=None):
    """Generate local +X-facing wheel geometry once; width is tire width, radius includes lugs.
    Returned records (vertices, faces, color, category, flat). Choose resolution for viewing size.
    Rim and tire are separate modeled pieces. Use unique named groups or source for editable instances.
    """
    R,W=float(radius),float(width)
    if not np.isfinite([R,W]).all() or min(R,W)<=0 or segments<16 or lugs<8 or lug_count<3:raise ValueError("Invalid wheel dimensions/resolution")
    pal=WHEEL_COLORS|dict(colors or {});out=[]
    # normalized to the DeepSeek design profile; tire core slightly smaller than lugs.
    rr=R*.94
    prof=[(.55,-.40),(.70,-.47),(.85,-.50),(.95,-.48),(.99,-.39),(1,-.16),(1,.16),(.99,.39),(.95,.48),(.85,.50),(.70,.47),(.55,.40),(.52,.25),(.52,-.25)]
    def add_mesh(p,f,cat,flat=False):out.append((p,f,pal[cat],cat,flat))
    def turn(prof,cat,n=segments,center=(0,0,0),closed=False):
        add_mesh(*lathe_geo(prof,center,'x',n,closed),cat)
    turn([(a*rr,b*W) for a,b in prof],'tire',closed=True)
    for k in range(lugs):
        for s in [-1,1]:
            a=2*np.pi*(k+(s>0)*.5)/lugs
            p,f=box_geo((0,0,0),(W*.43,2*np.pi*rr/lugs*.68,R*.068),rotation('z',s*.30))
            p+=np.array([s*W*.29,0,rr])
            p=p@rotation('x',a).T
            add_mesh(p,f,'tread',True)
    # fit the overall design radius exactly; only radial scaling applied.
    maxrad=max(np.linalg.norm(p[:,1:],axis=1).max() for p,_,_,_,_ in out)
    for p,_,_,_,_ in out:p[:,1:]*=R/maxrad
    rim=[(0,-.35),(.45,-.35),(.52,-.42),(.54,-.45),(.54,.45),(.51,.47),(.48,.39),(.42,.25),(.34,.18),(.25,.25),(.13,.35),(0,.35)]
    turn([(r*R,a*W) for r,a in rim],'rim')
    hub=[(0,.33),(.135,.33),(.135,.45),(.105,.56),(.07,.59),(0,.59)]
    turn([(r*R,a*W) for r,a in hub],'hub',24)
    for k in range(lug_count):
        t=2*np.pi*k/lug_count
        tprof=[(0,0),(.029*R,0),(.029*R,.037*W),(0,.037*W)]
        turn(tprof,'nut',8,(.42*W,.24*R*np.cos(t),.24*R*np.sin(t)))
    return tuple(out)

def place_template(template,name,center=(0,0,0),rot=None):
    """Copy arrays into one named parts group with a proper rigid transform."""
    c=_finite(center,(3,));r=_rotation(rot);parts.grp(name)
    for p,f,col,cat,flat in template:parts.add(np.asarray(p)@r.T+c,f,col,cat,flat)
