# motion_rig — Motion / optional

**Operation:** Evaluate explicit authored procedural rig records and pose named components via original player.
**Look for it when:** Load/evaluate authored procedural rig for existing player
**Returns / produces:** Named posed geometry and diagnostics
**Limits / fallback:** Authored rig JSON; no generic imported GLB auto-rig
**Transfer ideas:** Humanoid, custom articulated creature or mechanically authored chain if compatible; don't infer full rig from GLB.
**Read:** `scripts/stable/motion_rig.py`; `references/motion.md`

```python
Rig(self, d, L=DefaultMath)
Rig.pose(self, act, t)
load(path, L=DefaultMath)
```

**Adjacent candidates:** `motion_adaptive`, `motion_frames`, `motion_math`, `motion_primitives`, `motion_puppeteer`, `motion_recipes`.

