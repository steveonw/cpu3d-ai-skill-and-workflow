# loft — Geometry / core

**Operation:** Interpolate registered radial or elliptical cross sections; generate surfaces or evaluate the same profile as an implicit stock field.
**Look for it when:** Build continuous tapered/organic forms, hulls or necks
**Returns / produces:** Section or sweep mesh
**Limits / fallback:** Single star-shaped profile; split branches; local carving for concavity
**Transfer ideas:** Hull, neck, casing, eccentric grip, or bounded region to pass to local SDF; split branches and concavity.
**Read:** `scripts/stable/loft.py`; `references/four-method-construction.md`

```python
Profile(self, z, center, radius)
Sweep.skin(self, rows=64, angles=32, ripple=0)
build_loft(profile, rows=48, n=48)
Profile.rings(self, z, n)
Profile.sdf_grid(self, axes)
closed_strip(rows)
```

**Adjacent candidates:** `carve`, `cover`, `fastcut`, `hard_surface_kit`, `parts`, `ring_fit`, `skin_join`.

