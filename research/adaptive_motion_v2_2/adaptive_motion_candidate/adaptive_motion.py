"""Experimental reusable exact component memoization and route preparation.
No assumption that an inactive joint is safe to freeze when its parent moves.
Each caller supplies complete dependencies and owns its actor/rig cache.
"""
import numpy as np
from dataclasses import dataclass,field

def dependency_key(*values):
    return tuple((a.shape,a.tobytes()) for a in (np.asarray(v,dtype=np.float64) for v in values))

@dataclass
class ComponentCache:
    revision: object = None
    entries: dict = field(default_factory=dict)
    def reset(self,revision=None):
        self.entries.clear();self.revision=revision
    def evaluate(self,name,dependencies,compute,counts=None,counter=None):
        entry=self.entries.get(name)
        if entry is not None and entry[0]==dependencies:return entry[1]
        value=compute()
        self.entries[name]=(dependencies,value)
        if counts is not None:counts[counter or name]=counts.get(counter or name,0)+1
        return value

def prepare_route(router,start,goal,stage,rounder,radius=.57,clearance=.48):
    raw,info=router.plan(start,goal,radius=radius,step=.10)
    if raw is None:raise ValueError("No route: "+str(info))
    raw=np.asarray(raw)
    if np.linalg.norm(raw[-1]-stage)>1e-8:raw=np.vstack([raw,stage])
    path=rounder(raw) if len(raw)>2 else raw
    if not all(router.line_clear(a,b,clearance,sample=.025) for a,b in zip(path[:-1],path[1:])):
        raise ValueError("Smoothed route or docking approach violates clearance")
    lengths=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    if np.any(np.diff(lengths)<=0):raise ValueError("Degenerate route")
    derv=np.gradient(path,lengths,axis=0)
    yaws=np.unwrap(np.arctan2(derv[:,0],-derv[:,1]));yaws[[0,-1]]=0
    return raw,path,lengths,yaws,info
