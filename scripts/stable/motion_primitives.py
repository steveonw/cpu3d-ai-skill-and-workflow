"""Optional shared regional features from the tested primitive-motif lab.
These are normalized feature curves, not complete poses or absolute world tracks.
Use the old player and authored contact targets. B normally, C only if useful.
"""
import json, zlib
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator
DATA = Path(__file__).resolve().parents[2] / "assets" / "motion"
N=129
U=np.linspace(0,1,N)
REACH=['reach.table','reach.low','reach.floor_side']
WALK=['walk.cycle','walk.slow','walk.back','side.shuffle']
SIT=['sit.down','sit.rise','sit.still'];NAMES=REACH+WALK+SIT
def prog(v):
 v=np.asarray(v);d=v[-1]-v[0]
 if abs(d)<1e-6:return U.copy() if len(v)==N else np.linspace(0,1,len(v))
 q=np.maximum.accumulate(np.clip((v-v[0])/d,0,1));q[0]=0;q[-1]=1;return q
def quant(a):return np.round(np.asarray(a)*10000).astype(int).tolist()
def unq(a):return np.asarray(a,float)/10000
def fourier(u,K=3):
 return np.stack([np.ones_like(u),*[f(2*np.pi*k*u) for k in range(1,K+1) for f in (np.cos,np.sin)]],axis=1)
def expand(a):return PchipInterpolator(np.linspace(0,1,len(a)),a,axis=0)(U)
GRAPH=[
 ['stand','reaching','reach.begin','free_hand'],
 ['reaching','touch','reach.contact','target_reachable'],
 ['touch','stand','reach.withdraw','release'],
 ['stand','walking','walk.begin','feet_available'],
 ['walking','stand','walk.stop','planted_end'],
 ['stand','seated','sit.down','seat_available'],
 ['seated','seated','sit.still','seat_supported'],
 ['seated','stand','sit.rise','feet_planted'],
]
def graph_path(a,b,flags,graph=GRAPH):
 from collections import deque
 queue=deque([(a,[])]);seen={a}
 while queue:
  s,path=queue.popleft()
  if s==b:return path
  for src,dst,action,guard in graph:
   if src==s and flags.get(guard,False) and dst not in seen:
    seen.add(dst);queue.append((dst,path+[action]))
 return None
def decode_primitive(path):
 d=json.loads(zlib.decompress(path.read_bytes()));out={}
 for k in REACH:out[k]=expand(unq(d['reach']))
 for k in SIT[:2]:out[k]=expand(unq(d['sit']))
 out['sit.still']=np.zeros((N,3))
 raw=fourier(U)@unq(d['walk']);avg=raw.mean(0)
 for k in WALK:
  z=raw.copy();s=d['walk_style_scale'][k]
  # Retain neutral arm posture, vary only swinging component. Different contact schedules remain scene-owned.
  z[:,10:]=avg[10:]+s*(raw[:,10:]-avg[10:])
  z[:,0]*=s;z[:,1:10]=avg[1:10]+s*(raw[:,1:10]-avg[1:10])
  out[k]=z
 for k,v in d.get('residuals',{}).items():
  for obj in v.values():
   a,b=obj['slice'];out[k][:,a:b]+=expand(unq(obj['values']))
 for k in REACH:
  for col in (0,1):out[k][:,col]=prog(out[k][:,col]);out[k][0,col]=0;out[k][-1,col]=1
 for k in SIT[:2]:out[k][:,0]=prog(out[k][:,0])
 return out

def load(mode="B"):
    if mode not in ("B","C"):
        raise ValueError("Choose B or C")
    return decode_primitive(DATA / ("primitive-" + mode + ".bin"))

def sample(tracks, name, phase):
    arr = tracks[name]
    x = float(np.clip(phase,0,1))*(len(arr)-1)
    i = min(int(x),len(arr)-2)
    return arr[i]+(arr[i+1]-arr[i])*(x-i)
