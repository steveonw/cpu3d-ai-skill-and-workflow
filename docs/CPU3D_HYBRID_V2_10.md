# CPU3D Hybrid v2.10 — optional workshop pocket notes
2027-01-02 · approved documentation-only release.

## Scope

The director chose transferable building techniques, not a stock asset shelf.
The approved [workshop pocket notes](../references/workshop-notes.md) contain
550 words of optional problem-first guidance (65.5% fewer words than the
1,595-word draft). Each tip identifies a situation, useful existing method,
and an inspection or limitation. The neutral invitation in SKILL.md is
the only new workflow guidance: read selectively, borrow the method not the
design, skip when unnecessary.

Keep the layers distinct:
- Unified modeling plan: visual intent, named components, placements,
  dependencies and repair.
- Tool Atlas: capability discovery and verified interfaces.
- Pocket notes: transferable construction and inspection craftsmanship.
  
No new runtime code, constructor, renderer, model player, mocap data, dependency,
mandatory reading, geometry quota or asset library. Exact graph reuse and
all previous motion/scene/film capabilities remain unchanged.

## Experimental evidence

The technique workshops produced candidate tips across the four established
constructors, selective joining, complete-carrier cover fitting, local bends,
orientation, reuse/invalidation, camera selection, detail and hair. An elephant
watering-can transfer checked that the same principles apply to a different
object. The complete carrier comparison had 0/3,400 sampled intrusions vs 1,287
for body-only coverage; a direct annular rim profile took 1.76 ms vs 31.52 ms
for the local SDF alternative in that matched experiment, not a universal
performance result.

Two independent A/B studies followed, with the same default model and brief
in each pair, identical skill copies and reference art, separate sequential
runs, and only condition B given the relevant notes.

| Experiment | A — existing skill | B — skill plus notes |
|---|---:|---:|
| Sewing machine (longer notes), total elapsed | 302 s | 264 s |
| Sewing machine, visual repairs | 2 | 1 |
| Sewing machine, build/export CPU (measured inside Python) | 4.928 s | 5.509 s |
| Sewing machine, triangles | 233,896 | 104,756 |
| Horse (short pocket notes), total elapsed | 341 s | 338 s |
| Horse, visual repairs | 2 | 2 |
| Horse, build/export wall across three builds | 72.781 s | 52.933 s |
| Horse, build/export process CPU (shell user+sys) | 82.962 s | 62.148 s |
| Horse, final orbit tool CPU | 10.814 s | 12.993 s |
| Horse, six matched warmed camera draws, median CPU | 0.25236 s | 0.19247 s |
| Horse, triangles | 213,664 | 270,680 |
| Horse, GLB bytes | 6,429,252 | 8,136,112 |
| Horse, exact invalid indices/zero-area triangles/zero normals | 0/0/0 | 0/0/0 |
| Horse, hoof groups grounded and sampled overlapping skin | 4/4 | 4/4 |

Both horse models were usable and visually inspected from front, sides, rear,
obliques, upper, underside, clay, and decoded orbit samples. A had a fuller
chest and stronger hock definition; B had more varied mane locks and actual
shallow modeled nostrils. Both had stylized musculature, eyes and hooves.
B used 25.1% less modeling CPU but 26.7% more triangles; end-to-end elapsed was
nearly equal. The models are not equivalent geometries; differences in
authored shapes, source volume counts, join settings, sampling and renderer
work prevent attribution of timing differences solely to the notes.
Horse CPU measurements are process CPU, not AI time; nominal eight-worker
OMP and single-thread BLAS/MKL/VTK settings do not cap internal cKDTree workers
strictly. The sewing-machine baseline was visually closer to its master,
and B had higher construction CPU, despite shorter total elapsed.

B reported the short notes supported existing familiar tools, including T01,
T04, T09, T10 and T02, without constraining creativity or supplying a fixed
horse recipe. A independently arrived at the same broad loft/skin-join
approach. One agent per condition and nonidentical exports are not controlled
statistical or causal proof of a speed, CPU or visual-quality improvement.

Long-form workshop discoveries, source, models, reference images, actual
inspection/repair logs and videos are preserved in the director's saved
experimental labs. Only the general notes and aggregate evidence are public.

## Release verification

The installed skill's frontmatter validation passed. Atlas source/guide drift
check: 43 modules, 188 selected signatures, 88 source/guide hashes, 26 routes.
Current four-method, skin-join, construction-plan and construction-reuse
smoke tests passed. The earlier v2.9 validation and 18 v2.8 smoke checks are
historical. Runtime files are unchanged; no expanded test or performance
claims beyond the recorded scopes.

## Continuation

Model first, film second. Use real creative jobs to reveal worthwhile
improvements before adding more tools. Maintain the planning graph, optional
Atlas and optional notes as small complementary layers. Keep the universal
asset shelf, nested assembly compiler, renderer-level instancing, animated
marketplace and deferred motion tips parked. Read the [current handoff](AI_HANDOFF.md).
The separate text-to-3D research repository remains read-only.
