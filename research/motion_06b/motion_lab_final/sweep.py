from engine import *
from optimizations import section,width
import vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray

def contact(p,f,nr,na,mid):
    rr=f//na
    def poly(ff):
        s=vtk.vtkPolyData();pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(p,deep=True));s.SetPoints(pts)
        cells=vtk.vtkCellArray();cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*(len(ff)+1),3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(ff.astype('int64').ravel(),deep=True));s.SetPolys(cells);return s
    a=poly(f[np.all(rr<mid-1,axis=1)]);b=poly(f[np.all((rr>mid+1)&(rr<nr),axis=1)])
    test=vtk.vtkCollisionDetectionFilter();aT=vtk.vtkTransform();bT=vtk.vtkTransform();test.SetInputData(0,a);test.SetInputData(1,b);test.SetTransform(0,aT);test.SetTransform(1,bT);test.SetCollisionModeToAllContacts();test.Update()
    return int(test.GetNumberOfContacts())
def volume(p,f):
    q=p[f].astype(float)
    return abs(float(np.einsum('ij,ij->',q[:,0],np.cross(q[:,1],q[:,2]))/6))
def main():
    f=M.enrich();rows={};r=m.Raster();items=[]
    for name in ('arm1','leg1'):
        l=f['limbs'][name];v0=volume(wc.expand(l,None,np.eye(3),np.zeros(3))[0],l.f);results={}
        for deg in sorted(set(range(0,110,5))|set(range(110,146))):
            th=math.radians(deg);res={}
            for label,st in [('original',wc.section(l,th)),('adaptive',section(l,th,m))]:
                p,fa,no,col=wc.expand(l,st,np.eye(3),np.zeros(3));rr=p[:-2].reshape(l.nr,l.na,3);d=np.diff(rr.mean(1),axis=0)
                res[label]=dict(volume_pct=100*volume(p,fa)/v0,backward_edges=int(((np.diff(rr,axis=0)*d[:,None,:]).sum(-1)<0).sum()),separated_half_contacts=contact(p,fa,l.nr,l.na,int(round(l.l1/(l.l1+l.l2)*(l.nr-1)))))
                if deg in (90,120,135):
                    # Camera normal to bend plane; author x/z view.
                    g={name:(p,fa,no,col)};items.append((f'{name} {deg} {label}',m.render_scene(r,g,[l.l1*.72,0,.10],480,0,0,(260,240),clay=True)))
            results[str(deg)]=res
        rows[name]=results
    (OUT/'bend_sweep.json').write_text(json.dumps(rows,indent=2))
    m.sheet(items,'Angle-dependent joint envelope | actual limb meshes',cols=6,tile=(260,240)).save(OUT/'bend_sweep.png')
    for n,a in rows.items():
        bad=[d for d,x in a.items() if x['adaptive']['separated_half_contacts']>x['original']['separated_half_contacts'] or x['adaptive']['backward_edges']>x['original']['backward_edges']]
        print(n,'angle regressions',bad,'120',a['120'],flush=True)
if __name__=='__main__':main()
