"""Authored 24fps cape/scarf follower protocol, extracted from 06b. Not general cloth physics."""
import numpy as np
FPS=24

class ClothFollower:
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

def compile_trace(trace,ranks=(2,4,6,8,10,12,16,24,32,64,120),rms_mm=1.,max_mm=3.):
    """Optional offline compression of an already solved XYZ control trace.
    Returns basis, coefficients, errors. Include rank fallback, no prediction.
    Caller must check dense surfaces/normals and retain exact fallback states.
    """
    d=np.asarray(trace,float)
    if d.ndim!=2 or len(d)==0 or d.shape[1]%3 or not d.shape[1] or not np.isfinite(d).all():
        raise ValueError("finite frames x (3*controls) trace required")
    _,_,vt=np.linalg.svd(d,full_matrices=False)
    choices=sorted({min(int(k),len(vt)) for k in ranks if int(k)>0}|{len(vt)})
    for k in choices:
        V=vt[:k];co=d@V.T;err=np.linalg.norm((d-co@V).reshape(len(d),-1,3),axis=-1)*1000
        report=dict(rank=k,rms_mm=float(np.sqrt(np.mean(err**2))),max_mm=float(err.max()))
        if report['rms_mm']<=rms_mm and report['max_mm']<=max_mm:return V,co,report
    raise ValueError("trace threshold not satisfied; use exact trace")
