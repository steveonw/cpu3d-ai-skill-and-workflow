# CPU3D Hybrid v2.2 — adaptive motion
**Approved stable optional extension, December 31, 2026**

## Change
- Keep the four modeling methods, original Studio CPU raster, v2.0 motion, v2.1 scene assembly and existing visual repair policy.
- Add [adaptive motion guidance](../references/adaptive-motion.md) and `scripts/stable/motion_adaptive.py`: exact per-actor component memoization (simple tuple dependency keys with shape/argument boundaries), cheap radial/reach rejection, rounded static footprint routing with sampled clearance and arc-length position/heading.
- Author movement by necessary contact and purpose. Use admissible reach/bend constraints and cheap rejection; plant feet/tool tips in world, attach props to solved hand then support, activate limbs when action or parent dependency requires. Inactive arms may follow parent-local geometry cheaply. Exact state reuse is optional and must include all inputs; reset on rest/solver edits. No automatic all-joint freeze.
- Experimental byte-key cache did not demonstrate a consistent speed advantage, so preserve evidence but prefer the simpler tuple strategy.
- New optional regression `python scripts/stable/smoke_adaptive_motion.py`. No new mandatory dependencies or gates.

## Evidence
[Reproducible research](../research/adaptive_motion_v2_2/README.md), [original comparative JSON](../research/adaptive_motion_v2_2/adaptive_motion_candidate/results.json), [production integration check](../research/adaptive_motion_v2_2/release_v2_2/integration-results.json).

Combined 37 s / 888 frames / 24 fps cane-walk, sit, retrieve floor mug, place on table, rise, exit. A path around obstacles and shifted mug positions, same hand/contact recipe. Original combined fixture saved 30.3% pose CPU (9.50 to 6.63 s) and 16.5–21.4% on matched pose+raster samples. A later three-layout trial tested transfer, not just the original scene:

| Layout | Route m | Uncached pose CPU s | Prior tuple cache s | Experimental reusable cache s |
|---|---:|---:|---:|---:|
| Clear | 2.900 | 12.431 | 9.186 | 9.946 |
| Alternate detour | 3.148 | 11.763 | 6.567 | 8.960 |
| Staggered furniture | 4.872 | 14.542 | 7.237 | 6.584 |

Eight workers; one warmup and median of three measured interleaved rounds, same geometry/camera/poses, setup and encoding excluded. Each of the three layouts reduced limb solves 3552 to 2361 (33.5%). Across 2664 animation frames: 234432 exact mesh-array comparisons, 24 exact RGB comparison frames. Across 5325 half-frame checks, no detected unintended furniture/floor vertex penetration (intentional seat support excluded), no active IK clamp, planted-anchor drift below 1.5 nm. Blocked ground route and mug outside current seated reach recipe rejected before animation.

Pose+raster (128 frames, same resolution and native renderer): 10.816 / 10.780 / 10.920 worker CPU-s initial medians (no reliable gain); second balanced same-worker test across 384 frames per mode summed 36.118 / 32.845 / 32.236 CPU-s (experimental reuse 10.7% lower). Timings varied; **do not promise 55% speedup, or a general render speedup**. No change to raster algorithm. Motion-only savings and avoided evaluations are the strongest evidence.

## Production regression
Stable helper run on all three layouts: identical raw/rounded routes, cumulative distances and yaw arrays to studied fixture, exact mesh and sampled RGB results repeated. In 2 same-worker paired measured trials on the staggered route (8 workers, discarded warmup, 888 poses/trial), 20.181 to 14.128 worker CPU-s total, 30.0% observed; 3552 to 2361 limb solves per trial. Excludes setup/raster/encoding. New adaptive smoke, existing v2.0 motion, v2.1 scene-assembly and four-method smoke all passed. 93 baseline skill files, eight paths updated/added, 96 after release; 88 original files byte-identical (five documentation/metadata files updated, three added).

## Limitations and next
This is a reusable helper, not automatic task planning, imported mesh auto-rigging, complete joint-space navigation, dynamic balance, full self-collision/swept-volume validation or certified accuracy. A blocked seated target could be reached by a different stance/action, not by teleportation. Turn and side-step gait are still stylized; the character was intentionally a test mannequin. Use actual visual review plus contacts. Keep compact world recording, causal events, multi-actor rehearsal and independent camera work in research until separately tested and approved. Stable construction and renderer remain intact.

[Continuation handoff](AI_HANDOFF.md) · [Skill](../SKILL.md) · [Workflow](../WORKFLOW.md)
