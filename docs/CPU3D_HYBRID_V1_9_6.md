# CPU3D Hybrid v1.9.6 — Skin join

2026-12-27. One small addition on top of v1.9.5, which removed the last machine requirements.

## Why

In a real job, a see-through human body for a circulatory system model, GPT Sol had to call Blender to join 31 body parts into one skin. The skill had no tool for it. steveonw's rule is that the skill finishes the job by itself.

| File | Change |
|---|---|
| `scripts/stable/skin_join.py` | New. Joins overlapping closed parts into one closed skin. |
| `scripts/stable/smoke_skin_join.py` | New. Its test. |
| `references/skin-join.md` | New. The guide. |
| `scripts/stable/portable.py` | Lists joining next to carving. |
| `SKILL.md` and guides | One route line, version. |

## Same 31 parts, both ways (Claude’s reported comparison)

| | Blender 4.3.2 | skin_join.py |
|---|---:|---:|
| Separate skins | 1 | 1 |
| Triangles | 188,052 | 190,000 |
| Volume | 0.0909 m³ | 0.0910 m³ |
| Closed | yes | yes, 0 bad edges of 285,000 |

Points of the new skin lie a median of 1.6 mm from the nearest Blender skin point, 95% within 3.9 mm. Part of that is point spacing and a clearance fix made after the Blender join. Fingers and toes stay separate. It took 26 seconds on 2 CPU cores.

## Release corrections and independent tests

- Optional finishing helper, **not** a fifth construction method or an extra acceptance gate. Preserve the four methods and original C++ rasterizers.
- Welded input edges must each have exactly two incident faces; duplicate/zero-area triangles, invalid indices and invalid grid sizes are refused. Validate edge closure and finite nondegenerate triangles at float32 export precision; fall back to intact undecimated surface if decimation fails.
- Explicit source_path saves exact per-component geometry, normals, color and category labels in a new NPZ. Never overwrite an existing source. Stage the joined part before replacing the selected group. Use pure join() to try alternatives without editing the scene.
- Blend strengths are applied in insertion order. Build main masses first, then roots and small details; reordering unequal weights is not guaranteed invariant. A two-sphere test before correction changed volume by ~0.93%; this is documented rather than adding complicated field heuristics.
- Independent nonhuman fixture: 26 overlapping parts, 21,112 input triangles, one edge-closed 40,000-triangle export, 2.39 s on the available Linux CPU environment. Separate eye geometry unchanged; source arrays preserved. Eight angles plus clay inspected; small source tessellation and mild seam ripples remain. This is a synthetic smoke fixture, not a benchmark of anatomical quality.
- Paw, source backup equality, duplicate-face rejection, existing backup refusal, disjoint bodies, negative/NaN grid step, four methods, hard surface, finish, photo check, lettering and ordinary smoke passed. Both UV backends and no-compiler photo check passed.
- Independent comparison of the two **private** anatomy GLBs confirmed all 65 original vascular groups were byte-identical at the accessor-array level. New output 609,280 triangles, 73 named groups, no zero-area triangles found. Vertex containment found small organ protrusions (~19 mm liver, ~11 mm kidney, ~3 mm lung). This is not clinical validation. No private model or image is included here.

## Renderer checkpoint (deferred)

Combined Renderer 1.0 remains unchanged, including the fast path, prior shadow choice and experimental lighting research. The current transparency implementation does not composite all nested surfaces; transparent skin can hide internal organs. Keep multi-layer alpha composition as a separate renderer experiment, with opaque regression tests and bounded per-pixel memory. Do not install a new renderer or require Blender for ordinary models. Exported GLB material properties are not the same as preview rendering capability.

## Limits

- Needs VTK.
- Uses a grid, so details smaller than the step are rounded away.
- One color per joined skin, no UV map, and enclosed cavities are filled. Source backup retains the original parts (not the joined skin’s UVs). Edges being closed does not certify absence of all self-intersections or printability.
- Human comparison is Claude’s reported test, not independently replayed (31 original source parts not included in this review). The independent release tests cover small synthetic shapes, the creature fixture and the existing production tool tests.
