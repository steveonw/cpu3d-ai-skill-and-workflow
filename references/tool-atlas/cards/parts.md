# parts — Geometry / core

**Operation:** Accumulate named editable meshes, flat or vertex normals, colored pieces, sweep tubes, ellipsoids and rods; export GLB with one axis conversion.
**Look for it when:** Build named discrete meshes, mechanical parts and assemblies
**Returns / produces:** Vertex-color geometry and GLB
**Limits / fallback:** Z-up authorship, one export conversion; no global remeshing
**Transfer ideas:** A rod can be a limb, rivet, wire, branch or camera rail; a capsule can be an organic connector or bumper.
**Read:** `scripts/stable/parts.py`; `references/four-method-construction.md`

```python
grp(name)
add(p, f, c, cat='part', flat=False)
ellipsoid(cen, r, c, cat='organic', N=28, M=18, rot=None, jitter=0, colorfun=None, flat=False, seed=1)
rod(a, b, r, c, cat='branch', N=10)
export(path, glossy_modules=())
reset()
tube(pts, radii, c, N=16, steps=6, cat='swept part', aspect=1.0, bark=False, colorfun=None)
capsule(a, b, r1, r2, c, cat='limb', N=18)
lathe_rows(rows, N=16)
```

**Practical notes:** lathe_rows(rows, N) joins and caps equally sized ordered 3D contours; supply distinct rings with consistent winding, not duplicate rings. Build name groups with grp; add uses author-space metres, Z up/-Y front. tube requires one radius per distinct path point and adds to the current group. For a modest part, use the existing contour and sweep tools instead of inventing a new constructor.

**Adjacent candidates:** `construction_reuse`, `finish`, `hard_surface_kit`, `loft`, `multi_camera`, `portable`, `preview`, `ring_fit`, `textured`.

**Runnable optional fixtures:** [smooth_enclosure.py](../examples/smooth_enclosure.py)

