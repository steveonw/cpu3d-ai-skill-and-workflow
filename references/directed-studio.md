# CPU3D v2.5 — optional directed rehearsal and regional movement

Use the existing modeling foundation, geometry floor maps, analytic IK/controlled rings, adaptive exact dependency cache and digital puppeteer. Static assets need none of this additional motion work. These are tested compositional patterns and small reusable helpers, **not** a general autonomous simulator or another player. Prefer a simple scene-specific director over a costly generalized system.

## Story → script → physical rehearsal → camera

1. Write the story and action script first; split into few meaningful beats. For each character, record intention, what they can perceive, target/entity, relevant joints, start/end state and actual contact or support. World state (who owns the object, where it is, what is blocked, which seats are available) is authoritative. Bind fixed named goals; defer interchangeable chairs or lanes until a decision is needed. Reserve required resources atomically and deterministically; if none is viable, wait or report infeasibility.
2. Compile a cheap rehearsal in world metres before geometry evaluation. Reuse static map/routes and authoritative contact anchors. State/motif edges have preconditions: free hand, reachable target, release, available seat, feet planted. Use a short guarded graph for common sequences; do not search continuous joint combinations or pretend an absent edge works. The scene supplies scene-specific guards and semantics.
3. Ghost rehearsal: inspect predicted time/space trajectories and support changes. Reserve lanes/doors/objects, resolve conflicts by anticipation, timing and alternate valid paths; stagger arrivals/reaction times. Allow genuine waits at stable supports. Avoid a fake mid-stride root freeze, teleports, forced goals or synchronized background acting. Keep valid active paths and solved prefix; invalidate changed dependencies and repair affected suffixes. Retarget one or two future footfalls only if still viable; otherwise brake to planted stance, wait or reroute. Report unrecoverable active hazards; a static map is not a dynamic collision solver.
4. Direct performance: show motivation through focus before reach, small breath, stillness, weight/posture and temporal variation. B (digital puppeteer) normal; C (additional bounded lean and effort) selective. Add emotion only when it conveys the beat. Aim head/eyes at current world targets, cue reactions from actual events, not omniscience. Use scene-owned grips and foot/paw support; keep unused limbs passive, preserving parent transforms and exact dependency invalidation. Treat handedness, body scale and neutral axes explicitly.
5. Independent camera plan: establish geography and object, cover character interactions, show the visible cause and reaction; preserve action timing across cuts. Inspect actual model, contact close-ups, neutral shading and actual encoded playback. Compare equivalent cases at eight CPU workers when available, report process CPU, elapsed wall time and rendering separately. Check sampled unintended collisions, ground, planted targets, reach/clamps, ownership and visual continuity, with stated sampling limits. At most two focused repairs; keep simpler successful result. No automatic story-to-action parser is promised.

## Compact library: old player remains authoritative

Read [source credits and selection](../assets/motion/MOTION_SOURCES.md). The five regional order is legs (25 channels), back (6), head (3), armR and armL (12 each); original v2 body-relative encoding and contact hints. These are style guidance, not solved geometry. Use `scripts/stable/motion_recipes.py` with NumPy/SciPy already used by CPU3D.

```python
import motion_recipes as R
lib = R.load()  # decode trusted bundled data once per scene/worker
print(R.names(lib))
parts = R.guidance(lib, "give", 0.8)  # seconds; mix can hold or loop
# Apply ONLY the useful regions to the existing scene-led rig.
# The scene supplies hand/foot targets and root progress, solves old IK,
# tests joint limits and support before allowing release.
```

Direct recorded samples clamp in clip-local seconds; author loop seams/progress with the existing player (do not wrap translating root blindly). `lib[name]` returns (regional arrays, contact hints, metadata including source frame_time and source segment lengths). Source back/head/leg channels are not absolute world transforms. Existing v2 player retargets limb direction/angle hints to the current body; do not scale the root or overwrite support just because a recording moves. The original player owns procedural pole, cap, exact anchors, and contact masking. No replacement/blended player. The 34th internal clip is not a public recipe. Inspect each new rig/scene independently.

**Knee repair:** for walk.start, walk.stop, walk.turn90, walk.turn180, walk.back, use procedural actor-forward world knee guidance while keeping recorded upper-body and other useful regional hints, authored root and exact contacts. No change to walk.side. See `R.KNEE_FORWARD`. For any visible bad region, use existing procedural motion there; do not discard useful regions or retest indefinitely. The selection excludes failed squat/shelf/door contact, unverified or provisional crouch/run/airborne/floor recipes, and unsupported knee boost, box tip and shoulder push. Archived candidates are research, not additional runtime recipes.

## Shared mathematical motifs and graph

For repeated common motion use tested family features from `motion_primitives.py`: B shared phase curves, C small selective residuals. These are distinct from puppeteer B/C; neither replaces original IK. Each decoded track is 129 phase samples. `load("B")`, `load("C")`, `sample(tracks,name,phase)` (phase 0–1). Ten tracks cover table/low/floor-side reaches, sit down/rise/still and normal/slow/back/side-shuffle gait. Features:
- reach: progress, bend progress, upper arm direction XYZ, head pitch/yaw (7); floor reach source reversed to increasing progress.
- sit down/rise: descent progress, residual lean, head XYZ and two wrist-relative arm XYZ cues (11); rise source aligned to descent, reverse phase for rise. Sit still: three bounded head channels.
- walk: normalized pelvis height, torso angles XYZ, head XYZ, hip angles XYZ, armR and armL upper/fore direction XYZ (22). Scene owns speed, direction, step distance and anchors; phases are not foot-contact guarantees.

Use C for a materially better regional result (not mandatory). Prefer B or procedural for background tasks. These coefficients compress captured feature families, not full recordings. `graph_path(start,goal,flags,graph=GRAPH)` returns shortest allowed action sequence or None; flags must be current, recomputed when state changes; no general planner. The default graph is authored, not learned. Empty result means already at goal.

## Finite steps across species

`contact_steps.Steps(route,a,b,offsets,cycle,phases,swing,lift)`: route.at(distance) supplies (XY,yaw), a/b finite route distances, offsets local Z-up/-Y forward foot/paw centres, cycle nominal distance, phases as fractions, swing fraction, lift metres. `state(distance,leg_index)` returns world position, yaw and planted flag. Use for prechecked flat routes, finish each finite stride at a real anchor. For example two legs phases (0,.5), swing .46; dog four paws walk (0,.25,.5,.75), .23; diagonal trot (0,.5,.5,0), .46, only with correct leg indexing and rig-specific geometry. Use actual foot shape/clearance, leg anatomy and support tests; phase+swings must finish by cycle end. The dog stride of .54 m was visually selected for the flag chase, not a universal constant; horse/dog size, strides and flexion differ. Do not apply contact scheduler to unsupported gallop or airborne moves. For a dragon, prefer separately pivoted arm/wing, wrists/digits, shaped camber and restrained asymmetrical banking; cache unchanged folded/glide geometry exactly. Test real silhouettes and contacts; no takeoff/landing or aerodynamic solver.

## Performance and quality boundaries

The library and shared curves are optional; decode once, avoid dense full-body replay for every crowd member. Exact reuse must never skip a parent dependency. Separate route prepass, pose, raster and encode CPU. The village and stolen-flag productions demonstrated authored event scheduling, not general automatic behavior. The release evidence and remaining work are in the canonical repository [v2.5 release](https://github.com/steveonw/cpu3d-ai-skill-and-workflow/blob/main/docs/CPU3D_HYBRID_V2_5.md) and [handoff](https://github.com/steveonw/cpu3d-ai-skill-and-workflow/blob/main/docs/AI_HANDOFF.md). All scene-specific scripts, alternate/blended players and full experiments stay archived. Run `python scripts/stable/smoke_directed_studio.py` to check the portable additions; this is not visual validation of a new scene.
