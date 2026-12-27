"""Last touches on a finished model: real materials, a see-through preview, and a check for loose parts.

  import finish
  finish.export('out/chair.glb',{'Seat':'cloth','Legs':'wood','Table top glass':'glass'})        instead of parts.export(...)
  python finish.py out/chair.glb --out look        pictures with see-through glass, and the loose-parts check

Shapes and colors are not changed. Your part colors stay; the material says how the surface behaves in Blender or a game engine.
"""
import argparse,fnmatch,json,struct,sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import label,binary_fill_holes
from scipy.spatial import cKDTree

# metalness, roughness, opacity
MATERIALS=dict(paint=(0.,.5,1.),matte=(0.,.8,1.),metal=(1.,.4,1.),chrome=(1.,.08,1.),rubber=(0.,.92,1.),wood=(0.,.6,1.),cloth=(0.,.97,1.),leather=(0.,.5,1.),plastic=(0.,.35,1.),stone=(0.,.88,1.),glass=(0.,.04,.28))
KIT=dict(tire='rubber',tread='rubber')          # pieces of hard_surface_kit wheels, so one wheel part can hold both rubber and metal

def _read(path):
    raw=Path(path).read_bytes();n=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+n]),bytearray(raw[28+n:])
def _write(path,doc,blob):
    j=json.dumps(doc,separators=(',',':')).encode();j+=b' '*(-len(j)%4);Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(blob))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(blob),b'BIN\0')+bytes(blob))

def _match(key,names):
    """Exact name, wildcard, or a piece of the name."""
    if key in names:return [key]
    k=key.lower();hit=[n for n in names if fnmatch.fnmatch(n.lower(),k)] if any(c in k for c in '*[') else [n for n in names if k in n.lower()]
    if not hit:raise ValueError(f'No part matches "{key}". Parts: '+', '.join(list(names)[:60]))
    return hit

def apply(path,materials=None,cats=None,sizes=None):
    """Sets materials in an existing GLB, by part name. Later entries win. A part with the word glass in its name becomes glass unless you say otherwise.
    Returns which material each part got."""
    doc,blob=_read(path);names=[n.get('name','') for n in doc['nodes'] if 'mesh' in n];want={n:'glass' for n in names if 'glass' in n.lower().replace('_',' ').replace('-',' ').split()};chosen=set()
    for key,m in (materials or {}).items():
        if m not in MATERIALS:raise ValueError(f'Unknown material "{m}". Use one of: '+', '.join(MATERIALS))
        for n in _match(key,names):want[n]=m;chosen.add(n)
    index={};made={}
    def material(old,m):
        if (old,m) not in index:
            d=json.loads(json.dumps(doc['materials'][old]));metal,rough,alpha=MATERIALS[m];p=d.setdefault('pbrMetallicRoughness',{});p.update(metallicFactor=metal,roughnessFactor=rough);d['name']=m if 'baseColorTexture' not in p else f"{d.get('name','textured')} ({m})"
            p['baseColorFactor']=[*p.get('baseColorFactor',[1,1,1,1])[:3],alpha];d['alphaMode']='BLEND' if alpha<1 else 'OPAQUE';d.pop('alphaCutoff',None)
            index[old,m]=len(doc['materials']);doc['materials'].append(d)
        return index[old,m]
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        name=node.get('name','');prims=doc['meshes'][node['mesh']]['primitives'];per=None
        if name not in chosen and cats and len(prims)==1 and len(cats.get(name,()))==len(sizes.get(name,())):
            per=[want.get(name) or KIT.get(c) for c in cats[name]]
            if len(set(per))==1:per=None if per[0] is None else per
        if per and len(set(per))>1:                         # one part, two materials: sort its triangles by material and give each its own slice
            q=prims[0];a=doc['accessors'][q['indices']];v=doc['bufferViews'][a['bufferView']];o=v.get('byteOffset',0)+a.get('byteOffset',0)
            if a['componentType']!=5125 or a['count']!=3*sum(sizes[name]):continue
            I=np.frombuffer(bytes(blob[o:o+a['count']*4]),'<u4').reshape(-1,3);k=np.repeat(np.arange(len(per)),sizes[name]);kinds=list(dict.fromkeys(per));g=np.array([kinds.index(m) for m in per])[k];s=np.argsort(g,kind='stable');blob[o:o+a['count']*4]=I[s].tobytes();new=[];at=0
            for z,m in enumerate(kinds):
                c=int((g==z).sum());doc['accessors'].append(a|dict(byteOffset=a.get('byteOffset',0)+at*12,count=c*3));new.append(q|dict(indices=len(doc['accessors'])-1,material=q['material'] if m is None else material(q['material'],m)));at+=c
            doc['meshes'][node['mesh']]['primitives']=new;made[name]=' + '.join(m or 'as painted' for m in kinds)
        else:
            m=want.get(name) or (per[0] if per else None)
            if m:
                for q in prims:q['material']=material(q.get('material',0),m)
                made[name]=m
    _write(path,doc,blob);return made

def export(path,materials=None,textured=None):
    """parts.export (or textured.Textured().export with parts.GROUPS) plus materials. Returns the usual report and the material of each part."""
    import parts
    r=textured.export(path,parts.GROUPS) if textured is not None else parts.export(path);r['materials']=apply(path,materials,None if textured is not None else dict(parts.CATS),{n:[len(a[1]) for a in v] for n,v in parts.GROUPS.items()});return r

# ---------- see-through pictures ----------
class Look:
    """Per-pixel pictures of a GLB in which glass is see-through and smooth surfaces get a soft highlight. Not a realistic renderer."""
    def __init__(s,path):
        from preview_uv import load,RasterUV
        from native import Raster
        s.p,s.n,s.tint,s.uv,s.tex,s.f,s.names,im=load(path);s.r=RasterUV(im);s.z=Raster();doc,_=_read(path);alpha=[];rough=[];metal=[]
        def walk(i):
            n=doc['nodes'][i]
            if 'mesh' in n:
                for q in doc['meshes'][n['mesh']]['primitives']:
                    m=doc['materials'][q['material']] if 'material' in q else {};b=m.get('pbrMetallicRoughness',{});c=doc['accessors'][q['attributes']['POSITION']]['count'];alpha.append(np.full(c,b.get('baseColorFactor',[1,1,1,1])[3] if m.get('alphaMode')=='BLEND' else 1.));rough.append(np.full(c,b.get('roughnessFactor',1.)));metal.append(np.full(c,b.get('metallicFactor',1.)))
            for c in n.get('children',[]):walk(c)
        for i in doc['scenes'][doc.get('scene',0)]['nodes']:walk(i)
        s.alpha,s.rough,s.metal=map(np.concatenate,(alpha,rough,metal));s.clear=s.alpha[s.f[:,0]]<1
    def shade(s,q,R,size,back=230.):
        """q: projected points with a depth that is larger when closer; R: rows screen right, screen down, toward the viewer."""
        h,w=size[1],size[0];a=np.array([-.5,-.7,.8]);a/=np.linalg.norm(a);v=s.n@R.T;v=np.where(v[:,2:]<0,-v,v);half=a+[0,0,1];half/=np.linalg.norm(half);power=2/np.maximum(s.rough,.06)**2;spec=np.maximum(v@half,0)**power*(1-s.rough)**2*(.25+.5*s.metal);light=.64+.36*np.maximum(v@a,0)+spec
        solid=s.f[~s.clear];img=np.full((h,w,3),back,'f4') if not len(solid) else s.r(q,solid,(h,w),s.tint,s.uv,s.tex,light,back)
        if s.clear.any():
            zs=s.z(q,solid,(h,w)) if len(solid) else np.full((h,w),-np.inf);g=s.f[s.clear];zg=s.z(q,g,(h,w));see=np.isfinite(zg)&(zg>zs);layer=s.r(q,g,(h,w),s.tint,s.uv,s.tex,light,back);al=float(s.alpha[s.f[s.clear][:,0]].mean());img=np.where(see[...,None],layer*al+img*(1-al)+6,img)
        return img.clip(0,255)
    def draw(s,yaw,pitch,size=(960,640),zoom=1.,ss=2):
        from native import basis
        R=basis(-yaw,pitch);c=(s.p.min(0)+s.p.max(0))/2;q=(s.p-c)@R.T;k=.45*min(size[0]/max(abs(q[:,0]).max(),1e-9),size[1]/max(abs(q[:,1]).max(),1e-9))*zoom*ss;q=np.c_[q[:,:2]*k+np.array(size)*ss/2,q[:,2]]
        im=s.shade(q,R,(size[0]*ss,size[1]*ss)).reshape(size[1],ss,size[0],ss,3).mean((1,3));return Image.fromarray((im+.5).astype('u1'))

# ---------- loose parts ----------
def loose(path,ignore=(),cells=260,smallest=.01,anchor='ground'):
    """Finds pieces that touch nothing. The model is filled into a fine grid. In ground mode, disconnected components above the inferred floor are reported; in largest mode, the largest connected component is the anchor. Components at least 1% of the model's size are considered, with the gap to its nearest neighbour. Gaps under about half a percent of the model's size count as touching.
    ignore: names of parts that are meant to float, such as a balloon or a hanging lamp.
    anchor: ground (default, infer floor at the minimum Y) or largest (isolated free-floating asset)."""
    if anchor not in ("ground","largest"):raise ValueError("anchor must be ground or largest")
    from preview import read_glb
    from photo_check import part_points
    p,_,_,f,_=read_glb(path);p=np.asarray(p,float);f=np.asarray(f,int);pp=part_points(path,p.astype('f4'));names=list(pp);start=np.cumsum([0]+[len(v) for v in pp.values()])
    owner=_owners(path,names);size=np.ptp(p,axis=0);L=float(size.max());h=L/cells;t=p[f];k=np.maximum(1,np.ceil(np.linalg.norm(np.stack([t[:,1]-t[:,0],t[:,2]-t[:,1],t[:,0]-t[:,2]],1),axis=2).max(1)/(h*.7)).astype(int));P=[];F=[]
    for n in np.unique(k):                                 # points on every triangle, closer together than one cell
        i=np.nonzero(k==n)[0];a,b=np.meshgrid(np.arange(n+1),np.arange(n+1));m=a+b<=n;w=np.c_[a[m],b[m]]/n
        for c in range(0,len(i),max(1,2000000//len(w))):j=i[c:c+max(1,2000000//len(w))];P.append((t[j,0,None]+w[None,:,:1]*(t[j,1]-t[j,0])[:,None]+w[None,:,1:]*(t[j,2]-t[j,0])[:,None]).reshape(-1,3));F.append(np.repeat(j,len(w)))
    P=np.concatenate(P);F=np.concatenate(F);lo=p.min(0)-2*h;I=np.floor((P-lo)/h).astype(int);shape=I.max(0)+3;grid=np.zeros(shape,bool);grid[tuple(I.T)]=True;grid=binary_fill_holes(grid);lab,n=label(grid,np.ones((3,3,3)))
    if n<=1:return dict(loose=[],bodies=1,tolerance=round(1.5*h,4))
    of=lab[tuple(I.T)];count=np.bincount(lab[grid],minlength=n+1);main=int(count.argmax());out=[];stand=0;floor=p[:,1].min()+1.5*h
    for c in range(1,n+1):
        if anchor=="largest" and c==main:continue
        s=of==c;q=P[s];span=float(np.ptp(q,axis=0).max())
        if anchor=='ground' and q[:,1].min()<=floor:stand+=1;continue
        if span<smallest*L:continue
        rest=P[~s];rest_f=F[~s];d,i=cKDTree(rest).query(q[::max(1,len(q)//4000)]);j=int(d.argmin());who=[names[u] for u in dict.fromkeys(owner[f[F[s]][:,0]].tolist())]
        if ignore and all(any(k.lower() in w.lower() for k in ignore) for w in who):continue
        v=rest[i[j]]-q[::max(1,len(q)//4000)][j];ax=int(np.abs(v).argmax());way=(('left','right'),('up','down'),('forward','back'))[ax][0 if v[ax]>0 else 1]
        out.append(dict(parts=who[:4],size=round(span,3),gap=round(float(d[j]),4),nearest=names[owner[f[rest_f[i[j]],0]]],move=way,center=q.mean(0).round(3).tolist()))
    out.sort(key=lambda x:-x['size']);return dict(loose=out,bodies=n-len(out),tolerance=round(1.5*h,4))

def _owners(path,names):
    """Part number of every vertex, in the order preview.read_glb returns them."""
    doc,_=_read(path);o=[]
    def walk(i):
        n=doc['nodes'][i]
        if 'mesh' in n:
            m=doc['meshes'][n['mesh']];c=sum(doc['accessors'][q['attributes']['POSITION']]['count'] for q in m['primitives']);o.append(np.full(c,names.index(n.get('name',m.get('name',str(i))))))
        for c in n.get('children',[]):walk(c)
    for i in doc['scenes'][doc.get('scene',0)]['nodes']:walk(i)
    return np.concatenate(o)

def tell(r):
    """One line for people."""
    if not r['loose']:return True,'nothing floats'
    return False,'; '.join(f"{' + '.join(x['parts'])} floats {x['gap']:.3g} from {x['nearest']}, move it {x['move']}" for x in r['loose'][:5])+(f" and {len(r['loose'])-5} more" if len(r['loose'])>5 else '')

def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);ap.add_argument('model',type=Path);ap.add_argument('--out',type=Path);ap.add_argument('--ignore',nargs='*',default=[],help='parts that are meant to float');ap.add_argument('--anchor',choices=('ground','largest'),default='ground',help='ground for grounded scenes; largest for free-floating assets');ap.add_argument('--yaw',type=float,default=32);ap.add_argument('--pitch',type=float,default=16);ap.add_argument('--width',type=int,default=1200);ap.add_argument('--height',type=int,default=800);a=ap.parse_args()
    ok,text=tell(loose(a.model,a.ignore,anchor=a.anchor));print(f"LOOSE {'OK   ' if ok else 'FIX  '} {text}")
    if a.out:
        a.out.mkdir(parents=True,exist_ok=True);k=Look(a.model)
        for n,y in (('look',a.yaw),('look_other_side',a.yaw+180)):k.draw(y,a.pitch,(a.width,a.height)).save(a.out/(n+'.png'));print(a.out/(n+'.png'))
    return int(not ok)
if __name__=='__main__':sys.exit(main())
