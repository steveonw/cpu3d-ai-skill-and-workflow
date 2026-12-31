"""Real-floor route planning for the existing FootprintRouter (author metres, Z up). Optional.

FloorMap looks at the real triangles of a room, marks which floor squares have something standing on them,
and hands the result to scene_assembly.FootprintRouter. The router itself is unchanged.

    fm = FloorMap([(points, faces), ...], [xmin, ymin, xmax, ymax])   # furniture and people; leave out floor, rugs, lamps
    way = fm.route([2.6, 1.3], [-1.7, .9])                            # way['path'], way['length'], way['goal'], way['short_by']

One flat, still floor only: no stairs, and rebuild the map when furniture moves.
"""
import numpy as np
from scipy.ndimage import distance_transform_edt, label
from scene_assembly import FootprintRouter
from motion_adaptive import prepare_route

TRIES = ((.33, .12, .40), (.30, .10, .30), (.27, .10, .20), (.255, .08, .12), (.255, .035, .06))   # body radius, search step, corner


class FloorMap:
    def __init__(self, meshes, bounds, cell=.05, low=.10, high=1.75):
        """low..high is the height range a walking person would bump into."""
        self.cell = float(cell); self.lo = np.asarray(bounds[:2], float); size = np.asarray(bounds[2:], float) - self.lo
        if not np.isfinite(size).all() or (size <= 0).any() or cell <= 0: raise ValueError('bad bounds or cell')
        self.n = np.maximum(1, np.round(size / cell).astype(int)); g = np.zeros(self.n, bool)
        for p, f in meshes:
            t = np.asarray(p, float)[np.asarray(f)]; t = t[(t[:, :, 2].max(1) > low) & (t[:, :, 2].min(1) < high)]
            if not len(t): continue
            k = np.maximum(1, np.ceil(np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1) / (cell * .6)).astype(int))
            for m in np.unique(k):                                   # sample every triangle finer than a square
                u, v = np.meshgrid(np.arange(m + 1), np.arange(m + 1)); w = u + v <= m; u = u[w][None, :, None] / m; v = v[w][None, :, None] / m; q = t[k == m]
                s = (q[:, :1] + u * (q[:, 1] - q[:, 0])[:, None] + v * (q[:, 2] - q[:, 0])[:, None]).reshape(-1, 3); s = s[(s[:, 2] > low) & (s[:, 2] < high)]
                i = np.floor((s[:, :2] - self.lo) / cell).astype(int); i = i[((i >= 0) & (i < self.n)).all(1)]; g[i[:, 0], i[:, 1]] = True
        self.solid = g; self.room = distance_transform_edt(~np.pad(g, 1, constant_values=True))[1:-1, 1:-1] * cell
        self.router = FootprintRouter([*self.lo, *(self.lo + self.n * cell)], .4); self.boxes = self._rects(g)
        for k, (a, b, c, d) in enumerate(self.boxes): self.router.add_box(f'floor {k}', np.r_[self.lo, self.lo] + np.array([a, b, c, d]) * cell)

    def _rects(self, g):
        g = g.copy(); out = []
        for i, j in np.argwhere(g):
            if not g[i, j]: continue
            b = j + 1; a = i + 1
            while b < self.n[1] and g[i, b]: b += 1
            while a < self.n[0] and g[a, j:b].all(): a += 1
            g[i:a, j:b] = False; out.append((i, j, a, b))
        return out

    def square(self, xy): return tuple(np.clip(np.floor((np.asarray(xy, float)[:2] - self.lo) / self.cell).astype(int), 0, self.n - 1))
    def space(self, xy): return float(self.room[self.square(xy)])     # distance to the nearest thing, about one square exact

    def spots(self, xy, body=.26, near=None, count=14):
        """The point itself if a person fits and can get there, otherwise the closest places where one does."""
        xy = np.asarray(xy, float)
        lab, _ = label(self.room > body); fits = not self.router.blocked(xy, body)
        if fits and (near is None or lab[self.square(xy)] in (0, lab[self.square(near)])): return [xy]
        keep = lab > 0 if near is None or lab[self.square(near)] == 0 else lab == lab[self.square(near)]
        c = self.lo + (np.argwhere(keep) + .5) * self.cell; out = []
        for q in c[np.argsort(np.hypot(*(c - xy).T))]:
            if not self.router.blocked(q, body) and all(np.hypot(*(q - o)) > .15 for o in out): out.append(q)
            if len(out) == count: break
        return out

    def route(self, start, goal, tight=.8):
        """Checked route. Squeezes through a narrow gap only when that is shorter than `tight` x the roomy way."""
        start = np.asarray(start, float); a = self.spots(start)
        if not a: raise ValueError('nobody fits on this floor')
        for q in self.spots(goal, near=a[0]):
            best = None
            if np.hypot(*(q - a[0])) < 1e-6: best = dict(path=np.array([q, q]), dist=np.zeros(2), length=0., body=TRIES[0][0])
            else:
                for r, step, corner in TRIES:
                    try: _, p, d, _, _ = prepare_route(self.router, a[0], q, radius=r, clearance=min(r, .25), step=step, corner=corner)
                    except ValueError: continue
                    if best is None or d[-1] < tight * best['length']: best = dict(path=p, dist=d, length=float(d[-1]), body=r)
            if best: best.update(goal=q, start=a[0], short_by=float(np.hypot(*(q - np.asarray(goal, float))))); return best
        raise ValueError('no reachable place near that point')
