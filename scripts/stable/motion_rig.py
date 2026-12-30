"""Patched JSON rig loader. Retains one-rule frames and existing analytic IK."""
import json,math
import numpy as np
from motion_frames import Kernel
import motion_math as DefaultMath
def load(path,L=DefaultMath):
    with open(path,encoding="utf-8") as f:d=json.load(f)
    return Rig(d.get('rig',d),L)
def plane(L,axis,pole):
    u=L.unit(axis);v=np.asarray(pole,float)-u*np.dot(pole,u)
    if np.linalg.norm(v)<1e-10:v=L.perp(u)
    return -L.unit(np.cross(u,v))
def basis(L,a,h):
    u=L.unit(a);v=h-u*np.dot(h,u)
    if np.linalg.norm(v)<1e-10:v=L.perp(u)
    v=L.unit(v);return np.column_stack([u,v,np.cross(u,v)])
def order_bones(bones):
    out=[];active=set();done=set()
    def visit(n):
        if n in done:return
        if n not in bones:raise ValueError('unknown parent '+n)
        if n in active:raise ValueError('cyclic bone hierarchy')
        active.add(n);p=bones[n].get('parent')
        if p is not None:visit(p)
        active.remove(n);done.add(n);out.append(n)
    for n in bones:visit(n)
    return out
class Rig:
    def __init__(self,d,L=DefaultMath):
        self.d=d;self.L=L;self.at={n:np.array(b['at'],float) for n,b in d['bones'].items()};self.order=order_bones(d['bones'])
        if any(p.shape!=(3,) or not np.isfinite(p).all() for p in self.at.values()):raise ValueError('invalid bone position')
        self.k=k=Kernel();self.mesh={};P=L.parts
        for n in self.order:k.frame(n)
        for c in d.get('ik',[]):
            a,b,e=c['bones']
            if d['bones'][b].get('parent')!=a or d['bones'][e].get('parent')!=b:raise ValueError('IK needs consecutive parent chain')
            if min(L.norm(self.at[b]-self.at[a]),L.norm(self.at[e]-self.at[b]))<1e-10:raise ValueError('zero length IK bone')
        for n,q in d.get('parts',{}).items():
            P.reset();P.grp(n)
            if 'tube' in q:P.tube(q['tube'],q['radii'],q['color'],N=28,steps=q.get('steps',4))
            elif 'ball' in q:P.ellipsoid(q['ball'],q['size'],q['color'],N=32,M=20)
            else:v,f=L.box_arrays(q['box'],q['size']);P.add(v,f,q['color'],flat=True)
            v,f,_,c=P.GROUPS[n][0];k.add(n,v-self.at[q['bone']],q['bone']);self.mesh[n]=(f,c)
        self.ch={}
        for n,q in d.get('chains',{}).items():
            sw=L.loft.Sweep(q['points'],q['radii']);R,S=q['rings'],q['sides'];t=np.linspace(0,1,R);p,_,dd,u,v=sw.eval(t)
            pts,f,_,_=sw.skin(R,S);B=np.stack([u,v,dd],-1);ids=np.array([k.frame(f'{n}/{i}') for i in range(R)]);own=np.r_[np.repeat(np.arange(R),S),0,R-1]
            k.add(n,np.einsum('ij,ijk->ik',pts-p[own],B[own]),ids[own,None]);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
            if s[-1]<1e-10:raise ValueError('zero length chain')
            self.ch[n]=dict(p=p,B=B,ids=ids,bone=q['bone'],s=s)
            P.reset();P.grp(n);P.add(pts,f,q['color']);self.mesh[n]=(P.GROUPS[n][0][1],P.GROUPS[n][0][3])
        k.compile()
    @staticmethod
    def key(rows,t):
        a=np.asarray(rows,float)
        if a.ndim!=2 or not len(a) or not np.isfinite(a).all() or np.any(np.diff(a[:,0])<=0):raise ValueError('key times must be finite and strictly increasing')
        if len(a)==1:return a[0,1:].copy()
        i=int(np.clip(np.searchsorted(a[:,0],t,side='right')-1,0,len(a)-2));u=np.clip((t-a[i,0])/(a[i+1,0]-a[i,0]),0,1);u=u*u*(3-2*u);return a[i,1:]*(1-u)+a[i+1,1:]*u
    def pose(self,act,t):
        L=self.L;W={};rep={};ends={c['bones'][2]:c for c in self.d.get('ik',[]) if c['bones'][2] in act.get('reach',{})};solved={}
        for n in self.order:
            b=self.d['bones'][n];parent=b.get('parent')
            R,p=(np.eye(3),self.at[n]) if parent is None else (W[parent][0],W[parent][0]@(self.at[n]-self.at[parent])+W[parent][1])
            for c in ends.values():
                if n==c['bones'][0]:
                    a,m,e=(self.at[x] for x in c['bones']);tg=self.key(act['reach'][c['bones'][2]],t);l1,l2=L.norm(m-a),L.norm(e-m)
                    pole=np.asarray(c['pole'],float);worldpole=R@pole;mid,end,state,di=L.solve2(p,tg,l1,l2,worldpole,flex_max=math.radians(c.get('flex_max_deg',179.9)))
                    h0=np.cross(m-a,e-m);h0=L.unit(h0) if L.norm(h0)>1e-10 else plane(L,m-a,pole)
                    # The solver supplies a valid plane even at exact extension.
                    u,v=state;h1=-L.unit(np.cross(u,v))
                    solved[c['bones'][0]]=basis(L,mid-p,h1)@basis(L,m-a,h0).T
                    solved[c['bones'][1]]=basis(L,end-mid,h1)@basis(L,e-m,h0).T
                    rep[c['bones'][2]]=dict(miss_mm=di['residual']*1000,length_error_mm=1000*max(abs(L.norm(mid-p)-l1),abs(L.norm(end-mid)-l2)),clamped=bool(di['clamped']))
            if n in solved:R=solved[n]
            if n in ends:R=np.eye(3) # world orientation for independent endpoint
            if n in act.get('turn',{}):
                if n in solved:raise ValueError('turn on IK-controlled upper/lower bone is ambiguous')
                q=self.key(act['turn'][n],t);R=(L.rot_axis(q[:3],math.radians(q[3]))@R) if abs(q[3])>1e-12 else R
            W[n]=(R,p);self.k.set(n,R,p)
        self.last_world=W
        for n,c in self.ch.items():
            R0,p0=W[c['bone']];keys=act.get('curl',{}).get(n);bend,wave,cyc=self.key(keys,t) if keys is not None else (0.,0.,0.)
            u=c['s']/c['s'][-1];an=np.radians(bend*u**1.6+wave*u*np.sin(2*np.pi*(cyc*u-t*.7)));side=np.radians(.6*wave*u*np.cos(2*np.pi*(cyc*u-t*.5)))
            Rs=np.stack([L.rot_axis([1,0,0],a)@L.rot_axis([0,1,0],b) for a,b in zip(an,side)]);seg=np.diff(c['p'],axis=0);p=np.vstack([c['p'][0],c['p'][0]+np.cumsum(np.einsum('ijk,ik->ij',Rs[:-1],seg),0)])
            self.k.set(c['ids'],R0@Rs@c['B'],(p-self.at[c['bone']])@R0.T+p0);rep[n]=dict(length_error_mm=1000*abs(np.linalg.norm(np.diff(p,axis=0),axis=1).sum()-c['s'][-1]))
        P=self.k.pose()
        return {n:(P[self.k.parts[n]],*self.mesh[n]) for n in self.mesh},rep
