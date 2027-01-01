"""CPU3D optional recorded-region data reader, original v2 codec (Claude collaboration).
Only trusted bundled data. Not a new rig/player, motion solver, or contact schedule.
Source credit and exact selection: assets/motion/MOTION_SOURCES.md.
"""
import json, zlib
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator

WIDTH = dict(legs=25, back=6, head=3, armR=12, armL=12)
_arm = np.r_[[.003] * 3, [.008] * 6, [.04] * 3]
TOL = dict(legs=np.r_[[.0015] * 3, .006, [.012] * 3, [.006] * 12, [.03] * 6], back=np.r_[[.003] * 3, [.012] * 3], head=np.full(3, .02), armR=_arm, armL=_arm)   # metres, radians, unit-vector parts
def decode(blob):
    """(five dense parts at the source frame rate, contacts)"""
    r = zlib.decompress(blob); h = np.frombuffer(r, '<u2', 9).astype(int); n = h[1]; o = 18 + 2 * (h[2] + h[3]); e = np.frombuffer(r, '<u2', h[2] + h[3], 18).astype(int); touch = np.zeros((n, 2), bool); c = {}
    for i, x in enumerate((e[:h[2]], e[h[2]:])):
        for a, b in x.reshape(-1, 2): touch[a:b, i] = True
    for k, m in zip(WIDTH, h[4:]):
        ids = np.cumsum(np.frombuffer(r, 'u1', m, o)).astype(int); o += m; x = []
        for _ in range(m * WIDTH[k]):
            s = v = 0
            while True:
                b = r[o]; o += 1; v |= (b & 127) << s; s += 7
                if b < 128: break
            x.append(v // 2 if v % 2 == 0 else -(v + 1) // 2)
        c[k] = PchipInterpolator(ids, np.cumsum(np.reshape(x, (WIDTH[k], m)).T, 0) * TOL[k] * h[0] / 3000, axis=0)(np.arange(n))
    return c, touch

def flip(c):
    """The same move, left and right swapped."""
    v = np.array([-1, 1, 1.]); r = np.array([1, -1, -1.]); L = c['legs']; o = dict(legs=np.c_[-L[:, 0], L[:, 1:3], -L[:, 3], L[:, 4:7] * r, L[:, 13:16] * v, L[:, 16:19] * v, L[:, 7:10] * v, L[:, 10:13] * v, L[:, 22:25] * r, L[:, 19:22] * r], back=c['back'] * np.r_[v, r], head=c['head'] * r)
    for a, b in (('armR', 'armL'), ('armL', 'armR')): o[a] = c[b] * np.r_[v, v, v, r]
    return o

DATA = Path(__file__).resolve().parents[2] / "assets" / "motion"
KNEE_FORWARD = frozenset(("walk.start","walk.stop","walk.turn90","walk.turn180","walk.back"))

PRESETS = {
 'chair.pull':     dict(s=1.33, loop=True, legs=('walk.back', 0, 1.33), back=('push.walk', .3, .3), head=('push.walk', .3, .3), armR=('push.walk', 0, 1.08), armL=('push.walk', 0, 1.08), hands='both on the chair back'),
 'carry.one_hand': dict(s=1.08, loop=True, legs=('walk.cycle', 0, 1.08), back=('walk.cycle', 0, 1.08), head=('walk.cycle', 0, 1.08), armR=('stand.look', 0, 0), armL=('walk.cycle', 0, 1.08), hands='right hand hangs with the bag, no swing'),
 'give':           dict(s=3.2, loop=False, legs=('talk.offer', .2, 3.4), back=('talk.offer', .2, 3.4), head=('talk.offer', .2, 3.4), armR=('talk.offer', .2, 3.4), armL=('talk.offer', .2, 3.4), hands='left hand to the other person. Flip the whole move for take'),
 'sit.lean_in':    dict(s=2.2, loop=False, legs=('sit.still', 0, 1.5), back=('sit.rise', 0, .6), head=('sit.rise', 0, .6), armR=('sit.still', 0, 1.5), armL=('sit.still', 0, 1.5), hands='rest on the knees or table', back_and_forth=('back', 'head')),
 'sit.turn_talk':  dict(s=3.0, loop=False, legs=('sit.still', 0, 1.5), back=('stand.look', 0, 2.7), head=('stand.look', 0, 2.7), armR=('sit.still', 0, 1.5), armL=('sit.still', 0, 1.5), hands='none'),
 'sit.reach_side': dict(s=2.4, loop=False, legs=('sit.still', 0, 1.5), back=('reach.table', 0, 1.26), head=('reach.table', 0, 1.26), armR=('sit.still', 0, 1.5), armL=('reach.table', 0, 1.26), hands='left hand to the object', back_and_forth=('back', 'head', 'armL')),
}



def load(path=DATA / "regional-recipes.bin"):
    """Decode once per scene/worker; return original regional arrays and metadata."""
    r = Path(path).read_bytes()
    n = int.from_bytes(r[:4], "little")
    lib = {}
    for q in json.loads(zlib.decompress(r[4:4+n]))["clips"]:
        c, contact = decode(r[4+n+q["offset"]:4+n+q["offset"]+q["size"]])
        for arr in (*c.values(), contact):
            arr.setflags(write=False)
        lib[q["name"]] = (c, contact, q)
    return lib

def names(lib):
    """Only production choices, not private mix ingredients."""
    return sorted([k for k, (_, _, q) in lib.items() if q.get("role") == "recipe"] + list(PRESETS))

def sample(lib, clip, part, t):
    c, _, q = lib[clip]; v = c[part]; x = min(max(t / q['frame_time'], 0), len(v) - 1); i = min(int(x), len(v) - 2); return v[i] + (v[i + 1] - v[i]) * (x - i)


def play(lib, name, t):
    """Five parts at time t, ready for the same code that plays a recipe."""
    p = PRESETS[name]; u = t / p['s'] % 1 if p['loop'] else min(max(t / p['s'], 0), 1); o = {}
    for k in ('legs', 'back', 'head', 'armR', 'armL'):
        clip, a, b, *f = p[k]; w = u
        if k in p.get('back_and_forth', ()): w = min(1, 2.5 * min(u, 1 - u)); w = w * w * (3 - 2 * w)      # out, hold, and back
        if f: x = {'armR': 'armL', 'armL': 'armR'}.get(k, k); z = {m: np.zeros((1, n)) for m, n in WIDTH.items()}; z[x] = sample(lib, clip, x, a + (b - a) * w)[None]; o[k] = flip(z)[k][0]
        else: o[k] = sample(lib, clip, k, a + (b - a) * w)
    return o

def recorded(lib, name, t):
    """Five regions, in clip-local seconds (clamped). Scene schedules cycles and masks."""
    if lib[name][2].get("role") != "recipe":
        raise ValueError("Mix ingredient only: " + name)
    return {k: sample(lib, name, k, t) for k in WIDTH}

def guidance(lib, name, t):
    """Sample a retained recipe/mix; caller owns root, contacts and regional selection."""
    return play(lib, name, t) if name in PRESETS else recorded(lib, name, t)
