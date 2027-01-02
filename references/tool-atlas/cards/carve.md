# carve — Geometry / core

**Operation:** Evaluate padded bounded fields and subtract volumetric cutters to extract a local isosurface.
**Look for it when:** Make genuinely complex local sockets or organic transitions
**Returns / produces:** Local SDF mesh
**Limits / fallback:** VTK; positive-inside padded bounded stock; no whole-model carving by default
**Transfer ideas:** Mask relief, asymmetric socket, organic grip, model defect that explicitly requires volumetric cut; expensive where fine grids not needed.
**Read:** `scripts/stable/carve.py`; `references/four-method-construction.md`

```python
grid(bounds, step)
carve(stock, cutters, axes, smooth=0.52)
smooth_union(a, b, k)
```

**Adjacent candidates:** `hard_surface_kit`, `loft`, `skin_join`.

