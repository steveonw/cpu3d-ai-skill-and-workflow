from engine import *
def main():
    f=M.enrich();ps=M.panels(f);e=Engine(f,ps);gs=M.signals([M.action('Deep crouch',i) for i in range(M.N)])
    inputs=[]
    for g in gs[::5]:
        a=e.unified(g,e.prep(g,True),np.zeros(e.cut[-1]))
        inputs.append({n:(a[n][0],a[n][1]) for n in e.ring_normals})
    times={k:[] for k in ('generic','structured')}
    for i in range(5):
        for mode in list(times)[i%2:]+list(times)[:i%2]:
            t=time.perf_counter()
            for _ in range(3):
                for a in inputs:
                    for n,(p,f) in a.items():
                        nn=m.normals(p,f) if mode=='generic' else e.ring_normals[n](p)
            times[mode].append((time.perf_counter()-t)*1000/(3*len(inputs)))
    (OUT/'shading_metrics.json').write_text(json.dumps(dict(frames_per_pass=3*len(inputs),limbs_per_frame=4,repeats=times,median_ms={k:float(np.median(v)) for k,v in times.items()}),indent=2))
    print(times)
if __name__=='__main__':main()
