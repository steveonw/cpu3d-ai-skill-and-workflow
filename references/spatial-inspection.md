# Optional spatial inspection and support envelopes

Use when an actual moving or fitted mesh may intersect another part, especially
hidden contact, hinge travel, fingers near a carrier, or cloth over a changing
pose. Do not add a simulation requirement or run these checks for every frame.
The AI chooses the named pairs, times, units and relevant regions; graph anchors,
footprint maps, ordinary visual inspection and the original player remain useful.

## Selective checks in author-space metres (Z-up)

```python
from spatial_inspect import Solid, pose, directional_query, query
# p/f: actual local mesh vertices and indexed triangles
target = Solid("bench", bench_p, bench_f, step=.007, band=.032)
source = Solid("posed hand", hand_p, hand_f, make_grid=False)
r = directional_query(pose(source), pose(target, R=R_bench, t=t_bench),
                      threshold=.006, budget=7000)
print(r["status"], r["min_m"], r["witness"])
```

A Solid copies the local geometry and creates sparse probes (vertices, edge
midpoints and face centres). The optional field reuses existing cover.Carrier
and needs closed target geometry and VTK. A source-only mesh can be open or
deforming; only its actual samples are checked. Reuse the same Solid across
rigid Pose instances and sampled times; R is a proper rotation, t a translation.
Build a new Solid if intrinsic shape, scale, deformation, step or band changes.
Do not mutate the field or probe arrays. If both closed fields exist, query()
checks both directions. If only one exists it uses that direction; directional_query()
lets you choose explicitly. Use adaptive=False for the sparse-only check.

A world AABB rejection is cheap. Overlapping bounds trigger sparse samples;
refinement restricts midpoint subdivision to triangles near the target local
bounds and stops on a hit or a bounded work budget. The outputs are advisory:

- CLEAR_BY_BOUNDS: actual vertex world bounds are disjoint at this pose.
- HIT: at least one sampled field depth is below -threshold. Inspect the named
  direction and world-space witness; depth is approximate and band-limited.
- INDETERMINATE: overlapping bounds without a detected hit, including missing
  field, unsuitable band, near contact or budget exhaustion. Never call this a
  certified clearance. If consequential, check a smaller step/local region,
  use both directions or denser independently sampled actual triangles,
  examine an oblique/section view, or choose a different precise geometric
  check (e.g. a known sphere or swept hinge envelope).

The result reports probes, refined probes, refinement levels and whether a
budget stopped the search. Budget is additional candidate probes per direction,
not a cap on initial mesh preprocessing or distance-field memory. Keep
intentional intersections (e.g. hinge pins in bearings) separate from unwanted
ones; check required seated contact gaps independently. This is not continuous
collision detection, exact intersections or physics; finite sampling can miss
thin, grazing or between-frame collisions. Band and step must resolve the
feature; a positive clipped depth is not an exact distance. Report unresolved
results. Missing optional dependencies: use actual visual/analytic fit checks.

## Surface-aware panel fitting without a cloth solve

```python
from spatial_inspect import support_panel
from cover import shell
# grid: rows x columns x 3, current posed panel centre surface.
# carrier_vertices: relevant actual posed skin/trousers/armor samples, same frame.
# longitudinal and outward: nonzero orthogonal vectors, e.g. thigh axis and up/front.
corrected, row_shifts = support_panel(
    grid, carrier_vertices, longitudinal, outward,
    window=.046, lateral_window=.065, gap=.017, smooth=1.3)
p, f = shell(corrected, .006)
```

The helper projects local carrier samples into longitudinal, lateral and
outward coordinates. It raises each panel row enough to clear the maximum
nearby sampled support; smoothing only increases required shifts. It chunks
the temporary matrix, does not construct a deforming SDF, and leaves input
geometry untouched. Gap should allow for shell thickness and uncertainty.
Choose an appropriate support direction and windows; inspect silhouette,
thickness, anchor preservation and actual fit. Unsupported rows stay unchanged
except smoothing. The method is local sampled fitting, not complete clearance,
cloth dynamics, bending physics or preservation of arbitrary pins. It may be
useful for an apron, a protective flap, a padded belt, or a machine covering;
use existing cover/garment tools for other shapes. Repair only consequential
areas; do not use it automatically on every garment.

## Quick regression

```sh
python scripts/stable/smoke_spatial_inspect.py
```

The smoke exercises 56 known rigid box pair poses against analytic SAT,
missing field and budget outcomes, proper transforms, and sampled support.
See the release evidence for the independent workshop, hinge and glass tests.
