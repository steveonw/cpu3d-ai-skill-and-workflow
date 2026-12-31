# Optional geometry-derived floor maps (v2.4)

For repeated walks in a finished static flat room, preserve actual gaps between rotated/irregular furniture instead of occupying their whole XY bounding boxes. Keep v2.1 FootprintRouter for simple layouts; no new A* planner, scene modeler, animation solver or required gate. The map uses Claude's triangle sampling, closed-component slice fill and a cheap distance-transform bound with exact rectangle fallback.

## Use
```python
from floor_map import FloorMap, mesh_digest

# Already posed world-space meshes: (finite Nx3 XYZ vertices, integer Mx3 faces).
# Author metres, Z-up; omit floor/ceiling and intentionally nonblocking parts.
# Bounds must tile exactly at cell size; choose aligned bounds and inspect.
bounds = [-4.4, -3.4, 4.4, 3.4]
cell, low, high = .05, .10, 1.75
fm = FloorMap(meshes, bounds, cell=cell, low=low, high=high)
way = fm.route(start=[-3.9, -2.8], goal=[2.4, 2.8], radius=.29)
# way: path, dist, length, actual start/goal, short_by, snapped, body radius
fm.save("room-floor-map.npz")
# Compute signature from CURRENT geometry/configuration (not the saved file).
sig = mesh_digest(meshes, bounds, cell, low, high)
fm = FloorMap.load("room-floor-map.npz", expected_signature=sig)
```

- Measure actor/prop XY clearance; .29 m is a sample radius, not universal. Include body envelope and useful safety margin, not just feet. Set low/high to relevant occupied height range, including low trip hazards when needed; default .10..1.75 m intentionally ignores out-of-band geometry. Floor itself is not an obstacle. Tall solids and real openings must be checked visually.
- Exact endpoint by default; unreachable or blocked start/goal raises ValueError. If an intentional nearby stop is acceptable, explicitly pass `snap_goal=True`; inspect actual goal and `short_by` (bounded grid approximation, not mathematically nearest). Never silently move the actor or shrink the body. Stage docking/seat/reach/contact separately. Use existing adaptive-movement, contact/IK and acting tools after route planning.
- Build once for relevant static geometry; reuse for multiple characters and radii. Cache signature covers vertices, faces, ordered meshes, bounds, resolution and height band. Recompute from current world geometry after edits; rebuild on mismatch. Cache only occupancy, not paths; distance transforms and spatial index rebuild on load. Accelerated router is immutable; do not mutate its index or obstacle data. To add/move obstacles rebuild. For debugging use `fast=False` to compare identical occupied-cell rectangles with the original query. `space(xy)` is an approximate grid distance; `router.blocked(xy,radius)` is the actual map check.
- Use 5 cm normally; if actual mesh gap is confirmed but rejected, try 2.5 cm selectively or author better proxy/approach. Finer resolution costs more. A 58 cm body in 60 cm doorway remains too marginal at these tested grid sizes. Check the actual walking sequence with limb/prop sweeps; map uses a disc, not full articulated geometry.
- Closed watertight mesh components (welded equal positions) are filled at height band boundaries; genuine holes stay open. Open or nonmanifold mesh components receive surface-only sampling; supply suitable closed collision proxies for intended solids. Sampling approximates triangles: inspect consequential thin/sloped/uncertain geometry. Requires one static flat level; no stairs, moving agents, timed doors, balance or physical collision certificate. Static asset builds do not need maps.

Optional regression: `python scripts/stable/smoke_floor_map.py`. Original FootprintRouter remains available even when SciPy-backed map construction is not appropriate. Tests in the public research folder are development evidence, not gates.
