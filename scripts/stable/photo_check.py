"""One command for the three checks every build from a photo needs: size, photo match, lettering.

  python photo_check.py --start photo.png --out check                     grid picture and a plan.json to fill in
  python photo_check.py --start photo.png --out check --zoom X0 Y0 X1 Y1  close-up grid, still labeled in photo pixels
  python photo_check.py --parts model.glb                                 part names, centers and sizes
  python photo_check.py model.glb photo.png check/plan.json --out check   run the checks, then open check/sheet.png
  add --final for the last run: first read each marking again from both sides of the sheet into read_photo and read_model

Each line says OK, FIX or SKIP. The exit code is 1 if anything says FIX, 2 if the plan itself is wrong. The model is never changed.
The camera is solved from the points and locks itself once SIZE and PHOTO are both OK, so later mistakes cannot hide.
"""
import argparse,hashlib,json,struct,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import binary_erosion
from multi_camera import Camera,sha,_font
from preview_uv import load,RasterUV
from reference_fit import Perspective,solve_camera,reference_mask,SOLVED

SIZE_LIMIT=.06          # share of the real size
MEAN_LIMIT,WORST_LIMIT=.006,.015    # share of the photo's longer side
AXES=dict(width=0,height=1,length=2)
SIDES=dict(left=(0,1),right=(0,-1),top=(1,1),bottom=(1,-1),front=(2,1),back=(2,-1))   # the subject's own sides, exported glTF axes
TEMPLATE=dict(
    real_size=dict(length=None,width=None,height=None),
    size_unknown_reason="",
    leave_out_of_size=[],
    points=[dict(part="part name in the model",at="left",photo_px=[0,0])],
    markings=[dict(text="exact letters",sure=True,photo_box=[0,0,0,0],read_photo="",read_model="")],
    no_markings=False)

class PlanError(ValueError):pass

def part_points(path,points):
    """Vertices of every named part, using the same node order as preview.read_glb."""
    raw=Path(path).read_bytes();n=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+n]);out={};k=0
    def walk(i):
        nonlocal k
        node=doc['nodes'][i]
        if 'mesh' in node:
            mesh=doc['meshes'][node['mesh']];m=sum(doc['accessors'][q['attributes']['POSITION']]['count'] for q in mesh['primitives'])
            name=node.get('name',mesh.get('name',str(i)));out.setdefault(name,[]).append(points[k:k+m]);k+=m
        for c in node.get('children',[]):walk(c)
    for i in doc['scenes'][doc.get('scene',0)]['nodes']:walk(i)
    if k!=len(points):raise ValueError('Part list does not match the geometry')
    return {n:np.concatenate(v).astype(float) for n,v in out.items()}

def find_part(name,parts):
    if name in parts:return name
    hit=[k for k in parts if str(name).lower() in k.lower()]
    if len(hit)==1:return hit[0]
    raise PlanError(f'Part "{name}" '+('matches several: '+', '.join(hit[:8]) if hit else 'is not in the model. Parts: '+', '.join(list(parts)[:60])))

def model_point(item,parts):
    """Middle of a part, or with "at" the real corner or face of its mesh in that direction (not the corner of a box around it)."""
    if 'model_glTF' in item:
        p=np.asarray(item['model_glTF'],float)
        if p.shape!=(3,) or not np.isfinite(p).all():raise PlanError('model_glTF must be three numbers')
        return p,item.get('name','point')
    if 'part' not in item:raise PlanError('Each point needs "part" or "model_glTF"')
    name=find_part(item['part'],parts);v=parts[name];lo,hi=v.min(0),v.max(0);p=(lo+hi)/2;at=str(item.get('at','')).lower().replace('center','').replace('centre','').split()
    score=np.zeros(len(v))
    for w in at:
        if w not in SIDES:raise PlanError(f'"at" uses the words {", ".join(SIDES)}; got "{w}"')
        a,s=SIDES[w];score+=s*(v[:,a]-p[a])/max((hi[a]-lo[a])/2,1e-9)
    if at:near=v[score>=score.max()-.05];p=(near.min(0)+near.max(0))/2
    return p,name+(' ('+' '.join(at)+')' if at else '')

def open_photo(path):
    """Photo on white, plus its outline if that is known: transparency, or a clearly plain background."""
    im=Image.open(path)
    if 'A' in im.getbands() or 'transparency' in im.info:
        im=im.convert('RGBA');a=np.asarray(im)[...,3];rgb=Image.alpha_composite(Image.new('RGBA',im.size,'white'),im).convert('RGB')
        if (a<128).mean()>.01 and (a>=128).any():return rgb,a>127
    else:rgb=im.convert('RGB')
    a=np.asarray(rgb,float);edge=np.concatenate([a[0],a[-1],a[:,0],a[:,-1]])
    if np.percentile(np.linalg.norm(edge-np.median(edge,0),axis=1),97)<12:
        m=reference_mask(rgb)
        if .02<m.mean()<.95:return rgb,m
    return rgb,None

def same_text(a,b):
    """Ignores spaces and capitals. Use ? for a character that is hidden or unreadable."""
    a,b=(''.join(str(x).split()).casefold() for x in (a,b))
    return len(a)==len(b) and all(x==y or '?' in (x,y) for x,y in zip(a,b))

def grid(photo,out,zoom=None):
    im,_=open_photo(photo);x0,y0,x1,y1=zoom or (0,0,*im.size)
    if not (0<=x0<x1<=im.width and 0<=y0<y1<=im.height):raise PlanError(f'Zoom must be inside the photo, {im.width} x {im.height}')
    k=max(1.,1400/max(x1-x0,y1-y0));c=im.crop((x0,y0,x1,y1)).resize((round((x1-x0)*k),round((y1-y0)*k)),Image.Resampling.LANCZOS);d=ImageDraw.Draw(c,'RGBA')
    step=next(s for s in (5,10,20,25,50,100,200,250,500,1000,2000,5000) if s*k>=60);f=_font(15)
    for x in range(-(-x0//step)*step,x1,step):
        X=(x-x0)*k;d.line([(X,0),(X,c.height)],fill=(255,0,120,110));d.rectangle((X+1,0,X+10*len(str(x))+5,19),fill=(255,255,255,215));d.text((X+3,1),str(x),fill=(190,0,80),font=f)
    for y in range(-(-y0//step)*step,y1,step):
        Y=(y-y0)*k;d.line([(0,Y),(c.width,Y)],fill=(0,110,255,110));d.rectangle((0,Y+1,10*len(str(y))+5,Y+20),fill=(255,255,255,215));d.text((2,Y+2),str(y),fill=(0,70,200),font=f)
    name=Path(out)/('grid.png' if zoom is None else 'grid_%d_%d_%d_%d.png'%(x0,y0,x1,y1));c.save(name);return name,im.size

class Shots:
    """Pictures of the model through the photo camera, with sharp embedded textures and any zoom."""
    def __init__(self,path):
        self.p,self.n,self.tint,self.uv,self.tex,self.f,_,images=load(path);self.r=RasterUV(images);self.images=images
    def draw(self,view,box,size):
        x0,y0,x1,y1=box;w,h=size;k=w/(x1-x0);v=Perspective(view.center,(view.principal-np.array([x0,y0]))*k,view.yaw,view.pitch,view.roll,view.focal*k,view.distance,view.offset)
        a=np.array([-.5,-.7,.8]);g=self.n@(a/np.linalg.norm(a)@v.R);q=v.project(self.p)
        return Image.fromarray(self.r(q,self.f,(h,w),self.tint,self.uv,self.tex,.64+.36*np.maximum(g,0)).clip(0,255).astype('u1'))

def check_size(plan,parts):
    real={k:v for k,v in (plan.get('real_size') or {}).items() if v is not None}
    for k,v in real.items():
        if k not in AXES or not isinstance(v,(int,float)) or not v>0:raise PlanError('real_size takes positive numbers for length, width and height')
    skip={find_part(n,parts) for n in plan.get('leave_out_of_size',[])};keep=[v for n,v in parts.items() if n not in skip]
    if not keep:raise PlanError('leave_out_of_size removes every part')
    size=np.max([v.max(0) for v in keep],0)-np.min([v.min(0) for v in keep],0);now={k:round(float(size[a]),3) for k,a in AXES.items()}
    if not real:
        why=str(plan.get('size_unknown_reason','')).strip()
        return ('SKIP','real size not known: '+why,now) if why else ('FIX','give real_size (length, width or height), or say why it cannot be known in size_unknown_reason',now)
    bad=False;say=[]
    for k,v in real.items():
        e=now[k]/v-1;off=abs(e)>SIZE_LIMIT;bad|=off
        say.append(f'{k} {now[k]:.2f}, real {v:g}'+(f' ({abs(e)*100:.0f}% too {"big" if e>0 else "small"})' if off else ''))
    return 'FIX' if bad else 'OK','; '.join(say),now

def run(model,photo,plan_path,out,final=False):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    try:plan=json.loads(Path(plan_path).read_text())
    except json.JSONDecodeError as e:raise PlanError(f'{plan_path} is not valid JSON: {e}')
    im,outline=open_photo(photo);cam=Camera(model);parts=part_points(model,cam.p);W,H=im.size;L=max(W,H);lines=[]
    # 1. size
    s_state,s_text,size=check_size(plan,parts);lines.append(('SIZE',s_state,s_text))
    # 2. photo match
    P=[];U=[];names=[]
    for it in plan.get('points',[]):
        p,n=model_point(it,parts);u=np.asarray(it.get('photo_px'),float)
        if u.shape!=(2,) or not np.isfinite(u).all() or not (0<=u[0]<=W and 0<=u[1]<=H):raise PlanError(f'photo_px for {n} must be inside the photo, {W} x {H}')
        P.append(p);U.append(u);names.append(n)
    if len(P)<6:raise PlanError(f'{len(P)} points given; 6 to 12 are needed, on at least two sides of the subject and at different depths')
    P,U=np.array(P),np.array(U);lock=out/'camera_locked.json';key=hashlib.sha256(json.dumps([sha(photo),U.tolist()]).encode()).hexdigest();saved=None
    if lock.exists():
        c=json.loads(lock.read_text());saved=c if c.get('key')==key else None
    if saved:view=Perspective(saved['center_glTF'],saved['principal_px'],*[saved[k] for k in SOLVED]);how='locked camera'
    else:
        try:view,_=solve_camera(P,U,(W,H),cam.center,np.linalg.norm(np.ptp(cam.p,axis=0)),tolerance=.01*L)
        except ValueError as e:raise PlanError(str(e))
        how='camera solved again because the photo points changed' if lock.exists() else 'camera solved on this model'
    try:pred=view.project(P)[:,:2];mask=view.draw(cam,(W,H),'mask')
    except ValueError as e:raise PlanError(str(e))
    d=pred-U;err=np.linalg.norm(d,axis=1);mean=float(np.sqrt((err**2).mean()));ok=mean<=MEAN_LIMIT*L and err.max()<=WORST_LIMIT*L
    overlap=float((mask&outline).sum()/(mask|outline).sum()) if outline is not None else None
    def where(i):
        w=[f'{abs(d[i,a]):.0f} px too {t[int(d[i,a]>0)]}' for a,t in ((0,('far left','far right')),(1,('high','low'))) if abs(d[i,a])>.4*err[i]];return f'{names[i]} sits '+' and '.join(w)
    t=f'points off by {mean:.1f} px on average (limit {MEAN_LIMIT*L:.1f}), worst {err.max():.1f} (limit {WORST_LIMIT*L:.1f}); '+(f'outline overlap {overlap*100:.0f}%; ' if overlap is not None else 'no outline, the background is not plain; ')+how
    if not ok:t+='. In the picture: '+'; '.join(where(i) for i in np.argsort(-err)[:4] if err[i]>MEAN_LIMIT*L)
    lines.append(('PHOTO','OK' if ok else 'FIX',t))
    if ok and s_state!='FIX' and not saved:
        lock.write_text(json.dumps(view.record()|dict(key=key),indent=2)+'\n');lines.append(('NOTE','OK','camera is now locked for later runs; place the markings with lettering.py from_photo'))
    elif saved is None:lines.append(('NOTE','--','camera not locked yet; SIZE and PHOTO must both be OK'))
    # 3. lettering
    shots=Shots(model);rows=[];todo=[];unsure=[];wrong=[];marks=plan.get('markings',[])
    for i,m in enumerate(marks,1):
        b=np.asarray(m.get('photo_box',[]),float)
        if b.shape!=(4,) or not (0<=b[0]<b[2]<=W and 0<=b[1]<b[3]<=H):raise PlanError(f'photo_box for marking {i} must be [x0, y0, x1, y1] inside the photo, {W} x {H}')
        if not str(m.get('text','')).strip():raise PlanError(f'Marking {i} has no text')
        w=max(b[2]-b[0],1.9*(b[3]-b[1]))*1.35;h=w/1.9;c=(b[:2]+b[2:])/2;box=np.r_[c-[w/2,h/2],c+[w/2,h/2]];tile=(620,326)
        a=Image.new('RGB',tile,'white');k=tile[0]/w;crop=im.crop(tuple(np.round(box).astype(int))).resize(tile,Image.Resampling.LANCZOS);a.paste(crop)
        rows.append((i,a,shots.draw(view,box,tile)))
        if not m.get('sure',True):unsure.append(str(m['text']))
        a,b=(str(m.get(k,'')).strip() for k in ('read_photo','read_model'))
        if not a or not b:todo.append(i);continue
        if not same_text(a,m['text']):wrong.append(f'{i} noted as "{m["text"]}" but read from the photo as "{a}"')
        if not same_text(b,a) or (same_text(a,m['text']) and not same_text(b,m['text'])):wrong.append(f'{i} reads "{b}" on the model, should be "{a}"')
    if not marks:lines.append(('TEXT','OK' if plan.get('no_markings') else 'FIX','no markings on the subject' if plan.get('no_markings') else 'list every marking, or set no_markings to true'))
    else:
        t=[]
        if wrong:t.append('look closer and correct the notes or the model: '+'; '.join(wrong))
        if todo and final:t.append(f'open sheet.png, read marking {", ".join(map(str,todo))} fresh from each side without looking at your notes, fill in read_photo and read_model, then run --final again')
        elif todo:t.append(f'{len(todo)} to read from the sheet before the final run')
        if unsure:t.append('still unsure, say so in the handoff: '+', '.join(unsure))
        lines.append(('TEXT','FIX' if wrong or (todo and final) else 'LOOK' if todo else 'OK','; '.join(t) or f'{len(marks)} read the same on the photo and the model'))
    # picture: photo, model through the same camera, overlay; then photo and model close-ups of each marking (the noted text is left out on purpose)
    over=np.array(im);e=mask&~binary_erosion(mask,iterations=max(1,L//540))
    if outline is not None:over[outline&~binary_erosion(outline,iterations=max(1,L//540))]=(242,112,32)
    over[e]=(30,207,228);ov=Image.fromarray(over);dr=ImageDraw.Draw(ov);r=max(4,L/200);f=_font(max(12,L//50))
    for i,(u,q) in enumerate(zip(U,pred),1):
        dr.line([tuple(u),tuple(q)],fill=(255,0,200),width=max(2,L//400));dr.ellipse((u[0]-r,u[1]-r,u[0]+r,u[1]+r),outline=(255,90,0),width=max(2,L//500));dr.text((u[0]+r+1,u[1]-r),str(i),fill=(200,0,0),font=f,stroke_width=2,stroke_fill='white')
    tw=620;th=round(tw*H/W);sheet=Image.new('RGB',(tw*3+40,th+44+len(rows)*(326+34)),(25,30,35));ds=ImageDraw.Draw(sheet);f=_font(17)
    for i,(t,pic) in enumerate((('Photo',im),('Model, same camera',shots.draw(view,(0,0,W,H),(tw,th))),('Overlay: blue model, orange photo; numbers are your points',ov))):
        ds.text((10+i*(tw+10),6),t,font=f,fill='white');sheet.paste(pic.resize((tw,th),Image.Resampling.LANCZOS),(10+i*(tw+10),30))
    y=th+40
    for i,a,b in rows:
        ds.text((10,y+4),f'Marking {i}: photo',font=f,fill='white');ds.text((640,y+4),f'Marking {i}: model',font=f,fill='white');sheet.paste(a,(10,y+28));sheet.paste(b,(640,y+28));y+=360
    sheet.save(out/'sheet.png')
    past=out/'history.json';log=json.loads(past.read_text()) if past.exists() else [];log.append(dict(run=len(log)+1,final=final,model_sha256=cam.source_sha256,size=size,mean_px=round(mean,1),worst_px=round(float(err.max()),1),overlap=None if overlap is None else round(overlap,3),results={a:b for a,b,_ in lines if a!='NOTE'}));past.write_text(json.dumps(log,indent=1)+'\n')
    report=dict(run=len(log),final=final,lines=[dict(check=a,result=b,detail=c) for a,b,c in lines],size=size,points=[dict(name=n,photo_px=u.tolist(),model_px=q.round(1).tolist(),error_px=round(float(x),1)) for n,u,q,x in zip(names,U,pred,err)],camera=view.record(),outline_overlap=overlap,
                limitation='Agreement with one picture and the sizes you supplied. Not a measurement of the real object.')
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    if sha(model)!=cam.source_sha256:raise RuntimeError('Input model changed')
    return report

def show(report,out):
    print(f'Photo check, run {report["run"]}'+(' (final)' if report['final'] else ''))
    for l in report['lines']:print(f'{l["check"]:<6}{l["result"]:<5} {l["detail"]}')
    print(f'Now open {Path(out)/"sheet.png"} and look at it.')
    return any(l['result']=='FIX' for l in report['lines'])

def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('files',nargs='*',type=Path,help='model.glb photo.png plan.json');ap.add_argument('--out',type=Path)
    ap.add_argument('--start',type=Path,metavar='PHOTO');ap.add_argument('--zoom',type=int,nargs=4,metavar=('X0','Y0','X1','Y1'));ap.add_argument('--parts',type=Path,metavar='MODEL');ap.add_argument('--final',action='store_true')
    a=ap.parse_args()
    try:
        if a.parts:
            for n,v in part_points(a.parts,Camera(a.parts).p).items():print(f'{n}: center {((v.max(0)+v.min(0))/2).round(3).tolist()}, size {np.ptp(v,axis=0).round(3).tolist()}')
            return 0
        if not a.out:ap.error('--out is required')
        a.out.mkdir(parents=True,exist_ok=True)
        if a.start:
            name,size=grid(a.start,a.out,a.zoom);plan=a.out/'plan.json';print(f'Photo is {size[0]} x {size[1]} pixels. Grid: {name}')
            if not plan.exists():plan.write_text(json.dumps(TEMPLATE,indent=2)+'\n');print(f'Fill in {plan}')
            return 0
        if len(a.files)!=3:ap.error('Give model.glb photo.png plan.json')
        return int(show(run(*a.files,a.out,a.final),a.out))
    except PlanError as e:
        print('PLAN  FIX  ',e);return 2
if __name__=='__main__':sys.exit(main())
