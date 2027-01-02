# motion_frames — Motion / restricted helper

**Operation:** Compile/evaluate explicit weighted local-frame deformation; preserve bind offsets and topology.
**Look for it when:** Evaluate authored weighted local frame deformation
**Returns / produces:** Posed vertex buffers
**Limits / fallback:** Bind compensation; weights nonnegative sum to one; not imported-mesh auto-rig
**Transfer ideas:** Bend known limb/sleeve or flexible mechanical section with declared weights; no arbitrary imported rigging.
**Read:** `scripts/stable/motion_frames.py`; `references/motion.md`

```python
Kernel.frame(self, name)
Kernel.compile(self)
Kernel.set(self, name, R, t)
Kernel.pose(self, T=None)
```

**Adjacent candidates:** `motion_adaptive`, `motion_math`, `motion_rig`.

