"""Finite, world-anchored foot/paw placement extracted from the dog/human B test.
Route .at(distance) returns (xy in metres, yaw radians). Z-up, local -Y forward.
Offsets are rig-specific foot centres, not a universal anatomy model.
Only valid for prechecked flat routes, finite walk/trot, no dynamic balance.
"""
import math
import numpy as np
def rz(t):
 c,s=math.cos(t),math.sin(t)
 return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
def S(u):
 u=float(np.clip(u,0,1));return u*u*(3-2*u)
def mix(a,b,u):return (1-u)*np.asarray(a)+u*np.asarray(b)
def angle_lerp(a,b,u):return a+((b-a+math.pi)%(2*math.pi)-math.pi)*u
class Steps:
 def __init__(self,arc,a,b,off,cycle,phases,swing,lift):
  if b <= a or cycle <= 0 or not 0 < swing < 1 or lift < 0:
   raise ValueError("Positive route, cycle and lift; swing strictly between 0 and 1")
  if len(off) != len(phases) or any(p<0 or p+swing>1 for p in phases):
   raise ValueError("Each leg needs a complete swing within the final cycle")
  self.arc=arc;self.a=a;self.b=b;self.off=np.asarray(off);self.lift=lift;self.n=max(1,int(round((b-a)/cycle)));self.stride=(b-a)/self.n
  self.sw=swing;self.phases=phases;self.events=[]
  for i,phase in enumerate(phases):
   prev,py=self.anchor(a,i);ev=[]
   for k in range(self.n):
    lo=k+phase;hi=lo+swing
    # Each leg has neutral endpoints; future ground placement is centered in next stance.
    land=b if k==self.n-1 else a+min(self.n,hi+(1-swing)/2)*self.stride
    nxt,ny=self.anchor(land,i)
    ev.append((lo,hi,prev,nxt,py,ny));prev,py=nxt,ny
   self.events.append(ev)
 def anchor(self,s,i):
  xy,yaw=self.arc.at(s);return np.r_[xy,0]+rz(yaw)@self.off[i],yaw
 def state(self,s,i):
  q=float(np.clip((s-self.a)/max(self.stride,1e-8),0,self.n))
  ev=self.events[i];prev=ev[0][2];py=ev[0][4]
  for lo,hi,p0,p1,y0,y1 in ev:
   if q<=lo: p=prev.copy();yaw=py;plant=True;break
   if q<hi:
    u=(q-lo)/(hi-lo);w=S(u);p=mix(p0,p1,w);p[2]+=self.lift*math.sin(math.pi*u)**2;yaw=angle_lerp(y0,y1,w);plant=False;break
   prev,py=p1,y1
  else:p=prev.copy();yaw=py;plant=True
  return p,yaw,plant
