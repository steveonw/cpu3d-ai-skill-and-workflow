"""Puppeteering experiment. Immutable original scene / rig and authored cue plan.
B adds cheap independent focus and chest-only breath. C adds constrained manner.
The renderer and original solver are unchanged. No stochastic drift."""
import copy,bisect
from lighthouse import *
DIRECTION=json.loads((ROOT/'direction.json').read_text())
MODELS={'A':PLAYER}
class Puppeteer(Player):
 def __init__(self,variant):
    self.variant=variant;doc=copy.deepcopy(DOC)
    for c in doc['contacts']:c['approach']=DIRECTION['approach_start'][c['actor']]
    self.track={k:[(float(t),str(n)) for t,n in v] for k,v in DIRECTION['focus'].items()}
    self.tracktime={k:[t for t,n in v] for k,v in self.track.items()}
    self.effort={x['start']:x['power'] for x in DIRECTION['effort_moves']}
    super().__init__(doc,router,{'sea':np.array([0,4,1.25])})
 def segprop(self,x,t):
    if self.variant=='C' and x['verb']=='move':
        # Monotone time mapping within the same fixed start/end and spatial segment.
        u=float(np.clip((t-x['start'])/(x['end']-x['start']),0,1))
        z=sm(u**self.effort.get(x['start'],1.))
        return mix(x['p0'],x['position'],z),smooth_yaw(x['h0'],yaw(x['yaw']),z)
    return super().segprop(x,t)
 def weight(self,c,t):
    if self.variant=='C':
        u=float(np.clip((t-c['approach'])/(c['acquire']-c['approach']),0,1))
        v=float(np.clip((t-c['release'])/(c['withdraw']-c['release']),0,1))
        return sm(u**(1.18 if c['actor']=='keeper' else .9))*(1-sm(v**1.12))
    return super().weight(c,t)
 def attention(self,n,target,t,roots,pp,rt,eye):
    st=roots[n]
    if target=='neutral':return 0.,0.
    if target=='lantern':p=pp['lantern'][0]+[0,0,.20]
    elif target in roots:
        q=roots[target];rig=self.rigs[target];p=q['hip']+rz(q['yaw'])@rx(q['lean'])@(rig.neck+np.array([0,0,.142])*rig.s)
    elif target=='pedestal':p=np.array([1.17,.52,.96])
    elif target=='sea':p=np.array([0.,4.,1.25])
    elif target=='route_entry':
        p=np.array([self.routes[0]['path'][1][0],self.routes[0]['path'][1][1],eye[2]-.32])
    elif target=='path':
        x=next(x for x in self.roots[n] if x['verb']=='walk')
        path,lens,ys=x['path'];u=clock(t,x['start'],x['end'],x['cycles'])/x['cycles'];xy,_=sample_route(path,lens,ys,min(1.,u+.16))
        p=np.r_[xy,eye[2]-.34]
    else:raise ValueError(target)
    v=rt.T@(p-eye)
    # Head can turn and tilt within authored anatomical envelope.
    a=np.clip(math.atan2(v[0],-v[1]),-math.radians(55),math.radians(55))
    b=np.clip(math.atan2(-v[2],math.hypot(v[0],v[1])),math.radians(-13),math.radians(30))
    return float(a),float(b)
 def state(self,t):
    roots={n:self.root(n,t) for n in self.rigs};pp={n:self.prop(n,t) for n in self.props}
    if self.variant=='C':
        for n,st in roots.items():
            for x in DIRECTION['weight_posture'][n]:
                a,b,c,d=x['times'];q=ease(t,a,b)*(1-ease(t,c,d))
                if q:
                    st['hip']=st['hip'].copy();st['hip'][2]-=x['dip_m']*q
                    st['lean']+=math.radians(x['lean_deg'])*q
    for n,st in roots.items():
        rig=self.rigs[n];rt=rz(st['yaw'])@rx(st['lean']);eye=st['hip']+rt@(rig.neck+np.array([0,0,.142])*rig.s)
        track=self.track[n];j=min(len(track)-2,max(0,bisect.bisect_right(self.tracktime[n],t)-1));a,ta=track[j];b,tb=track[j+1]
        pa=self.attention(n,ta,t,roots,pp,rt,eye);pb=pa if ta==tb else self.attention(n,tb,t,roots,pp,rt,eye)
        u=ease(t,a,b)
        st['look']=angle_lerp(pa[0],pb[0],u);st['pitch']=pa[1]*(1-u)+pb[1]*u
        breath=DIRECTION['breath'][n];phase=2*PI*t/breath['period_s']+breath['phase_rad']
        st['breath']=.5-.5*math.cos(phase)
        st['breath_x']=breath['lateral_fraction'];st['breath_y']=breath['depth_fraction']
    return roots,pp
 def pose(self,t,mode=1,caches=None,counts=None):
    if caches is None:caches={n:ComponentCache(n) for n in self.rigs}
    roots,pp=self.state(t);items={};diag={}
    for n,st in roots.items():
        rig=self.rigs[n];ca=caches[n];hp=st['hip'];rr=rz(st['yaw']);rt=rr@rx(st['lean']);s=rig.s
        local={};dd={}
        for k,m in rig.body.items():
            if k=='shirt':
                # Tiny chest deformation local to the shirt: shoulder and hip anchors are unchanged.
                sc=np.array([1+st['breath']*st['breath_x'],1+st['breath']*st['breath_y'],1.])
                def breath_mesh():
                    p,f,no,c=m;ctr=np.array([0,0,.226])*s
                    return trans(((p-ctr)*sc+ctr,f,unit(no/sc),c),hp,rt)
                local[k]=use(ca,'body '+k,(hp,rt,sc),breath_mesh,mode,counts,'breath_chest')
            else:local[k]=use(ca,'body '+k,(hp,rt),lambda m=m:trans(m,hp,rt),mode,counts,'body')
        hr=rt@rz(st['look'])@rx(st['pitch']);hc=hp+rt@rig.neck
        for k,m in rig.head.items():local[k]=use(ca,'head '+k,(hc,hr),lambda m=m:trans(m,hc,hr),mode,counts,'head')
        for i in range(2):
            w,fr,pl=st['feet'][i];o=hp+rr@rig.hips[i];pole=rr@np.array([(-1 if i==0 else 1)*.08,-1,.04])
            m,d=use(ca,'leg'+str(i),(o,w,pole),lambda:rig.legs[i].pose(o,w,pole),mode,counts,'leg_ik');local['leg '+str(i)]=m;dd['leg '+str(i)]=d
            local['shoe '+str(i)]=use(ca,'shoe'+str(i),(w,fr),lambda:trans(rig.shoe,w,fr),mode,counts,'shoe')
            o,w,pole=local_arms(rig,i,'free')
            # Passive local swing, no independent world-space IK on an unconstrained hand.
            swing=math.radians(28 if self.variant=='B' else 21)*st['swing']*(-1 if i==0 else 1);ar=rt@rx(swing)
            p0=hp+rt@o-ar@o
            contact=next((c for c in self.doc['contacts'] if c['actor']==n and c['arm']==i and c['approach']<t<c['withdraw']),None)
            if contact:
                w=mix(p0+ar@w,self.world_anchor(contact,pp),self.weight(contact,t))
                arm_pose(rig,st,i,w,rt,ca,mode,counts,local,dd,'grip')
            else:
                m,d=use(ca,'local arm '+str(i),(o,w,pole),lambda:rig.arms[i].pose(o,w,pole),mode,counts,'passive_arm_ik')
                local['arm '+str(i)]=trans(m,p0,ar);local['hand '+str(i)]=trans(rig.palm,p0+ar@d['end'],ar);dd['arm '+str(i)]=d
        items.update({n+'/'+k:v for k,v in local.items()});diag[n]=dd
    return items,roots,pp,diag
MODELS.update({k:Puppeteer(k) for k in 'BC'})
# Select independent Player in the original scene module, retaining renderer and geometry.
import lighthouse as L
def select(v):L.PLAYER=MODELS[v]
def pose_v(v,t,mode=1,cache=None,counts=None):
    select(v);return L.pose(t,mode,cache,counts)
def frame_v(v,f,mode=1,cache=None,alt=False):
    select(v);return L.frame(f,mode,cache,alt)
