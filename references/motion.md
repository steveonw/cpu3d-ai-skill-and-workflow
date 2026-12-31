# CPU motion and contact staging (v2.0)

Use only for requested motion. Static builds still use the four unchanged construction methods and original Studio preview. The user need only describe what should move; the AI authors the rig, motion, timing and cameras. No mandatory Blender, external asset library, learned rig, new renderer, or new quality gate.

## Choose by action

- **Rigid object or mechanism:** use named parts, a pivot, a parent-local frame and the appropriate transform. Slide/turn/hinge, spin, roll or follow a path; do not deform a box or wheel. `motion_rings.support_roll` integrates support height in author Z-up for a rigid body rolling around +Y on a flat floor, with input vertices centered on the pivot and monotonically increasing angle samples. The returned rotations and translations keep the lowest vertex at Z=0; not a force/impact simulation.
- **Character or quadruped:** build neutral shapes with the existing four methods. Establish named shoulder/elbow/wrist, hip/knee/ankle or hip/hock/paw anchors and limb-local front/up axes. Author contact trajectories (plant feet on ground in world coordinates; aim hands at real prop touchpoints). Use analytic two-bone IK and pole/limits; record clamped reach instead of moving the prop to hide a miss. Use controlled continuous ring surfaces for appropriate limbs, rigid frames for hands, shoes, eyes, accessories and equipment; use conventional mesh/rig techniques when the task explicitly requires them. Preserve original shape, named parts and rest pose.
- **Secondary motion:** sparse authored/damped cape or scarf follower, head/ear/tail/cable chains or small rigid accessories, only when useful. Do not simulate cloth as a full physical solver. For cloth close to another surface, check contact and revise the authored action or use the existing cover/drape tools.
- **Repeating or multi-camera shots:** default to live evaluation from immutable rest data, not cumulative vertex transforms. Optional exact pose-state cache for identical input and optional shot-specific modal replay for an already solved trace. Never pretend replay predicts new movement. Invalidate when action, topology, constraints, driver, frame cadence or rest geometry changes.

## Portable helper APIs

Add `$SKILL/scripts/stable` to the Python path. Author metres, Z-up, -Y forward, +X subject left. Convert to glTF axes once on export. Use `motion_math.solve2(root,target,l1,l2,pole,state=None,dt=1/30,flex_max=...)` for analytic fixed-length joint / end / bend state / diagnostics. Retain previous bend state for changing poles near straight; default limits are geometric, use joint-appropriate limits. No full skeleton solver for arbitrary loops.

```python
import numpy as np
from motion_frames import Kernel
from motion_math import rot_axis, normals
from motion_rings import ControlledLimb, support_roll

# Bind once in local coordinates, share one frame across any named rigid parts.
k = Kernel()
k.frame("hinge")
k.add("door", local_vertices, "hinge")  # Nx3 rest relative to hinge origin
k.compile()
k.set("hinge", rot_axis([0,0,1], angle_radians), world_hinge)
vertices = k.pose()[k.parts["door"]]

# Continuous limb, neutral longitudinal +X; normalized longitudinal station,
# lateral radius, bend-plane depth radius. Supply design-specific profile.
limb = ControlledLimb(.305, .275, [[0,.04,.04],[.5,.045,.04],[1,.025,.025]], "506e90")
mesh, info = limb.pose(root, wrist_target, pole, adaptive=True)
p, faces, n, color = mesh
# info includes joint, end, residual, clamped and theta_rad.
```

Kernel uses a compiled CSR weighted homogeneous frame map; weights must be nonnegative and sum to one. Include bind compensation in each blended frame. `set(frame, R, t)` expects a conventional 3x3 rotation and translation. `pose(T)` accepts packed `(frames,4,3)` matrices with R transpose and translation row. Name every group; leave original rest data intact. Do not rebuild static geometry per frame. Rotate precomputed rigid normals. `motion_rig.Rig(document)` or `load(path)` supports descriptive JSON parented bones, rigid box/ball/tube parts and continuous curl chains; see the small `assets/motion/lamp.json` and `octopus.json` fixtures for exact schema. Author action key rows [seconds, values...]; strictly increasing times. Reach values are world targets; turns are world axis/degree increments; curl rows are bend/wave/cycles. Do not apply competing FK on an IK-controlled bone. Returns {name: (positions, faces, colors)}, diagnostics. Use existing parts and export helper; this is a procedural rig description, not a glTF skeleton or arbitrary imported-mesh auto-rigger. Use named local frames and skinning weights for arbitrary authored geometry.

For controlled ring limbs, use `motion_rings.section(limb,theta,adaptive=False)` for the tested circular fillet and spatially limited inner-crease correction. The original width is the safe default; explicitly enable adaptive for compatible two-bone limbs when beneficial. Adaptive normalized 8 cm through 118 degrees, returns smoothly to original at 130 degrees, scaled by adjacent bone lengths (0.27 m reference). No width change to tail by default. Do not use tilted view-registration rings as bone rotations; construction rings and motion rings are separate. Keep skeletal endpoints fixed and inspect inner/outer contours. Use `RingNormals(nr,na,faces)(positions)` for exact area-weighted normals if topology matches `loft.closed_strip` (either winding); otherwise generic normals. This is a structured sum, not approximate shading. Use `motion_math.normals` on non-ring geometry. The selected width can still self-intersect at deep flexion. Fallback to original or adjust motion/part geometry; do not add arbitrary global collision patches.

For a sparse cloth follower, `motion_follow.ClothFollower(panel)` retains the tested 24 fps cape/scarf protocol. Author a panel adapter supplying cr, cc, vv, uu, kind ("cloak"/"scarf"), side (+/-1), precomputed disjoint edge blocks (indices a,b, rest length, inverse anchor weights), and base(g, coarse=True) world carrier points; g supplies vel, acc, omega, alpha, amp, ph, armup, CR. See exact panel/follower example in the canonical [Motion Lab source](https://github.com/steveonw/cpu3d-ai-skill-and-workflow/tree/main/research/motion_06b). Keep live as default and restore neutral offsets when motion settles; choose constrained low-cost following only if needed. Do not call it cloth collision simulation. Optional `compile_trace(trace)` accepts already computed frame-by-concatenated XYZ offsets, selects a compact SVD basis using <=1 mm RMS and <=3 mm max coarse point error, retains exact trace if validation fails. Fuse linear grid interpolation into the basis when useful. Check dense geometry and normals, use exact per-panel trace on detected normal reversal; do not retain the old sampled collision fallback. Timings must include compilation and checking separately, not compare an offline replay to a live solver without disclosure.

## Optional adaptive motion (v2.2)

For contact-heavy/extended sequences, use [adaptive motion](adaptive-motion.md) with the existing scene helpers: bound reach before solving, route around static obstacles, keep world-space plants and prop contacts, selectively evaluate active/dependency-changed components, and retain passive parent-local motion. Exact per-rig state reuse is optional; invalidate when inputs/rest/solver change. This is an optimization and authored action workflow, not autonomy or balance simulation.

## Action and inspection

For environmental interactions, use the optional [scene assembly](scene-assembly.md) helper to plan actual obstacle clearance, world-space stance and held-prop contact switches. Preserve the existing motion solver; do not use a collision proxy as proof of full mesh clearance.

1. Ask what the character/object is doing, not merely where it moves. Anchor objects, supports, gaze, grips and pivots to the actual geometry; use storyboard/action beats for multi-shot scenes. Author normal rest, anticipation, contact, follow-through and return/rest only as appropriate; a continuous walk need not stop at rest each cycle.
2. Separate camera path from scene time/pose. Render quick matched side / front-oblique / reverse views and watch the motion, especially contact frames, floor/paw drift, hands/props, knees/elbows, neck, cloth and intersections. Use at most the existing two repair rounds. For real export, inspect representative static poses and actual movie frames; note deliberate approximation. For user-requested movies sample at intended cadence, label any reduced preview cadence.
3. Return editable static/posed GLBs, MP4 or GIF preview, procedural source and sidecar motion descriptions as useful. A static GLB is not an animated GLB. For actual native rig/animation export, use a separately validated exporter rather than claiming the procedural source already is one. Original Studio preview remains default. The separate CPU3D Combined Renderer supports free camera and its own JSON animation/shadow features; not automatically integrated here.
4. Keep timestamps/action data, frame coordinates, pivots and named parts reusable. Report motion-only vs render/encoding timings separately, with tested workload/threads; never extrapolate from these fixtures to arbitrary scene FPS.

Development smoke: `python "$SKILL/scripts/stable/smoke_motion.py"`. Full 06b reproducibility and limits in canonical release notes, not an extra user acceptance gate. Existing two-repair limit, static UV, photo checks, and explicit evidence-led gates remain unchanged.
