"""Experimental restricted fast path: exact area-weighted normals on closed ring grids.
Unrecognized connectivity falls back to generic normals. No geometry changes."""
import math
import numpy as np

def width(theta,l1,l2,adaptive=True):
    scale=min(l1,l2)/.27
    t=float(np.clip((theta-math.pi/2)/math.radians(55),0,1))
    old=min(.42*min(l1,l2),(.09+.025*t*t*(3-2*t))*scale)
    if not adaptive:return old
    u=float(np.clip((math.degrees(theta)-118)/12,0,1))
    b=u*u*(3-2*u)
    return (1-b)*min(old,.08*scale)+b*old

def section(l,theta,m,adaptive=True):
    if theta<1e-7:return None
    s=l.s;ll=l.l1;h=width(theta,l.l1,l.l2,adaptive)
    rad=h/math.tan(theta/2);q=np.clip((s-(ll-h))/(2*h),0,1);ang=q*theta
    ctr=np.c_[ll-h+rad*np.sin(ang),np.zeros_like(s),rad*(1-np.cos(ang))]
    pre=s<=ll-h;post=s>=ll+h;ctr[pre]=l.c[pre];pv=np.array([ll,0,0]);ctr[post]=(l.c[post]-pv)@m.rot_axis([0,-1,0],theta).T+pv
    taper=m.smooth(q/.13)*m.smooth((1-q)/.13)
    return ctr,np.sin(ang),np.cos(ang),taper,.82*rad

class RingNormals:
    def __init__(self,nr,na,faces,loft,slow):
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
