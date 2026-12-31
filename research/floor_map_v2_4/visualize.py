"""Render independently measured routes over real footprints and occupancy.
Marker = same 0.29 m clearance radius used in tests; not an articulated character."""
from test_map import *
import subprocess
from PIL import Image
j=json.loads((ROOT/'candidate-results.json').read_text());v=json.loads((ROOT/'validation-results.json').read_text())
rows=[r for r in j['queries'] if r['trial']==0]
rows+=v['tight_probes'];SCENES['Tavern precision stress']=tavern
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';BOLD='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(n,b=False):return ImageFont.truetype(BOLD if b else FONT,n)
def get(s,n):return next(r for r in rows if r['scene']==s and r['query']['name']==n)
CASES=[('Diagonal corridor','through diagonal opening','Diagonal passage: a shorter route'),('Tavern precision stress','precision 8','Tavern: a legitimate destination rejected by boxes'),('Solid and invalid endpoint','both points inside solid','Tall solid: original surface map left an unsafe interior'),('Hollow solid frame','inside genuine courtyard','Courtyard: real empty space must remain open')]
MODE={'A':'Existing object boxes','B':'Claude original floor map','D':'Repaired and accelerated'}
PREV={}
def panel(row,mode,w=580,h=390,progress=None):
 s=SCENES[row['scene']];q0=row['query'];res=row['mode'][mode];im=Image.new('RGB',(w,h),'#f4f5f3');d=ImageDraw.Draw(im)
 d.rectangle([0,0,w,41],fill='#122939');d.text((15,10),MODE[mode],font=font(17,True),fill='#ffffff')
 lo,hi=s['bounds'][:2],s['bounds'][2:];size=hi-lo;sc=min((w-40)/size[0],(h-102)/size[1]);cx=w/2;cy=(h+25)/2;center=(lo+hi)/2
 def xyp(p):return tuple([cx+(p[0]-center[0])*sc,cy-(p[1]-center[1])*sc])
 def rect(a,b):
  x0,y1=xyp(a);x1,y0=xyp(b);return [x0,y0,x1,y1]
 d.rectangle(rect(lo,hi),fill='#ffffff',outline='#9aa6a6',width=2)
 for x in range(math.ceil(lo[0]),math.floor(hi[0])+1):d.line([xyp([x,lo[1]]),xyp([x,hi[1]])],fill='#e7eae6',width=1)
 for y in range(math.ceil(lo[1]),math.floor(hi[1])+1):d.line([xyp([lo[0],y]),xyp([hi[0],y])],fill='#e7eae6',width=1)
 k=(row['scene'],mode)
 if k not in PREV:PREV[k]=build(s,mode)
 router,fm=PREV[k]
 if fm is None:
  for b in router.index.boxes:
   # boxindex boxes is list of xy min|max
   d.rectangle(rect(b[:2],b[2:]),fill='#e9c4a9',outline='#b48d6c',width=1)
 else:
  for a,b,c,e in fm.boxes:
   d.rectangle(rect(fm.lo+[a*CELL,b*CELL],fm.lo+[c*CELL,e*CELL]),fill='#a8bac5')
 # True solid geometry outline over representation.
 for part in s['parts']:
  p=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])*part['size'][:2]/2@rot(part['yaw']).T+part['xy']
  xy=[xyp(t) for t in p];d.line(xy+[xy[0]],fill='#566a70',width=2)
 a,b=np.array(q0['a']),np.array(q0['b'])
 if res['found']:
  path=np.asarray(res['path']);color='#087f77' if res['valid'] else '#c33b37'
  d.line([xyp(t) for t in path],fill=color,width=4,joint='curve')
  if progress is not None:
   cum=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
   pos=np.array([np.interp(progress*cum[-1],cum,path[:,i]) for i in range(2)]);sx,sy=xyp(pos)
   r=R*sc;d.ellipse([sx-r,sy-r,sx+r,sy+r],fill='#1b8d86' if res['valid'] else '#d94b45',outline='#07544f' if res['valid'] else '#882522',width=2)
 else:color='#ad4235'
 for pos,label,fc in [(a,'S','#246296'),(b,'G','#4d7b38')]:
  x,y=xyp(pos);d.ellipse((x-9,y-9,x+9,y+9),fill=fc,outline='#fff',width=1);d.text((x,y),label,font=font(11,True),fill='white',anchor='mm')
 status=(f'{res["length_m"]:.2f} m  |  clearance {res["clearance_m"]*100:.1f} cm' if res['found'] and res['valid'] else 'UNSAFE: route inside solid' if res['found'] else 'No exact route')
 d.rectangle([0,h-39,w,h],fill='#e7efec' if res.get('valid') else '#f3e3de')
 d.text((14,h-29),status,font=font(15,True),fill='#16665e' if res.get('valid') else '#a43c34')
 return im
def sheet():
 W,H=1740,4*433+82;im=Image.new('RGB',(W,H),'#edf1ef');d=ImageDraw.Draw(im)
 d.text((19,10),'CPU3D floor map  •  matched routes',font=font(30,True),fill='#122939')
 d.text((20,47),'S = start  |  G = exact destination  |  outlines = actual geometry  |  shaded regions = planner obstacles  |  actor radius = 0.29 m',font=font(17),fill='#53656a')
 for i,(sn,n,desc) in enumerate(CASES):
  y=82+i*433;d.text((18,y+5),desc,font=font(21,True),fill='#122939')
  row=get(sn,n)
  for m,k in [('A',0),('B',1),('D',2)]:im.paste(panel(row,m),(580*k,y+35))
 im.save(OUT/'floor-map-comparison.png')
def video():
 W,H=1740,480;fps=24;frames=ROOT/'frames';frames.mkdir(exist_ok=True);i=0
 for sn,n,desc in CASES:
  row=get(sn,n)
  for f in range(72):
   im=Image.new('RGB',(W,H),'#edf1ef');d=ImageDraw.Draw(im);d.text((19,7),desc,font=font(26,True),fill='#122939')
   d.text((20,43),'Same pathfinder, scene and 29 cm footprint radius. Moving disk visualizes clearance, not an animated person.',font=font(17),fill='#52646b')
   for m,k in [('A',0),('B',1),('D',2)]:im.paste(panel(row,m,progress=min(1,f/59)),(k*580,81))
   im.save(frames/f'{i:04d}.jpg',quality=86);i+=1
 subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate',str(fps),'-i',str(frames/'%04d.jpg'),'-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-threads','8','-movflags','+faststart',str(OUT/'floor-map-comparison.mp4')],check=True)
if __name__=='__main__':sheet();video()
