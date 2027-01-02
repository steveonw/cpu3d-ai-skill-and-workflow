# motion_follow — Motion / restricted helper

**Operation:** Cheap sparse secondary follower for authored cloth accessory and replayable trace.
**Look for it when:** Sparse cape/scarf secondary motion and replay
**Returns / produces:** Follower state or prepared trace
**Limits / fallback:** Authored 24fps protocol; not cloth dynamics
**Transfer ideas:** Cape, strap, flag, tassel; limited fixed authored protocol, not complete collision cloth sim.
**Read:** `scripts/stable/motion_follow.py`; `references/motion.md`

```python
ClothFollower.step(self, g)
compile_trace(trace, ranks=(2, 4, 6, 8, 10, 12, 16, 24, 32, 64, 120), rms_mm=1.0, max_mm=3.0)
```

**Adjacent candidates:** `motion_math`, `motion_rings`, `orientation`, `scene_assembly`.

