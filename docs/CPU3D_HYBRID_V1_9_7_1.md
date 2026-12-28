# CPU3D Hybrid v1.9.7.1 — skin-join maintenance patch

2026-12-27. Creator-approved maintenance release on top of v1.9.7. Apply the externally supplied three-line distance-band fix and its regression after independent reproduction. Credit the supplied skin-join fix contribution; review and tests performed independently in the project CPU environment.

## What changed

During ordered smooth union, each part's signed distance was truncated according to its own blend width plus three grid steps. A later wider blend could need values outside an earlier narrow band, causing a sharp ridge or a small volume discrepancy. In `scripts/stable/skin_join.py`, extend each sampled band to `K[i:].max() + 3*step`. The widest blend still to come determines the required distance range. Retain the original ordered smooth-union expression, validation and source backups.

`scripts/stable/smoke_skin_join.py` adds a narrow-then-wide two-sphere test against the same wide-blend control. The skill title, exporter metadata, handoff and checksum manifest reflect the maintenance version. No change to the modeling workflow, four construction methods, camera/repair limits, dependencies or either renderer.

## Independent checks

Same overlapping spheres, radii 100/70 mm, positions separated by 130 mm, 4 mm grid step; no decimation requested. Narrow-first blend widths 4/50 mm; equal-width control 50/50 mm. All meshes were finite, valid and edge-closed. The diagnostic is the 99.9th percentile adjacent-face normal angle, not a measurement of anatomical fidelity.

| Test | Before | After |
| --- | ---: | ---: |
| Narrow-to-wide angle diagnostic | 44.456° | 7.573° |
| Equal-wide control angle | 7.597° | 7.597° |
| Narrow-to-wide volume (m³) | 0.00557540 | 0.00561678 |
| Equal-wide control volume (m³) | 0.00562119 | 0.00562119 |
| Narrow-to-wide triangles | 30,908 | 30,236 |

The new regression failed on the prior implementation and passed on the patched copy. The equal-width and an independently tested three-ball descending-blend (50/12/4 mm) control produced exactly identical position and face arrays before and after. A three-ball ascending-blend test (4/12/50 mm) produced valid closed meshes both ways; its angle diagnostic changed only from 20.370° to 20.103°. The ~83% angle reduction above applies only to the specific two-sphere regression, not all anatomy or assets.

Re-ran the full skin-join smoke (including paw toe separation, source backup equality, validation/refusal checks), the four-method smoke and skill validation on the installed v1.9.7.1 files: all passed. Four-method rasterizer hash unchanged.

Reproduce:
```bash
python scripts/stable/smoke_skin_join.py --out /tmp/cpu3d-skin-1971
python scripts/stable/smoke_four_methods.py --out /tmp/cpu3d-four-1971
```
Use fresh output directories.

## Limits

Larger distance bands can require extra temporary memory/work. Descending blend order is still the efficient default where appropriate; unequal blend strengths are still order-dependent. The patch removes one truncation defect, not all semantic seams, joint/hand/foot anatomy problems, self-intersections, or printability limitations. No character-specific recipe, new solver, or extra acceptance gate is promoted. Combined Renderer 1.0 and original Studio preview remain unchanged. See [v1.9.7 production workflow release](CPU3D_HYBRID_V1_9_7.md) and [skin join guidance](../references/skin-join.md).
