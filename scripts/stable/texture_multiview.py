"""Optional CPU reference-to-UV finish for static, flat-export CPU3D GLBs.
Usage: python texture_multiview.py model.glb plan.json --out new.glb
Add --landmarks for a conservative, reserved-point-checked local correction.
See references/multi-view-texture.md. No changes to geometry or Studio renderer.
"""
from pathlib import Path
import numpy as np, ctypes as ct, io, json, struct, copy, time, argparse, hashlib
from collections import Counter
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates,distance_transform_edt,gaussian_filter
from uv_local import smooth
import fit_points as F
import textured as TX
from native import Raster
from preview import read_glb
from portable import compile_cpp
R=Path(__file__).resolve().parent
_lib=None
_loaded=False
def atlas_lib():
 global _lib,_loaded
 if not _loaded:
  _lib=compile_cpp(R/'texture_atlas.cpp');_loaded=True
  if _lib:
   _lib.atlas.argtypes=[ct.c_int,ct.c_int]+[ct.c_void_p]*4+[ct.c_int]+[ct.c_void_p]*2
   _lib.atlas.restype=None
 return _lib
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def info(path):
 raw=Path(path).read_bytes()
 if len(raw)<28 or struct.unpack_from('<4sII',raw)!=(b'glTF',2,len(raw)):raise ValueError('Need GLB 2.0')
 k=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+k]);b=raw[28+k:]
 if raw[16:20]!=b'JSON' or raw[24+k:28+k]!=b'BIN\0' or len(doc.get('buffers',[]))!=1:raise ValueError('Need a single embedded GLB buffer')
 return doc,b
def acc(doc,b,i):
 a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']];dtype=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]);n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
 return np.ndarray((a['count'],n),dtype,b,v.get('byteOffset',0)+a.get('byteOffset',0),(v.get('byteStride',n*dtype.itemsize),dtype.itemsize)).copy()
def auth(p):return p[:,[0,2,1]]*[1,-1,1]
def atlas_uv(p,f,n=None):
 # Six disjoint local planar charts (split opposite-facing planes). UV padding leaves room for dilation.
 p=np.asarray(p,float); f=np.asarray(f,int);a,b,c=p[f].transpose(1,0,2);g=np.cross(b-a,c-a);axis=np.argmax(np.abs(g),1);sgn=(g[np.arange(len(g)),axis]>=0).astype(int);chart=2*axis+sgn
 P,faces,N,idx,K=TX.split_charts(p,f,chart,n)
 result=np.empty((len(P),2))
 for k in np.unique(K):
  m=K==k;ax=k//2;axes=[i for i in range(3) if i!=ax];q=P[m][:,axes];low=q.min(0);hi=q.max(0);q=(q-low)/np.maximum(hi-low,1e-7)
  q[:,1]=1-q[:,1];q=.04+.92*q;result[m]=(q+[k%3,k//3])/[3,2]
 return P,faces,N,result

def atlas_samples(p,n,uv,f,W,H):
 f=np.ascontiguousarray(f,'u4');p=np.ascontiguousarray(p,'f4');n=np.ascontiguousarray(n,'f4');uv=np.ascontiguousarray(uv,'f4')
 out=np.zeros((H,W,6),'f4');ok=np.zeros((H,W),'u1');lib=atlas_lib()
 if lib:lib.atlas(W,H,uv.ctypes.data,p.ctypes.data,n.ctypes.data,f.ctypes.data,len(f),out.ctypes.data,ok.ctypes.data)
 else:
  # Same pixel-centre barycentric raster without compiler. Slow on dense meshes.
  values=np.c_[p,n];u=uv*np.array([W,H])-.5
  for ids in f:
   a,b,c=u[ids];v=b-a;w=c-a;det=v[0]*w[1]-v[1]*w[0]
   if abs(det)<1e-9:continue
   l,t=np.maximum(np.ceil(u[ids].min(0)).astype(int),0);r,bot=np.minimum(np.floor(u[ids].max(0)).astype(int),[W-1,H-1])
   if l>r or t>bot:continue
   yy,xx=np.mgrid[t:bot+1,l:r+1];x=xx-a[0];y=yy-a[1];B=(x*w[1]-y*w[0])/det;C=(y*v[0]-x*v[1])/det;A=1-B-C;mask=np.minimum(np.minimum(A,B),C)>=-1e-5
   iy,ix=yy[mask],xx[mask];_,b,c=ids;new=A[mask,None]*values[ids[0]]+B[mask,None]*values[b]+C[mask,None]*values[c]
   old=ok[iy,ix];collision=(old==2)|((old==1)&(np.linalg.norm(out[iy,ix,:3]-new[:,:3],axis=1)>1e-5))
   ok[iy,ix]=np.where(collision,2,1);out[iy,ix]=new
 return out,ok==1,int((ok==2).sum())
def view_depth(c,P,faces,size,flat,raster):
 yaw,pitch=np.radians(c[:2]);back=np.array([np.sin(yaw)*np.cos(pitch),-np.cos(yaw)*np.cos(pitch),np.sin(pitch)])
 depth=(P-c[5:8])@back;xy=F.project(c,P,size,flat);z=raster(np.c_[xy,depth],faces,(size[1],size[0]));return z,back
def polys(size,rules):
 im=Image.new('L',size);d=ImageDraw.Draw(im)
 for p in rules.get('include',[]):d.polygon(p,fill=255)
 for p in rules.get('exclude',[]):d.polygon(p,fill=0)
 return np.asarray(im)>0
def masked_dist(mask):return distance_transform_edt(np.pad(mask,1))[1:-1,1:-1]
def sample(arr,xy,order=1,cval=0):
 return map_coordinates(arr,[xy[:,1],xy[:,0]],order=order,mode='constant',cval=cval,prefilter=False)
def local_displacement(q,control,target,radius):
 # Smooth residuals, regularized toward zero outside observed landmarks.
 # Chunk to bound memory on UV atlases.
 out=np.zeros_like(q,dtype=float)
 for i in range(0,len(q),16384):
  u=q[i:i+16384];dist2=((u[:,None,:]-control[None,:,:])**2).sum(2)
  w=np.exp(-dist2/(2*radius**2));out[i:i+len(u)]=w@(target-control)/np.maximum(w.sum(1)[:,None],.8)
 return out
def choose_registration(control,target,size):
 # Select correction size from training landmarks alone, using leave-one-out.
 # Independent held-out points are never consulted for the correction.
 candidates=[(min(size)*r,a) for r in (.06,.12,.22) for a in (0.,.25,.50,.75,1.)]
 residual=target-control;best=(float('inf'),0.,0.)
 for radius,alpha in candidates:
  D=((control[:,None,:]-control[None,:,:])**2).sum(2);W=np.exp(-D/(2*radius**2));np.fill_diagonal(W,0)
  pred=(W@residual)/np.maximum(W.sum(1)[:,None],.8)
  err=np.linalg.norm(residual-alpha*pred,axis=1)
  score=np.mean(np.minimum(err,60))+alpha*.12
  if score<best[0]:best=(score,radius,alpha)
 return best[1],best[2]
def camera_records(cfg,P,faces,root,landmarks=False):
 records=[];stats={};raster=Raster()
 for v in cfg['views']:
  im=Image.open(root/v['image']).convert('RGB');size=im.size
  rgb=np.asarray(im,float);pts={k:np.asarray(vv,float) for k,vv in v['model_points'].items()};src={k:np.asarray(x,float) for k,x in v['pixels'].items()}
  if v.get('flat',True) is not True:raise ValueError('Only orthographic reference cameras are supported')
  train=[k for k in src if k not in v.get('hold',[])];hold=[k for k in src if k in v.get('hold',[])]
  if len(train)<6 or any(k not in pts for k in src) or not all(x.shape==(3,) and np.isfinite(x).all() for x in pts.values()) or not all(x.shape==(2,) and np.isfinite(x).all() for x in src.values()):raise ValueError('Provide at least six finite named training correspondences')
  if np.linalg.matrix_rank(np.asarray([src[k] for k in train])-np.mean([src[k] for k in train],axis=0))<2:raise ValueError('Landmarks must cover a 2D region')
  if 'camera' in v:
   c=np.asarray(v['camera'],float)
   if c.shape!=(8,) or not np.isfinite(c).all():raise ValueError('Locked camera requires 8 finite fit_points values')
   fit_report='supplied locked orthographic camera'
  else:
   vv=F.View(v['name'],size,{k:src[k] for k in train},yaw=v['yaw'],pitch=v.get('pitch',0),flat=True,yaw_free=v.get('yaw_free',5),pitch_free=v.get('pitch_free',5))
   r=F.fit(lambda s:pts,{},{},[vv],tries=3,tolerance=4);c=r.cameras[0];fit_report=r.report()
  z,back=view_depth(c,P,faces,size,True,raster)
  control=F.project(c,[pts[k] for k in train],size,True);target=np.asarray([src[k] for k in train])
  hs=F.project(c,[pts[k] for k in hold],size,True) if hold else np.empty((0,2))
  target_h=np.asarray([src[k] for k in hold]).reshape(-1,2)
  errs=np.linalg.norm(hs-target_h,axis=1)
  radius,alpha=choose_registration(control,target,size) if landmarks else (min(size)*.12,0.)
  e2=np.linalg.norm(hs+alpha*local_displacement(hs,control,target,radius)-target_h,axis=1)
  # Reserved observations are a validation gate, not a new training objective.
  # If optional correction has no convincing benefit, retain direct projection.
  accepted=bool(alpha>0 and len(hold)>=3 and np.mean(e2)<.95*np.mean(errs))
  stats[v['name']]={'train':len(train),'hold':len(hold),'direct_hold':errs.tolist(),'candidate_hold':e2.tolist(),'candidate_strength':alpha,'applied_strength':alpha if accepted else 0.,'fit_report':fit_report,'camera':c.tolist()}
  if not accepted:alpha=0.
  masks={};lo={}
  for key,rule in v['masks'].items():
   mask=polys(size,rule)
   if not mask.any():continue
   # Source alpha and a normalized light-field estimate local to each material. 
   dist=masked_dist(mask); sigma=max(3,min(size)*.023);weight=gaussian_filter(mask.astype(float),sigma);low=np.stack([gaussian_filter(rgb[...,i]*mask,sigma)/np.maximum(weight,1e-6) for i in range(3)],-1)
   masks[key]=(dist,low,np.median(rgb[mask],axis=0))
  records.append(dict(name=v['name'],rgb=rgb,size=size,c=c,z=z,back=back,control=control,target=target,masks=masks,radius=radius,alpha=alpha))
 return records,stats
def texture(doc,b,prim):
 m=doc['materials'][prim['material']]['pbrMetallicRoughness'];i=doc['textures'][m['baseColorTexture']['index']]['source'];v=doc['bufferViews'][doc['images'][i]['bufferView']];o=v.get('byteOffset',0);return Image.open(io.BytesIO(b[o:o+v['byteLength']])).convert('RGB')
def patch(path,doc,b,changes):
 d=copy.deepcopy(doc);blob=bytearray(b)
 for index,img in changes.items():
  z=io.BytesIO();Image.fromarray(img).save(z,'PNG',compress_level=4);data=z.getvalue();blob.extend(b'\0'*(-len(blob)%4));j=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':len(blob),'byteLength':len(data)});blob.extend(data)
  j2=len(d['images']);d['images'].append({'name':d['materials'][index].get('name',str(index))+' - '+path.stem,'mimeType':'image/png','bufferView':j})
  tx=d['textures'][d['materials'][index]['pbrMetallicRoughness']['baseColorTexture']['index']];k=len(d['textures']);d['textures'].append({'source':j2,'sampler':tx['sampler']});d['materials'][index]['pbrMetallicRoughness']['baseColorTexture']['index']=k
 blob.extend(b'\0'*(-len(blob)%4));d['buffers'][0]['byteLength']=len(blob);j=json.dumps(d,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
 path.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(blob))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(blob),b'BIN\0')+blob)
 dd,bb=info(path);assert dd['accessors']==doc['accessors'] and dd['meshes']==doc['meshes'] and dd['nodes']==doc['nodes'] and bb[:len(b)]==b and all(x==y for i,(x,y) in enumerate(zip(dd['materials'],doc['materials'])) if i not in changes)
def selected(doc,cfg,b):
 names=Counter(n.get('name') for n in doc['nodes']);usage=Counter(q.get('material') for n in doc['nodes'] if 'mesh' in n for q in doc['meshes'][n['mesh']]['primitives'])
 supported=[]
 if any(any(k in n for k in ('matrix','translation','rotation','scale','skin')) for n in doc['nodes']) or doc.get('animations') or doc.get('skins'):raise ValueError('Use static CPU3D export with transforms baked before texture projection')
 if any(n.get('children') for n in doc['nodes']):raise ValueError('Use flat CPU3D named-module export')
 for name,key in cfg['modules'].items():
  if names[name]!=1:raise ValueError(f'{name}: name missing or ambiguous')
  node=next(n for n in doc['nodes'] if n.get('name')==name)
  if 'mesh' not in node or len(doc['meshes'][node['mesh']]['primitives'])!=1:raise ValueError(f'{name}: need one triangle primitive')
  prim=doc['meshes'][node['mesh']]['primitives'][0];at=prim['attributes'];mat=doc['materials'][prim['material']];m=mat['pbrMetallicRoughness'];base=m.get('baseColorTexture',{})
  if usage[prim['material']]!=1 or prim.get('mode',4)!=4 or not {'POSITION','NORMAL','TEXCOORD_0'}<=set(at) or 'COLOR_0' in at or not base or base.get('texCoord',0)!=0 or base.get('extensions') or prim.get('targets') or mat.get('alphaMode','OPAQUE')!='OPAQUE' or not np.allclose(m.get('baseColorFactor',[1,1,1,1]),1):raise ValueError(f'{name}: need unique opaque embedded untinted TEXCOORD_0 material')
  tex=doc['textures'][base['index']];sampler=doc['samplers'][tex['sampler']]
  if sampler.get('wrapS')!=33071 or sampler.get('wrapT')!=33071:raise ValueError(f'{name}: need clamp chart, not repeating UVs')
  uv=acc(doc,b,at['TEXCOORD_0'])
  if not np.isfinite(uv).all() or uv.min()<-1e-6 or uv.max()>1+1e-6:raise ValueError(f'{name}: UVs outside 0..1')
  supported.append((name,key,prim,uv))
 return supported
def run(model,plan,output,landmarks=False):
 start=time.perf_counter();model,plan,output=map(Path,(model,plan,output))
 if output.resolve()==model.resolve() or output.exists() or output.with_suffix('.json').exists():raise ValueError('Choose a fresh output GLB and report; original is never overwritten')
 before=digest(model);cfg=json.loads(plan.read_text());doc,b=info(model);modules_to_bake=selected(doc,cfg,b)
 if not modules_to_bake:raise ValueError('Select at least one named module')
 if not cfg.get('views') or len({v['name'] for v in cfg['views']})!=len(cfg['views']):raise ValueError('Choose uniquely named reference views')
 tol=float(cfg['depth_tol']);feather=float(cfg.get('mask_feather',8));weight_full=float(cfg.get('weight_full',.48));max_blend=float(cfg.get('max_blend',.85));light=float(cfg.get('remove_light',.25));match=float(cfg.get('match_color',.4))
 if not np.isfinite([tol,feather,weight_full,max_blend,light,match]).all() or min(tol,feather,weight_full)<=0 or not all(0<=a<=1 for a in (max_blend,light,match)):raise ValueError('Invalid depth, feather, coverage or blend settings')
 p,n,_,f,_=read_glb(model);P=auth(p);views,stats=camera_records(cfg,P,f,plan.parent,landmarks)
 changes={};modules={}
 for name,key,prim,uv in modules_to_bake:
  at=prim['attributes'];pos=auth(acc(doc,b,at['POSITION']));norm=auth(acc(doc,b,at['NORMAL']));tri=acc(doc,b,prim['indices']).reshape(-1,3);base=texture(doc,b,prim)
  W,H=base.size;data,valid,collisions=atlas_samples(pos,norm,uv,tri,W,H)
  if not valid.any():
   modules[name]={'covered_share':0.,'overlap_share':0.,'conflicting_texels':collisions,'note':'no unique occupied texels'};continue
  world=data[valid,:3];nn=data[valid,3:];nn=nn/np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-9)
  orig=np.asarray(base,float);base_rgb=orig[valid];median=np.median(base_rgb,axis=0);sums=np.zeros_like(base_rgb);weights=np.zeros(len(world));count=np.zeros(len(world),'u2')
  for vr in views:
   if key not in vr['masks']:continue
   dist,low,source_median=vr['masks'][key];dxy=F.project(vr['c'],world,vr['size'],True)
   depth=(world-vr['c'][5:8])@vr['back'];z=sample(vr['z'],dxy-.5,order=0,cval=-1e6)
   vis=(depth>=z-tol)&np.isfinite(z)&(z!=-1e6);angle=np.clip(nn@vr['back'],0,1);aw=angle**2.3*vis*(angle>.14)
   xy=dxy+vr['alpha']*local_displacement(dxy,vr['control'],vr['target'],vr['radius']) if vr['alpha'] else dxy
   m=sample(dist,xy);w=aw*smooth(m/feather)
   pixel=np.stack([sample(vr['rgb'][...,i],xy) for i in range(3)],-1);lp=np.stack([sample(low[...,i],xy) for i in range(3)],-1)
   correction=np.clip((median-source_median),-30,30)*match;rgb=np.clip(pixel+correction-light*(lp-source_median),0,255)
   sums+=rgb*w[:,None];weights+=w;count+=(w>.10)
  photo=sums/np.maximum(weights[:,None],1e-8);alpha=smooth(weights/weight_full)*max_blend
  output_rgb=orig.copy();output_rgb[valid]=base_rgb*(1-alpha[:,None])+photo*alpha[:,None]
  # Preserve unoccupied texels, including deliberately collapsed charts and ambiguous overlaps.
  # Author chart gutters in the base image. No blanket dilation over another chart.
  if (alpha>0).any():changes[prim['material']]=np.uint8(np.clip(output_rgb+.5,0,255))
  modules[name]={'covered_share':float((alpha>.15).mean()),'overlap_share':float((count>=2).mean()),'mean_alpha':float(alpha.mean()),'conflicting_texels':collisions}
  print(name,modules[name],flush=True)
 if not changes:raise ValueError('No confident projected texels; retain original model')
 output.parent.mkdir(parents=True,exist_ok=True);patch(output,doc,b,changes)
 if digest(model)!=before:raise RuntimeError('Original model changed')
 report={'source_sha256':before,'output_sha256':digest(output),'geometry_unchanged':True,'camera_stats':stats,'modules':modules,'seconds':time.perf_counter()-start,'triangles':len(f),'positions':len(P),'changed_materials':len(changes),'atlas_backend':'C++' if _lib else 'NumPy','limitations':'Flat cameras; authored masks and unique clamp charts; approximate color and shading, no true albedo recovery. Compare the actual export. Coverage is per occupied UV texel, not surface area.'}
 output.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print('multiview texture:',report['changed_materials'],'materials in',round(report['seconds'],2),'s');return report
if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('model',type=Path);ap.add_argument('plan',type=Path);ap.add_argument('--out',required=True,type=Path);ap.add_argument('--landmarks',action='store_true');a=ap.parse_args();run(a.model,a.plan,a.out,a.landmarks)
