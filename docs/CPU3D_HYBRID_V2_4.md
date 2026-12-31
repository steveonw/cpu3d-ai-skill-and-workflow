# CPU3D Hybrid v2.4 — optional reusable geometry floor maps

**Approved December 31, 2026 by steveonw.** Credit Claude for the original FloorMap contributed in the People Actions + Floor Map handoff. Promote only the repaired geometry-navigation tool; do not promote the separate people-actions controller or the mocap experiments.

## Changes
- [floor_map.py](../scripts/stable/floor_map.py): actual world-space triangle-derived static XY occupancy; original surface sampling plus closed-component height-band slice fill. Maintain genuine holes and courtyards. Fast conservative distance-transform bounds with exact original rectangle fallback. Existing FootprintRouter A* unchanged.
- Measured actor radius, explicit exact goal default, optional bounded nearby-goal search with returned actual goal and short_by, immutable accelerated obstacle state, no silent actor movement or shrinkage. Save compact occupancy with scene/configuration signature, reload only with a current verified signature.
- [Guide](../references/floor-maps.md) and optional [smoke regression](../scripts/stable/smoke_floor_map.py); mentions in scene-assembly and adaptive-motion guides. No changes to original router, geometry construction, motion, renderer or default static builds.

## Matched evidence

The isolated fixtures and original Claude source are retained in [research/floor_map_v2_4](../research/floor_map_v2_4/README.md). Five representations, identical 0.29 m radius/FootprintRouter search settings, six scene layouts with 39 endpoint requests (34 geometrically legal, 5 invalid), three rotated trials on eight CPU workers. Independent collision check against known oriented solids and domain at <=12 mm path samples. CPU seconds summed across workers, median per trial; map build, raster and encoding excluded.

| Method | Legal standard routes | Invalid requests rejected | Deliberately difficult tavern targets | Route CPU s |
|---|---:|---:|---:|---:|
| A whole-object AABB | 32/34 | 5/5 | 0/8 | 16.22 |
| P component AABB | 33/34 | 5/5 | 0/8 | 17.13 |
| B original triangle map | 34/34 | 4/5 | 8/8 | 20.59 |
| C repaired solid occupancy, exact rectangle query | 34/34 | 5/5 | 8/8 | 18.50 |
| D repaired occupancy + conservative accelerated lookup | 34/34 | 5/5 | 8/8 | 6.12 |

D: 62.3% lower median route CPU versus A, 66.9% versus C. C/D path arrays identical in all 117 paired requests; 36,000 random/grid-edge clearance queries had zero mismatches. Extra eight precision probes explicitly selected geometrically legal AABB-rejected targets, not random representative requests. Diagonal passage 9.55 m object-box detour vs 7.00 m true corridor. All 23 ordinary tavern requests succeeded for A and D; D median 4.54 CPU s versus A 10.93. Tavern map build D median 130 ms vs A 0.33 ms; saved map 2,378 bytes, load ~18 ms in separate trial (not including digest of live geometry), path exactly reproduced; moved geometry invalidates cache. Visual comparisons showed solid interior repair and hollow courtyard retained.

## Production integration and limits
Packaged public/installed mapper is a standalone module retaining tested math; adds input validation, immutable grid/obstacle methods. Eight-worker production equivalence confirms 47 requests, 42 legal paths, five rejects with identical candidate route arrays. New smoke passes 6,000 parity probes, cache reload/invalidation, immutable state, tall solid, courtyard, blocked endpoint and empty room. Existing core, scene assembly, motion, adaptive motion and puppeteer smokes pass. Prior router/motion source bytes unchanged. This is scoped evidence, not a general CPU or collision guarantee.

Use only static flat single-level spaces; 5 cm occupancy can conservatively close marginal doorways. At 29 cm body radius both tested alignments pass 66 cm gaps at 5 cm grid, 62 cm at 2.5 cm; 60 cm did not pass either tested resolution. Choose height band to contain body/prop/trip hazards. Open meshes are sampled as surfaces; use valid proxies when intended as solids. No full-body physics or dynamic-agent collision. Simple scenes may be better served by existing proxies.

Motion-capture primitive/library research is separate, remains experimental, and no external data or assets are added by this release.
