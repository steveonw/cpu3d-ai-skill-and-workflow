# cover — Fitting / optional

**Operation:** Fit a shell or thick covering to the complete closed carrier assembly; drop a sheet with stated obstacles/anchors; diagnose sampled penetrations.
**Look for it when:** Fit thick armor, clothes, padding or cloth over carrier
**Returns / produces:** Cover meshes, dropped cloth, poke checks
**Limits / fallback:** Validated closed carriers, VTK; inspect actual clearance; use loft when adequate
**Transfer ideas:** Padded tire belt, robot shell, armor, clothing, case liner or supported cloth. Include every relevant protrusion; sampled checks are not global clearance guarantees.
**Read:** `scripts/stable/cover.py`; `references/cover-and-landmarks.md`

```python
Carrier(s, meshes, step=0.002, band=0.03, box=None, pad=None)
Carrier.cover(s, where, gap=0.001, thick=0.003, bridge=0.0, edge=None, round=0.5, triangles=None, smooth=0.8)
Carrier.add(s, *meshes)
drop(carrier, sheet, pinned=None, thick=0.004, steps=260, floor=0.0, rub=0.6, stiff=0.25, settle=3, film=None, small=8)
pokes(inner, outer, base=None, limit=0.0005, look=0.03)
```

**Adjacent candidates:** `fastcut`, `fit_points`, `garment_drape`, `loft`, `multi_camera`, `spatial_inspect`.

