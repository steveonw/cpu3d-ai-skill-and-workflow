# contact_steps — Motion / optional

**Operation:** Create finite timed, local step/paw contact targets and phases along prechecked flat route; no full skeleton motion.
**Look for it when:** Schedule finite human or quadruped foot/paw anchors
**Returns / produces:** Contact targets and phase state
**Limits / fallback:** Prechecked flat route, rig-specific offset; no dynamic balance/gallop
**Transfer ideas:** Human feet, quadruped paws, mechanical crawler on rigidly transformed wall-local plane. No full-body balance or gallop physics.
**Read:** `scripts/stable/contact_steps.py`; `references/directed-studio.md`

```python
Steps(self, arc, a, b, off, cycle, phases, swing, lift)
Steps.anchor(self, s, i)
Steps.state(self, s, i)
```

**Adjacent candidates:** `floor_map`, `motion_adaptive`, `motion_math`, `orientation`, `scene_assembly`.

