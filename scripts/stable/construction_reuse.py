"""Optional project-local reuse of immutable, static construction-plan meshes.

Geometry keys must cover ALL local constructor inputs (including baked color,
source data, resolution and fit dependencies). Keep identity, transform and
optional uniform material tint separate. Not an asset database or renderer.
"""
from dataclasses import dataclass
import json
import struct
from pathlib import Path
import numpy as np
from motion_adaptive import ComponentCache

_AXIS=np.array([[1.,0,0],[0,0,1.],[0,-1.,0]])
def _readonly(a,dtype):
    a=np.ascontiguousarray(a,dtype=dtype)
    return np.frombuffer(a.tobytes(),dtype=a.dtype).reshape(a.shape)

@dataclass(frozen=True,eq=False)
class Mesh:
    """Author-space positions, triangle indices, unit normals and optional sRGB 0..255 vertices."""
    p:np.ndarray
    f:np.ndarray
    n:np.ndarray
    c:np.ndarray|None=None
    def __post_init__(self):
        p,f,n=np.asarray(self.p),np.asarray(self.f),np.asarray(self.n)
        if p.ndim!=2 or p.shape[1]!=3 or len(p)==0 or n.shape!=p.shape:
            raise ValueError('expected nonempty Nx3 positions and normals')
        if f.ndim!=2 or f.shape[1]!=3 or len(f)==0 or f.dtype.kind not in 'iu' or f.min()<0 or f.max()>=len(p) or f.max()>np.iinfo(np.uint32).max:
            raise ValueError('invalid triangle indices')
        p,n=p.astype('<f4'),n.astype('<f4')
        if not np.isfinite(p).all() or not np.isfinite(n).all() or not np.allclose(np.linalg.norm(n,axis=1),1.,rtol=0,atol=.002):
            raise ValueError('nonfinite geometry or nonunit normals')
        c=self.c
        if c is not None:
            c=np.asarray(c,dtype='<f4')
            if c.shape!=p.shape or not np.isfinite(c).all() or c.min()<0 or c.max()>255:
                raise ValueError('invalid baked RGB')
        for name,arr,dt in [('p',p,'<f4'),('f',f,'<u4'),('n',n,'<f4')]:
            object.__setattr__(self,name,_readonly(arr,dt))
        if c is not None:object.__setattr__(self,'c',_readonly(c,'<f4'))
    @property
    def nbytes(self):
        return self.p.nbytes+self.f.nbytes+self.n.nbytes+(0 if self.c is None else self.c.nbytes)

@dataclass(frozen=True,eq=False)
class Instance:
    """Independent named static placement. Proper rotation, positive scale, optional uniform color."""
    name:str
    mesh:Mesh
    rotation:np.ndarray
    translation:np.ndarray
    scale:tuple=(1.,1.,1.)
    color:tuple=(255.,255.,255.)
    def __post_init__(self):
        if not isinstance(self.name,str) or not self.name or not isinstance(self.mesh,Mesh):raise ValueError('invalid name or mesh')
        R,t,s,c=map(lambda a:np.asarray(a,float),(self.rotation,self.translation,self.scale,self.color))
        if R.shape!=(3,3) or t.shape!=(3,) or s.shape!=(3,) or c.shape!=(3,) or not all(np.isfinite(x).all() for x in (R,t,s,c)):
            raise ValueError('invalid transform or color')
        if not np.allclose(R.T@R,np.eye(3),rtol=0,atol=1e-8) or not np.isclose(np.linalg.det(R),1.,rtol=0,atol=1e-8) or min(s)<=0:
            raise ValueError('need proper rotation and positive scale')
        if min(c)<0 or max(c)>255 or (self.mesh.c is not None and not np.all(c==255)):
            raise ValueError('uniform color or baked RGB, not both')
        # Reject float32 overflow before export; zero/near-zero singular scales fail safely.
        A=R@np.diag(s)
        if not np.isfinite(A.astype('<f4')).all() or np.any(s.astype('<f4')==0) or not np.isfinite(t.astype('<f4')).all():
            raise ValueError('transform outside float32 range')
        object.__setattr__(self,'rotation',_readonly(R,'<f8'));object.__setattr__(self,'translation',_readonly(t,'<f8'))
        object.__setattr__(self,'scale',tuple(s.tolist()));object.__setattr__(self,'color',tuple(c.tolist()))

class ReuseBank:
    """One bounded project/recipe bank; cross-plan reuse only for matching exact signature keys."""
    def __init__(self):
        self.local=ComponentCache();self.world=ComponentCache()
    def template(self,signatures,component,build,counts=None):
        key=signatures.key(component)
        def make():
            value=build()
            if not isinstance(value,Mesh):raise TypeError('constructor must return Mesh')
            return value
        return self.local.evaluate(key,key,make,counts,counter='templates')
    def instance(self,plan,component,build,*,signatures=None,frames=None,scale=(1,1,1),color=(255,255,255),counts=None):
        signatures=plan.signatures() if signatures is None else signatures
        if signatures.graph is not plan:raise ValueError('signatures belong to another plan')
        frames=plan.solve() if frames is None else frames
        R,t=frames[component]
        return Instance(component,self.template(signatures,component,build,counts),R,t,scale,color)
    def bake(self,namespace,instance,counts=None):
        """Return read-only author-space (P,F,N,C) for ordinary parts.export.
        Namespace is the independent model/scene identity, not a geometry key.
        """
        if not isinstance(namespace,str) or not namespace:raise ValueError('explicit namespace required')
        m=instance.mesh;R=instance.rotation;t=instance.translation;s=instance.scale
        key=(m,R.tobytes(),t.tobytes(),s,instance.color)
        def make():
            A=R@np.diag(s)
            p=m.p@A.T+t;n=m.n@np.linalg.inv(A);n=n/np.linalg.norm(n,axis=1)[:,None]
            if not np.isfinite(p.astype('<f4')).all() or not np.isfinite(n).all():raise ValueError('invalid transformed vertices or normals')
            c=m.c if m.c is not None else _readonly(np.tile(instance.color,(len(p),1)),'<f4')
            return _readonly(p,'<f4'),m.f,_readonly(n,'<f4'),c
        return self.world.evaluate((namespace,instance.name),key,make,counts,counter='placements')
    def prune(self,namespace,active_names):
        names=set(active_names)
        for key in tuple(self.world.entries):
            if key[0]==namespace and key[1] not in names:del self.world.entries[key]
    def clear(self):
        self.local.reset();self.world.reset()

def _linear(c):
    v=np.asarray(c,dtype='<f4')/255.
    return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4).astype('<f4')

def export_shared(path,instances,*,share=True):
    """Optional ordinary GLB 2.0 static, untextured, vertex or uniform RGB exporter.
    Keep named nodes and shared geometry/accessors; no UV, skins, animation,
    transparency, instanced-renderer extension, or arbitrary material features.
    Use existing parts/textured exporters for unsupported cases.
    """
    instances=list(instances)
    if not instances or not all(isinstance(x,Instance) for x in instances) or len({x.name for x in instances})!=len(instances):
        raise ValueError('require nonempty uniquely named instances')
    views=[];access=[];chunks=[];materials=[];mat_ids={};geo_ids={};bounds={};meshes=[];mesh_ids={};nodes=[];offset=0
    def acc(a,typ,component,target):
        nonlocal offset
        a=np.ascontiguousarray(a);b=a.tobytes();assert offset%4==0
        vi=len(views);views.append(dict(buffer=0,byteOffset=offset,byteLength=len(b),target=target));chunks.append(b);offset+=len(b)
        row=dict(bufferView=vi,componentType=component,count=len(a),type=typ)
        if typ=='VEC3' and target==34962:row.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        access.append(row);return len(access)-1
    for i,x in enumerate(instances):
        m=x.mesh;g=m if share else i
        if g not in geo_ids:
            p=(m.p@_AXIS.T).astype('<f4');n=(m.n@_AXIS.T).astype('<f4')
            attrs={'POSITION':acc(p,'VEC3',5126,34962),'NORMAL':acc(n,'VEC3',5126,34962)}
            if m.c is not None:attrs['COLOR_0']=acc(_linear(m.c),'VEC3',5126,34962)
            geo_ids[g]=(attrs,acc(m.f.ravel(),'SCALAR',5125,34963))
            bounds[g]=np.max(np.abs(p),axis=0).astype(float)
        c=x.color
        if c not in mat_ids:
            mat_ids[c]=len(materials);materials.append(dict(doubleSided=True,pbrMetallicRoughness=dict(baseColorFactor=[*_linear(c).tolist(),1.],metallicFactor=0.,roughnessFactor=.8)))
        mi=mat_ids[c];key=(g,mi)
        if key not in mesh_ids:
            attrs,idx=geo_ids[g];mesh_ids[key]=len(meshes);meshes.append(dict(primitives=[dict(attributes=attrs,indices=idx,material=mi,mode=4)]))
        X=np.eye(4);X[:3,:3]=_AXIS@(x.rotation@np.diag(x.scale))@_AXIS.T;X[:3,3]=_AXIS@x.translation
        # Detect unrepresentable world vertices without baking all geometry: bound by local maxima and transform size.
        bound=np.abs(X[:3,:3])@bounds[g]+np.abs(X[:3,3])
        if np.any(bound>np.finfo(np.float32).max):raise ValueError('transformed bounds exceed float32')
        nodes.append(dict(name=x.name,mesh=mesh_ids[key],matrix=X.flatten(order='F').tolist()))
    blob=b''.join(chunks)
    doc=dict(asset={'version':'2.0','generator':'CPU3D construction reuse'},scene=0,scenes=[{'nodes':list(range(len(nodes)))}],nodes=nodes,meshes=meshes,materials=materials,buffers=[{'byteLength':len(blob)}],bufferViews=views,accessors=access)
    j=json.dumps(doc,separators=(',',':'),allow_nan=False).encode();j+=b' '*((-len(j))%4)
    with open(path,'wb') as f:
        f.write(struct.pack('<4sII',b'glTF',2,28+len(j)+len(blob)));f.write(struct.pack('<I4s',len(j),b'JSON'));f.write(j);f.write(struct.pack('<I4s',len(blob),b'BIN\0'));f.write(blob)
    return dict(nodes=len(nodes),geometry_sets=len(geo_ids),mesh_records=len(meshes),materials=len(materials),glb_bytes=Path(path).stat().st_size)
