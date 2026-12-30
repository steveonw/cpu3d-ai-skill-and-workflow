"""CPU motion math extracted from the validated Motion Lab. Author metres, Z-up."""
import math
import numpy as np
import parts, loft

def norm(a): return float(np.linalg.norm(a))

def unit(a):
    a=np.asarray(a,float);m=norm(a)
    if m<1e-12: raise ValueError('zero axis')
    return a/m

def smooth(x):
    x=np.clip(x,0,1); return x*x*(3-2*x)

def smoother(x):
    x=np.clip(x,0,1);return x**3*(10+x*(-15+6*x))

def perp(u):
    a=np.eye(3)[np.argmin(np.abs(u))];return unit(a-u*np.dot(a,u))

def rot_axis(axis,theta):
    a=unit(axis);x,y,z=a
    K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    return np.eye(3)+np.sin(theta)*K+(1-np.cos(theta))*(K@K)

def solve2(o,t,l1,l2,pole,state=None,dt=1/30,flex_max=np.pi):
    """Stateful analytic triangle. Pole is preferred bend direction in world after parent transform.
    flexion is 0 at straight. Geometric and joint-limit clamp distinguished."""
    o,t,pole=map(lambda a:np.asarray(a,float),(o,t,pole))
    d=t-o;raw=norm(d)
    u=d/raw if raw>1e-12 else (state[0] if state is not None else np.array([1.,0,0]))
    rmin=math.sqrt(max(0,l1*l1+l2*l2+2*l1*l2*math.cos(flex_max)))
    r=float(np.clip(raw,max(rmin,1e-12),l1+l2))
    w=o+r*u
    x=(l1*l1-l2*l2+r*r)/(2*r);h=math.sqrt(max(0,l1*l1-x*x))
    cand=pole-u*np.dot(pole,u);s=norm(cand)
    if state is not None:
        prev_u,prev_b=state
        # Rotation-minimizing transport where direction change isn't antipodal.
        m=prev_u+u
        prev=prev_b-2*np.dot(prev_b,m)/np.dot(m,m)*m if np.dot(m,m)>1e-10 else prev_b
        prev=prev-u*np.dot(prev,u);prev=unit(prev) if norm(prev)>1e-10 else perp(u)
    else: prev=unit(cand) if s>1e-10 else perp(u)
    b=prev.copy()
    if s>1e-10 and h>0.003:
        c=cand/s
        phi=math.atan2(np.dot(u,np.cross(prev,c)),np.clip(np.dot(prev,c),-1,1))
        blend=float(smooth(s/max(norm(pole),1e-12)/.15))*float(smooth((h-.003)/.012))
        b=rot_axis(u,float(np.clip(phi*blend,-8*dt,8*dt)))@prev
    e=o+x*u+h*b
    return e,w,(u,b),{'distance':raw,'residual':norm(w-t),'clamped':abs(r-raw)>1e-9}

def box_arrays(center,size):
    c=np.asarray(center);s=np.asarray(size)/2
    p=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])*s+c
    f=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
    return p,f
def normals(p,f):
    a,b,c=p[f.T];fn=np.cross(b-a,c-a)
    ix=f.ravel();normal=np.stack([np.bincount(ix,weights=np.repeat(fn[:,j],3),minlength=len(p)) for j in range(3)],1).astype('f4')
    ln=np.linalg.norm(normal,axis=1);return normal/np.maximum(ln[:,None],1e-12)

def limb_pose(root,target,l1,l2,pole):
    e,w,state,di=solve2(root,target,l1,l2,pole,flex_max=math.radians(145))
    a=unit(e-root);normal=unit(np.cross(state[0],state[1]));z=unit(np.cross(a,normal));normal=np.cross(z,a)
    R=np.column_stack([a,normal,z]);b=unit(w-e)
    theta=math.acos(float(np.clip(np.dot(a,b),-1,1)))
    return theta,R,w,di,e
