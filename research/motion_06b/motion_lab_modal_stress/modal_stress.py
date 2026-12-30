"""Experiment 05: diverse held-out motion on an articulated armored technical figure.
No installed skill or renderer changes. CPU sparse follower, not calibrated cloth.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VTK_SMP_MAX_THREADS'):os.environ[k]='1'
import sys,time,math,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'results';OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT.parent/'motion_lab_compiled'))
import walk_compile as wc
cw=wc.cw;m=cw.m;parts=m.parts;FPS=24;N=120
TRAIN=['Walk','Fast stride','Turn and reach']
TEST=['Deep crouch','Overhead twist','Hop and land','Side dodge']
CLIPS=TRAIN+TEST
def smooth(x):return float(m.smoother(np.clip(x,0,1)))
def env(t,a=.12,b=.84):return smooth((t-a)/.12)*smooth((b-t)/.14)
def bump(t,a,b):return math.sin(math.pi*np.clip((t-a)/(b-a),0,1))**2 if a<t<b else 0.
def blend(a,b,t):return np.array(a)*(1-t)+np.array(b)*t
def rx(x):return m.rot_axis([1,0,0],x)
def ry(x):return m.rot_axis([0,1,0],x)
def rz(x):return m.rot_axis([0,0,1],x)
def action(name,i):
    t=i/(N-1);e=env(t);ph=2*math.pi*(t-.12)*2.3
    p=np.zeros(3);pel_yaw=0.;yaw=0.;pitch=0.;roll=0.;travel=0.;v=0.;lift=0.
    foot={s:np.array([s*.115,0,.112]) for s in (-1,1)}
    hand={s:np.array([s*.246,-.025,.885]) for s in (-1,1)}
    if name in ('Walk','Fast stride'):
        # Same independent planted-foot gait from exp03. Faster clip traverses the same
        # track with compressed timing, enhanced arm swing/foot lift, not a running claim.
        factor=1.0 if name=='Walk' else 1.36
        j=min(cw.N-1,int(round(i*(cw.N-1)/(N-1)*factor)))
        g=cw.gait(j);p=g['pelvis'].copy();travel=g['d'];v=g['v']*(cw.N-1)/(N-1)*factor
        # Difference between pose and travel is a tracking coordinate transform.
        for s in (-1,1):
            foot[s]=np.array([s*.115,g['d']-g['foot'][s],.112+g['lift'][s]*(1. if name=='Walk' else 1.23)])
            hand[s]=np.array([s*.246,-.025+s*.20*g['amp']*math.cos(g['ph']),.885+.045*g['amp']])
        PR=g['PR'];CR=g['CR'];yaw=-.085*g['amp']*math.sin(g['ph']);pitch=.055*g['amp'];ph=g['ph'];e=g['amp']
        return dict(pelvis=p,PR=PR,CR=CR,feet=foot,hands=hand,travel=travel,world=np.array([0.,-travel,0.])+p,ph=ph,amp=e,yaw=yaw,pitch=pitch,roll=roll,stage=name)
    if name=='Turn and reach':
        yaw=.88*e*math.sin(2*math.pi*(t-.13)*1.45);pel_yaw=.22*yaw
        pitch=.16*e;p[2]=-.055*e;p[0]=.035*e*math.sin(ph)
        hand[1]=blend(hand[1],[.39,-.39,1.28],e);hand[-1]=blend(hand[-1],[-.36,.07,1.01],.75*e)
    elif name=='Deep crouch':
        q=bump(t,.13,.82);p[2]=-.265*q;p[1]=.045*q;pitch=.36*q
        hand[1]=blend(hand[1],[.31,-.36,1.18],q);hand[-1]=blend(hand[-1],[-.31,-.36,1.18],q)
    elif name=='Overhead twist':
        q=bump(t,.10,.84);yaw=.98*q*math.cos(2*math.pi*t);pel_yaw=.12*yaw;pitch=-.14*q;roll=.10*q
        p[2]=-.045*q;hand[1]=blend(hand[1],[.38,-.10,1.82],q);hand[-1]=blend(hand[-1],[-.42,-.24,1.36],q)
    elif name=='Hop and land':
        # Standing compression, airborne arch with both feet, damped landing.
        take=bump(t,.17,.36);land=bump(t,.51,.72)
        airborne=(t-.35)/.20
        h=.24*4*airborne*(1-airborne) if 0<airborne<1 else 0.
        p[2]=h-.17*take-.20*land;pitch=.24*(take+land)-.10*(h/.24)
        for s in (-1,1):
            foot[s][2]+=h;hand[s]=blend(hand[s],[s*.38,-.10,1.68],min(1.,h/.24+.38*take));hand[s][1]-=.12*land
    elif name=='Side dodge':
        # Lead and trailing feet step separately, pelvis travels only after lead toe lifts.
        q1=smooth((t-.13)/.15);q2=smooth((t-.30)/.15);q3=smooth((t-.54)/.15);q4=smooth((t-.70)/.15)
        d=.33
        foot[1][0]+=d*(q1-q4);foot[-1][0]+=d*(q2-q3)
        for s,aa,bb,cc,dd in [(1,.13,.28,.70,.85),(-1,.30,.45,.54,.69)]:
            foot[s][2]+=.085*(bump(t,aa,bb)+bump(t,cc,dd))
        p[0]=d*(smooth((t-.17)/.24)-smooth((t-.55)/.25));p[2]=-.105*e
        roll=.28*e*math.sin(2*math.pi*t);yaw=.85*e*math.sin(2*math.pi*(t-.10));pel_yaw=.12*yaw;pitch=.12*e
        hand[1]=blend(hand[1],[.58,-.12,1.26],e);hand[-1]=blend(hand[-1],[-.38,-.34,1.23],e)
    PR=rz(pel_yaw);CR=rz(yaw)@ry(roll)@rx(pitch)
    return dict(pelvis=p,PR=PR,CR=CR,feet=foot,hands=hand,travel=travel,world=p,ph=ph,amp=e,yaw=yaw,pitch=pitch,roll=roll,stage=name)
def signals(gs):
    pos=np.array([g['world'] for g in gs]);vel=np.gradient(pos,1/FPS,axis=0);acc=np.gradient(vel,1/FPS,axis=0)
    ang=np.array([[g['yaw'],g['pitch'],g['roll']] for g in gs]);om=np.gradient(ang,1/FPS,axis=0);oa=np.gradient(om,1/FPS,axis=0)
    for i,g in enumerate(gs):
        g['vel']=vel[i]@g['CR'];g['acc']=np.clip(acc[i]@g['CR'],-8,8);g['omega']=np.clip(om[i],-5,5);g['alpha']=np.clip(oa[i],-18,18)
        g['armup']=np.array([max(0.,(g['hands'][s][2]-1.08)/.74) for s in (-1,1)])
    return gs
def enrich():
    f=m.build_fixture(nr=100,na=72)
    # Technical fixture variant: deterministic details, no new artistic likeness claim.
    # Preserve old rig skeleton; add named rigid chest and boot gear and local cuffs.
    parts.reset()
    for s in [-1,1]:
        m.ell('pauldron_'+str(s),[s*.181,.008,1.445],[.079,.097,.055],'7e8b8a',36,22)
        m.ell('pauldron_cap_'+str(s),[s*.186,.012,1.477],[.061,.076,.034],'b7a16d',32,18)
        for j in range(3):
            m.box('boot_plate_'+str(j)+'_'+str(s),[s*.115,-.066,.104+j*.027],[.101,.014,.024],'7a8c8d')
        m.box('boot_buckle_'+str(s),[s*.164,-.016,.115],[.018,.038,.026],'b7a16d')
        m.ell('belt_pouch_'+str(s),[s*.172,-.022,.982],[.049,.052,.068],'66533c',28,20)
        m.box('pouch_flap_'+str(s),[s*.172,-.062,1.008],[.072,.025,.042],'826849')
        m.ell('cloak_clasp_'+str(s),[s*.104,-.071,1.471],[.025,.012,.023],'d0b16d',24,16)
    m.ell('chest_crest',[0,-.123,1.307],[.040,.011,.040],'b7a16d',40,20)
    m.ell('crest_center',[0,-.135,1.307],[.018,.009,.018],'496b68',24,16)
    # Wrapped scarf collar and tail attachment behind right shoulder.
    m.loft_z('scarf_collar',[1.467,1.483,1.507,1.526],[[.084,.073],[.085,.075],[.067,.062],[.059,.055]],'ca9c51',24,72)
    m.ell('scarf_knot',[-.081,.047,1.493],[.038,.041,.031],'c79b55',30,20)
    extras=m.frozen(m.get_groups());f['static'].update(extras)
    # Arm cuffs local to hand mesh, rotate correctly with the hand.
    for s in [-1,1]:
        parts.reset();parts.grp('bracelet');parts.tube([[0,.018,0],[0,-.004,0]],[.030,.032],'b19e72',N=36,steps=3,aspect=.83)
        p,fa,no,c=m.merge_groups(m.get_groups());a,b,n,co=f['hands'][s];f['hands'][s]=(np.vstack([a,p]),np.vstack([b,fa+len(a)]),np.vstack([n,no]),np.vstack([co,c]))
    # A distinct helmet-like brow circlet, mounted to head, using old facial geometry.
    parts.reset();a=np.linspace(-1.28,1.28,32)
    parts.grp('brow_band');parts.tube([[.087*math.sin(k),-.078*math.cos(k),1.704+.013*abs(k)] for k in a],[.008]*len(a),'b49d71',N=12,steps=1)
    m.ell('circlet_gem',[0,-.086,1.707],[.015,.009,.018],'55827a',24,16)
    p,fa,no,c=m.merge_groups(m.get_groups());a,b,n,co=f['head'];f['head']=(np.vstack([a,p]),np.vstack([b,fa+len(a)]),np.vstack([n,no]),np.vstack([co,c]))
    return f
def body(f,g):
    out={};joints={};maxerr=0.;clamp=0
    for n,mesh in f['static'].items():
        if n.startswith(('sole_','boot_','boot_lace_')):
            s=-1 if n.split('_')[-1].startswith('-1') else 1
            out[n]=m.rigid(mesh,np.eye(3),g['feet'][s]-np.array([s*.115,0,.112]))
        else:out[n]=cw.mapped_mesh(mesh,cw.torus_follow(mesh[0],g))
    out['head']=cw.move_mesh(f['head'],g['CR'],g)
    for s in (-1,1):
        n='leg'+str(s);root=cw.tr(f['roots'][n],g['PR'],g);target=g['feet'][s]
        th,R,w,di,j=m.limb_pose(root,target,.419,.398,[0,-1,0]);out[n]=f['limbs'][n].deform(th,R,root)
        maxerr=max(maxerr,m.norm(w-target));clamp+=di['clamped'];joints[n]=(root,j,w)
        n='arm'+str(s);root=cw.tr(f['roots'][n],g['CR'],g);target=cw.tr(g['hands'][s],g['CR'],g)
        th,R,w,di,j=m.limb_pose(root,target,.305,.275,[s*.8,.70,-.18]);out[n]=f['limbs'][n].deform(th,R,root)
        axis=m.unit(w-j);hy=-axis;sx=np.array([1.,0,0]);sx=sx-hy*np.dot(sx,hy)
        if np.linalg.norm(sx)<.06:sx=np.cross(hy,[0.,0.,1.])
        sx=m.unit(sx);Rhand=np.column_stack([sx,hy,np.cross(sx,hy)])
        out['hand'+str(s)]=m.rigid(f['hands'][s],Rhand,w)
        maxerr=max(maxerr,m.norm(w-target));clamp+=di['clamped'];joints[n]=(root,j,w)
    return out,dict(ik_mm=maxerr*1000,clamped=int(clamp),joints=joints)
class Panel:
    def __init__(self,name,rest,cr,cc,color,trim,kind,side):
        self.name=name;self.rest=rest;self.nr,self.nc=rest.shape[:2];self.cr=cr;self.cc=cc;self.kind=kind;self.side=side
        self.vv,self.uu=np.meshgrid(np.linspace(0,1,cr),np.linspace(-1,1,cc),indexing='ij')
        self.dense_coord=np.stack(np.meshgrid(np.linspace(0,cr-1,self.nr),np.linspace(0,cc-1,self.nc),indexing='ij'))
        self.coarse_coord=np.stack(np.meshgrid(np.linspace(0,self.nr-1,cr),np.linspace(0,self.nc-1,cc),indexing='ij'))
        p,f=cw.shell(rest,.003);self.faces=f.astype('i4');self.color=np.tile(parts.col(color),(len(p),1)).astype('f4')
        ccx=self.color.reshape(2,self.nr,self.nc,3);ccx[:,-2:,:,:]=parts.col(trim);ccx[:,:,:1,:]=parts.col(trim);ccx[:,:,-1:,:]=parts.col(trim)
        # Subtle woven stripe from actual mesh rows, not a second geometry layer.
        if kind=='scarf':ccx[:,::5,:,:]*=.87
        self.cr0=self.coarse(rest)
        idx=np.arange(cr*cc).reshape(cr,cc);self.blocks=[]
        for axis in (0,1):
            for o in (0,1):
                if axis==0:a,b=idx[o:-1:2,:].ravel(),idx[o+1::2,:].ravel()
                else:a,b=idx[:,o:-1:2].ravel(),idx[:,o+1::2].ravel()
                L=np.linalg.norm(self.cr0.reshape(-1,3)[a]-self.cr0.reshape(-1,3)[b],axis=1)
                self.blocks.append((a,b,L,(a>=cc).astype(float),(b>=cc).astype(float)))
    def coarse(self,g):return np.stack([map_coordinates(g[...,j],self.coarse_coord,order=1,mode='nearest') for j in range(3)],-1)
    def base(self,g,coarse=False):
        p=self.cr0 if coarse else self.rest
        return cw.tr(p,g['CR'],g) if self.kind=='scarf' else cw.torus_follow(p,g)
    def expand(self,g,x):
        d=np.stack([map_coordinates(x[...,j],self.dense_coord,order=1,mode='nearest') for j in range(3)],-1)
        return self.base(g)+d@g['CR'].T
    def mesh(self,grid):
        no=np.cross(np.gradient(grid,axis=0),np.gradient(grid,axis=1))
        no/=np.maximum(np.linalg.norm(no,axis=-1,keepdims=True),1e-10)
        p=np.concatenate([(grid+no*.0015).reshape(-1,3),(grid-no*.0015).reshape(-1,3)]).astype('f4')
        return p,self.faces,m.normals(p,self.faces),self.color
def panels(f):
    names=['uniform_torso','trouser_hips','shoulder_-1','shoulder_1','pauldron_-1','pauldron_1']
    p,fa,*_=m.merge_groups({k:[f['static'][k]] for k in names});support=cw.RadialSupport(p,fa)
    out=[]
    for side in (-1,1):
        nr,nc=46,39;u,v=np.meshgrid(np.linspace(0,1,nc),np.linspace(0,1,nr))
        # Separate rear panels. Angular gap opens toward hem; asymmetric hems.
        edge=.11+.08*v;wide=1.03-.30*v
        a=(edge+(wide-edge)*u) if side==1 else (-wide+(wide-edge)*u)
        theta=np.pi+a
        end=(.46 if side==1 else .56)+.06*(u-.5)**2
        z=1.458+(end-1.458)*v
        minr=(.15+.02*np.sin(np.pi*u))*(1-v)+(.33+.045*np.cos(np.pi*(u-.5)))*v
        _,_,_,o,inn=cw.build_drape(support,theta,z,minr,clearance=.017,thickness=.004,fold_amplitude=.022,fold_count=11,inward_relax=.01)
        out.append(Panel('cloak_left' if side==-1 else 'cloak_right',(o+inn)*.5,11,9,'415e67' if side==-1 else '38545d','c1a270','cloak',side))
    # Long narrow independent scarf tail from knot. Goes aft/outboard, not through body.
    nr,nc=38,19;u,v=np.meshgrid(np.linspace(-1,1,nc),np.linspace(0,1,nr))
    # mostly behind outer left cloak; close sewn attachment on shoulder.
    x=-.082-.15*v+.048*u*(1-.32*v)
    y=.052+.34*v+.017*np.sin(2*np.pi*u)*v
    z=1.493-.41*v+.028*u*v
    rest=np.stack([x,y,z],-1)
    out.append(Panel('scarf_tail',rest,13,5,'c79b55','e3c687','scarf',-1))
    return out
class Net:
    def __init__(self,p):
        self.p=p;self.x=np.zeros((p.cr,p.cc,3));self.v=self.x.copy()
    def step(self,g):
        p=self.p;x=self.x;v,u=p.vv,p.uu;V=g['vel'];A=g['acc'];om=g['omega'];al=g['alpha'];a=g['amp'];ph=g['ph'];arm=g['armup'][0 if p.side<0 else 1]
        # Driven, damped sparse control net; vary inertia according to fabric length.
        # The driver is derived from body translation, acceleration, twist and arm movement.
        # No independently generated pose sequence, no modal fitting inside the solve.
        goal=np.zeros_like(x);L=1.0 if p.kind=='cloak' else 1.22;side=p.side
        goal[...,0]=L*v**1.6*(-.065*V[0]-.013*A[0]+.029*om[0]+.006*al[0]+.022*a*np.sin(ph+side*.6+u*.9))
        goal[...,1]=L*v**1.5*(-.105*V[1]-.014*A[1]+.023*abs(om[0])+.016*a*np.cos(ph+u*1.4+side*.8)+.038*arm*(.55+.45*u))
        goal[...,2]=L*v**1.5*(.026*abs(V[1])-.023*V[2]-.009*A[2]+.018*a*np.sin(ph+side*.6+1.5*u)+.024*abs(om[1])+.014*arm)
        # Moderate angular/local excitation, different spatial response on loose scarf.
        goal[...,0]+=v**2*(.021*side*np.sin(u*np.pi)*om[0]+.012*np.cos(u*2*np.pi)*om[2])
        goal[...,1]+=v**1.4*(.016*np.sin(u*np.pi)*om[1] + .008*np.sin(2*np.pi*u+ph)*a)
        if p.kind=='scarf':
            goal[...,0]+=.045*v**1.3*arm*np.sin(np.pi*v+.9)
            goal[...,1]+=.041*v**1.2*np.sin(2*np.pi*v+ph)*a+.011*v**1.7*al[0]
            goal[...,2]+=.036*v**1.7*om[1]*np.cos(np.pi*v)+.024*v**1.5*arm*np.sin(np.pi*u)
        # Bound unsafe giant kicks; retain natural secondary movement amplitude.
        goal=np.clip(goal,-.26,.26);goal[0]=0
        if np.max(np.abs(goal))<1e-8 and np.max(np.abs(x))<.00045 and np.max(np.abs(self.v))<.002:
            x.fill(0);self.v.fill(0);return x.copy()
        dt=1/FPS/3;stiff=58. if p.kind=='cloak' else 47.;damp=13. if p.kind=='cloak' else 10.
        for _ in range(3):
            pad=np.pad(x,((1,1),(1,1),(0,0)),mode='edge');lap=pad[:-2,1:-1]+pad[2:,1:-1]+pad[1:-1,:-2]+pad[1:-1,2:]-4*x
            self.v+=((goal-x)*stiff-self.v*damp+15*lap)*dt;x+=self.v*dt;x[0]=0;self.v[0]=0
        base=p.base(g,True);R=g['CR'];world=(base+x@R.T).reshape(-1,3).copy()
        for _ in range(3):
            for a,b,L,wa,wb in p.blocks:
                d=world[b]-world[a];l=np.linalg.norm(d,axis=1);ex=np.maximum(l-1.02*L,0.)
                q=d*(ex/np.maximum(l,1e-10)/np.maximum(wa+wb,1.))[:,None];world[a]+=q*wa[:,None];world[b]-=q*wb[:,None]
        change=(world.reshape(x.shape)-base)@R-x;x+=change;self.v+=.35*FPS*change;x[0]=0;self.v[0]=0
        return x.copy()
def solve(ps,gs):
    nets=[Net(p) for p in ps];D=np.empty((len(gs),sum(p.cr*p.cc*3 for p in ps)));t=time.perf_counter()
    for i,g in enumerate(gs):D[i]=np.concatenate([n.step(g).ravel() for n in nets])
    return D,(time.perf_counter()-t)*1000/len(gs)
def splits(ps):
    lens=[p.cr*p.cc*3 for p in ps];return np.r_[0,np.cumsum(lens)]
def fit(D,k):
    _,s,V=np.linalg.svd(D,full_matrices=False)
    return V[:k],s
def error(D,Q,ps,cut):
    dd=(Q-D).reshape(len(D),-1,3);d=np.linalg.norm(dd,axis=-1)
    return dict(rms_mm=float(np.sqrt(np.mean(d*d))*1000),p95_mm=float(np.percentile(d,95)*1000),max_mm=float(d.max()*1000),hem_max_mm=float(max(np.linalg.norm((Q-D)[:,cut[j]:cut[j+1]].reshape(len(D),p.cr,p.cc,3)[:,-1],axis=-1).max() for j,p in enumerate(ps))*1000))
def length_metrics(p,grid):
    return wc.edges(p,grid)
def stats_dense(ps,gs,D,recs,cut):
    vals={name:[[],[],[]] for name in recs}
    # Actual dense geometry, not just coarse control points. All frames.
    for i,g in enumerate(gs):
        for j,p in enumerate(ps):
            full=p.expand(g,D[i,cut[j]:cut[j+1]].reshape(p.cr,p.cc,3))
            for n,Q in recs.items():
                q=p.expand(g,Q[i,cut[j]:cut[j+1]].reshape(p.cr,p.cc,3))
                d=np.linalg.norm(q-full,axis=-1);vals[n][0].append(float(np.max(d)*1000));vals[n][1].append(float(np.mean(d*d)*1e6));vals[n][2].append(length_metrics(p,q)[0])
    return {n:dict(max_dense_error_mm=max(v[0]),dense_rms_mm=float(np.sqrt(np.mean(v[1]))),max_extension_pct=max(v[2])) for n,v in vals.items()}
def collision_sample(groups,garments):
    # Check sampled garment shell vertices and triangle centroids against body using
    # actual named meshes. Also garment-on-garment sampled containment.
    body_n=0;inter_n=0;sample_n=0
    for n,mesh in garments.items():
        ck=cw.collision_sample(groups,mesh);body_n+=ck['inside'];sample_n+=ck['samples']
        # Rename other garment meshes to supported prefix for existing VTK diagnostic.
        inter_n+=cw.collision_sample({'jacket_'+k:v for k,v in garments.items() if k!=n},mesh)['inside']
    return dict(samples=sample_n,inside_body=body_n,inside_other_cloth=inter_n)
def main():
    t0=time.perf_counter();f=enrich();ps=panels(f);cut=splits(ps);allgs={n:signals([action(n,i) for i in range(N)]) for n in CLIPS}
    D={};ts={}
    for n in CLIPS:
        reps=[]
        for rep in range(3):q,t=solve(ps,allgs[n]);reps.append(t)
        D[n]=q;ts[n]=float(np.median(reps))
    training=np.vstack([D[n] for n in TRAIN]);st=time.perf_counter();W,s=fit(training,12);WW,_=fit(D['Walk'],6)
    local=[fit(training[:,cut[j]:cut[j+1]],6)[0] for j in range(len(ps))]
    fitms=(time.perf_counter()-st)*1000
    print('SETUP',len(training),cut.tolist(),fitms,ts,flush=True)
    variants=['Full','Walk6','Mixed6','Mixed12','Per-panel6'];results={};allrec={}
    for n in CLIPS:
        d=D[n];rec={'Full':d,'Walk6':d@WW.T@WW,'Mixed6':d@W[:6].T@W[:6],'Mixed12':d@W.T@W,'Per-panel6':np.concatenate([d[:,cut[j]:cut[j+1]]@V.T@V for j,V in enumerate(local)],1)}
        allrec[n]=rec
        results[n]={k:error(d,rec[k],ps,cut) for k in variants}
        results[n]['dense']=stats_dense(ps,allgs[n],d,{k:rec[k] for k in ['Full','Mixed6','Mixed12','Per-panel6']},cut)
        print('ERROR',n,json.dumps(results[n]),flush=True)
    # Benchmark replay (coefficients are encoded from full solves: no novel prediction).
    timing={};coeffs={}
    stack=np.vstack([D[n] for n in TEST])
    for mode,bases in [('Mixed6',[W[:6]]),('Mixed12',[W]),('Per-panel6',local)]:
        if mode=='Per-panel6':co=[stack[:,cut[j]:cut[j+1]]@basis.T for j,basis in enumerate(bases)]
        else:co=[stack@bases[0].T]
        vals=[]
        for _ in range(8):
            t=time.perf_counter()
            for i in range(len(stack)):q=np.concatenate([c[i]@basis for c,basis in zip(co,bases)])
            vals.append((time.perf_counter()-t)*1000/len(stack))
        timing[mode]=dict(decode_ms=float(np.median(vals)),coeff_bytes=sum(c.nbytes for c in co),basis_bytes=sum(b.nbytes for b in bases),full_bytes=stack.nbytes,repeats=vals)
        coeffs[mode]=co
    np.savez_compressed(OUT/'modal_stress_basis.npz',global12=W,walk6=WW,**{f'panel{j}_6':v for j,v in enumerate(local)},split_indices=cut,singular_values=s,train=np.array(TRAIN),test=np.array(TEST),**{f'test_{i}':D[n] for i,n in enumerate(TEST)})
    # Video: held-out clips, same motion and camera on all three candidates.
    # 12 fps preview uses every second frame from actual 24 fps dynamics.
    r=m.Raster();diagnostics={};exports=[];frames_ms=[];snapshots={};maxik=0.;clamps=0
    checks={'Deep crouch':[52,70],'Overhead twist':[43,62],'Hop and land':[53,67],'Side dodge':[37,74]}
    video_modes=['Full','Mixed6','Per-panel6'];tile=(320,420)
    def images():
        nonlocal maxik,clamps
        for clip in TEST:
            diagnostics[clip]={k:[] for k in video_modes}
            for i in range(0,N,2):
                g=allgs[clip][i];b,ck=body(f,g);maxik=max(maxik,ck['ik_mm']);clamps+=ck['clamped']
                # Ground reference remains underneath feet; world-space art not part of export.
                fl=cw.floor_mesh(dict(d=g['travel']))
                cloth={}
                for mode in video_modes:
                    q=allrec[clip][mode][i]
                    cloth[mode]={p.name:p.mesh(p.expand(g,q[cut[j]:cut[j+1]].reshape(p.cr,p.cc,3))) for j,p in enumerate(ps)}
                    if i in checks[clip]:
                        diagnostics[clip][mode].append(dict(frame=i,**collision_sample(b,cloth[mode])))
                if i==checks[clip][0] or (i==checks[clip][0]+1 and i%2==0):
                    snapshots[clip]={k:b|cloth[k] for k in video_modes}
                yaw=135+32*math.sin(2*math.pi*i/(N-1))
                # Wide enough to see arms, side-step feet and jump.
                t=time.perf_counter();im=Image.new('RGB',(960,474),(24,31,39));dr=ImageDraw.Draw(im)
                for j,mode in enumerate(video_modes):
                    label=['Full control net','Six global modes','Six per panel (18)'][j]
                    im.paste(m.render_scene(r,b|cloth[mode]|fl,[.08,0,.99],186,yaw,6,tile),(j*320,30))
                    dr.text((j*320+9,4),label,font=m.font(17),fill='white')
                dr.text((12,452),f'HELD OUT: {clip}  |  {i/FPS:.2f}s  |  same body and camera  |  trained on different actions',font=m.font(14),fill='white')
                frames_ms.append((time.perf_counter()-t)*1000)
                yield im
            print('RENDER',clip,diagnostics[clip],flush=True)
    m.make_video(OUT/'modal_stress_comparison.mp4',images(),(960,474),12)
    items=[]
    for clip,snap in snapshots.items():
        for mode,groups in snap.items():
            if mode not in ('Full','Mixed6','Per-panel6'):continue
            path=OUT/(clip.lower().replace(' ','_')+'_'+mode+'.glb');m.export_scene(path,groups);raw=m.preview.read_glb(str(path));p,no,co,faces=raw[:4]
            area=np.linalg.norm(np.cross(p[faces[:,1]]-p[faces[:,0]],p[faces[:,2]]-p[faces[:,0]]),axis=1)
            exports.append(dict(file=path.name,vertices=len(p),triangles=len(faces),finite=bool(np.isfinite(p).all() and np.isfinite(no).all()),valid_indices=bool(faces.min()>=0 and faces.max()<len(p)),degenerate=int((area<=2e-12).sum())))
            for yaw in (45,135,180):items.append((f'{clip} | {mode} | {yaw}',m.render(r,raw[:4],[.08,0,.99],154,yaw,5,(245,320))))
    m.sheet(items,'Actual held-out GLBs: front-oblique / rear-oblique / rear',cols=9,tile=(245,320)).save(OUT/'modal_stress_camera.png')
    # Rest identity and independent front/side inspection of one chosen pose.
    g=allgs['Walk'][0];b,_=body(f,g);cloth={p.name:p.mesh(p.expand(g,np.zeros((p.cr,p.cc,3)))) for p in ps};rest=OUT/'armored_traveler_rest.glb';m.export_scene(rest,b|cloth)
    raw=m.preview.read_glb(str(rest))
    m.sheet([(f'Neutral / {yaw}',m.render(r,raw[:4],[0,0,.95],180,yaw,4,(280,350))) for yaw in [0,45,90,135,180,-90,-45]],'Armored traveler: original CPU Studio, neutral model',cols=4,tile=(280,350)).save(OUT/'traveler_rest_cameras.png')
    result=dict(experiment='05 six-mode stress',production_changed=False,train=TRAIN,test=TEST,frames_per_action=N,simulation_fps=FPS,video_fps=12,panels=[dict(name=p.name,controls=p.cr*p.cc,vertices=2*p.nr*p.nc,triangles=len(p.faces)) for p in ps],sparse_dimensions=int(cut[-1]),original_solver_ms=ts,fit_all_bases_ms=fitms,singular_values=s[:24].tolist(),errors=results,heldout_replay=timing,collision_samples=diagnostics,maximum_ik_error_mm=maxik,clamped_ik_in_rendered_frames=clamps,render_three_views_median_ms=float(np.median(frames_ms)),exports=exports,elapsed_s=time.perf_counter()-t0,notes=['Technical fixture variant on old skeleton, not new likeness or photogrammetry.','SVD training contains only three separate motion clips. Test coefficients encoded from full follower traces; no predictive simulation claim.','Per-panel6 uses 18 total coefficients, not 6.','One numerical CPU thread; body and renderer excluded from modal timings.','Sparse spring/length follower with authored drive, not calibrated physics or certified collisions. Actual video is 12 fps sampled from 24 fps solves.','Body geometry is identical by construction across candidates, reused per frame. Surface sample collision misses self-intersections and can overcount paired panel shell samples.'])
    (OUT/'modal_stress_metrics.json').write_text(json.dumps(result,indent=2)+'\n');print('RESULT',json.dumps(result),flush=True)
if __name__=='__main__':main()
