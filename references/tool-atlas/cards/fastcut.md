# fastcut — Geometry / core

**Operation:** Create explicit 2.5D profile stock minus depth-labelled outline regions, or sample a closed curved panel between two single-valued depth functions.
**Look for it when:** Make planar through-holes, panels, recesses and repeated profiles
**Returns / produces:** 2.5D mesh
**Limits / fallback:** Layered profiles need GEOS >=3.10; row shells or parts/carve otherwise; not arbitrary 3D CSG
**Transfer ideas:** Barcode cutout, hinge bracket, gate, ornamental relief, armor plate, bent shell using row_shell; not whole 3D Boolean.
**Read:** `scripts/stable/fastcut.py`; `references/four-method-construction.md`

```python
row_shell(z, widths, field, nx)
layered_profiles(outer, cut_layers, bottom, top)
rectangle(x0, x1, z0, z1)
circle(x, z, r, n=64)
```

**Adjacent candidates:** `cover`, `hard_surface_kit`, `lettering`, `loft`.

**Runnable optional fixtures:** [flat_cut.py](../examples/flat_cut.py)

