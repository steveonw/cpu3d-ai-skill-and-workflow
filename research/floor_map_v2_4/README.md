# CPU3D independent floor-map research
Designed with steveonw; original optional floor mapper contributed by Claude in the supplied **People Actions + Floor Map** handoff dated 31 December 2026. Extracted only floor_map.py, unmodified, as floor_map_claude.py; the separate people_actions controller is intentionally excluded. This folder preserves the isolated v2.3 experiment. The repaired mapper alone was approved and promoted as optional production v2.4; see ../../docs/CPU3D_HYBRID_V2_4.md and ../../references/floor-maps.md. The research copies remain independent.

## Methods
A: existing object-level axis-aligned bounding boxes, 2D FootprintRouter.
P: stronger baseline: individual component AABBs (rather than whole-piece furniture boxes).
B: Claude's original triangle-sampled occupancy map translated into rectangular obstacles, existing FootprintRouter.
C: corrected map: also fill height-band cross-sections of closed components by odd/even scanline crossings. Genuine enclosed courtyards remain empty. Same original collision query.
D: C plus a distance-transform broad phase. Exact original rectangle/circle clearance query is used whenever the quick bounds cannot decide. It does not replace A* or silently shrink actor radius.

D also exposes measured-radius route(), exact destination by default and bounded explicitly reported approximate destination only when snap_goal=True. Invalid starting poses are refused rather than silently relocating characters. Save/load stores only compressed occupied cells, dimensions/height band, version and a SHA-256 signature of the scene geometry/configuration. Caller must compute the expected current signature; moved furniture invalidates the cache. Distance transforms and spatial index are rebuilt at load.

## How to reproduce
Python 3, numpy, scipy, Pillow, ffmpeg, and CPU3D v2.3 installed. Set CPU3D_SKILL to the absolute path of this repository root (or installed skill root). Run from this directory:
- python test_map.py — three matched eight-worker route trials, plus map construction times.
- python validation.py — 36,000 random/grid-boundary query parity checks, route API/refusal/snap checks, saved map reload/invalidation, and eight deliberate stress probes.
- python resolution_probe.py — known doorway widths, two grid alignments and two cell sizes.
- python visualize.py — actual recorded route map and 12-second comparison video.

Fixtures are authored technical tests, not artistic assets. Six rooms, 39 exact-endpoint queries of which 34 physically valid and 5 invalid. Independent validation on XY projection of known oriented solids and room bounds, sampled every <=12 mm. This is not continuous articulated-body collision certification. Eight precision probes intentionally select places with true clearance >=34 cm but coarse AABB rejects; separate from the normal requests. All methods use 29 cm disc radius, same underlying router, step 0.14 m, sample 0.035 m, 16,000 maximum nodes. Different occupancy representations may generate different paths. All route results and failure cases retained. Median of three summed worker process CPU timings; construction timed separately. The C/D comparison isolates acceleration since C/D path arrays match. No raster or encoding time counted as route timing.

Constraints: static single flat level, no stairs, moving crowds or time-dependent obstacles. Height band defaults to 0.10–1.75 m; obstacles outside it are deliberately ignored, so choose bounds appropriate to feet/body/props. Surface raster samples approximate the triangles at the given grid spacing and can conservatively close very marginal gaps. Closed watertight components are classified after positional welding; open meshes retain surface-only treatment and need suitable proxies if their interior is intended to be solid. Nested and overlapping nonmanifold geometry need explicit inspection; this is not universal mesh collision. The rectangular-grid map requires room bounds aligned to its cell size. A marked feasible path uses a disc envelope, not feet, hands, swing or full 3D collision. Rebuild when relevant geometry changes. New code belongs to an optional measured experiment, not an acceptance gate.

Production packaging equivalence: set CPU3D_SKILL to the repository root and run python integration_check.py. Installed production uses one self-contained floor_map.py (instead of the research candidate plus original class), rejects mutations of the fast grid, validates inputs, and reproduced all 47 candidate route outcomes and actual path arrays with eight workers. The separate original people-actions script was not included.
