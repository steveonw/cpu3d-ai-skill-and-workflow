# CPU3D Hybrid v2.0 — optional procedural motion

Released 2026-12-29 after creator approval. This is an additive optional production route, not a geometry or renderer rewrite. The installed and canonical skill retain v1.9.9 static methods and texture finishing, original Studio renderer, locked master/reference checks, research for uncertain shapes, and up to two targeted repair passes.

## What is promoted

- `motion_math.py`: fixed-length two-bone IK and robust straight/unreachable target handling.
- `motion_frames.py`: compiled weighted frame kernel, immutable rest data.
- `motion_rig.py`: named parented bones, rigid geometry and controlled curl, JSON fixtures (not a general auto-rigger).
- `motion_rings.py`: controlled two-bone ring surfaces, exact structured normals with generic fallback, optional adaptive bend width, kinematic rigid support rolling.
- `motion_follow.py`: sparse cape/scarf follower and compact trace compiler; replay is optional, not a predictive solver.
- `references/motion.md` and `scripts/stable/smoke_motion.py`: usage, constraints and repeatable regression test.

Live is the default. Adaptive bend trim is opt-in (return to original baseline at 130 degrees, not 138); original width remains available. No change to the static construction algorithms or original renderer except the static exporter generator version string. No new dependency. No full physical cloth or native glTF animation track is claimed.

The four-method smoke passed (7,736 vertices, 15,452 triangles, six named modules, closed carve, source unchanged). A separate new hinged/contact-pad fixture passed 61 motion samples, maximum floor/contact difference 2.92e-8 m, fixed-length error 1.11e-16 m, three valid static GLB poses, and rigid rolling floor clearance zero. This is a small known-fixture test, not certification across arbitrary scenes.

## Frozen v1.9.9 experiment evidence

See the [archived benchmark source and numerical records](../research/motion_06b/README.md). This is the exact pre-promotion experiment; the text below describes that historical scope, not the subsequent release. Public repository contains source and numerical evidence, no private rendered model assets.

```text
CPU3D Motion Lab — Experiment 06b
Claude review follow-up; experimental only. No production skill, renderer or GitHub edits.

RESULTS — CPU geometry + normals, median ms/frame, one numeric thread
                                    Human                 Dog
Original live                         36.544               13.833
Experiment 06's kernel live           26.480                  —
New live                              18.239                8.230
Optional new replay                   15.492                5.876
Human: 2.00x original live, 1.45x old kernel live.
Dog: 1.68x original live. Replay separate.
Human 480 frames/pass across deep crouch, overhead twist, hop/land and side dodge;
two rotated-order repeats. Dog 120 frames/pass, three rotated-order repeats.
Identical authored drivers for all modes. Input generation and static build excluded; actual
per-frame pose solve, cloth step, vertex transform and normals included for live.
Render and video encode excluded. Dog run-to-run timing variation is substantial
(9.90–14.60 ms original); treat the ratios as fixture-specific, not universal.
Human geometry: 81,934 vertices, 162,420 triangles.
Dog geometry: 53,202 vertices, 106,180 triangles.

1. EXACT STRUCTURED LIMB NORMALS
Use direct ring-grid neighborhood accumulation of the same area-weighted triangle
normals, including exact cap triangles. Recognize both windings; fallback on
unknown connectivity. Not estimated gradient normals. Change accumulation order only.
Four-limb microbenchmark: 6.179 -> 2.529 ms, 2.44x;
72 sampled geometry evaluations/pass, 5 alternating repeats.
Across all 480 human frames: position error 0.000000 mm;
maximum normal angular difference 0.00002463 deg; no flips.
Dog: 0.000000 mm; max angle 0.00001231 deg; no flips.

2. ADAPTIVE CONTROLLED RINGS
Proposed 8 cm trim (scale by shortest adjacent bone / 0.27 m) through 118 degrees,
smooth return to original at 138 degrees. First sweep found a knee regression:
3 backward axial edges at 135 degrees, original 0. Revised return at 130 degrees.
58 angles per limb, 0–145 degrees (5 degree steps up to 105; 1 degree thereafter).
No increases in sampled separated-half contacts or backward axial edges in revised
arm and leg sweep. Baseline deep-bend contacts remain: not universal collision safety.
At 120 degrees, volume retention arm 86.76% -> 89.64%;
leg 87.29% -> 90.50%.
Baseline shape with original bend matches Experiment 06 kernel within
0.000123104 mm. Adaptive geometry intentionally moves limb points
up to 18.00 mm on the human and 8.08 mm on the dog.
Nonlimb changes: 0.000000 mm. Dog tail retains original width.
Dog sampled backward edge count 0 before and after, paw ground error
0.000468 mm and planted-world consecutive drift 2.22e-13 mm, unchanged.
16 actual posed GLBs tested: finite values, valid indices, zero degenerate triangles.
Camera sheets inspected at matching 45/90/135 degree human and profile/oblique dog.
Comparison movie sampled at 8 fps from 24 fps solve, visually inspected.
Existing body/clothing overlaps and deep-flexion intersections not repaired.

3. REPLAY OPTIONAL
Human setup 2.071 s plus 4.590 s checking normals.
At this measured timing, break-even ~5.1 complete 480-frame playbacks, excluding already-common bind.
Coarse rank selected per shot from completed traces. Rendered cloth surface error
max 3.164 mm among non-fallback panels; 13 reversed normals prior
to fallback, exact original coarse data on these panel/frame pairs.
Drop the old sampled collision fallback; retain only normal-reversal fallback.
Dog exact cyclic replay needs only 0.078 s to compile 24 phases.
Live is default recommendation; replay is not a general live IK or cloth solver.
Two matched human camera views: 44.901 ms median render/composite time
(excludes motion evaluation; not a renderer speedup).

4. BUNDLE
Added garment_drape.py, cover.py and transitive skin_join.py. Clean staged archive
probes resolved all imports from its own dependency tree, passed straight/unreachable
IK and cycle/ordering regressions, human and dog instantiation, reversed winding
and unknown topology fallback. No installed skill required. Benchmark uses copied
stable snapshot. Full checks in JSON; images and source included; posed GLBs and
movie can be regenerated (GLBs omitted from the compact transport ZIP).
Recommendation: keep live exact structured shading and tested adaptive width as
an opt-in joint option; keep exact old width fallback, optional replay. Stop
routine motion tuning. Drawing and action/rig quality are now higher priorities.
```
