"""Real lettering for models: flat, raised, engraved, wrapped round a cylinder, laid on a curved part, or along an arc.
A small helper on top of parts.py, FastCut and textured.py, not another construction method. Author space: Z up, front -Y, +X = the subject's own left.

  add_text('KX 407','f0eee0',height=.09,center=(.46,-.2,.6),side='left',surface='Body')

The letters come from a font (Pillow's built-in one unless you give a file), so nobody has to draw glyphs. They always read the right way round.
Unreadable characters are never invented: a ? stops the tool unless you choose unknown='gap' (leave a space) or unknown='draw' (a real question mark).
Needs NumPy, SciPy and Pillow. Engraving also needs GEOS, like FastCut.
"""
import json,math
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import parts

# reading direction and up direction, as seen by somebody looking at that side of the subject
SIDES=dict(front=((1,0,0),(0,0,1)),back=((-1,0,0),(0,0,1)),left=((0,1,0),(0,0,1)),right=((0,-1,0),(0,0,1)),top=((1,0,0),(0,1,0)))
FONTS=Path(__file__).resolve().parents[2]/'assets/fonts'          # unmodified open-license fonts; each has its license beside it
# ready-made looks; anything you pass yourself wins.
STYLES=dict(plain=dict(),modern=dict(weight=0.,spacing=.05),military=dict(font='BebasNeue-Regular.ttf',weight=0.,stencil=True,spacing=.04),
            industrial=dict(font='BebasNeue-Regular.ttf',weight=.015,spacing=.03),western=dict(font='Rye-Regular.ttf',weight=0.),decorative=dict(font='OleoScript-Bold.ttf',weight=0.))
EM=200          # pixels per font size while tracing; outlines are smoothed below one pixel

# ---------- symbols many fonts lack; coordinates in cap heights, y up ----------
def _star(r=.5,c=(.5,.5)):
    a=np.pi/2+np.arange(10)*np.pi/5;q=np.where(np.arange(10)%2,r*.382,r);return np.c_[c[0]+q*np.cos(a),c[1]+q*np.sin(a)]
def _circle(r,c=(.5,.5),n=64):a=np.arange(n)*2*np.pi/n;return np.c_[c[0]+r*np.cos(a),c[1]+r*np.sin(a)]
def _symbol(ch):
    """list of (polygon, True to add / False to remove)"""
    tri=lambda k:(np.array([[0,0],[1.1,0],[.55,1]])-[.55,.36])*k+[.55,.36]
    return {'★':[(_star(),1)],'☆':[(_star(),1),(_star(.3),0)],'▲':[(tri(1),1)],'△':[(tri(1),1),(tri(.52),0)],'●':[(_circle(.5),1)],'○':[(_circle(.5),1),(_circle(.38),0)],
            '✪':[(_circle(.5),1),(_circle(.43),0),(_star(.40),1)],'■':[(np.array([[0,0],[1,0],[1,1],[0,1]],float),1)]}.get(ch)
FRACTIONS={'½':'12','¼':'14','¾':'34','⅓':'13','⅔':'23','⅛':'18'}      # built from the font's own digits, so every font has them
ALIKE={'Δ':'△','∆':'△','⍟':'✪','–':'-','—':'-','−':'-','’':"'",'‘':"'",'“':'"','”':'"'}      # used only if the font lacks the first one, and always reported

# ---------- outlines ----------
def _font(path,size):
    if path:return ImageFont.truetype(str(path),size)
    f=ImageFont.load_default(size)
    if not isinstance(f,ImageFont.FreeTypeFont):raise RuntimeError('This Pillow has no built-in outline font; pass font="/path/to/font.ttf"')
    return f

def _trace(a):
    """Closed outlines of a grey picture at half brightness, solid on the left: outer loops counter-clockwise, holes clockwise (y up)."""
    a=np.pad(np.asarray(a,float),2);v=a>127.5;code=v[:-1,:-1]*1+v[:-1,1:]*2+v[1:,1:]*4+v[1:,:-1]*8;nxt={};pt={}
    table={1:'LT',2:'TR',4:'RB',8:'BL',3:'LR',6:'TB',12:'RL',9:'BT',14:'TL',13:'RT',11:'BR',7:'LB',5:'LTRB',10:'TRBL'}
    def key(y,x,e):
        k=dict(T=(0,y,x),B=(0,y+1,x),L=(1,y,x),R=(1,y,x+1))[e]
        if k not in pt:
            s,yy,xx=k;p,q=a[yy,xx],(a[yy,xx+1] if s==0 else a[yy+1,xx]);t=(127.5-p)/(q-p);pt[k]=(xx+t,-yy) if s==0 else (xx,-(yy+t))
        return k
    for y,x in zip(*np.nonzero((code>0)&(code<15))):
        m=table[int(code[y,x])]
        for i in range(0,len(m),2):nxt[key(y,x,m[i])]=key(y,x,m[i+1])
    out=[]
    while nxt:
        s,k=next(iter(nxt.items()));del nxt[s];loop=[pt[s]]
        while k!=s:loop.append(pt[k]);k=nxt.pop(k)
        out.append(np.array(loop)-[2,-2])
    return out

def _simplify(q,tol):
    def run(i,j):
        if j<=i+1:return []
        a,b=q[i],q[j%len(q)];d=b-a;l=np.hypot(*d);m=q[i+1:j]-a;e=np.abs(m[:,0]*d[1]-m[:,1]*d[0])/l if l>1e-12 else np.hypot(*m.T);k=int(e.argmax())
        return [] if e[k]<=tol else run(i,i+1+k)+[i+1+k]+run(i+1+k,j)
    c=int(np.hypot(*(q-q.mean(0)).T).argmax());q=np.roll(q,-c,0);h=int(np.hypot(*(q-q[0]).T).argmax());return q[[0]+run(0,h)+[h]+run(h,len(q))]

def _area(q):x,y=q.T;return float((x*np.roll(y,-1)-y*np.roll(x,-1)).sum()/2)
def _inside(p,q):
    x,y=p;a,b=q,np.roll(q,-1,0);m=(a[:,1]>y)!=(b[:,1]>y);return bool((m&(x<a[:,0]+(y-a[:,1])*(b[:,0]-a[:,0])/np.where(m,b[:,1]-a[:,1],1))).sum()%2)

@lru_cache(maxsize=512)
def _glyph(ch,font,weight,stencil,detail):
    """advance, tuple of shapes; a shape is (outer loop, holes). Units: cap height = 1."""
    f=_font(font,EM);cap=-f.getbbox('H',anchor='ls')[1];s=max(0,round(weight*cap));sym=_symbol(ch)
    if sym:
        k=cap;im=Image.new('L',(round(1.3*k)*4,round(1.2*k)*4),0);d=ImageDraw.Draw(im)
        for q,on in sym:d.polygon([(4*(x+.1)*k,4*(1.1-y)*k) for x,y in q],fill=255 if on else 0)
        im=im.resize((im.width//4,im.height//4),Image.Resampling.BOX);ox,oy=.1*k,1.1*k;adv=(1.1 if ch in '△▲' else 1.)*k+.12*k
    else:
        l,t,r,b=f.getbbox(ch,anchor='ls',stroke_width=s);adv=f.getlength(ch)+2*s
        if r<=l or b<=t:return f.getlength(ch)/cap,()
        pad=4;im=Image.new('L',(int(r-l)+2*pad,int(b-t)+2*pad),0);ox,oy=pad-l,pad-t;ImageDraw.Draw(im).text((ox,oy),ch,font=f,fill=255,anchor='ls',stroke_width=s);ox-=s
    a=np.asarray(im,float)
    if stencil and not sym:                              # bridges, as in a cut stencil: every closed eye is tied to the outside
        a=a.copy();w=max(3,round((.075+.3*weight)*cap))
        for q in _trace(a):
            if _area(q)<0:c=int(round((q[:,0].min()+q[:,0].max())/2));a[:,max(0,c-w//2):c-w//2+w]=0
    loops=[_simplify(q,detail*cap) for q in _trace(a)];loops=[(q-[ox,-oy])/cap for q in loops if len(q)>2 and abs(_area(q))>(.02*cap)**2]
    outer=[q for q in loops if _area(q)>0];holes=[[] for _ in outer]
    for h in (q for q in loops if _area(q)<0):
        own=[i for i,o in enumerate(outer) if _inside(h[0],o)]
        if own:holes[min(own,key=lambda i:_area(outer[i]))].append(h)
    return adv/cap,tuple((o,tuple(h)) for o,h in zip(outer,holes))

def _fraction(ch,font,weight,stencil,detail):
    k=.52;top,low=FRACTIONS[ch];a,A=_glyph(top,font,weight*1.3,stencil,detail);b,B=_glyph('/',font,weight*.8,False,detail);c,C=_glyph(low,font,weight*1.3,stencil,detail);xs=a*k*.86;xc=xs+b*.72;put=lambda G,z,d:tuple((o*z+d,tuple(h*z+d for h in hs)) for o,hs in G)
    return xc+c*k,put(A,k,[0,1-k])+put(B,1,[xs-.1*b,0])+put(C,k,[xc,0])

def _missing(ch,font):
    if _symbol(ch) or ch in FRACTIONS or ch.isspace():return False
    f=_font(font,60);m=lambda c:(f.getmask(c).size,bytes(f.getmask(c)));return m(ch) in (m('\ue000'),m('\uffff'))

def layout(text,height=None,width=None,style='plain',font=None,weight=None,stencil=None,spacing=None,unknown='stop',exact=False,detail=.006):
    """Shapes in a flat frame centred on the visible lettering, x to the right, y up. height and width are the visible size of the whole block;
    give one to keep the proportions, or both to squeeze or stretch it. Returns (shapes, info). info['replaced'] lists look-alike characters; exact=True refuses them."""
    if style not in STYLES:raise ValueError('style must be one of '+', '.join(STYLES))
    look=dict(font=None,weight=.03,stencil=False,spacing=0.)|STYLES[style]|{k:v for k,v in dict(font=font,weight=weight,stencil=stencil,spacing=spacing).items() if v is not None};font,weight,stencil,spacing=(look[k] for k in ('font','weight','stencil','spacing'));said=[]
    if font is not None and not Path(font).exists():
        if (FONTS/str(font)).exists():font=FONTS/str(font)
        elif font==STYLES[style].get('font'):said.append(f'{font} is not in {FONTS}, so the built-in font was used');font=None
        else:raise ValueError(f'Font file not found: {font}')
    text=str(text).strip('\n');swap={c:ALIKE[c] for c in dict.fromkeys(text) if c in ALIKE and _missing(c,font)}
    if swap and exact:raise ValueError('The font lacks '+' '.join(swap)+'. Pass a font that has it, or drop exact=True to draw '+', '.join(f'{b} for {a}' for a,b in swap.items()))
    text=''.join(swap.get(c,c) for c in text)
    if not text.strip():raise ValueError('No text given')
    if unknown not in ('stop','gap','draw'):raise ValueError("unknown must be 'stop', 'gap' or 'draw'")
    if '?' in text and unknown=='stop':raise ValueError("The text has a ?. Zoom in and read it, or pass unknown='gap' to leave a space, or unknown='draw' for a real question mark. Do not guess.")
    bad=sorted({c for c in text if c!='\n' and _missing(c,font)})
    if bad:raise ValueError('The font has no '+' '.join(bad)+'; pass another font file or use one of ★ ☆ ▲ △ ● ○ ✪ ■')
    shapes=[]
    for n,line in enumerate(text.split('\n')):
        x=0.;row=[]
        for c in line:
            adv,g=(_fraction if c in FRACTIONS else _glyph)(c,None if font is None else str(font),weight,stencil,detail)
            if not (c=='?' and unknown=='gap'):row+=[(o+[x,-1.35*n],tuple(h+[x,-1.35*n] for h in hs)) for o,hs in g]
            x+=adv+spacing
        if row:w=max(o[:,0].max() for o,_ in row)+min(o[:,0].min() for o,_ in row);shapes+=[(o-[w/2,0],tuple(h-[w/2,0] for h in hs)) for o,hs in row]
    if not shapes:raise ValueError('Nothing visible to draw')
    q=np.concatenate([o for o,_ in shapes]);lo,hi=q.min(0),q.max(0);sz=hi-lo
    if height is None and width is None:raise ValueError('Give height, width or both')
    for v in (height,width):
        if v is not None and not (np.isfinite(v) and v>0):raise ValueError('height and width must be positive')
    k=np.array([(width if width is not None else height/sz[1]*sz[0])/sz[0],(height if height is not None else width/sz[0]*sz[1])/sz[1]]);m=(lo+hi)/2
    return [((o-m)*k,tuple((h-m)*k for h in hs)) for o,hs in shapes],dict(text=text,width=float(sz[0]*k[0]),height=float(sz[1]*k[1]),squeeze=round(float(k[0]/k[1]),2))|(dict(replaced=[f'{a} drawn as {b}' for a,b in swap.items()]) if swap else {})|(dict(font_note=said[0]) if said else {})

# ---------- triangles ----------
def _cap(outer,holes):
    """Ear clipping with holes joined by bridges. Returns points and triangles; uses only the given points."""
    P=np.concatenate([outer,*holes]);n=len(outer);poly=list(range(n));at=n;H=[]
    for h in holes:H.append(list(range(at,at+len(h))));at+=len(h)
    cr=lambda a,b,c:(P[b][0]-P[a][0])*(P[c][1]-P[a][1])-(P[b][1]-P[a][1])*(P[c][0]-P[a][0])
    def crosses(a,b,ring):
        A=P[ring];B=np.roll(A,-1,0);p,q=P[a],P[b];s=lambda o,d,x:d[...,0]*(x[...,1]-o[...,1])-d[...,1]*(x[...,0]-o[...,0])
        d=q-p;e=B-A;s1,s2=s(p,d,A),s(p,d,B);s3,s4=s(A,e,p[None]),s(A,e,q[None]);return bool(((s1*s2<-1e-18)&(s3*s4<-1e-18)).any())
    for r in sorted(H,key=lambda r:-P[r][:,0].max()):
        i=max(range(len(r)),key=lambda j:P[r[j]][0]);m=r[i];rest=[poly]+[q for q in H if q is not r]
        for j in sorted(range(len(poly)),key=lambda j:((P[poly[j]]-P[m])**2).sum()):
            b=poly[j];u,w=poly[j-1],poly[(j+1)%len(poly)];ins=(cr(u,b,m)>0 and cr(b,w,m)>0) if cr(u,b,w)>0 else not (cr(u,b,m)<=0 and cr(b,w,m)<=0)
            if ins and not any(crosses(m,b,q) for q in rest+[r]):break
        else:raise RuntimeError('Could not join a hole')
        poly=poly[:j+1]+r[i:]+r[:i+1]+poly[j:]
    T=[]
    while len(poly)>3:
        best=None;Q=P[poly]
        for j in range(len(poly)):
            a,b,c=poly[j-1],poly[j],poly[(j+1)%len(poly)];A=cr(a,b,c)
            if A<=1e-14:continue
            pa,pb,pc=P[a],P[b],P[c];side=lambda s,t:(t[0]-s[0])*(Q[:,1]-s[1])-(t[1]-s[1])*(Q[:,0]-s[0])
            same=(Q==pa).all(1)|(Q==pb).all(1)|(Q==pc).all(1)
            if ((side(pa,pb)>=-1e-14)&(side(pb,pc)>=-1e-14)&(side(pc,pa)>=-1e-14)&~same).any():continue
            shape=A/max(((pa-pb)**2).sum(),((pb-pc)**2).sum(),((pc-pa)**2).sum())
            if best is None or shape>best[0]:best=(shape,j)
            if shape>.5:break
        if best is None:                                  # only straight leftovers remain
            j=min(range(len(poly)),key=lambda j:abs(cr(poly[j-1],poly[j],poly[(j+1)%len(poly)])))
        else:j=best[1]
        T.append((poly[j-1],poly[j],poly[(j+1)%len(poly)]));del poly[j]
    T.append(tuple(poly));return P,np.array(T)

def _split(p,f,size,bent=None,rounds=12):
    """Halve long edges on both sides at once, so no gaps appear, until every edge is shorter than size.
    bent(a,b): optional test that also marks edges whose middle would leave the surface."""
    p=[tuple(q) for q in p];f=[tuple(t) for t in f]
    for _ in range(rounds):
        A=np.array(p);F=np.array(f);e=np.unique(np.sort(F[:,[0,1,1,2,2,0]].reshape(-1,2),1),axis=0);long=np.hypot(*(A[e[:,0]]-A[e[:,1]]).T)>size
        if bent is not None:long|=bent(A[e[:,0]],A[e[:,1]])
        if not long.any():break
        mid={}
        for a,b in {(int(a),int(b)) for a,b in e[long]}:mid[a,b]=len(p);p.append(tuple((A[a]+A[b])/2))
        new=[]
        for t in f:
            m=[mid.get((min(a,b),max(a,b))) for a,b in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0]))];k=sum(v is not None for v in m)
            if k==0:new.append(t);continue
            if k==3:a,b,c=t;x,y,z=m;new+=[(a,x,z),(x,b,y),(z,y,c),(x,y,z)];continue
            r=next(i for i in range(3) if m[i] is not None and (k==1 or m[(i+1)%3] is not None));a,b,c=t[r],t[(r+1)%3],t[(r+2)%3];x,y=m[r],m[(r+1)%3]
            new+=[(a,x,c),(x,b,c)] if k==1 else [(x,b,y),(a,x,y),(a,y,c)]
        f=new
    return np.array(p),np.array(f)

# ---------- placing ----------
def _unit(v,what):
    v=np.asarray(v,float)
    if v.shape!=(3,) or not np.isfinite(v).all() or np.linalg.norm(v)<1e-9:raise ValueError(f'{what} must be a direction of three numbers')
    return v/np.linalg.norm(v)

def frame(side=None,right=None,up=None,turn=0.):
    """Reading direction, up and outward normal. right x up is always the outward side, so lettering cannot come out mirrored."""
    if side is not None:
        if side not in SIDES:raise ValueError('side must be one of '+', '.join(SIDES))
        r,u=(np.array(v,float) for v in SIDES[side])
    elif right is None or up is None:raise ValueError('Give side, or both right and up')
    if right is not None:r=_unit(right,'right')
    if up is not None:u=_unit(up,'up')
    r=_unit(r,'right');u=_unit(u-r*(u@r),'up');t=math.radians(turn);r,u=r*math.cos(t)+u*math.sin(t),u*math.cos(t)-r*math.sin(t);return r,u,np.cross(r,u)

def part_mesh(name):
    """Triangles of a parts.py group built so far; a shortened name is fine if it matches one group."""
    hit=[k for k in parts.GROUPS if k==name] or [k for k in parts.GROUPS if str(name).lower() in k.lower()]
    if len(hit)!=1:raise ValueError(f'Part "{name}" '+('matches several: '+', '.join(hit[:8]) if hit else 'does not exist yet. Build it before the lettering. Parts: '+', '.join(list(parts.GROUPS)[:40])))
    it=parts.GROUPS[hit[0]];o=np.cumsum([0]+[len(a[0]) for a in it]);return np.concatenate([a[0] for a in it]).astype(float),np.concatenate([a[1]+k for a,k in zip(it,o)])

def _mesh(surface):
    p,f=part_mesh(surface) if isinstance(surface,str) else surface;return np.asarray(p,float),np.asarray(f,int)

def cast(origins,directions,mesh):
    """First hit per ray: distance (inf if none) and triangle number."""
    p,f=mesh;a,b,c=p[f].transpose(1,0,2);e1,e2=b-a,c-a;O=np.atleast_2d(origins).astype(float);D=np.broadcast_to(np.asarray(directions,float),O.shape);T=np.full(len(O),np.inf);K=np.full(len(O),-1)
    for i,(o,d) in enumerate(zip(O,D)):
        h=np.cross(d,e2);q=(e1*h).sum(1);ok=np.abs(q)>1e-14;inv=1/np.where(ok,q,1);s=o-a;u=(s*h).sum(1)*inv;w=np.cross(s,e1);v=(w@d)*inv;t=(e2*w).sum(1)*inv
        t=np.where(ok&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>1e-9),t,np.inf);k=int(t.argmin())
        if np.isfinite(t[k]):T[i],K[i]=t[k],k
    return T,K

def text_geo(text,*,height=None,width=None,center=(0,0,0),side=None,right=None,up=None,turn=0.,surface=None,cylinder=None,arc=None,depth=None,note=None,**look):
    """One closed solid per letter piece: ([(points, faces), ...], info).
    surface: part name or (points, faces) to lay the letters on, straight in from the reading side. cylinder: dict(base=(x,y,z), axis='z', radius=r) to wrap round it.
    arc: radius for text along a circle round center, positive over the top, negative under the bottom. depth: how far the letters stand out; small by default.
    look: style, font, weight, stencil, spacing, unknown, exact, detail, as in layout()."""
    if surface is not None and cylinder is not None:raise ValueError('Use surface or cylinder, not both')
    S,info=layout(text,height,width,**look);r,u,n=frame(side,right,up,turn);c=np.asarray(center,float);h=info['height'];line=h/(1+1.35*info['text'].count('\n'))
    if c.shape!=(3,) or not np.isfinite(c).all():raise ValueError('center must be three numbers')
    d=float(depth if depth is not None else .01*line)
    if not d>0:raise ValueError('depth must be positive; use engraved_panel for cut-in letters')
    mesh=None if surface is None else _mesh(surface);step=None
    if mesh is not None:step=line/4
    if arc is not None:
        if abs(arc)<=h/2:raise ValueError('arc radius must be larger than half the text height')
        if info['width']>2*math.pi*abs(arc):raise ValueError('The text is longer than the circle')
        step=min(step or 1e9,abs(arc)*.12)
    if cylinder is not None:
        R=float(cylinder['radius']);ax=cylinder.get('axis','z');ax=_unit(np.eye(3)['xyz'.index(ax)] if isinstance(ax,str) else ax,'axis');base=np.asarray(cylinder['base'],float);around='x' if abs(u@ax)>.99 else 'y' if abs(r@ax)>.99 else None
        if not R>0:raise ValueError('radius must be positive')
        if around is None:raise ValueError('On a cylinder the text must run round it (up along the axis) or along it (right along the axis)')
        if (info['width'] if around=='x' else h)>2*math.pi*R:raise ValueError('The text is longer than the way round the cylinder')
        out=c-base;axial=out@ax;out=out-ax*axial;out=n if np.linalg.norm(out)<1e-9 else out/np.linalg.norm(out);out=out if out@n>-.01 else n;step=min(step or 1e9,R*.12);tang=np.cross(u,out) if around=='x' else np.cross(out,r)
    G=[];off=0;steep=0.;far=None if mesh is None else np.ptp(mesh[0],axis=0).sum()+np.linalg.norm(c-mesh[0].mean(0))+1
    for o,hs in S:
        p,f=_cap(o,hs)
        if step:p,f=_split(p,f,step)
        if mesh is not None and arc is None:              # follow creases: add points where a straight edge would cut under or float over the surface
            def bent(A,B):
                ok=np.hypot(*(A-B).T)>line/60;out=np.zeros(len(A),bool)
                if ok.any():
                    A,B=A[ok],B[ok];g=lambda q:cast(c+np.outer(q[:,0],r)+np.outer(q[:,1],u)+n*far,-n,mesh)[0];t=g(np.r_[A,B,(A+B)/2]).reshape(3,-1)
                    with np.errstate(invalid='ignore'):out[ok]=np.abs(t[2]-(t[0]+t[1])/2)>.4*d
                return out
            p,f=_split(p,f,1e9,bent,6)
        e=f[:,[0,1,1,2,2,0]].reshape(-1,2);key=np.sort(e,1);_,i,k=np.unique(key[:,0]*len(p)+key[:,1],return_index=True,return_counts=True);edge=e[i[k==1]]
        q=p
        if arc is not None:R0=abs(arc);t=p[:,0]/R0;q=np.c_[(R0+p[:,1])*np.sin(t),(R0+p[:,1])*np.cos(t)] if arc>0 else np.c_[(R0-p[:,1])*np.sin(t),-(R0-p[:,1])*np.cos(t)]
        if cylinder is not None:
            a,l=(q[:,0],q[:,1]) if around=='x' else (q[:,1],q[:,0]);along=u if around=='x' else r;t=a/R;nn=np.outer(np.cos(t),out)+np.outer(np.sin(t),tang);foot=base+ax*axial+np.outer(l,along)+nn*R
        else:
            foot=c+np.outer(q[:,0],r)+np.outer(q[:,1],u);nn=np.broadcast_to(n,foot.shape)
            if mesh is not None:
                t,k=cast(foot+n*far,-n,mesh);off+=int(np.isinf(t).sum())
                if np.isfinite(t).all():foot=foot+np.outer(far-t,n);a,b,cc=mesh[0][mesh[1][k]].transpose(1,0,2);m=np.cross(b-a,cc-a);m/=np.maximum(np.linalg.norm(m,axis=1,keepdims=True),1e-12);steep=max(steep,float(np.degrees(np.arccos(np.clip(np.abs(m@n),0,1))).max()))
        N=len(foot);G.append((np.r_[foot+nn*d,foot-nn*min(d,.02*line)],np.r_[f,f[:,::-1]+N,np.c_[edge[:,1],edge[:,0],edge[:,0]+N],np.c_[edge[:,1],edge[:,0]+N,edge[:,1]+N]]))
    if off:raise ValueError(f'{off} points of "{info["text"]}" hang over the edge of the surface; the block is {info["width"]:.3g} wide and {h:.3g} high. Move center, make the text smaller, or use a larger part.')
    info.update(triangles=int(sum(len(f) for _,f in G)),pieces=len(G),depth=d,normal=n.round(4).tolist(),steepest_degrees=round(steep))
    if note:info['note']=note
    if steep>60:info['warning']='Part of the surface turns away from the reading side by more than 60 degrees, so letters stretch there; use cylinder, or a side that faces it'
    return G,info

def add_text(text,color,**k):
    """Adds the letters, crisp, to the current parts group (call parts.grp('Marking ...') first). Same options as text_geo. Returns info."""
    G,info=text_geo(text,**k)
    for p,f in G:parts.add(p,f,color,'lettering',True)
    return info

def engraved_panel(text,panel_width,panel_height,thickness,cut,**k):
    """Closed plate with the letters cut in to a depth (FastCut). Centred on center; the reading side is at +thickness/2. Returns (points, faces, info)."""
    import fastcut
    place={q:k.pop(q) for q in ('side','right','up','turn') if q in k};c=np.asarray(k.pop('center',(0,0,0)),float);S,info=layout(text,**k);r,u,n=frame(**place)
    if not 0<cut<thickness:raise ValueError('cut must be less than the thickness')
    if info['width']>=panel_width or info['height']>=panel_height:raise ValueError('The text is larger than the panel')
    holes=[h[::-1] for _,hs in S for h in hs];layers=([(holes,thickness)] if holes else [])+[([o for o,_ in S],thickness-cut)]
    p,f=fastcut.layered_profiles(fastcut.rectangle(-panel_width/2,panel_width/2,-panel_height/2,panel_height/2),layers,0.,thickness);p=np.asarray(p,float)
    return c+np.outer(p[:,0],r)+np.outer(p[:,2],u)+np.outer(p[:,1]-thickness/2,n),np.asarray(f,int)[:,::-1],info

def add_engraved(text,color,fill=None,*,panel_width,panel_height,thickness,cut,**k):
    """Adds an engraved plate to the current parts group. fill: optional paint color in the cut letters, so they can be read from far away."""
    p,f,info=engraved_panel(text,panel_width,panel_height,thickness,cut,**k);parts.add(p,f,color,'engraved',True)
    if fill is not None:
        n=frame(**{q:k[q] for q in ('side','right','up','turn') if q in k})[2];c=np.asarray(k.pop('center',(0,0,0)),float)+n*(thickness/2-cut);d=min(.1*cut,.01*info['height']);add_text(text,fill,center=c,depth=d,**k)
    return info

# ---------- pictures for textured.py: many small letters without many triangles ----------
def label_image(text,width,height,color,background,pixels_per_unit=600,margin=.08,border=0.,**k):
    """A sign, plate or label as a picture in its real proportions. Use Textured().image(key,picture,'clamp') and quad()."""
    s=2;W,H=(max(8,round(v*pixels_per_unit)) for v in (width,height));box=(width*(1-2*margin),height-2*margin*width)
    if min(box)<=0:raise ValueError('Margin is too large for this label')
    S,info=layout(text,height=k.pop('text_height',None) or box[1],**k)
    if info['width']>box[0]:S,info=layout(text,width=box[0],**k)
    im=Image.new('RGB',(W*s,H*s),tuple(int(v) for v in parts.col(background)[:3]));d=ImageDraw.Draw(im);fg=tuple(int(v) for v in parts.col(color)[:3]);q=lambda o:[((x/width+.5)*W*s,(.5-y/height)*H*s) for x,y in o]
    if border:b=border*pixels_per_unit*s;d.rectangle((b,b,W*s-1-b,H*s-1-b),outline=fg,width=max(1,round(b)))
    m=Image.new('L',im.size,0);e=ImageDraw.Draw(m)
    for o,hs in S:
        e.polygon(q(o),fill=255)
        for h in hs:e.polygon(q(h),fill=0)
    im.paste(fg,mask=m);return im.resize((W,H),Image.Resampling.LANCZOS)

def quad(width,height,center,offset=.001,**place):
    """Flat rectangle for label_image, facing the reading side: points, faces, uv, normals."""
    r,u,n=frame(**place);c=np.asarray(center,float)+n*offset;x,y=width/2,height/2
    return np.array([c-r*x-u*y,c+r*x-u*y,c+r*x+u*y,c-r*x+u*y]),np.array([[0,1,2],[0,2,3]]),np.array([[0,1],[1,1],[1,0],[0,0]],float),np.tile(n,(4,1))

# ---------- size and place straight from the photo ----------
@lru_cache(maxsize=1)
def _raster():
    from native import Raster
    return Raster()

def _hidden(points,surface,view,gl):
    """Which points on a named part are covered by some other part in the photo view? Parts built later cannot be seen here, so add lettering last."""
    own=[k for k in parts.GROUPS if k==surface] or [k for k in parts.GROUPS if str(surface).lower() in k.lower()];it=[a for k,v in parts.GROUPS.items() if k not in own for a in v]
    if not it:return np.zeros(len(points),bool)
    o=np.cumsum([0]+[len(a[0]) for a in it]);q=view.project(gl(np.concatenate([a[0] for a in it]).astype(float)));f=np.concatenate([a[1]+k for a,k in zip(it,o)]);w=view.project(gl(points));lo=w[:,:2].min(0)-2;size=np.ptp(w[:,:2],axis=0)+4;z=min(4.,1600/size.max())
    q[:,:2]=(q[:,:2]-lo)*z;w[:,:2]=(w[:,:2]-lo)*z;t=q[f];keep=(t[:,:,0].max(1)>0)&(t[:,:,1].max(1)>0)&(t[:,:,0].min(1)<size[0]*z)&(t[:,:,1].min(1)<size[1]*z);W,H=np.ceil(size*z).astype(int)
    if not keep.any():return np.zeros(len(points),bool)
    d=_raster()(q,f[keep],(H,W));x=np.clip(w[:,0].astype(int),0,W-1);y=np.clip(w[:,1].astype(int),0,H-1);return d[y,x]>w[:,2]*1.0002

def from_photo(text,box,camera,surface,side,fallback=None,**k):
    """Finds center, size and tilt so the lettering covers photo_box in the photo. camera: the photo check folder, or its camera_locked.json.
    surface: the part it sits on, by name. Add lettering after all other parts, so it can keep clear of them. If the model differs from the photo there, the
    lettering slides or shrinks to the nearest place that fits and info['note'] says so; strict=True stops instead. If the camera never locked, the last solved
    camera is used and noted. fallback: dict(center=(x,y,z),height=h) places it by hand if the photo cannot. Returns options for add_text:
    add_text(text,color,**from_photo(text,box,'check','Body','left'))."""
    try:return _photo_place(text,box,camera,surface,side,**k)
    except ValueError as e:
        if fallback is None or '?' in str(text) and k.get('unknown','stop')=='stop':raise
        k.pop('strict',None);return dict(side=side,surface=surface,note=f'placed by hand, not from the photo: {e}')|k|dict(fallback)

def _photo_place(text,box,camera,surface,side,strict=False,**k):
    from scipy.optimize import least_squares
    from reference_fit import Perspective,SOLVED
    c=Path(camera);c=c if c.suffix=='.json' else c/'camera_locked.json'
    j=json.loads(c.read_text()) if c.exists() else None;loose=None
    if j is None:                                          # not locked: the last solved camera is still useful, but say so
        q=c.parent/'report.json';j=json.loads(q.read_text()).get('camera') if q.exists() else None;loose='the photo camera is not locked, so place and size are approximate'
        if j is None:raise ValueError(f'No photo camera in {c.parent}. Run photo_check.py first, or place it by hand: add_text(text,color,height=...,center=(x,y,z),side="{side}",surface="{surface}")')
        if strict:raise ValueError(loose)
    V=Perspective(j['center_glTF'],j['principal_px'],*[j[q] for q in SOLVED]);mesh=_mesh(surface);b=np.asarray(box,float)
    if b.shape!=(4,) or not (b[0]<b[2] and b[1]<b[3]):raise ValueError('box must be [x0, y0, x1, y1] in photo pixels')
    au=lambda q:np.stack([q[...,0],-q[...,2],q[...,1]],-1);gl=lambda q:np.stack([q[...,0],q[...,2],-q[...,1]],-1)
    eye=au(V.center+V.R.T@np.array([-V.offset[0],-V.offset[1],V.distance]))
    def ray(px):v=V.R.T@np.array([*(np.asarray(px,float)-V.principal)/V.focal,-1.]);return au(v/np.linalg.norm(v))
    m=(b[:2]+b[2:])/2;t,i=cast(eye[None],ray(m),mesh);r,u,n=frame(side);P,F=mesh;q=P[F];N=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12);cen=q.mean(1)
    N*=np.where(((N*(cen-P.mean(0))).sum(1)<0)[:,None],-1,1);tri=int(i[0]);hit=eye+ray(m)*t[0] if np.isfinite(t[0]) else None
    if hit is None or N[tri]@n<.25:                         # the model differs from the photo here: take the nearest place on that side of the part
        far=np.ptp(P,axis=0).sum()+1;w=np.linspace(0,1,9);g=np.array([(a,c_) for a in w for c_ in w if a+c_<=1]);good=np.nonzero(N@n>.25)[0]
        if strict or not len(good):raise ValueError(f'The middle of the box does not fall on the {side} side of that part in the photo. Check the box, the part, or the photo match.')
        Q=(q[good,0][:,None]*(1-g.sum(1))[None,:,None]+q[good,1][:,None]*g[None,:,:1]+q[good,2][:,None]*g[None,:,1:]).reshape(-1,3);e=np.hypot(*(V.project(gl(Q))[:,:2]-m).T);z=int(e.argmin());hit=Q[z];tri=int(good[z//len(g)])
    nn=N[tri]
    u=_unit(u-nn*(u@nn),'up');r=np.cross(u,nn);opt={q:v for q,v in k.items() if q in ('style','font','weight','stencil','spacing','unknown','exact','detail')};S,info=layout(text,height=1.,**opt);O=np.concatenate([o for o,_ in S]);D=float(np.linalg.norm(hit-eye))*(b[3]-b[1])/V.focal
    def corner(x):
        w=gl(hit+np.outer(O[:,0]*np.exp(x[2])*D+x[0]*D,r)+np.outer(O[:,1]*np.exp(x[3])*D+x[1]*D,u));z=V.project(w)[:,:2];return np.r_[z.min(0),z.max(0)]
    # a loose box must not squash the lettering: emblems keep their shape, letters may be at most 1.7 times narrower or wider than the font
    plain=not any(q.isalnum() for q in info['text']);size=min(b[2]-b[0],b[3]-b[1]);cap=np.log(1.7)
    if plain:f=least_squares(lambda x:corner(np.r_[x,x[2]])-b,np.zeros(3),bounds=([-20,-20,-3],[20,20,3]));x=np.r_[f.x,f.x[2]]
    else:f=least_squares(lambda x:np.r_[corner(x)-b,size*20*max(0.,abs(x[2]-x[3])-cap)],np.zeros(4),bounds=([-20,-20,-3,-3],[20,20,3,3]));x=f.x
    miss=float(np.abs(corner(x)-b).max());loose_box=miss>.25*size
    c=hit+r*x[0]*D+u*x[1]*D;W,H=float(info['width']*np.exp(x[2])*D),float(np.exp(x[3])*D);note=None
    # where on that plane is there really surface facing the reader? then keep the whole block on it
    from scipy.ndimage import minimum_filter,uniform_filter
    step=min(W,H)/12;step=max(step,max(W,H)/90);gx=np.arange(-1.6*W-step,1.6*W+step,step);gy=np.arange(-2.2*H-step,2.2*H+step,step);X,Y=np.meshgrid(gx,gy);far=np.ptp(P,axis=0).sum()+np.linalg.norm(c-P.mean(0))+1
    T,K=cast(c+np.outer(X.ravel(),r)+np.outer(Y.ravel(),u)+nn*far,-nn,mesh);ok=np.isfinite(T)&(np.abs(N[K]@nn)>.5)&(np.abs(T-far)<max(W,H));covered=0
    if isinstance(surface,str):
        g=np.nonzero(ok)[0]
        if len(g):v=_hidden((c+np.outer(X.ravel(),r)+np.outer(Y.ravel(),u)+nn*(far-np.where(np.isfinite(T),T,far))[:,None])[g],surface,V,gl);hid=np.zeros(len(ok),bool);hid[g[v]]=True;covered=int(v.sum())
    ok=ok.reshape(X.shape);hid=hid.reshape(X.shape) if covered else np.zeros(X.shape,bool)
    letters=any(q.isalnum() for q in info['text']);best=None      # an emblem may pass under a thin trim line; letters must stay readable
    for zy in (1.,.93,.86,.8,.72,.65,.58,.5,.42,.35,.28):
        for sq in ((1.,.9,.8,.7) if letters else (1.,)):
            if best and zy*zy*sq<=best[0]:continue
            size=[int(np.ceil(v*z/step/2+.6))*2+1 for v,z in ((H,zy),(W,zy*sq))];fits=minimum_filter(ok,size=size,mode='constant',cval=False)&(uniform_filter(hid.astype(float),size=size,mode='constant')<(.004 if letters else .15))
            if fits.any():
                e=np.where(fits,np.hypot(X,Y),np.inf);y0,x0=np.unravel_index(int(e.argmin()),e.shape);score=zy*zy*sq*(1-.25*min(1,e[y0,x0]/max(W,H)))
                if best is None or score>best[0]:best=(score,zy,sq,np.array([X[y0,x0],Y[y0,x0]]))
    if best is None:raise ValueError(f'There is no room for "{text}" on the {side} side of "{surface}" near the box. Check that this is the right part; if the model has no panel there, use another part or fallback=dict(center=..., height=...)')
    _,z,sq,shift=best
    if np.abs(shift).max()<=step*.75 and z==sq==1.:shift=shift*0
    c=c+r*shift[0]+u*shift[1];off=float(np.hypot(*(V.project(gl(c[None]))[0,:2]-m)))
    if off>.35*min(b[2]-b[0],b[3]-b[1]) or z*sq<1:
        note=f'moved {off:.0f} px from the photo position'+(f', {100-z*100:.0f}% smaller' if z<1 else '')+(f', {100-sq*100:.0f}% narrower' if sq<1 else '')+' to stay on the part'+(' and clear of other parts' if covered else '')+'; the model differs from the photo here'
        if strict:raise ValueError(f'"{text}" {note}')
    if loose_box:note='; '.join(q for q in (note,f'the photo box does not have the shape of this lettering here (off by {miss:.0f} px); check that the box is tight and the side is right') if q)
    if strict and loose_box:raise ValueError(note)
    note='; '.join(q for q in (loose,note) if q) or None
    return dict(center=c.tolist(),width=W*z*sq,height=H*z,right=r.tolist(),up=u.tolist(),surface=surface,note=note)|k
