"""Small portable regression for optional Virtual Film Set; compares actual Studio RGB pixels."""
import numpy as np
from native import Raster
from visibility_map import Camera,VisibilityMap,bounds,geometry_key,relative_frame,submission

def quad(x0,x1,y,z0,z1):
    return np.array([[x0,y,z0],[x1,y,z0],[x1,y,z1],[x0,y,z1]],float),np.array([[0,1,2],[0,2,3]],int)
def combined(parts):
    ps=[];fs=[];cs=[];n=0
    for p,f,c in parts:ps.append(p);fs.append(f+n);cs.append(np.broadcast_to(c,p.shape));n+=len(p)
    return np.concatenate(ps),np.concatenate(fs),np.concatenate(cs)
def render(c,parts,raster):
    p,f,col=combined(parts);q,z=c.project(p);f=f[np.all(z[f]>c.near,axis=1)]
    return raster(q,f,(c.height,c.width),col)
def main():
    raster=Raster();cam=Camera([0,0,1],[0,5,1],58,320,180)
    # Real split opaque wall with a central opening.
    p,f=quad(-4,-.6,3,-2,4);p2,f2=quad(.6,4,3,-2,4)
    wall,faces,_=combined([(p,f,[100,90,80]),(p2,f2,[100,90,80])])
    v=VisibilityMap.build(cam,wall,faces,visibility_state='open doorway',raster=raster);key=v.key
    hidden=quad(-2.0,-1.4,5,.7,1.3);visible=quad(-.3,.3,5,.7,1.3);outside=quad(15,16,5,.6,1.4)
    objects=[hidden,visible,outside];labels=[submission(cam,bounds(a),visibility=v,current_key=key,direct_opaque=True) for a,_ in objects]
    assert labels==['occluded','submit','outside'],labels
    fixed=[(wall,faces,[116,105,88])]
    allp=fixed+[(a,b,[190,80,30]) for a,b in objects]
    opt=fixed+[(a,b,[190,80,30]) for (a,b),s in zip(objects,labels) if s=='submit']
    assert np.array_equal(render(cam,allp,raster),render(cam,opt,raster))
    # Moving rigid owner: same local camera and bounds after exact frame inversion.
    for a in (0.,.3,1.1,-2.0):
        R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1.]])
        t=np.array([6.,-8.,1.5]);r,off=relative_frame(R,t,R,t)
        assert submission(cam,bounds(hidden[0]),r,off,visibility=v,current_key=key,direct_opaque=True)=='occluded'
    changed=geometry_key(wall,faces,'door geometry state changed')
    assert not v.occluded(cam,bounds(hidden[0]),current_key=changed,direct_opaque=True)
    assert not v.occluded(Camera([0,0,1],[0,5,1],60,320,180),bounds(hidden[0]),current_key=key,direct_opaque=True)
    assert not v.occluded(cam,bounds(hidden[0]),current_key=key)
    assert submission(cam,bounds(outside[0]))=='submit'
    assert submission(cam,None,visibility=v,current_key=key,direct_opaque=True)=='submit'
    assert not v.occluded(cam,([0,0,1],[1,1,1]),current_key=key,direct_opaque=True)
    # Removing the blocker, not just changing a key, restores the actor.
    empty=VisibilityMap.build(cam,np.empty((0,3)),np.empty((0,3),int),visibility_state='all removed',raster=raster)
    assert submission(cam,bounds(hidden[0]),visibility=empty,current_key=empty.key,direct_opaque=True)=='submit'
    print('virtual film set: opaque wall / real doorway / outside / rigid owner / stale state / near-plane / RGB parity OK')
if __name__=='__main__':main()
