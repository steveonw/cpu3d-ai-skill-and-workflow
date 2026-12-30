"""Checked sparse weighted-frame deformation kernel (experimental).
Adapted from the supplied One Rule proposal. No production changes.
Coordinates are rest/local for each row; blended frame matrices must include
the appropriate bind compensation. All nonzero weights sum to one."""
import numpy as np
from scipy.sparse import csr_matrix
class Kernel:
    def __init__(self):
        self.frames={};self.parts={};self._rows=[];self.n=0;self.A=None
    def frame(self,name):
        if not isinstance(name,str) or not name:raise ValueError("frame name required")
        if self.A is not None and name not in self.frames:raise ValueError("compiled kernel is immutable")
        return self.frames.setdefault(name,len(self.frames))
    def add(self,name,points,frames,weights=None):
        if self.A is not None or name in self.parts:raise ValueError("compiled or duplicate part")
        p=np.asarray(points,float)
        if p.ndim!=2 or p.shape[1]!=3 or not len(p) or not np.isfinite(p).all():raise ValueError("finite Nx3 points required")
        N=len(p)
        if isinstance(frames,str):ids=np.full((N,1),self.frame(frames),dtype=np.int64)
        else:
            ids=np.asarray(frames)
            if not np.issubdtype(ids.dtype,np.integer):raise ValueError("integer frame ids required")
            ids=ids.reshape(N,-1)
            if not ids.shape[1] or np.any(ids<0) or np.any(ids>=len(self.frames)):raise ValueError("unknown frame id")
        w=np.ones(ids.shape) if weights is None else np.asarray(weights,float).reshape(ids.shape)
        if not np.isfinite(w).all() or np.any(w<0) or not np.allclose(w.sum(1),1,atol=1e-8,rtol=0):raise ValueError("nonnegative normalized weights required")
        self._rows.append((p,ids,w));self.parts[name]=slice(self.n,self.n+N);self.n+=N;return self.parts[name]
    def compile(self):
        if not self._rows:raise ValueError("empty kernel")
        rr=[];cc=[];vv=[];off=0
        for p,ids,w in self._rows:
            h=np.c_[p,np.ones(len(p))]
            for k in range(ids.shape[1]):
                keep=np.flatnonzero(w[:,k]);rr.append(np.repeat(off+keep,4));cc.append((ids[keep,k,None]*4+np.arange(4)).ravel());vv.append((h[keep]*w[keep,k,None]).ravel())
            off+=len(p)
        self.A=csr_matrix((np.concatenate(vv),(np.concatenate(rr),np.concatenate(cc))),shape=(self.n,4*len(self.frames)));self.A.eliminate_zeros()
        self.T=np.zeros((len(self.frames),4,3));self.T[:,:3]=np.eye(3)
        self._rows=[] # topology/binding retained in CSR, not duplicated in source arrays
        return self
    def set(self,name,R,t):
        i=self.frames[name] if isinstance(name,str) else name
        R=np.asarray(R,float);t=np.asarray(t,float)
        if not np.isfinite(R).all() or not np.isfinite(t).all():raise ValueError("nonfinite frame")
        self.T[i,:3]=np.swapaxes(R,-1,-2);self.T[i,3]=t
    def pose(self,T=None):
        if self.A is None:raise ValueError("compile first")
        return self.A@(self.T if T is None else T).reshape(-1,3)
