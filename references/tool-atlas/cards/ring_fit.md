# ring_fit — Geometry / optional

**Operation:** Register cross-section outline constraints from multiple known axes and compare reserved silhouette views.
**Look for it when:** Register front/profile/oblique silhouette sections
**Returns / produces:** Local ring observations and loft profiles
**Limits / fallback:** Require registered camera/axis; reject contradictory evidence; simple loft fallback
**Transfer ideas:** Fit ellipsoid-like machine housing or creature trunk; preserve extent and uncertain oblique measurements.
**Read:** `scripts/stable/ring_fit.py`; `references/multi-view-rings.md`

```python
Rings(self, rows, z, front_exp, back_exp)
Rings.profile(self, nstations=81, n=180)
fit(rows, observations, *, base=2.18, soft=True, regularization=0.02, control_supports=None)
```

**Adjacent candidates:** `fit_points`, `hard_surface_kit`, `loft`, `orientation`, `parts`, `reference_fit`.

