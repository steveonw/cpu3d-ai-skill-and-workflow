# motion_puppeteer — Acting / optional

**Operation:** Apply local acting cues to motivated focus, breath and stillness; selective bounded timing/posture.
**Look for it when:** Apply focus, breath, motivated stillness and bounded effort
**Returns / produces:** Local angle, breath, effort cues
**Limits / fallback:** B normal; C selective; preserve anchors and original player
**Transfer ideas:** Person listening, mechanical mascot with expressive attention, character holding position; B normally, C when warranted, anchor checks.
**Read:** `scripts/stable/motion_puppeteer.py`; `references/digital-puppeteer.md`

```python
target_angles(eye, target, torso_R, yaw_deg=55.0, up_deg=13.0, down_deg=30.0)
breath_cycle(t, period, phase=0.0)
posture_window(t, times)
effort_progress(u, power=1.0)
```

**Adjacent candidates:** `motion_primitives`, `motion_recipes`, `motion_rig`.

