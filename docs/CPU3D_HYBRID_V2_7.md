# CPU3D Hybrid v2.7 — unified modeling planning layer

Approved January 1, 2027. Model first, film second.

[Skill](../SKILL.md) · [Workflow](../WORKFLOW.md) · [Planning guide](../references/construction-planning.md) · [Handoff](AI_HANDOFF.md)

## Release scope

Combine the visual storyboard, named construction graph and regional fit dependencies into one living, optional modeling plan. Lock the master, request additional consistent views only for meaningful uncertainties, build rough shapes before details, inspect actual exported geometry and repair affected components. Existing four constructors, renderer, original player, motion library and visibility tools remain unchanged.

The optional scripts/stable/construction_plan.py helper validates separate placement and shape dependencies and exact finite JSON-like inputs, provides authored root-region fit keys with conservative whole-component fallback, and supports revision invalidation and change inspection. It works with the existing ComponentCache. It does not create geometry, discover physical interfaces automatically or validate surface clearance.

## Measured experimental evidence

Eight workers; median process CPU for a warm repair build and complete GLB export. This is not total modeling, animation or rendering time.

| Edit | Whole graph components rebuilt | Regional rebuilt | Whole to regional CPU |
|---|---:|---:|---:|
| Mechanic second repair | 18 | 8 | 855 to 315 ms (63.2% lower) |
| Tank combined repair | 29 | 8 | 602 to 156 ms (74.0% lower) |
| Tank hub | 4 | 1 | 310 to 207 ms |
| Tank hull nose | 14 | 4 | 132 to 66 ms |
| Tank turret rear | 7 | 2 | 45 to 29 ms |

These are scoped laboratory timings, not universal speed promises. A wrist-only mechanic edit did not yield a measured speed improvement. The wider-track edit regenerated the same four components in both graphs. The lamp experiment demonstrated targeted geometry and placement-only repairs; ordinary selective script control was similarly fast. In the mechanic experiment an actual sleeve gap revealed a missing fit dependency despite a passing numerical radial check. Repair and visual reinspection were necessary.

## Release verification

Replayed eleven previous mechanic and tank edit cases on the promoted helper: all 33 full/whole/regional exports matched the corresponding previous exact hashes. An independent fitted-cover fixture confirmed shape changes invalidate necessary parts, unrelated changes reuse fitted parts, and a hinge placement edit requires no local mesh regeneration. Ten selected smoke checks passed. The older SHA256SUMS manifest is historical, not refreshed for v2.7; compare the release Git file identities and run:

    python scripts/stable/smoke_construction_plan.py

Do not interpret identical exports as physical certification. Keep the four constructors and earlier production capabilities. Continue real model-quality work before further tool expansion.
