# CPU3D Hybrid v2.1 — optional spatial scene assembly

Approved by project creator steveonw on 2026-12-29; canonical repository synchronized on 2026-12-30. The installed v2.1 skill is the source of truth for this additive release.

## What is promoted

- `scripts/stable/scene_assembly.py`: named immutable broad-phase AABBs with a spatial hash and exhaustive comparison, bounded deterministic XY placement for movable modules, a footprint A* router with box/circle obstacles and sampled line clearance, and named attachment/support translations.
- `scripts/stable/smoke_scene_assembly.py`: repeatable, independent placement, query, routing and contact checks.
- [Scene assembly guide](../references/scene-assembly.md): planning, intended-contact pairs, actual geometry checks, world-space stance, grip/support continuity, camera review and bounded repair.
- The skill metadata, motion, production-pattern and project-history guides route multi-object/environmental work to these optional helpers.

The four established construction methods (parts-first, cross-section loft, FastCut, local SDF carving), original Studio CPU rasterizer, v2.0 analytic IK/controlled-ring motion, reference and finishing workflows, named editable modules and two-round visual repair policy are retained. No new renderer, dependencies, asset library or mandatory animation setup for static models.

## Historical v2.1 experiment evidence (reported, not rerun for this sync)

| Test | Scoped result |
| --- | --- |
| Large forest: 3,140 objects, approximately 1.47 million triangles | Equivalent placement: 2.515 s exhaustive to 0.285 s spatial indexing. |
| Animated tavern, 288 frames | Body-proxy clearance failure frames 53 to 0; sampled ring/slab intersections 2,003 to 42; selected fingertip penetration samples 16,928 to 0. |
| Same tavern rendering, eight workers | 15.50 s to 14.82 s; roughly unchanged in this authored scene. |

These figures are the existing scene-assembly development results described in the skill and its release handoff. They are not new benchmarks, a general render-speed claim, or a proof of collision freedom. Private scene assets are not included in this synchronization.

## Publication verification (2026-12-30)

The installed 93-file stable package was compared to the v2.0 Git tree: 85 byte-identical Git blobs, five changed documents/metadata files and three additive scene-assembly files. The following current stable checks passed before publication:

- `python scripts/stable/smoke_scene_assembly.py`: deterministic hash/exhaustive conflicts and placement; identical route and blocked-endpoint behavior; contact-anchor and support transforms. In this fixture the exhaustive router performed 12,954 neighbor tests versus 2,474 hashed, with 661 nodes in each route search.
- `python scripts/stable/smoke_motion.py`: lamp/octopus geometry; straight/extended/unreachable IK; normalized weights, invalid cycle/time rejection; controlled rings, exact normals, rolling, modal traces and GLB checks.
- `python scripts/stable/smoke.py --out /tmp/cpu3d-hybrid-smoke`: original Studio C++ renderer, 27,776 vertices, 55,528 triangles, four named modules, 16 preview frames; source unchanged. Preview hero inspected.
- The installed stable file checksums were unchanged by these tests.

Run those commands from the canonical repository after installing the existing requirements. Optional tests are development/regression tools, not new gates for every asset.

## Scope and limits

`BoxIndex` is a broad-phase spatial proxy, not a mesh collision certificate. `FootprintRouter` plans bounded sampled 2D routes around static proxies, not dynamic multi-agent physics or locomotion. Inspect actual contact geometry and encoded actions, preserve fixed structures and report failed paths/targets honestly. Native glTF animation export and general physical simulation are not implied; static posed GLBs and procedural motion source remain distinct. Keep the current world-motion director, compact world recording, candidate rehearsal and causal-event experiments separate until specifically approved for a future release.

See [SKILL.md](../SKILL.md), [workflow](../WORKFLOW.md), [scene assembly](../references/scene-assembly.md), [motion](../references/motion.md) and [v2.0 release](CPU3D_HYBRID_V2_0.md).
