# CPU3D Hybrid v2.8 — graph reuse lock

January 2, 2027. Approved by steveonw. Scope: the graph only. Preserve v2.7 unified visual/construction planning, regional dependency contracts, the original four constructors, old player and CPU raster. No new required workflow or renderer. The tool atlas review is next; nested assemblies, permanent universal asset library and instance-aware rendering are shelved.

## What is locked

- Optional `scripts/stable/construction_reuse.py`: immutable author-local mesh templates, exact construction-plan signature reuse across matching recipes, independent instance names/transforms/material color, project-local cache and namespace-specific placed buffers. Existing `ComponentCache` handles matching outputs. No cross-project persistent cache.
- Optional compact static RGB GLB export uses ordinary glTF mesh/accessor references, preserving named independent nodes. No proprietary extension, UVs, skins, animation, transparency or general materials. Existing exporters remain the default outside this scope. CPU renderer still expands local geometry on load.
- Existing `construction_plan.py` signature and dependency semantics unchanged. Same role names and exact scoped inputs permit reuse across separate model plans; unknown fit inputs must remain conservative. Local edits create a new template without modifying the old one. Inspect real geometry, not just named anchors.

## Evidence

| Experiment | Result | Scope |
|---|---|---|
| Marketplace, 1/10/50/100 NPCs | 100 NPCs: 5,399 instances, 18 local templates; 7.954 → 0.287 s (96.4% less), GLB 30.26 → 1.33 MB; 231.7 → 183.6 MiB peak whole test RSS | Earlier isolated prototype, matched 8 workers, 3 repetitions; CPU build+export only; no consistent raster speed gain |
| Cross-model robot / wagon / windmill | final 236 components; length, diameter, robot-only warm repair: 1, 4, 1 unique constructors. CPU 95.3/109.9/97.6 ms vs cold shared 216.4/200.6/229.6 ms (55.9/45.2/57.5% lower) | Earlier prototype, 8 workers, 5 repetitions, plan + build + placement + export of all three; byte-identical matched exports; not AI authoring |
| Candidate marketplace replay | 5,399 nodes / 18 templates; 30,181,600 → 1,325,324 bytes; exact expanded P/N/C/F and 3 RGB images; single shape override changed one instance | Promoted helper, existing unmodified CPU renderer, no new timing claim |
| Candidate portfolio replay | baseline 92 templates / 236 placements; length 1/26, diameter 4/12, robot-only 1/11; actual export arrays match earlier exports within 5e-5 float32 tolerance, face indices and names exact | Promoted helper, conventional exporter; normalization may change last-bit normals |
| Fresh railway platform | 276 components, 27 initial templates; single lamp length/color variant 1 new template, other 275 instance geometries retained; 1,006,576 → 160,108 bytes for final matched edit, four exact RGB views and arrays | Promoted helper; stylized loose reference, not measured engineering |
| Fresh platform timing | 726.1 → 493.0 → 134.0 ms (81.6% lower vs independent; 72.8% lower vs cold shared) | New helper, 8 workers, 3 repetitions, independent vs cold shared vs warm edit, same final geometry and full export; CPU incl plan, excluding warm-state creation, raster and AI authoring. Individual timings vary under contention. |
| Regression battery | 18/18 smoke scripts pass; new reuse smoke repeated after caching bounds per template | All existing stable smoke scripts + new reuse test; eight concurrent workers. |

The fresh model was visually checked front, oblique, reverse and profile, with one focused lantern-cage repair; repeat exact comparison after repair. The project director did not request perfection or animation. All constructors are still authored by an AI; the graph does not infer missing dependencies or engineering fit. Keep visual inspection and independent full-rebuild checks. No claim of general CPU acceleration, full material support, automatic physical repair, or arbitrary hierarchical asset system.

## Next

Review and test the atlas separately, then document shelved research. Prefer normal modeling tasks and actual quality feedback over additional tools. See [planning guide](../references/construction-planning.md) and [handoff](AI_HANDOFF.md).
