"""Optional deterministic scene layout and contact helpers (author XYZ, Z up).

Use named, intentionally grouped collision proxies, not every overlapping mesh
triangle. This is a broad phase/2D clearance planner, not a physics engine.
"""
import heapq
import itertools
import math
from collections import defaultdict
import numpy as np


def _box(value, dim):
    a = np.asarray(value, float)
    if a.shape != (2*dim,) or not np.isfinite(a).all() or np.any(a[:dim] > a[dim:]):
        raise ValueError("expected finite [min..., max...] bounds")
    return a


def overlap(a, b, tol=1e-5):
    a, b = np.asarray(a), np.asarray(b)
    d = len(a)//2
    return bool(np.all(a[:d] < b[d:]-tol) and np.all(a[d:] > b[:d]+tol))


class BoxIndex:
    """Hash immutable named boxes; query returns insertion-ordered candidates.

    Large boxes are stored separately to cap index memory. Query with method
    'all' for an exhaustive control. Candidates still need a narrow check.
    """
    def __init__(self, cell=.65, dim=3, max_cells=4096):
        if dim not in (2, 3) or not math.isfinite(cell) or cell <= 0 or max_cells < 1:
            raise ValueError("invalid spatial index settings")
        self.cell, self.dim, self.max_cells = cell, dim, max_cells
        self.names, self.boxes, self.cells, self.large = [], [], defaultdict(list), []
        self._names = set()

    def _keys(self, b):
        lo = [math.floor(float(x)/self.cell) for x in b[:self.dim]]
        hi = [math.floor(float(x)/self.cell) for x in b[self.dim:]]
        if math.prod(y-x+1 for x,y in zip(lo,hi)) > self.max_cells:
            return None
        return itertools.product(*(range(x,y+1) for x,y in zip(lo,hi)))

    def add(self, name, bounds):
        if name in self._names:
            raise ValueError("duplicate object name: "+str(name))
        b = _box(bounds, self.dim).copy(); i = len(self.boxes)
        self.names.append(name); self.boxes.append(b); self._names.add(name)
        kk = self._keys(b)
        if kk is None: self.large.append(i)
        else:
            for k in kk: self.cells[k].append(i)
        return i

    def candidates(self, bounds, method='hash'):
        b = _box(bounds, self.dim)
        if method == 'all': return range(len(self.boxes))
        if method != 'hash': raise ValueError("method must be hash or all")
        kk = self._keys(b)
        if kk is None: return range(len(self.boxes))
        return sorted(set(self.large).union(i for k in kk for i in self.cells.get(k, ())))

    def conflicts(self, bounds, method='hash', exclude=(), tol=1e-5):
        b = _box(bounds, self.dim); skip=set(exclude); hits=[]; tests=0
        for i in self.candidates(b, method):
            if self.names[i] in skip: continue
            tests += 1
            if overlap(b, self.boxes[i], tol): hits.append(self.names[i])
        return hits, tests

    def place_near(self, name, local_box, preferred, domain, step=.1, maxring=10,
                   method='hash', exclude=()):
        """Search bounded Manhattan XY offsets, retain Z and authored size.

        Return (translation or None, diagnostics). Add only successful
        placement; caller decides how to handle an unresolved object.
        """
        if self.dim != 3: raise ValueError("place_near requires 3D bounds")
        b = _box(local_box,3); room = _box(domain,3); p = np.asarray(preferred,float)
        if p.shape != (3,) or not np.isfinite(p).all() or not math.isfinite(step) or step<=0 or maxring<0:
            raise ValueError("invalid placement input")
        stats=dict(tests=0,trials=0)
        for r in range(maxring+1):
            offsets=sorted(((x,y) for x in range(-r,r+1) for y in range(-r,r+1)
                            if abs(x)+abs(y)==r),key=lambda q:(q[0]**2+q[1]**2,q))
            for x,y in offsets:
                t=p+np.array([x*step,y*step,0]); a=b+np.tile(t,2); stats['trials']+=1
                if np.any(a[:3]<room[:3]) or np.any(a[3:]>room[3:]): continue
                hits,n=self.conflicts(a,method,exclude); stats['tests']+=n
                if not hits: self.add(name,a); return t,stats
        return None,stats


class FootprintRouter:
    """Static XY obstacles (boxes or circles) + clearance radius, bounded A*.

    Exact endpoints, deterministic path smoothing with sampled segment
    clearance. The caller must inspect limb/body/prop extents separately.
    """
    def __init__(self, domain, cell=.6):
        self.domain=_box(domain,2); self.index=BoxIndex(cell,2); self.circles={}; self.tests=0

    def add_box(self,name,bounds):
        return self.index.add(name,bounds)

    def add_circle(self,name,center,radius):
        c=np.asarray(center,float)
        if c.shape!=(2,) or not np.isfinite(c).all() or not math.isfinite(radius) or radius<0:
            raise ValueError("invalid circle")
        i=self.index.add(name,np.r_[c-radius,c+radius]); self.circles[i]=(c,radius); return i

    def blocked(self,p,radius,method='hash'):
        p=np.asarray(p,float)
        if p.shape!=(2,) or not np.isfinite(p).all() or not math.isfinite(radius) or radius<0:
            raise ValueError("invalid clearance query")
        if np.any(p-radius<self.domain[:2]) or np.any(p+radius>self.domain[2:]): return True
        for i in self.index.candidates(np.r_[p-radius,p+radius],method):
            self.tests+=1
            if i in self.circles:
                c,r=self.circles[i]; d=p-c
                if d@d<(radius+r)**2: return True
            else:
                b=self.index.boxes[i]; d=np.maximum(np.maximum(b[:2]-p,p-b[2:]),0)
                if d@d<radius**2 or (radius==0 and np.all(p>=b[:2]) and np.all(p<=b[2:])): return True
        return False

    def line_clear(self,a,b,radius,method='hash',sample=.045):
        if not math.isfinite(sample) or sample<=0: raise ValueError("invalid sample spacing")
        a,b=np.asarray(a,float),np.asarray(b,float)
        n=max(2,int(np.linalg.norm(a-b)/sample)+2)
        return all(not self.blocked(q,radius,method) for q in np.linspace(a,b,n))

    def plan(self,start,goal,radius=.30,step=.12,method='hash',sample=.045,max_nodes=50000):
        self.tests=0; start=np.asarray(start,float); goal=np.asarray(goal,float)
        if not math.isfinite(step) or step<=0 or max_nodes<1: raise ValueError("invalid search settings")
        if self.blocked(start,radius,method) or self.blocked(goal,radius,method):
            return None,{'tests':self.tests,'reason':'endpoint blocked'}
        def clear(a,b):return self.line_clear(a,b,radius,method,sample)
        if clear(start,goal): return np.asarray([start,goal]), {'tests':self.tests,'reason':'direct'}
        key0=(0,0); heap=[(0.,0.,key0)]; prev={}; cost={key0:0.}; reached=None; nodes=0
        def pt(k):return start+step*np.asarray(k)
        while heap and nodes<max_nodes:
            _,d,k=heapq.heappop(heap)
            if d>cost[k]+1e-9:continue
            nodes+=1; p=pt(k)
            if np.linalg.norm(p-goal)<step*1.833333333333 and clear(p,goal):reached=k;break
            for di,dj in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
                q=(k[0]+di,k[1]+dj); pos=pt(q); nd=d+math.hypot(di,dj)
                if nd>=cost.get(q,float('inf')) or not clear(p,pos):continue
                prev[q]=k; cost[q]=nd; heapq.heappush(heap,(nd+np.linalg.norm(pos-goal)/step,nd,q))
        if reached is None:return None,{'tests':self.tests,'reason':'search exhausted','nodes':nodes}
        out=[goal,pt(reached)]
        while reached!=key0:reached=prev[reached];out.append(pt(reached))
        out=out[::-1]; keep=[out[0]]; i=0
        while i<len(out)-1:
            j=len(out)-1
            while j>i+1 and not clear(out[i],out[j]):j-=1
            if not np.array_equal(out[j],keep[-1]):keep.append(out[j])
            i=j
        return np.asarray(keep),{'tests':self.tests,'reason':'detour','nodes':nodes}


def attached_translation(parent_R,parent_t,parent_anchor,child_R,child_anchor):
    """World child translation that aligns named local anchors; rotations are authored."""
    return (np.asarray(parent_R)@np.asarray(parent_anchor)+np.asarray(parent_t)
            -np.asarray(child_R)@np.asarray(child_anchor))


def support_translation(vertices,R,xy,height):
    """Place lowest vertex on flat Z=height; preserve supplied world XY."""
    p=np.asarray(vertices,float)@np.asarray(R,float).T
    return np.r_[np.asarray(xy,float),height-p[:,2].min()]
