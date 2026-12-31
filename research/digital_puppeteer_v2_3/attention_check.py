"""Geometric attention check, not a perceived-naturalness score."""
from puppet import *
def gaze_error(v,t,n):
    p=MODELS[v];st,pp=p.state(t);st=st[n];r=p.rigs[n];rt=rz(st['yaw'])@rx(st['lean']);hr=rt@rz(st['look'])@rx(st.get('pitch',0.))
    eye=st['hip']+rt@r.neck+hr@(np.array([0,-.095,.142])*r.s)
    target=pp['lantern'][0]+[0,0,.20];a=unit(target-eye);f=hr@np.array([0,-1.,0])
    return math.degrees(math.acos(float(np.clip(a@f,-1,1))))
r={}
for v in 'ABC':
    pickup=[gaze_error(v,f/FPS,'technician') for f in range(5,17)]
    transfer=[gaze_error(v,f/FPS,n) for f in range(149,166) for n in ('technician','keeper')]
    seat=[gaze_error(v,f/FPS,'keeper') for f in range(207,224)]
    r[v]={'pickup_mean_deg':float(np.mean(pickup)),'handoff_mean_deg':float(np.mean(transfer)),'placement_mean_deg':float(np.mean(seat))}
print(json.dumps(r,indent=2));(ROOT/'attention-results.json').write_text(json.dumps(r,indent=2))
