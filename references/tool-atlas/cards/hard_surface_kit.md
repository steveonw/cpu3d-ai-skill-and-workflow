# hard_surface_kit — Geometry / optional

**Operation:** Generate parameterized explicit box/bevel, axisymmetric profiles, torus, planar cut prism, angled section hull and template wheels.
**Look for it when:** Reuse parameterized wheels, rings, boxes, and crisp profiles
**Returns / produces:** Reusable local meshes or named parts
**Limits / fallback:** Existing four constructors underneath; use simplest sufficient method
**Transfer ideas:** Lathe: lighthouse, lens, lantern or hinge pin; ring: braid guide, decorative cage, wrist trim; prism: trouser buckle, gear plate, model hinge.
**Read:** `scripts/stable/hard_surface_kit.py`; `references/hard-surface-and-inspection.md`

```python
wheel_template(radius, width, segments=44, lugs=28, lug_count=6, colors=None)
place_template(template, name, center=(0, 0, 0), rot=None)
add_box(center, size, color, cat='box', rot=None, bevel=0.0)
add_prism(outer, low, high, color, plane='xz', cuts=(), cat='panel', bevel=0.0)
padded_grid(stock_bounds, step, border_voxels=3)
box_geo(center, size, rot=None)
lathe_geo(profile, center=(0, 0, 0), axis='x', segments=40, closed=False)
ring_geo(center, normal, major_radius, minor_radius, segments=40, section_segments=12)
prism_geo(outer, low, high, plane='xz', cuts=())
section_loft_geo(stations)
rounded_box_geo(center, size, bevel, rot=None)
rounded_prism_geo(outer, low, high, bevel, plane='xz', cuts=())
rotation(axis, angle)
rounded_rect(cx, cy, width, height, radius, arc_segments=4)
```

**Practical notes:** rounded_box_geo is a 44-triangle single-chamfer box, not a sampled round fillet. rounded_prism_geo also uses one bevel band. For a smooth rounded enclosure, combine rounded_rect (full width/height, radius, samples per corner) with parts.lathe_rows and multiple offset sections; see smooth_enclosure.py. lathe_geo profile tuples are (radius, signed axial offset from center), axis string or vector; axis -Y is toward the author-space front. closed=True requires positive radii and no repeated endpoint. prism_geo depth cuts are ([outline1, ...], floor_or_None) entries; None is a through-cut.

**Adjacent candidates:** `carve`, `construction_plan`, `construction_reuse`, `fastcut`, `lettering`, `loft`, `motion_adaptive`, `parts`, `ring_fit`.

**Runnable optional fixtures:** [flat_cut.py](../examples/flat_cut.py), [smooth_enclosure.py](../examples/smooth_enclosure.py)

