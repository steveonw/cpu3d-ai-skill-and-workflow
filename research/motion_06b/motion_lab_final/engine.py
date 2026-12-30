"""Experiment 06: preserve controlled-ring geometry, compile weighted frames and adaptive cloth replay.
All code is experimental; original skill and renderer untouched. One numerical thread."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VTK_SMP_MAX_THREADS'):os.environ[k]='1'
import sys,time,math,json
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results';OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT.parent/'motion_lab_modal_stress'))
import modal_stress as M
from frames_kernel import Kernel
from optimizations import RingNormals, section
cw=M.cw;wc=M.wc;m=M.m
def weights(p):return m.smooth(np.clip((p[:,2]-1.02)/.32,0,1))[:,None]
def foot_side(n):return -1 if n.split('_')[-1].startswith('-1') else 1
def interp(p,q):return np.stack([map_coordinates(q[...,j],p.dense_coord,order=1,mode='nearest') for j in range(3)],-1)
class Engine:
    def __init__(self,f,ps):
        self.f=f;self.ps=ps;self.cut=M.splits(ps);self.k=K=Kernel();self.meta={};self.ring={};self.dense_cut=np.r_[0,np.cumsum([p.nr*p.nc for p in ps])]
        self.pr=K.frame('pelvis');self.cr=K.frame('chest')
        self.feet={s:K.frame('foot'+str(s)) for s in (-1,1)}
        self.hands={s:K.frame('hand'+str(s)) for s in (-1,1)}
        def mixed(n,p):
            w=weights(p).astype("f8");K.add(n,p,np.tile([self.pr,self.cr],(len(p),1)),np.hstack([1-w,w]))
            return self.pr if np.all(w==0) else self.cr if np.all(w==1) else -1
        def rigid(n,mesh,id):
            K.add(n,mesh[0],np.full((len(mesh[0]),1),id));self.meta[n]=(mesh[1],mesh[2],mesh[3],id)
        for n,mesh in f['static'].items():
            p,fa,no,c=mesh
            if n.startswith(('sole_','boot_','boot_lace_')):rigid(n,mesh,self.feet[foot_side(n)])
            else:
                id=mixed(n,p);self.meta[n]=(fa,m.normals(p,fa) if id>=0 else None,c,id)
        rigid('head',f['head'],self.cr)
        for s in (-1,1):rigid('hand'+str(s),f['hands'][s],self.hands[s])
        for n,l in f['limbs'].items():
            nr,na=l.off.shape[:2];ids=np.array([K.frame(n+'/'+str(i)) for i in range(nr)])
            p=np.vstack([l.off.reshape(-1,3),l.off[0].mean(0),l.off[-1].mean(0)])
            K.add(n,p,np.r_[np.repeat(ids,na),ids[0],ids[-1]][:,None]);self.meta[n]=(l.f,None,l.colors,-1);self.ring[n]=ids
        for p in ps:
            v=p.rest.reshape(-1,3)
            if p.kind=='scarf':K.add(p.name,v,np.full((len(v),1),self.cr))
            else:mixed(p.name,v)
        K.compile()
        self.fast={p.name:FastPanel(p) for p in ps}
        self.ring_normals={n:RingNormals(l.nr,l.na,l.f,m.loft,m.normals) for n,l in f["limbs"].items()}
    def prep(self,g,adaptive=False):
        T=np.empty_like(self.k.T);state={}
        def setframe(id,R,t):T[id,:3]=R.T;T[id,3]=t
        for id,R in ((self.pr,g['PR']),(self.cr,g['CR'])):setframe(id,R,cw.PIV+g['pelvis']-R@cw.PIV)
        for s in (-1,1):
            setframe(self.feet[s],np.eye(3),g['feet'][s]-np.array([s*.115,0,.112]))
            for kind in ('leg','arm'):
                n=kind+str(s);l=self.f['limbs'][n];ids=self.ring[n]
                if kind=='leg':root=cw.tr(self.f['roots'][n],g['PR'],g);tar=g['feet'][s];pole=[0,-1,0]
                else:root=cw.tr(self.f['roots'][n],g['CR'],g);tar=cw.tr(g['hands'][s],g['CR'],g);pole=[s*.8,.70,-.18]
                th,R,w,di,j=m.limb_pose(root,tar,l.l1,l.l2,pole);st=section(l,th,m) if adaptive else wc.section(l,th);state[n]=(st,R,root)
                if st is None:ctr=l.c;B=np.broadcast_to(R,(len(ids),3,3))
                else:
                    ctr,si,co,taper,cap=st
                    A=np.zeros((len(ids),3,3));A[:,0,0]=A[:,2,2]=co;A[:,0,2]=-si;A[:,2,0]=si;A[:,1,1]=1
                    B=R@A
                T[ids,:3]=B.transpose(0,2,1);T[ids,3]=ctr@R.T+root
                if kind=='arm':
                    hy=-m.unit(w-j);sx=np.array([1.,0,0])-hy*np.dot([1.,0,0],hy)
                    if np.linalg.norm(sx)<.06:sx=np.cross(hy,[0.,0.,1.])
                    sx=m.unit(sx);Rhand=np.column_stack([sx,hy,np.cross(sx,hy)]);setframe(self.hands[s],Rhand,w)
        return T,state
    def direct(self,g,prepared,q):
        T,state=prepared;out={}
        for n,mesh in self.f['static'].items():
            fa,no,c,id=self.meta[n]
            if id>=0:out[n]=m.rigid((mesh[0],fa,no,c),T[id,:3].T,T[id,3])
            else:out[n]=cw.mapped_mesh(mesh,cw.torus_follow(mesh[0],g))
        out['head']=cw.move_mesh(self.f['head'],g['CR'],g)
        for s in (-1,1):
            id=self.hands[s];out['hand'+str(s)]=m.rigid(self.f['hands'][s],T[id,:3].T,T[id,3])
        for n,l in self.f['limbs'].items():out[n]=wc.expand(l,*state[n])
        for j,p in enumerate(self.ps):out[p.name]=p.mesh(p.expand(g,q[self.cut[j]:self.cut[j+1]].reshape(p.cr,p.cc,3)))
        return out
    def dense_modes(self,V):
        return np.stack([np.concatenate([interp(p,row[self.cut[j]:self.cut[j+1]].reshape(p.cr,p.cc,3)).ravel() for j,p in enumerate(self.ps)]) for row in V])
    def unified(self,g,prepared,q,dense=False,fast=False,fast_limbs=False):
        T,state=prepared;P=self.k.pose(T);out={}
        for n,l in self.f['limbs'].items():
            st,R,root=state[n]
            if st is not None:
                ctr,si,co,taper,cap=st;ix=np.flatnonzero(taper>0)
                if len(ix):
                    a,b=int(ix[0]),int(ix[-1])+1;na=l.off.shape[1];d=-taper[a:b,None]*np.maximum(0,l.off[a:b,:,2]-cap)
                    start=self.k.parts[n].start
                    P[start+a*na:start+b*na]+=(d[...,None]*T[self.ring[n][a:b],2,:][:,None,:]).reshape(-1,3)
        for n,(fa,no,c,id) in self.meta.items():
            p=P[self.k.parts[n]].astype('f4');out[n]=(p,fa,(no@T[id,:3]).astype('f4') if id>=0 else (self.ring_normals[n](p) if fast_limbs and n in self.ring_normals else m.normals(p,fa)),c)
        for j,p in enumerate(self.ps):
            d=q.reshape(-1,3)[self.dense_cut[j]:self.dense_cut[j+1]].reshape(p.nr,p.nc,3) if dense else interp(p,q[self.cut[j]:self.cut[j+1]].reshape(p.cr,p.cc,3))
            grid=P[self.k.parts[p.name]].reshape(p.nr,p.nc,3)+d@g['CR'].T
            out[p.name]=self.fast[p.name].mesh(grid) if fast and p.kind=='cloak' else p.mesh(grid)
        return out
class FastPanel:
    def __init__(self,p):
        self.p=p;ix=np.arange(2*p.nr*p.nc).reshape(2,p.nr,p.nc);border=np.unique(np.r_[ix[:,0,:].ravel(),ix[:,-1,:].ravel(),ix[:,:,0].ravel(),ix[:,:,-1].ravel()])
        faces=p.faces[np.isin(p.faces,border).any(1)];self.used=np.unique(faces);self.faces=np.searchsorted(self.used,faces);self.border=border;self.local=np.searchsorted(self.used,border)
        nn=self.gradient(p.rest);reference=p.mesh(p.rest)[2][:p.nr*p.nc]
        self.sign=1 if np.mean(np.sum(nn.reshape(-1,3)*reference,axis=1))>=0 else -1
    def gradient(self,g):
        n=np.cross(np.gradient(g,axis=0),np.gradient(g,axis=1));return n/np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-10)
    def mesh(self,g):
        p=self.p;n=self.gradient(g);v=np.concatenate([(g+n*.0015).reshape(-1,3),(g-n*.0015).reshape(-1,3)]).astype('f4')
        no=(np.concatenate([n.reshape(-1,3),-n.reshape(-1,3)])*self.sign).astype('f4')
        no[self.border]=m.normals(v[self.used],self.faces)[self.local]
        return v,p.faces,no,p.color
def original(f,ps,g,vec,cut):
    b,ck=M.body(f,g)
    return b|{p.name:p.mesh(p.expand(g,vec[cut[j]:cut[j+1]].reshape(p.cr,p.cc,3))) for j,p in enumerate(ps)}
def compare(a,b,names):
    d=[];ang=[];flips=0
    for n in names:
        p,fa,no,c=a[n];q,fb,nb,cb=b[n];assert np.array_equal(fa,fb) and np.array_equal(c,cb)
        d.append(np.linalg.norm(p-q,axis=1)*1000)
        good=(np.linalg.norm(no,axis=1)>.9)&(np.linalg.norm(nb,axis=1)>.9)
        z=np.einsum('ij,ij->i',no[good].astype(float),nb[good].astype(float))/np.maximum(np.linalg.norm(no[good].astype(float),axis=1)*np.linalg.norm(nb[good].astype(float),axis=1),1e-12)
        ang.append(np.degrees(np.arccos(np.clip(z,-1,1))));flips+=int((z<0).sum())
    return np.concatenate(d),np.concatenate(ang),flips
def stat(ds,angs,flips):
    d=np.concatenate(ds);a=np.concatenate(angs);return dict(max_mm=float(d.max()),rms_mm=float(np.sqrt(np.mean(d*d))),normal_p99_deg=float(np.percentile(a,99)),normal_max_deg=float(a.max()),normal_flips=flips,samples=len(d))
