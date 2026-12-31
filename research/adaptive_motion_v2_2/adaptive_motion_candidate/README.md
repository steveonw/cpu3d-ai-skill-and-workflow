# CPU3D adaptive motion candidate — isolated research
2026-12-31. No production integration or GitHub push.

## Scope
Reusable exact component dependency cache and route preparation built on CPU3D v2.1's stable FootprintRouter and controlled-ring limbs, not a new renderer or autonomous locomotion engine. Original combined-motion character, fixed chair/table, hand/cane/shoe geometry and seat-contact recipe reused as the technical master. Before the run, three layouts and two deliberately impossible cases were declared in experiment.py. New obstacle configurations and small mug start/destination changes are supplied as data; chair docking, support and interaction timings remain authored. Pathfinding is for the approach, not every action. The exit is still fixed. The reach test rejects an unreachable mug in this recipe; it does not establish global impossibility (a character could move, stand or otherwise replan). No change to the production modeling foundation.

## Candidate
- `ComponentCache`: exact dependency key, one cached output per named component, explicit per-actor/rig cache ownership. Treat returned arrays as immutable; callers must include complete dependencies, such as a moving parent transform of an anchored limb, and reset after rest mesh/rig/solver revision. Float64 input domain; no tolerance/quantization. Duplicates may recompute if byte representation differs. Cache is not a generic dependency graph or thread-safe mutable object.
- `prepare_route`: existing footprint planning, checked smoothed route and last approach, arc length / facing samples. Static obstacle model with sampled clearance, not a dynamic replanner.
- Adapter reuses existing passive local-space right arm, world-space feet/cane, reach-bounded pelvis and authored grip/release. No motion is simply omitted from the scene.
- `test_cache.py`: checks exact reuse, parent, target, pole changes, input mutation, shape changes, explicit revision reset and per-actor isolation.

## Reproduce
Keep archive directory layout. Installed CPU3D v2.1, Python/NumPy/SciPy/Pillow, C++ native raster, FFmpeg. Set CPU3D_SKILL if necessary. Use eight logical CPU workers when available; omit taskset if not supported.
```sh
cd adaptive_motion_candidate
PYTHONDONTWRITEBYTECODE=1 python test_cache.py
PYTHONDONTWRITEBYTECODE=1 taskset -c 0-7 python experiment.py qc open left_detour staggered blocked far_mug
PYTHONDONTWRITEBYTECODE=1 taskset -c 0-7 python experiment.py bench open left_detour staggered
PYTHONDONTWRITEBYTECODE=1 taskset -c 0-7 python experiment.py render staggered
```
Benchmarks use eight persistent workers, discard first round, medians of three interleaved rounds. 888 pose frames per valid layout, fixed 37s timeline, 24fps. Baseline mode 0 recalculates every component; mode 1 previous scene-specific tuple-key cache; mode 2 new reusable bytes-key cache. Same authored scene and code except these caches. Setup/planning, explicit QA, serialization and movie encoding excluded. Additional pose + native raster sample (128 frames) in staggered layout, same camera for each variant. Cache checked against uncached mesh arrays and RGB images; quantitative results in results.json. CPU process time is summed, wall time separate. Timing variability may be large; compare equivalent conditions and do not extrapolate to arbitrary scenes.

## Quality limits
Each viable case checked in 1,775 half-frame samples for vertex penetration into furniture boxes (intended pelvis-seat support excluded), floor penetration, reach clamp and planted contact drift. Not proof of continuous collision-free movement or self-collision freedom. No simulation of dynamic balance, force/weight transfer, physical grasp, or general pathfinding in joint space. Character is the existing stylized mannequin; aesthetic motion and corner turning remain mechanical. Validation is separate from a cheap preflight. Successful samples do not imply arbitrary layouts will work.

## Visual review
Native renderer, original geometry, 16 sampled rendered frames in each valid layout inspected at multiple camera angles/cuts. Most complex route also supplied as a review movie. Static positioning is not an animated GLB. 

Decoded review movie (37s, 1280x800, 24fps, 888 frames): inspected 40 route frames at 4fps and 54 subsequent contact/action frames at 2fps. No visual repair undertaken; turning and sideways walking remain stylized/mechanical, and support forces are not modeled. Numerical equivalence covers all 2,664 pose frames and 24 selected native RGB frames. The one scene-specific cache was retained as a performance comparison; do not equate code consolidation with a demonstrated speed improvement over that cache.

## Results and recommendation
All 3 valid layouts: 1,775 checks each, zero sampled furniture or floor vertex penetration, zero clamped active limbs, planted foot drift below 1.5 nm. Both adverse preflights rejected. Actual 2,664 animation frames compared, 234,432 mesh arrays and 24 RGB frames matched exactly. Per-layout CPU medians (uncached / old cache / reusable bytes cache, seconds): open 12.431 / 9.186 / 9.946; left detour 11.763 / 6.567 / 8.960; staggered 14.542 / 7.237 / 6.584. Strong host timing variability; 1,191 fewer limb solves per layout (3,552 to 2,361), identical geometry, is the more robust result. Do not claim 55% general savings.

Paired render rerun: `PYTHONDONTWRITEBYTECODE=1 taskset -c 0-7 python paired_raster.py`. Aggregate worker CPU for 384 frames per mode: 36.118s uncached, 32.845s prior cache, 32.236s new cache; 10.7% new vs uncached. Original raster test medians 10.816s / 10.780s / 10.920s, no meaningful CPU improvement. Both timings exclude encoding/writing and are not complete video-production time. Reusable bytes-key cache did not demonstrate consistent speed advantage over simpler prior cache; keep component dependency interface and route helper research, prefer proven key implementation or benchmark both when consolidating. No production promotion without project review. All 93 files in previous production inventory verified unchanged.
