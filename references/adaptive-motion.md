# Adaptive motion and selective calculation (v2.2)

Optional for motion; reuse the original CPU3D motion and scene-assembly helpers. No effect on a static model or scene. Use inexpensive rejection tests before expensive geometry; author the minimum necessary movement and preserve actual contact.

## Plan from purpose, constraints and contact

1. Specify what the actor wants to do and with what: hand, foot, tool, support, prop, destination and required contact. Preserve named actor/rig/object IDs, rest geometry and parent frames. Research unfamiliar biomechanics or customary behavior when a decision matters. A person taking a mug usually need not move the other arm; the other arm still follows the body and participates when balance, support or another contact requires it.
2. Use the existing FootprintRouter for static ground navigation. Account for actor width, carried tools and clearance. Use a local contact/docking recipe for sitting, stepping or grasping; do not assume the footprint route solves limb paths. Reject blocked routes or change the action explicitly; do not tunnel through furniture.
3. Before sampling a limb, use length, joint-specific flexion limits, admissible bend directions/poles and a cheap radial reach test. Exclude impossible poses; use the existing analytic IK and controlled rings. A reach shell is necessary, not sufficient: it does not encode complete shoulder anatomy or collision freedom. A preferred comfortable bend is a soft cost, not a universal anatomical wall. Inspect nearby actual geometry and choose an alternate contact/pose if necessary. Never silently relocate a fixed target to hide reach failure.
4. Use sparse contact/action phases (approach, grasp, carry, support, release, rest). Keep planted feet and cane/toe contacts fixed in world; maintain a solved hand-to-prop transform until the prop reaches support. Interpolate in between, retain timing, appropriate anticipation and natural passive body-relative motion. Only recalculate limbs whose *inputs* or constraints changed. A planted hand/foot still needs IK if its shoulder/hip moves. Do not freeze all nonparticipating limbs in world space; use an inexpensive local neutral pose and parent transform for passive motion. Activate another limb if the action physically requires it.
5. Check planned contact transitions, reach residuals, floor and furniture clearance sampled at frame and half-frame intervals, and inspect the actual motion and close-up views. Proxy clearance, vertex samples and exact cache equality are not a continuous swept collision or self-collision proof. The ordinary visual review/repair policy remains. Don't confuse an authored action schedule with autonomous behavior or real balance.

## Portable helper

Add `$SKILL/scripts/stable` to Python path; use metres, Z up, -Y forward. `motion_adaptive.py` exports a per-rig exact last-state cache, reach tests and checked route preparation. No dependency beyond NumPy/existing motion/scene functions.

```python
from motion_adaptive import ComponentCache, dependency_key, check_reach, prepare_route, sample_route
from scene_assembly import FootprintRouter

cache = ComponentCache("actor_A/rest_version_1")
# During live evaluation, for a fixed ring rig and fixed solver settings:
# result = cache.evaluate("right_arm", dependency_key(shoulder, wrist, pole),
#                         lambda: limb.pose(shoulder, wrist, pole))
# Add hand orientation, aperture, parent transform, solver inputs etc. for any
# component that depends on them. Treat the result as immutable.
# cache.reset("actor_A/rest_version_2") after change of rest mesh/rig/settings.

feasible = check_reach([0,0,0], [.4,0,0], .305, .275, flex_max=2.53)
# 'reachable' only means within the radial envelope.
router = FootprintRouter([-2,-2,2,2])
router.add_box("cabinet", [-.3,-.4,.3,.4])
raw, path, distance, yaw, diagnostic = prepare_route(
    router, [0,1.5], [0,-1.2], stage=[0,-1.5], radius=.28)
xy, heading = sample_route(path, distance, yaw, .5)
```

Use an explicit cache per actor/rig and thread or contiguous worker chunk. Store one previous state per named component, not full-frame geometry or unbounded history. Input keys are exact finite float64 tuples with shape/argument boundaries; no epsilon/quantization. Include all dependencies, including previous bend or other state when applicable; only cache a stateful solver if its outgoing state is also restored on a hit. Invalidate on rest, topology, action/solver configuration or other omitted dependency changes. If reuse costs more than recomputing, use direct evaluation.

Route helper wraps bounded A* and sampled line checks, blends corners and returns cumulative arc length and tangent headings. Optional final stage is an authored approach point and must also clear obstacles; optional start/end heading is not a turn-in-place action. Default clearance equals planning radius. Only reduce it with justified actual extent and separate checking. No route/invalid smoothing is a reported ValueError, not permission to force a route. The caller still sets gait/contact timings and validates full meshes.

## Decide using equivalent workloads
- Run `python scripts/stable/smoke_adaptive_motion.py` as an optional development regression (actual ring mesh equality, invalidation, reach and route).
- For a cache experiment compare exactly the same target/pose schedule, meshes, lighting, cameras, frame cadence, resolution and worker count; count actual avoided calls, compare geometry and pixels, report CPU and elapsed time separately. Include cache key cost. State setup/encoding exclusions and timing variability. Inspect the result; never render fewer frames/parts in the optimized comparison.
- In the approved three-layout research fixture: 3,552 to 2,361 limb evaluations per 888-frame scene (33.5% fewer), exact arrays across 2,664 frames, 24 RGB frames equal. The reusable experimental cache saved 20.0%, 23.8%, 54.7% pose CPU in noisy runs; not a general guarantee. Render-inclusive savings were inconsistent (~0% initial, 10.7% paired aggregate); the earlier simple tuple cache was generally preferable to the experimental byte-key approach. The stable helper retains the simple tuple strategy. No renderer change or automatic physical simulation.

- Production release check: integrated stable tuple helper repeated all three routes and exact arrays/RGB checks. On the staggered pose fixture, two measured same-worker paired trials (888 frames each, eight workers, discarded warmup) totaled 20.181 → 14.128 worker CPU-s, 30.0% observed savings; same counts and no rendering in that repeat.


For complex flat static environments, optionally provide the geometry-derived [FloorMap](floor-maps.md) to the existing route preparation. Its cached occupancy and exact broad-phase fallback reduce expensive static clearance queries; use a measured radius and rebuild when geometry changes. Do not treat map clearance as full-body or contact clearance.
