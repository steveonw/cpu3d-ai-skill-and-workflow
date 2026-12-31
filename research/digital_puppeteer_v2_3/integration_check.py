"""Compare original B/C fixture with the extracted production math."""
import sys, os, types
from pathlib import Path
fixture=Path(os.environ.get('PUPPET_FIXTURE',Path(__file__).resolve().parent))
sys.path.insert(0,str(fixture))
import puppet as original
import numpy as np
import multiprocessing as mp
source=(fixture/'puppet.py').read_text()
replacements=[
('import copy,bisect','import copy,bisect\nimport motion_puppeteer as PUP'),
('z=sm(u**self.effort.get(x[\'start\'],1.))','z=PUP.effort_progress(u,self.effort.get(x[\'start\'],1.))'),
("sm(u**(1.18 if c['actor']=='keeper' else .9))*(1-sm(v**1.12))","PUP.effort_progress(u,1.18 if c['actor']=='keeper' else .9)*(1-PUP.effort_progress(v,1.12))"),
('v=rt.T@(p-eye)\n    # Head can turn and tilt within authored anatomical envelope.\n    a=np.clip(math.atan2(v[0],-v[1]),-math.radians(55),math.radians(55))\n    b=np.clip(math.atan2(-v[2],math.hypot(v[0],v[1])),math.radians(-13),math.radians(30))\n    return float(a),float(b)','return PUP.target_angles(eye,p,rt)'),
("a,b,c,d=x['times'];q=ease(t,a,b)*(1-ease(t,c,d))","q=PUP.posture_window(t,x['times'])"),
("st['look']=angle_lerp(pa[0],pb[0],u);st['pitch']=pa[1]*(1-u)+pb[1]*u","st['look'],st['pitch']=PUP.blend_angles(pa,pb,u)"),
("breath=DIRECTION['breath'][n];phase=2*PI*t/breath['period_s']+breath['phase_rad']\n        st['breath']=.5-.5*math.cos(phase)","breath=DIRECTION['breath'][n];st['breath']=PUP.breath_cycle(t,breath['period_s'],breath['phase_rad'])"),
("sc=np.array([1+st['breath']*st['breath_x'],1+st['breath']*st['breath_y'],1.])","sc=PUP.chest_scale(st['breath'],st['breath_x'],st['breath_y'])"),
("return trans(((p-ctr)*sc+ctr,f,unit(no/sc),c),hp,rt)","return trans(PUP.breathe_mesh_local(m,ctr,sc),hp,rt)"),
]
for a,b in replacements:
    assert source.count(a)==1, a
    source=source.replace(a,b)
module=types.ModuleType('extracted')
exec(compile(source,str(fixture/'puppet.py'),'exec'),module.__dict__)
def compare(x):
    v,fs=x; count=0
    for f in fs:
        t=f/original.FPS
        a=original.pose_v(v,t,mode=0)[0]; b=module.pose_v(v,t,mode=0)[0]
        assert a.keys()==b.keys()
        for k in a:
            for aa,bb in zip(a[k],b[k]):
                assert np.array_equal(aa,bb),(v,f,k,np.max(np.abs(aa-bb)))
                count+=1
    return count
if __name__=='__main__':
    with mp.get_context('fork').Pool(8) as pool:
        counts=pool.map(compare,[(v,fs) for v in 'BC' for fs in np.array_split(np.arange(original.N),8)])
    print(f'PASS extracted B/C math: {2*original.N} frames; {sum(counts)} identical mesh arrays; 8 workers')
