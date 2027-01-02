# motion_math — Motion / operator helper

**Operation:** Analytic two-bone IK with lengths, pole and limits; small math for interpolation, proper rotation and normals.
**Look for it when:** Analytic two-bone IK and mesh normal calculation
**Returns / produces:** Joint/end/bend state diagnostics and mesh arrays
**Limits / fallback:** Authored pole, appropriate joint limits and contacts; no arbitrary loops
**Transfer ideas:** Human limb, robotic manipulator, two-link mechanical legs or bird-inspired joint chain; not collision planner.
**Read:** `scripts/stable/motion_math.py`; `references/motion.md`

```python
solve2(o, t, l1, l2, pole, state=None, dt=1 / 30, flex_max=np.pi)
limb_pose(root, target, l1, l2, pole)
normals(p, f)
rot_axis(axis, theta)
smooth(x)
smoother(x)
```

**Adjacent candidates:** `contact_steps`, `motion_adaptive`, `motion_follow`, `motion_frames`, `motion_rig`, `motion_rings`, `orientation`, `scene_assembly`.

