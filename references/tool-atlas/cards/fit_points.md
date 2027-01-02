# fit_points — Fitting / optional

**Operation:** Fit parameter values or local vertex displacements from named correspondence observations. Lock reference frame; reserve checks; protect unaffected region.
**Look for it when:** Fit authored settings to corresponding visible named landmarks
**Returns / produces:** Fitted settings and residual/camera information
**Limits / fallback:** Reserved points, locked camera, known/assumed scale; no metric reconstruction; lift/bend/fit_slow experimental
**Transfer ideas:** Align sleeve end to socket, match housing profile or mask landmarks. Point error is not whole-surface accuracy; local warp helpers experimental.
**Read:** `scripts/stable/fit_points.py`; `references/cover-and-landmarks.md`

```python
View(s, name, size, pixels, yaw=0.0, pitch=5.0, yaw_free=25.0, flat=False, weight=1.0, pitch_free=12.0)
fit(points, start, limits, views, fixed=None, loose=0.35, tolerance=2.0, tries=5, seed=1, focal=1.6, extra=None)
project(c, P, size, flat=False)
Result.report(s)
bend(p, source, target, reach=None, stiff=0.0)
lift(names, result, views=None, keep=0.02)
fit_slow(points, start, limits, views, rounds=3, workers=1, step=0.08, **k)
```

**Adjacent candidates:** `construction_plan`, `construction_reuse`, `cover`, `garment_drape`, `lettering`, `orientation`, `photo_check`, `reference_fit`, `ring_fit`.

