"""Data-driven cue executor. Scene-independent: roots, prop attachment paths,
contacts and gaze are compiled from a JSON document. Procedural authored planner,
not automatic language understanding, inverse dynamics or collision repair."""
from rig_common import *
import copy
def yaw(v):return math.radians(v)
def smooth_yaw(a,b,u):return angle_lerp(a,b,u)
def unpack_pose(p):return np.array(p['position'],float),yaw(p['yaw'])
class Player:
 def __init__(self,doc,router,landmarks):
    self.doc=doc;self.router=router;self.landmarks=landmarks
    self.validate_cues()
    self.rigs={n:Rig(n,a['scale'],a['shirt'],a['pants'],a['skin'],a['hair'],a['kind']) for n,a in doc['actors'].items()}
    self.roots={};self.routes=[]
    for n,a in doc['actors'].items():
        xy=np.array(a['start'],float);h=yaw(a['yaw']);seq=[]
        for x in a['root']:
            z=dict(x,startxy=xy.copy(),startyaw=h);h1=yaw(x['yaw'])
            if x['verb']=='walk':
                xy1=np.array(x['to'],float);raw,p,l,ys,info=prepare_route(router,xy,xy1,radius=x['radius'],clearance=x['radius'],step=.095,start_heading=h,end_heading=h1)
                z['path']=(p,l,ys);z['endxy']=xy1;self.routes.append(dict(actor=n,path=raw.tolist(),length_m=float(l[-1]),diagnostic=info,radius=x['radius']))
                xy=xy1
            elif x['verb']=='turn':z['endxy']=xy.copy()
            else:raise ValueError(x['verb'])
            z['endyaw']=h1;h=h1;seq.append(z)
        self.roots[n]=seq
    # Each prop motion starts from preceding endpoint, including its actual actor frame.
    self.props={}
    for n,p in doc['props'].items():
        pos,h=unpack_pose(p['initial']);seq=[]
        for x in p['motion']:
            z=dict(x,p0=pos.copy(),h0=h)
            if x['verb']=='follow':
                a=self.root(x['actor'],x['start']);z['local0']=rz(a['yaw']).T@(pos-a['hip']);z['rel0']=h-a['yaw']
            pos,h=self.segprop(z,x['end']);z['p1']=pos.copy();z['h1']=h;seq.append(z)
        self.props[n]=seq
 def validate_cues(self):
    # Sparse schedule validation; explicit acquisition/release, no silent third hand.
    for c in self.doc['contacts']:
        assert c['actor'] in self.doc['actors'] and c['prop'] in self.doc['props']
        assert c['anchor'] in self.doc['props'][c['prop']]['anchors']
        assert c['approach']<=c['acquire']<=c['release']<=c['withdraw']
    for i,c in enumerate(self.doc['contacts']):
        for d in self.doc['contacts'][i+1:]:
            if (c['actor'],c['arm'])==(d['actor'],d['arm']) and max(c['approach'],d['approach'])<min(c['withdraw'],d['withdraw']):
                raise ValueError('conflicting arm reservations: '+c['actor'])
    for n,p in self.doc['props'].items():
        for x in p['motion']:
            owner=x['owner']
            if owner not in self.doc['actors'] and owner!='both':continue
            active={c['actor'] for c in self.doc['contacts'] if c['prop']==n and c['acquire']<=x['start']+1e-8 and c['release']>=x['end']-1e-8}
            if (owner=='both' and len(active)<2) or (owner!='both' and owner not in active):
                raise ValueError(f"ownership {n}/{owner} has no reserved grip for {x['start']}..{x['end']}")
 def root(self,n,t):
    a=self.doc['actors'][n];rig=self.rigs[n];xy=np.array(a['start'],float);h=yaw(a['yaw'])
    for x in self.roots[n]:
        if t<x['start']:break
        if t<x['end']:
            if x['verb']=='walk':
                path,l,ys=x['path'];fn=lambda u:sample_route(path,l,ys,u)
                return gait(rig,t,x['start'],x['end'],fn,x['cycles'],.85)
            fn=lambda u:(xy,smooth_yaw(h,x['endyaw'],u))
            return gait(rig,t,x['start'],x['end'],fn,2,.28)
        xy=x['endxy'];h=x['endyaw']
    return standing(rig,xy,h)
 def segprop(self,x,t):
    u=ease(t,x['start'],x['end'])
    if x['verb']=='hold':return x['p0'],x['h0']
    if x['verb']=='move':return mix(x['p0'],x['position'],u),smooth_yaw(x['h0'],yaw(x['yaw']),u)
    if x['verb']=='follow':
        a=self.root(x['actor'],t);v=mix(x['local0'],x['offset'],u);rh=smooth_yaw(x['rel0'],yaw(x['relative_yaw']),u)
        return a['hip']+rz(a['yaw'])@v,a['yaw']+rh
    raise ValueError(x['verb'])
 def prop(self,n,t):
    x=self.doc['props'][n]['initial'];pos,h=unpack_pose(x);owner=x['owner']
    for z in self.props[n]:
        if t<z['start']:break
        if t<z['end']:
            p,r=self.segprop(z,t);return p,r,z['owner']
        pos=z['p1'];h=z['h1'];owner=z['owner']
    return pos,h,owner
 def weight(self,c,t):
    return ease(t,c['approach'],c['acquire'])*(1-ease(t,c['release'],c['withdraw']))
 def world_anchor(self,c,pp):
    p,h,owner=pp[c['prop']]
    return p+rz(h)@np.array(self.doc['props'][c['prop']]['anchors'][c['anchor']])
 def state(self,t):
    roots={n:self.root(n,t) for n in self.rigs};pp={n:self.prop(n,t) for n in self.props}
    for n,st in roots.items():
        for cue in self.doc['actors'][n].get('look',[]):
            if cue['start']<=t<cue['end']:
                dest=roots[cue['target']]['hip'] if cue['target'] in roots else self.landmarks[cue['target']]
                v=dest-st['hip'];target=math.atan2(v[0],-v[1]);a=(target-st['yaw']+PI)%(2*PI)-PI
                u=min(ease(t,cue['start'],cue['start']+.23),1-ease(t,cue['end']-.23,cue['end']))
                st['look']=float(np.clip(a,-1.0,1.0))*cue['weight']*u
    return roots,pp
 def pose(self,t,mode=1,caches=None,counts=None):
    if caches is None:caches={n:ComponentCache(n) for n in self.rigs}
    roots,pp=self.state(t);items={};diag={}
    for n,st in roots.items():
        rig=self.rigs[n];ca=caches[n];hp=st['hip'];rr=rz(st['yaw']);rt=rr@rx(st['lean']);s=rig.s
        local={};dd={}
        for k,m in rig.body.items():local[k]=use(ca,'body '+k,(hp,rt),lambda m=m:trans(m,hp,rt),mode,counts,'body')
        hr=rt@rz(st['look']);hc=hp+rt@rig.neck
        for k,m in rig.head.items():local[k]=use(ca,'head '+k,(hc,hr),lambda m=m:trans(m,hc,hr),mode,counts,'head')
        for i in range(2):
            w,fr,pl=st['feet'][i];o=hp+rr@rig.hips[i];pole=rr@np.array([(-1 if i==0 else 1)*.08,-1,.04])
            m,d=use(ca,'leg'+str(i),(o,w,pole),lambda:rig.legs[i].pose(o,w,pole),mode,counts,'leg_ik');local['leg '+str(i)]=m;dd['leg '+str(i)]=d
            local['shoe '+str(i)]=use(ca,'shoe'+str(i),(w,fr),lambda:trans(rig.shoe,w,fr),mode,counts,'shoe')
            o,w,pole=local_arms(rig,i,'free');swing=math.radians(28)*st['swing']*(-1 if i==0 else 1);ar=rt@rx(swing)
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
