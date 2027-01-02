# CPU3D v2.6 — January 1, 2027 project checkpoint and production-first focus

Status: **approved project direction, documentation only**. Technical production stays at CPU3D Hybrid v2.6. This checkpoint is a return point, not a v2.7 release or approval to promote experimental code.

## Why we are pausing tool expansion

We have accumulated enough tools to produce complete animated stories. The limiting factor is increasingly visual judgment, convincing characters and meaningful performances, not simply more algorithms or more CPU savings. Use the existing tools in actual productions to find consequential gaps. Do not let interesting but unrelated research displace the current production. The human and AI work as equal project partners.

## Frozen reference point

Canonical approved v2.6 implementation: [commit 1f378276](https://github.com/steveonw/cpu3d-ai-skill-and-workflow/commit/1f3782760d3fca1629734d98679c1dbd3c401918). Read [the release and evidence](CPU3D_HYBRID_V2_6.md), [skill](../SKILL.md), [workflow](../WORKFLOW.md), and [continuation handoff](AI_HANDOFF.md).

- Four existing constructors: named parts, cross-section lofts/registered rings, FastCut and localized SDF. Retain the reference-led modeling, faces/hair/cloth/texture/finishing and inspection foundation.
- Original CPU Studio rasterizer and original scene-led V2 player. Retain optional named frames, analytic IK, selective limb evaluation, planted contacts and navigation maps. No replacement renderer/player.
- v2.5 optional directed rehearsal, compact regional motion, shared motifs, bounded acting and procedural fallback. 33 recorded recipes plus 6 reusable mixes; motion data payload 52,005 bytes. HOLD and ACCAD provenance in [the data folder](../assets/motion/MOTION_SOURCES.md).
- v2.6 optional Virtual Film Set: intact physical world, render-only cutaway masks, conservative camera frustum filtering and guarded cached opaque depth with invalidation.
- Companion [reference-model repository](https://github.com/steveonw/text-and-jpeg-reffence-to-3d-model) and [CPU engine repository](https://github.com/steveonw/cpu3d-phyon) already point to v2.6 and the canonical handoff. [text-to-3d](https://github.com/steveonw/text-to-3d) remains a read-only research source.
- Status review checked the installed SKILL.md, visibility_map.py, directed-studio.md and regional-recipes.bin against GitHub blob hashes; all matched. The installed Virtual Film Set smoke regression passed. This was a targeted check, not a complete new test suite certification.

### Preserved benchmark landmarks

| Experiment | Observed CPU reduction | Scope |
|---|---:|---|
| Adaptive limb reuse | 30.0% | Matched pose CPU |
| Geometry floor maps | 62.3% | Static routing, median of three trials |
| Village schedule repair | 52.4% | Warm planning CPU |
| Train 100 walkers | 55.4% | Geometry submission plus raster vs full submission; intentional cutaway included, filtered vs matching cutaway RGB exact |
| Train cached opaque visibility | 9.8% | Additional reduction vs ordinary frustum in a separate matched six-angle sample |
| One More Time repaired diner | 72.81% | Sampled matched camera-stage CPU comparison; zero changed raw pixels; experimental, not a new release |

These are different subsystem benchmarks, not additive or end-to-end speed claims. Preserve the original release notes and evidence. The earlier train, ship, village and mechanical experiments remain valuable, but no general physical simulation, autonomous crowd solver or universal collision guarantee is implied.

## Current active focus: make better productions with what we have

1. **Character quality.** Prioritize faces and hands, believable bodies and clothing, seated and standing poses, grounded feet, relaxed nonworking limbs, natural contacts, expressions and acting. Repair geometry before disguising it with textures. Use appropriate reference and existing character tools before designing another general engine.
2. **Storyboard-led planning.** Story → script → timed beats and shot plan → locked master visual references → targeted extra references when an actual question about anatomy, geometry, contact, camera composition or continuity remains. The AI decides which missing views matter and can ask for/generate them. No fixed image quota. Storyboards guide construction and performance, not a substitute for true editable 3D geometry.
3. **Hidden geometry inspection.** In a diagnostic view only, temporarily hide furniture/walls or other obstructing layers to see seated pelvis, knees, feet, shoulders, wrists and contacts. Inspect complete scene and reverse/close/neutral views as well. Keep original world geometry, supports, collision proxies and scene ownership intact. Treat this as a promising production practice; it is not yet a new mandatory skill gate or a proof of continuous collision safety.
4. **Performance and film.** Use story and character intention to motivate movement and stillness. Rehearse poses/actions, preserve contact and continuity, direct cameras independently, render with existing CPU tools. Use voice, ambience and effects as appropriate to the story; check timing, legibility, emotional beat and the actual resulting video. Keep editability and reproducibility.
5. **Moving worlds when the story needs them.** Use existing local frames, shared mathematics and causal contacts where applicable. Put broad new moving-world subsystem development behind the immediate visual production focus, unless a scene demonstrates a worthwhile gap.

For this phase, optimize only where existing evidence or a production bottleneck justifies it. Do not expand the motion library to fill an arbitrary quota, revisit the old/blended player decision, replace the renderer, or build new general tools simply because we can. A small targeted experiment is appropriate when the current production exposes a repeatable limitation. Keep experiments separate; compare equivalent baselines, usually on eight available CPU workers, inspect actual images and movies; one or two focused repairs; jointly decide whether to promote.

## Latest case study: One More Time (experimental, not locked)

The 30-second diner short tested script → visual storyboard and supplementary views → editable modeled set and characters → action and independent camera → dialogue/sound and CPU-rendered film (720p, 24 fps, 720 frames). It showed that the combined workflow is viable but the visual result remains stylized. The first review caught both male actors intersecting the booth seating and Maya's twisted arms. A focused repair raised the seated pelvis anchors, corrected knees/feet and pants geometry, relaxed Maya's nonworking arm and aligned the counter-side wrist/forearm. Temporary furniture removal and alternate-angle inspection made the hidden pose problem visible. Sampled vertex/proxy checks found no unintended booth or counter penetration after repair; these are not exhaustive mesh or continuous collision tests. Repaired matched camera test saved 72.81% sampled camera-stage CPU with zero changed raw pixels; this is not total film speed. Soundtrack was unchanged; file-level timing/decoding were checked, but dialogue was not independently listened to word for word in that session.

Private project archive (filenames in the director's ChatGPT Library, not published to GitHub): One-More-Time-Storyboard.mp4, One-More-Time-CPU3D-Pose-Repair.mp4, One-More-Time-Pose-Repair-Kit.zip and One-More-Time-Pose-Inspection.jpg. The repair kit includes source, references, timing/audio, model exports and QC/benchmark records. Preserve earlier versions as evidence; use the repaired version as the continuation example. Do not assume a previous temporary workspace still exists.

## Parked research — resume deliberately after this phase

- Shared ocean field and fleets, Astra's Bellwick walking village, nested moving-world frames, train local-space contact and batch IK, clocks/cup/tea-serving automaton and causal mechanisms.
- Broader motion library growth, unresolved recorded floor/run/leap/gallop/flight cases, dense dynamic crowds, contact/balance and improved general physics; old/blended player comparisons remain archived.
- Existing modeling backlog (cathedral, glass human, building recipe integration, 3D print checks and multi-model chair test), alternate rendering methods and historic experiments. See the existing handoff and release notes; none are erased or promoted by this checkpoint.

## How to know when to return to the parked work

Make several different complete scenes or short films using the current production tools. Review how well the models match references, whether poses/contacts look natural, whether the story is clear and whether the result is reasonably inexpensive. Keep a brief production defect log noting what failed, what existing tool fixed it, and which problems recur. After the director and AI partner agree that visual quality and the production workflow are reliable enough for the intended work, revisit this checkpoint together, choose the next research priority using those findings, and update the handoff. This is a qualitative decision, not a fixed film count, perfect realism requirement or automatic version promotion.

No production changes or new mandatory tools are authorized by this checkpoint. Document lessons and decisions; lock code or workflow changes only after explicit approval.
