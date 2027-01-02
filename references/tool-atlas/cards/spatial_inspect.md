# spatial_inspect — Inspection / fitting / optional

**Operation:** Reject disjoint world bounds, sample actual posed source geometry into reusable local closed Carrier fields, refine overlapping triangle regions under a budget, or support a panel from nearby actual carrier samples.
**Look for it when:** Inspect a named suspected intersection, hidden hinge travel or support a posed panel using actual carrier surfaces.
**Returns / produces:** Advisory status, sampled depth and world witness, counts and budgets; shifted support grid and row offsets.
**Limits / fallback:** Closed target fields (optional VTK); source-only can be open. HIT is sampled, disjoint bounds alone are clear, other outcomes indeterminate. No exact or continuous collision or cloth physics; static local reuse only, rebuild changed geometry. Inspect and escalate as warranted.
**Transfer ideas:** Fingers/box, lid/lamp, hinge swing, clothing/armor/padded belts. Use directional source checks with a fixed target; no full-field dynamic cloth solver.
**Read:** `scripts/stable/spatial_inspect.py`; `references/spatial-inspection.md`

```python
Solid(self, name, p, f, step=0.004, band=0.036, make_grid=True)
Solid.info(self)
Pose (class; inspect constructor/fields)
pose(s, R=None, t=(0, 0, 0))
bbox_overlap(a, b)
directional_query(a, b, threshold=0.002, adaptive=True, budget=10000)
query(a, b, threshold=0.002, adaptive=True, budget=10000)
support_panel(grid, carrier_vertices, longitudinal, outward, window=0.046, lateral_window=0.065, gap=0.017, smooth=1.3, chunk=64)
```

**Adjacent candidates:** `cover`, `garment_drape`, `multi_camera`.

