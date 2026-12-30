"""The two drawing engines (raster.cpp and raster_uv.cpp) written in NumPy, for machines without a C++ compiler. Same rules, slower."""
import numpy as np

def _hits(q,f,z,budget=3000000):
    """Visible pixels, a batch of triangles at a time: pixel number, triangle number and the two weights. Updates the depth picture z in place."""
    h,w=z.shape;Z=z.reshape(-1);t=q[f].astype('f4');a=t[:,0,:2]-np.float32(.5);b=t[:,1,:2]-t[:,0,:2];c=t[:,2,:2]-t[:,0,:2];det=b[:,0]*c[:,1]-c[:,0]*b[:,1]
    lo=np.ceil(np.maximum(0,a+np.minimum(0,np.minimum(b,c)))).astype('i8');hi=np.floor(np.minimum(np.array([w-1,h-1],'f4'),a+np.maximum(0,np.maximum(b,c)))).astype('i8');n=np.maximum(hi-lo+1,0);area=n[:,0]*n[:,1];area[np.abs(det)<1e-10]=0
    use=np.nonzero(area)[0];cut=np.cumsum(area[use]);i=0
    while i<len(use):
        j=max(i+1,int(np.searchsorted(cut,(cut[i-1] if i else 0)+budget,'right')));k=use[i:j];i=j;m=area[k];T=np.repeat(k,m);r=np.arange(len(T))-np.repeat(np.cumsum(m)-m,m);x=lo[T,0]+r%n[T,0];y=lo[T,1]+r//n[T,0];dx=x.astype('f4')-a[T,0];dy=y.astype('f4')-a[T,1];D=det[T]
        u=(dx*c[T,1]-dy*c[T,0])/D;v=(dy*b[T,0]-dx*b[T,1])/D;s=1-u-v;ok=np.minimum(np.minimum(s,u),v)>=np.float32(-1e-5);T,u,v,s,p=T[ok],u[ok],v[ok],s[ok],(y*w+x)[ok];d=t[T,0,2]*s+t[T,1,2]*u+t[T,2,2]*v;ok=d>Z[p];T,u,v,p,d=T[ok],u[ok],v[ok],p[ok],d[ok]
        if not len(p):continue
        np.maximum.at(Z,p,d);ok=np.nonzero(d==Z[p])[0];first=np.full(h*w,-1,'i8') if len(ok)>h*w//8 else None
        if first is not None:first[p[ok[::-1]]]=ok[::-1];ok=first[first>=0]
        else:ok=ok[np.unique(p[ok],return_index=True)[1]]             # of two equally near triangles the earlier one wins
        yield p[ok],T[ok],u[ok],v[ok]

def draw(q,f,shape,colors=None):
    z=np.full(shape,-np.inf,'f4');im=None if colors is None else np.full((shape[0]*shape[1],3),230,'u1')
    for p,T,u,v in _hits(q,f,z):
        if im is not None:g=f[T];im[p]=np.clip((1-u-v)[:,None]*colors[g[:,0]]+u[:,None]*colors[g[:,1]]+v[:,None]*colors[g[:,2]]+.5,0,255).astype('u1')
    return z if im is None else im.reshape(*shape,3)

class Textures:
    """Pictures with smaller copies, as in raster_uv.cpp."""
    def __init__(s,images):
        s.t=[]
        for im,ws,wt in images:
            m=[np.asarray(im,'f4')]
            while max(m[-1].shape[:2])>1:
                a=m[-1];H,W=a.shape[:2];h,w=max(1,H//2),max(1,W//2);y0=np.arange(h)*H//h;x0=np.arange(w)*W//w;y1=np.maximum(y0+1,(np.arange(h)+1)*H//h);x1=np.maximum(x0+1,(np.arange(w)+1)*W//w);S=np.zeros((H+1,W+1,3));S[1:,1:]=a.cumsum(0,dtype='f8').cumsum(1);m.append(((S[y1][:,x1]-S[y0][:,x1]-S[y1][:,x0]+S[y0][:,x0])/((y1-y0)[:,None]*(x1-x0))[...,None]).astype('f4'))
            s.t.append((m,ws,wt))
    def sample(s,i,level,U,V):
        m,ws,wt=s.t[i];m=m[level];H,W=m.shape[:2]
        def wrap(k,n,mode):
            if mode==0:return np.clip(k,0,n-1)
            if mode==1:return k%n
            k=k%(2*n);return np.where(k<n,k,2*n-1-k)
        x=(np.clip(U,0,1) if ws==0 else U)*W-.5;y=(np.clip(V,0,1) if wt==0 else V)*H-.5;fx=np.floor(x);fy=np.floor(y);x=(x-fx)[:,None];y=(y-fy)[:,None];x0,x1,y0,y1=wrap(fx.astype('i8'),W,ws),wrap(fx.astype('i8')+1,W,ws),wrap(fy.astype('i8'),H,wt),wrap(fy.astype('i8')+1,H,wt)
        return (m[y0,x0]*(1-x)+m[y0,x1]*x)*(1-y)+(m[y1,x0]*(1-x)+m[y1,x1]*x)*y
    def draw(s,q,f,shape,tint,uv,tex,light,back):
        z=np.full(shape,-np.inf,'f4');im=np.full((shape[0]*shape[1],3),back,'f4')
        for p,T,u,v in _hits(q,f,z):
            g=f[T];w=np.stack([1-u-v,u,v],1);o=np.ones((len(p),3),'f4');ids=tex[g[:,0]]
            for i in np.unique(ids[ids>=0]):
                k=np.nonzero(ids==i)[0];base=s.t[i][0];H,W=base[0].shape[:2];G=g[k];P=q[G];b=P[:,1,:2]-P[:,0,:2];c=P[:,2,:2]-P[:,0,:2];d=b[:,0]*c[:,1]-c[:,0]*b[:,1];A=uv[G];e1=(A[:,1]-A[:,0])*(W,H);e2=(A[:,2]-A[:,0])*(W,H);gx=(e1*c[:,1:]-e2*b[:,1:])/d[:,None];gy=(e2*b[:,:1]-e1*c[:,:1])/d[:,None];s1=np.hypot(gx[:,0],gx[:,1]);s2=np.hypot(gy[:,0],gy[:,1]);M=np.maximum(s1,s2)
                lod=np.clip(np.log2(np.maximum(1e-6,np.sqrt(np.maximum(s1*s2,.25*M*M)))),0,len(base)-1);l0=lod.astype(int);lf=lod-l0;at=(A*w[k][:,:,None]).sum(1)
                for l in np.unique(l0):
                    n=l0==l;e=s.sample(i,l,at[n,0],at[n,1]);r=lf[n][:,None]
                    if l+1<len(base):e=e*(1-r)+s.sample(i,l+1,at[n,0],at[n,1])*r
                    o[k[n]]=e
            c=np.clip(o*(tint[g]*w[:,:,None]).sum(1),0,1);c=np.where(c<=.0031308,12.92*c,1.055*np.maximum(c,1e-9)**(1/2.4)-.055);im[p]=np.clip(c*(light[g]*w).sum(1)[:,None],0,1)*255
        return im.reshape(*shape,3)
