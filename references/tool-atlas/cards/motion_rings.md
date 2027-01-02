# motion_rings — Motion / restricted helper

**Operation:** Pose controlled ring grids, structured normals, and rigid rolling support; require topology and physical hypotheses.
**Look for it when:** Controlled ring pose, exact structured normals, rigid rolling
**Returns / produces:** Ring poses/normals or rolling transforms
**Limits / fallback:** Known topology; generic normals fallback; deep bend can intersect; no force simulation
**Transfer ideas:** Bent sleeve, tentacle section, rolling barrel or wheel; no dynamics/collision guarantee.
**Read:** `scripts/stable/motion_rings.py`; `references/motion.md`

```python
ControlledLimb.pose(self, root, target, pole, adaptive=False)
RingNormals(self, nr, na, faces, loft=M.loft, slow=M.normals)
support_roll(points, angles)
```

**Adjacent candidates:** `motion_follow`, `motion_math`, `orientation`, `scene_assembly`.

