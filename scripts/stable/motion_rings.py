"""Experimental restricted fast path: exact area-weighted normals on closed ring grids.
Unrecognized connectivity falls back to generic normals. No geometry changes."""
import math
import numpy as np
import motion_math as M
from motion_frames import Kernel
from scipy.interpolate import PchipInterpolator

def width(theta,l1,l2,adaptive=False):
    scale=min(l1,l2)/.27
    t=float(np.clip((theta-math.pi/2)/math.radians(55),0,1))
    old=min(.42*min(l1,l2),(.09+.025*t*t*(3-2*t))*scale)
    if not adaptive:return old
    u=float(np.clip((math.degrees(theta)-118)/12,0,1))
    b=u*u*(3-2*u)
    return (1-b)*min(old,.08*scale)+b*old

def section(l,theta,m=M,adaptive=False):
    if theta<1e-7:return None
    s=l.s;ll=l.l1;h=width(theta,l.l1,l.l2,adaptive)
    rad=h/math.tan(theta/2);q=np.clip((s-(ll-h))/(2*h),0,1);ang=q*theta
    ctr=np.c_[ll-h+rad*np.sin(ang),np.zeros_like(s),rad*(1-np.cos(ang))]
    pre=s<=ll-h;post=s>=ll+h;ctr[pre]=l.c[pre];pv=np.array([ll,0,0]);ctr[post]=(l.c[post]-pv)@m.rot_axis([0,-1,0],theta).T+pv
    taper=m.smooth(q/.13)*m.smooth((1-q)/.13)
    return ctr,np.sin(ang),np.cos(ang),taper,.82*rad

class RingNormals:
    def __init__(self,nr,na,faces,loft=M.loft,slow=M.normals):
        self.nr=nr;self.na=na;self.slow=slow;self.faces=faces
        _,f=loft.closed_strip(np.zeros((nr,na,3)))
        self.sign=1 if np.array_equal(f,faces) else -1 if np.array_equal(f[:,[0,2,1]],faces) else 0
    def __call__(self,p):
        if not self.sign:return self.slow(p,self.faces)
        n,k=self.nr,self.na
        g=p[:n*k].reshape(n,k,3);a=g[:-1];b=np.roll(a,-1,axis=1);c=g[1:];d=np.roll(c,-1,axis=1)
        # Faces (a,b,d) and (a,d,c). Sum each area vector into its three vertices.
        A=np.cross(b-a,d-a);B=np.cross(d-a,c-a);AB=A+B
        out=np.zeros_like(g);out[:-1]+=AB+np.roll(A,1,axis=1);out[1:]+=B+np.roll(AB,1,axis=1)
        top=np.cross(np.roll(g[0],-1,axis=0)-p[-2],g[0]-p[-2])
        bot=np.cross(g[-1]-p[-1],np.roll(g[-1],-1,axis=0)-p[-1])
        out[0]+=top+np.roll(top,1,axis=0);out[-1]+=bot+np.roll(bot,1,axis=0)
        N=np.vstack([out.reshape(-1,3),top.sum(0),bot.sum(0)])*self.sign
        return (N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)).astype('f4')


def expand(l,st,R,root):
    if st is None:rows=l.rest
    else:
        ctr,si,co,taper,rad=st;z=l.off[:,:,2]-taper[:,None]*np.maximum(0,l.off[:,:,2]-rad)
        rows=np.empty_like(l.rest);rows[:,:,0]=ctr[:,0,None]-si[:,None]*z;rows[:,:,1]=l.off[:,:,1];rows[:,:,2]=ctr[:,2,None]+co[:,None]*z
    v=np.vstack([rows.reshape(-1,3),rows[0].mean(0),rows[-1].mean(0)])
    p=(v@R.T+root).astype('f4')
    return p,l.f,M.normals(p,l.f),l.colors

class ControlledLimb:
    """Closed continuous two-bone loft. Profile rows [normalized station, lateral radius, depth radius].
    Construct and pose in a neutral part-local longitudinal X frame. Width stays old by default.
    """
    def __init__(self,l1,l2,profile,color,nr=100,na=72):
        self.l1=float(l1);self.l2=float(l2);self.nr=int(nr);self.na=int(na)
        profile=np.asarray(profile,float)
        if min(self.l1,self.l2)<=0 or self.nr<3 or self.na<3 or profile.ndim!=2 or profile.shape[1]!=3 or len(profile)<2 or not np.isfinite(profile).all() or np.any(profile[:,1:]<=0) or np.any(np.diff(profile[:,0])<=0) or profile[0,0]!=0 or profile[-1,0]!=1:
            raise ValueError("positive bone lengths and radii, increasing normalized 0..1 profile required")
        self.s=np.linspace(0,self.l1+self.l2,self.nr)
        rr=PchipInterpolator(profile[:,0]*(self.l1+self.l2),profile[:,1:],axis=0)(self.s)
        ang=np.arange(self.na)*2*np.pi/self.na
        self.off=np.stack([np.zeros((self.nr,self.na)),rr[:,0,None]*np.cos(ang),rr[:,1,None]*np.sin(ang)],-1)
        self.c=np.c_[self.s,np.zeros((self.nr,2))];self.rest=self.c[:,None]+self.off
        p,f=M.loft.closed_strip(self.rest)
        aa,bb,cc=(p-p.mean(0))[f.T];fn=np.cross(bb-aa,cc-aa)
        self.f=(f[:,[0,2,1]] if (aa*fn).sum()<0 else f).astype('i4')
        self.colors=np.tile(M.parts.col(color),(len(p),1)).astype('f4')
        self.shade=RingNormals(self.nr,self.na,self.f)
    def pose(self,root,target,pole,adaptive=False):
        theta,R,end,diag,joint=M.limb_pose(np.asarray(root,float),np.asarray(target,float),self.l1,self.l2,pole)
        st=section(self,theta,M,adaptive)
        if st is None:rows=self.rest
        else:
            ctr,si,co,taper,cap=st;z=self.off[:,:,2]-taper[:,None]*np.maximum(0,self.off[:,:,2]-cap)
            rows=ctr[:,None]+np.stack([-si[:,None]*z,self.off[:,:,1],co[:,None]*z],-1)
        p=(np.vstack([rows.reshape(-1,3),rows[0].mean(0),rows[-1].mean(0)])@R.T+root).astype('f4')
        return (p,self.f,self.shade(p),self.colors),dict(diag,joint=joint,end=end,theta_rad=theta)

def support_roll(points,angles):
    """Rigid rolling about author +Y on z=0, increasing angles in radians.
    Points relative to pivot. Returns sampled rotations/translations; resolution governs integral accuracy.
    No dynamics simulation. The no-slip integral assumes a fixed transverse axis.
    """
    from scipy.integrate import cumulative_trapezoid
    p=np.asarray(points,float);a=np.asarray(angles,float)
    if p.ndim!=2 or p.shape[1]!=3 or not len(p) or a.ndim!=1 or not len(a) or not np.isfinite(p).all() or not np.isfinite(a).all() or np.any(np.diff(a)<0):
        raise ValueError("finite Nx3 centered geometry and increasing angles required")
    R=np.stack([M.rot_axis([0,1,0],x) for x in a])
    h=np.array([-float((p@r.T)[:,2].min()) for r in R])
    # Refine angular integration independently of delivered frames.
    dense=np.linspace(a[0],a[-1],max(2,int(np.ceil((a[-1]-a[0])*4000))+1))
    height=np.array([-float((-np.sin(x)*p[:,0]+np.cos(x)*p[:,2]).min()) for x in dense])
    distance=np.r_[0,cumulative_trapezoid(height,dense)]
    return R,np.c_[np.interp(a,dense,distance),np.zeros(len(a)),h]
