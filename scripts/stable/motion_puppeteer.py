"""Optional authored acting layers: local focus, breath and selective effort.

No action planner, rig, contacts, renderer, or automatic motion. Call only for
meaningful animated scenes. Angles are radians in the CPU3D Z-up/-Y-front frame.
Use full dependency keys and keep the original world anchors.
"""
import math
import numpy as np


def smoothstep(u):
    u = float(np.clip(u, 0, 1))
    return u*u*(3-2*u)


def target_angles(eye, target, torso_R, yaw_deg=55., up_deg=13., down_deg=30.):
    """Head-local yaw and pitch; upper/lower limits may be rig-specific."""
    v = np.asarray(torso_R).T @ (np.asarray(target)-np.asarray(eye))
    a = np.clip(math.atan2(v[0], -v[1]), -math.radians(yaw_deg), math.radians(yaw_deg))
    b = np.clip(math.atan2(-v[2], math.hypot(v[0], v[1])),
                -math.radians(up_deg), math.radians(down_deg))
    return float(a), float(b)


def blend_angles(a, b, u):
    """Shortest yaw interpolation; pitch interpolates linearly."""
    return (a[0]+((b[0]-a[0]+math.pi)%(2*math.pi)-math.pi)*u,
            a[1]*(1-u)+b[1]*u)


def breath_cycle(t, period, phase=0.):
    if period <= 0:
        raise ValueError("breathing period must be positive")
    return .5-.5*math.cos(2*math.pi*t/period+phase)


def chest_scale(breath, lateral_fraction=.012, depth_fraction=.034):
    """Tiny local scale; choose only non-anchor chest/clothing mesh."""
    return np.array([1+breath*lateral_fraction, 1+breath*depth_fraction, 1.])


def breathe_mesh_local(mesh, center, scale):
    """Keep faces/colors unchanged; inverse-transpose scale for normals."""
    p, f, no, c = mesh
    center, scale = np.asarray(center), np.asarray(scale)
    if np.any(scale <= 0):
        raise ValueError("chest scale must remain positive")
    normals = no/scale
    normals = normals/np.maximum(np.linalg.norm(normals, axis=-1, keepdims=True), 1e-9)
    return (p-center)*scale+center, f, normals, c


def posture_window(t, times):
    """Bounded independent ease-in/hold/ease-out; caller validates contacts."""
    a,b,c,d = times
    if not a < b <= c < d:
        raise ValueError("expected start < full <= release < end")
    return smoothstep((t-a)/(b-a))*(1-smoothstep((t-c)/(d-c)))


def effort_progress(u, power=1.):
    """Monotone timing within fixed phase boundaries, not altered endpoints."""
    if power <= 0:
        raise ValueError("effort power must be positive")
    return smoothstep(float(np.clip(u, 0, 1))**power)
