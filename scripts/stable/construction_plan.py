"""Optional unified visual/construction planning; no new geometry or rendering engine.

Records describe named local shapes, anchors, world rotations and exact fit
interfaces. Storyboard evidence/questions are metadata. Cache reuse remains
the caller's responsibility, using these keys and the existing ComponentCache.
"""
from dataclasses import dataclass, field
import copy
import math
import numpy as np
from scene_assembly import attached_translation

def _vector(v):
    q=np.asarray(v,float)
    if q.shape!=(3,) or not np.isfinite(q).all():raise ValueError("invalid three-vector")
    return q

def freeze(value):
    """Exact, finite, tagged JSON-like values; no tolerance or quantization."""
    if value is None:return ('none',)
    if isinstance(value,bool):return ('bool',value)
    if isinstance(value,str):return ('str',value)
    if isinstance(value,int):return ('int',value)
    if isinstance(value,float):
        if not math.isfinite(value):raise ValueError("nonfinite planning value")
        return ('float',value)
    if isinstance(value,(tuple,list)):return ('sequence',tuple(freeze(x) for x in value))
    if isinstance(value,dict):
        if any(not isinstance(k,str) for k in value):raise ValueError("planning mapping keys must be strings")
        return ('mapping',tuple((k,freeze(value[k])) for k in sorted(value)))
    raise TypeError("unsupported planning value: "+str(type(value)))

@dataclass
class ConstructionPlan:
    records:list
    storyboard:dict=field(default_factory=dict)
    recipe_revision:str="1"

    def __post_init__(self):
        # Own the snapshot: mutating the caller's dictionaries cannot rewrite it.
        self.records=copy.deepcopy(self.records)
        self.storyboard=copy.deepcopy(self.storyboard)
        if not isinstance(self.recipe_revision,str) or not self.recipe_revision:raise ValueError("missing recipe revision")
        freeze(self.storyboard)
        self.by_id={r['id']:r for r in self.records}
        if len(self.by_id)!=len(self.records):raise ValueError("duplicate component")
        for r in self.records:
            if not isinstance(r['id'],str) or not r['id']:raise ValueError("invalid component ID")
            if not isinstance(r['kind'],str) or not r['kind']:raise ValueError("invalid construction kind")
            freeze(r['parameters'])
            R=np.asarray(r['rotation'],float)
            if R.shape!=(3,3) or not np.isfinite(R).all() or not np.allclose(R.T@R,np.eye(3),rtol=0,atol=1e-8) or not np.isclose(np.linalg.det(R),1,rtol=0,atol=1e-8):
                raise ValueError("bad orientation: "+r['id'])
            for v in r['anchors'].values():_vector(v)
            deps=r.get('build_dependencies',[])
            if len(set(deps))!=len(deps):raise ValueError("duplicate shape dependency")
            for d in deps:
                if d not in self.by_id:raise ValueError("missing build dependency")
            for d in r.get('dependency_scopes',{}):
                if d not in deps:raise ValueError("scope without declared shape edge: "+r['id'])
            p=r.get('parent')
            if p:
                if p not in self.by_id:raise ValueError("missing parent")
                if r['parent_anchor'] not in self.by_id[p]['anchors'] or r['own_anchor'] not in r['anchors']:raise ValueError("missing named anchor")
            else:_vector(r['origin'])
        self.order=self._order(lambda r:[r['parent']] if r.get('parent') else [])
        self.shape_order=self._order(lambda r:r.get('build_dependencies',[]))

    def _order(self,dependencies):
        done=set();visiting=set();order=[]
        def visit(k):
            if k in done:return
            if k in visiting:raise ValueError("cycle")
            visiting.add(k)
            for d in dependencies(self.by_id[k]):visit(d)
            visiting.remove(k);done.add(k);order.append(k)
        for k in self.by_id:visit(k)
        return order

    def solve(self):
        """Authored WORLD rotations, named anchor coincidence; not IK/physics."""
        frames={}
        for k in self.order:
            r=self.by_id[k];R=np.asarray(r['rotation'],float)
            if r.get('parent'):
                p=r['parent'];P,t=frames[p]
                t=attached_translation(P,t,self.by_id[p]['anchors'][r['parent_anchor']],R,r['anchors'][r['own_anchor']])
            else:t=np.asarray(r['origin'],float)
            frames[k]=(R,t)
        return frames

    def descendants(self,ids):
        affected=set(ids)
        for k in self.order:
            if self.by_id[k].get('parent') in affected:affected.add(k)
        return [k for k in self.order if k in affected]

    def audit(self,frames,tolerance=.001):
        """Check declared coincident anchors; not surface collision/gap detection."""
        if not math.isfinite(tolerance) or tolerance<0:raise ValueError("invalid anchor tolerance")
        findings=[]
        for k in self.order:
            r=self.by_id[k];p=r.get('parent')
            if not p:continue
            P,t=frames[p];R,s=frames[k]
            a=P@self.by_id[p]['anchors'][r['parent_anchor']]+t
            b=R@r['anchors'][r['own_anchor']]+s
            gap=float(np.linalg.norm(a-b))
            findings.append(dict(parent=p,child=k,relationship=r.get('relationship','coincident anchors'),gap_mm=gap*1000,tolerance_mm=tolerance*1000,status='PASS' if gap<=tolerance else 'FAIL'))
        return findings

    def signatures(self,mode='scoped'):
        return SignatureGraph(self,mode)

    def changes(self,previous,mode='scoped'):
        """Compare immutable plan snapshots. Repose includes regenerated outputs.
        Geometry and appearance inputs must all be declared in parameters.
        """
        a=previous.signatures(mode);b=self.signatures(mode)
        fa=previous.solve();fb=self.solve()
        regen=[];repose=[];keep=[]
        for k in self.order:
            if k not in previous.by_id or a.key(k)!=b.key(k):
                regen.append(k);repose.append(k)
            elif not all(np.array_equal(x,y) for x,y in zip(fa[k],fb[k])):
                repose.append(k)
            else:keep.append(k)
        return dict(regenerate=regen,repose=repose,preserve=keep,removed=[k for k in previous.order if k not in self.by_id],scope_events=b.events)

    def sidecar(self,frames=None):
        if frames is None:frames=self.solve()
        return dict(schema='cpu3d-construction-plan/1',recipe_revision=self.recipe_revision,units='authored units; prefer metres',axes='author Z-up; -Y forward; +X subject left',storyboard=copy.deepcopy(self.storyboard),records=[dict(copy.deepcopy(r),world_translation=frames[r['id']][1].tolist()) for r in self.records])

class SignatureGraph:
    """Per-plan exact shape keys; optional named fit dependencies on root providers."""
    def __init__(self,graph,mode='scoped'):
        if mode not in ('whole','scoped'):raise ValueError(mode)
        self.graph=graph;self.by=graph.by_id;self.mode=mode
        self.events=[];self._whole={};self._effective={}

    def whole(self,id):
        if id in self._whole:return self._whole[id]
        r=self.by[id]
        key=('whole-v1',self.graph.recipe_revision,r['kind'],freeze(r['parameters']),tuple((k,self.whole(k)) for k in r.get('build_dependencies',[])))
        self._whole[id]=key;return key

    def port(self,provider,name):
        r=self.by[provider];ports=r.get('interfaces',{})
        p=ports.get(name) if isinstance(ports,dict) and isinstance(name,str) else None
        if not isinstance(p,dict) or not p:return None,'unpublished interface'
        if not isinstance(p.get('version'),str) or not p['version'] or 'value' not in p:return None,'incomplete interface'
        known=p.get('known_inputs')
        if not isinstance(known,(list,tuple)) or not all(isinstance(x,str) for x in known):return None,'missing or invalid known_inputs'
        unknown=set(r['parameters'])-set(known)
        if unknown:return None,'unclassified provider input(s): '+','.join(sorted(unknown))
        if r.get('build_dependencies'):return None,'upstream shape dependency not classified'
        try:v=freeze(p['value'])
        except (ValueError,TypeError):return None,'invalid interface value'
        return ('port-v1',self.graph.recipe_revision,r['kind'],name,p['version'],v),'contract'

    def key(self,id):
        if id in self._effective:return self._effective[id]
        if self.mode=='whole':return self.whole(id)
        r=self.by[id];edges=[]
        for d in r.get('build_dependencies',[]):
            scope=r.get('dependency_scopes',{}).get(d)
            if scope:
                sig,why=self.port(d,scope)
                if sig is not None:
                    self.events.append((id,d,scope,'scoped',why));edges.append((d,scope,sig));continue
                self.events.append((id,d,scope,'whole-fallback',why));edges.append((d,'whole-fallback',self.whole(d)));continue
            edges.append((d,'effective',self.key(d)))
        key=('effective-v1',self.graph.recipe_revision,r['kind'],freeze(r['parameters']),tuple(edges))
        self._effective[id]=key;return key

# Compatibility spelling for the isolated experiment harnesses.
Graph=ConstructionPlan
