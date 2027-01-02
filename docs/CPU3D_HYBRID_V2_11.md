# CPU3D Hybrid v2.11 — optional selective spatial inspection
2027-01-02 · director-approved lock after isolated experiments and two visual repair rounds.

## Production scope
New optional `scripts/stable/spatial_inspect.py`: reuse existing closed
Carrier fields in local frames, test actual posed geometry with disjoint world
bounds, sparse probes and bounded local subdivision; one-way or bidirectional
queries. `support_panel` is the workshop's inexpensive, chunked geometry-aware
support fitting generalized to a panel direction and actual carrier samples.
See [the guide](../references/spatial-inspection.md), [Atlas card](../references/tool-atlas/cards/spatial_inspect.md),
and [craft notes](../references/workshop-notes.md). No mandatory stage,
physics, collision certification, renderer/player/constructor replacement,
motion-data change or added default dependency. Existing code remains unchanged.
No private references, footage, models or workshop scripts are published.

## What we learned
- Bounds first; use sparse inspection when sufficient, refine on possible
  contact. Dense or independent exact geometry checks are an escalation, not
  a mandatory frame-by-frame operation. HIT is sampled penetration; only
  separated bounds establish CLEAR_BY_BOUNDS. All other outcomes are
  INDETERMINATE. The signed field is approximate and band-limited.
- Rigid local fields can be shared across placements and times. Rebuild for
  changed shape/scale/resolution; do not spend a new full field on every pose
  of deforming cloth/body. Use a deformed source with a reusable closed
  target field where possible.
- Fit support against actual relevant surface samples, then inspect; the
  same principle transfers to armor, clothing, lids and other coverings.
- A simpler behavior can avoid a geometry problem. Pulling a box outward
  before lifting was preferable to forcing a deeper bend. The original
  animation and separate movie studio are not replaced.

## Isolated evidence (not universal performance guarantees)
Spatial fixture: 94 beam/hinge cases with 31 analytic overlaps: sparse 28,
adaptive 29; two tiny 0.178 mm overlaps intentionally under the 2 mm detection
threshold. Seeded 56 box pair poses: 32 exact-SAT overlaps, sparse 17/32,
adaptive and dense 32/32; no reported false hits; separated but overlapping
AABBs remain unresolved. Cached-field median query CPU (7 runs): sparse
6.35 ms, adaptive 20.72 ms, dense 201.76 ms. Dense generation extra 30.92 ms.

Tidekeeper: six identical closed copper sheets, 29 poses over seven seconds,
435 unordered pair checks; 319 cleared by bounds, 116 indeterminate, zero
sampled hits. Six separately built same grids vs one yielded exact grid
arrays: 7.429 vs 1.162 s CPU and 55.89 vs 9.31 MB grid bytes. Independent
sphere reserve/mesh check: 0.333 m minimum sampled clearance; moved petal,
detached foot and shifted rod positive controls detected. Not a full machine
or continuous collision claim. Glass used existing approximate transparent
finish/view rather than a new shader.

Carpenter's workshop: original actual head/tabletop hit at three sampled poses
and apron/thigh penetration at eight checks. After two visual repairs overall
(pickup reach/path, then pull-out-first/support-envelope), final 31 poses,
196 selected pairs all clear by bounds; 18 apron/thigh checks, six clear by
bounds, twelve indeterminate, no detected hits. Independent dense signed
samples normal seated apron +17.2 mm vs original -65.7 mm. Synthetic faults:
finger/box, knee/rail, lid/lamp at two angles, apron/thigh. At 60 degrees
lid/lamp independent sampled -11.2 mm, sparse missed and adaptive refined caught.

| Same 16 actual-mesh controlled cases | Sparse | Adaptive | Dense |
|---|---:|---:|---:|
| Independent sample-confirmed faults detected (5) | 4 | 5 | 5 |
| Sum of per-case median CPU (3 runs), ms | 4.92 | 3.79 | 26.23 |
| Field probe evaluations | 4,949 | 5,010 | 54,571 |

Adaptive saved 85.5% query CPU and 90.8% probe evaluations vs dense in this
small matched fixture; difference from sparse is noisy, not a speed claim.
No sampled false positives. Dense sample generation extra 1.62 s CPU.
Summed local source point arrays over 16 cases: 0.87 vs 18.0 MB (repeated
geometry, not peak RSS). Both use the same target fields; five static grid
arrays total 7.72 MB and ~3.10 s wall construction. A posed leg field ~3.76 MB
and 0.68 s wall; 18 rebuilt fields ~11.06 s. Final 12 s stylized video,
800x450 / 20 fps, 240 frames, two rendering workers, 58.027 s wall;
pickup partly hidden, ~15 mm pull wrist residual, stiff procedural action.
Do not equate contact sampling or keyframed targets with forces, perfect
grasp, physically exact cloth or a comprehensive collision test.
Private experiment artifacts and raw before/after witnesses retained
separately in the saved spatial and workshop labs.

## Release checks
Production replay matched all 196 actual workshop movement statuses and all
16 controlled sparse/adaptive outcomes. Generalized support-panel grid
coordinates matched the original math to 1.12e-16 m maximum difference.
The new smoke matched the seeded 56-case SAT fixture (17/32 sparse, 32/32
adaptive, zero false hits); missing-field, band and budget outcomes, rigid
transforms and support-envelope chunk parity passed. Atlas: 44 modules, 196
selected signatures, 27 routes, 19 smoke fixtures and 91 source/guide hashes.
Maintain the catalog generator and individual card. Future work only if justified by creative needs: thin/open targets,
continuous motion, exact contact, and automatic repair are not promoted.
