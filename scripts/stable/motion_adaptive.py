"""Optional adaptive motion helpers: exact dependency reuse, reach and static routing.

Callers own authored contact schedules and immutable rest geometry. This module
does not automatically choose actions, solve balance or certify collisions.
"""
import math
import numpy as np


def dependency_key(*values):
    """Exact finite float64 numeric state with shape and argument boundaries.

    Use all relevant transform/target/pole/shape/state inputs. Use a separate
    cache per rig and reset it when rest data, solver settings or topology change.
    This deliberately uses straightforward tuple equality, not quantization.
    """
    key = []
    for value in values:
        a = np.asarray(value, dtype=np.float64)
        if not np.isfinite(a).all():
            raise ValueError("nonfinite motion dependency")
        key.append((a.shape, tuple(a.ravel().tolist())))
    return tuple(key)


class ComponentCache:
    """One last-state output per named component; outputs are read-only by contract.

    Do not cache a stateful solver unless its complete incoming state is included
    and its outgoing state is restored. No caching across independent actors.
    """
    def __init__(self, revision=None):
        self.revision = revision
        self.entries = {}

    def reset(self, revision=None):
        self.entries.clear()
        self.revision = revision

    def evaluate(self, name, dependencies, compute, counts=None, counter=None):
        entry = self.entries.get(name)
        if entry is not None and entry[0] == dependencies:
            return entry[1]
        value = compute()
        self.entries[name] = (dependencies, value)
        if counts is not None:
            label = counter if counter is not None else name
            counts[label] = counts.get(label, 0) + 1
        return value


def reach_interval(l1, l2, flex_max=math.pi, reserve=0.):
    """Cheap radial two-bone reach envelope; flexion 0 = straight.

    Not a complete anatomical/obstacle or balance test. Reserve reduces only
    maximum reach; an empty envelope is invalid. Match flex_max to the IK solver.
    """
    if not all(math.isfinite(v) for v in (l1, l2, flex_max, reserve)):
        raise ValueError("nonfinite reach parameters")
    if min(l1, l2) <= 0 or not 0 <= flex_max <= math.pi or reserve < 0:
        raise ValueError("invalid reach parameters")
    low = math.sqrt(max(0., (l1-l2)**2 + 4*l1*l2*math.cos(flex_max/2)**2))
    high = l1+l2-reserve
    if high < low-1e-12:
        raise ValueError("empty reach envelope")
    return low, max(low, high)


def check_reach(root, target, l1, l2, flex_max=math.pi, reserve=0., tol=1e-9):
    a, b = np.asarray(root, float), np.asarray(target, float)
    if a.shape != (3,) or b.shape != (3,) or not (np.isfinite(a).all() and np.isfinite(b).all()):
        raise ValueError("expected finite world-space XYZ anchors")
    if not math.isfinite(tol) or tol < 0:
        raise ValueError("invalid tolerance")
    low, high = reach_interval(l1, l2, flex_max, reserve)
    d = float(np.linalg.norm(b-a))
    return {"reachable": low-tol <= d <= high+tol, "distance_m": d,
            "min_m": low, "max_m": high,
            "reason": "too close" if d < low-tol else "too far" if d > high+tol else "within radial envelope"}


def round_path(path, corner=.24):
    """Local quadratic corner blends, retaining endpoints; no clearance claim."""
    p = np.asarray(path, float)
    if p.ndim != 2 or p.shape[1] != 2 or len(p) < 2 or not np.isfinite(p).all():
        raise ValueError("expected finite XY polyline with two or more points")
    if not math.isfinite(corner) or corner < 0:
        raise ValueError("invalid corner distance")
    if np.any(np.linalg.norm(np.diff(p, axis=0), axis=1) <= 1e-12):
        raise ValueError("degenerate route")
    if corner == 0 or len(p) == 2:
        return p.copy()
    result = [p[0]]
    for i in range(1, len(p)-1):
        a, b, c = p[i-1:i+2]
        v, w = b-a, c-b
        rr = min(corner, np.linalg.norm(v)*.36, np.linalg.norm(w)*.36)
        u, z = b-v/np.linalg.norm(v)*rr, b+w/np.linalg.norm(w)*rr
        result.append(u)
        for t in np.linspace(0.,1.,11)[1:]:
            result.append((1-t)**2*u+2*t*(1-t)*b+t*t*z)
    result.append(p[-1])
    return np.asarray(result)


def prepare_route(router, start, goal, stage=None, *, radius=.57,
                  clearance=None, step=.10, sample=.025, corner=.24,
                  start_heading=None, end_heading=None, max_nodes=50000):
    """Existing FootprintRouter plus checked corner rounding, arc length and yaw.

    Return (raw_xy, route_xy, cumulative_m, yaw_rad, diagnostics). Stage is
    an optional authored final approach waypoint, not an autonomous docking
    solution. Default clearance is the planning radius; only choose a smaller
    value deliberately from character/prop extent evidence. Reject no-route,
    degenerate or invalid rounded/last-approach segments.
    """
    if clearance is None:
        clearance = radius
    if not all(math.isfinite(x) for x in (radius, clearance, step, sample, corner)):
        raise ValueError("nonfinite route parameters")
    if min(radius, clearance, corner) < 0 or min(step, sample) <= 0:
        raise ValueError("invalid route parameters")
    for heading in (start_heading, end_heading):
        if heading is not None and not math.isfinite(heading):
            raise ValueError("invalid heading")
    raw, info = router.plan(start, goal, radius=radius, step=step, max_nodes=max_nodes)
    if raw is None:
        raise ValueError("No route: "+str(info))
    raw = np.asarray(raw, float)
    if stage is not None:
        q = np.asarray(stage, float)
        if q.shape != (2,) or not np.isfinite(q).all():
            raise ValueError("invalid stage waypoint")
        if np.linalg.norm(raw[-1]-q) > 1e-8:
            raw = np.vstack((raw,q))
    path = round_path(raw, corner)
    if not all(router.line_clear(a,b,clearance,sample=sample) for a,b in zip(path[:-1],path[1:])):
        raise ValueError("Smoothed route or final approach violates sampled clearance")
    lengths = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    if np.any(np.diff(lengths) <= 1e-12):
        raise ValueError("degenerate route")
    tangent = np.gradient(path,lengths,axis=0)
    yaws = np.unwrap(np.arctan2(tangent[:,0],-tangent[:,1]))
    for i, heading in ((0,start_heading),(-1,end_heading)):
        if heading is not None:
            yaws[i] = heading + round((yaws[i]-heading)/(2*math.pi))*(2*math.pi)
    return raw,path,lengths,yaws,info


def sample_route(path, lengths, yaw, progress):
    """Interpolate position and unwrapped heading at normalized arc length."""
    if not math.isfinite(progress):
        raise ValueError("nonfinite progress")
    distance = float(np.clip(progress,0.,1.))*lengths[-1]
    return np.array([np.interp(distance,lengths,path[:,i]) for i in range(2)]), float(np.interp(distance,lengths,yaw))
