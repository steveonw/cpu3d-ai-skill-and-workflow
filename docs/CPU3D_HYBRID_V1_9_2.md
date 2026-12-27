# CPU3D Hybrid v1.9.2 — Required Photo Checks

2026-12-26. Stable release: the new code is one script and its test. No construction method, renderer or earlier tool is replaced.

## Why

DeepSeek built the same vehicle from one photo with v1.8 and v1.9.1, one run each. The v1.9.1 run was faster (6 against 21 minutes) but matched the photo less well (81.5% against 86.5% outline overlap). One run each cannot separate the skill from luck, but its recorded thinking showed three clear gaps:

- It read the guide to the photo overlay, which was marked optional, and never considered using it.
- It noted the right real length at the start, built the model 18% too long, and never compared the two.
- It guessed an unclear marking, did not mark it unsure, and did not check it again.

## What changed

| File | Change |
|---|---|
| `scripts/stable/photo_check.py` | New. One command for size, photo match and lettering. |
| `scripts/stable/smoke_photo_check.py` | New. Test on a made-up cart. |
| `references/photo-check.md` | New. How to fill in the plan and read the answers. |
| `SKILL.md` | New required section for photo builds; clearer repair counting; shorter overlay text. |
| `scripts/stable/reference_fit.py` | `solve_camera` has a `tolerance` setting. The default keeps the v1.9.1 result. |
| `scripts/stable/parts.py` | Version label only. |
| `references/hard-surface-and-inspection.md` | Points photo jobs to the new check. Its example no longer uses real points from the test photo, which would have given that benchmark a hint. |

## Test results

One vehicle photo, 1080 x 810, limits 6.5 px average and 16.2 px worst. The same points were matched to the same features on each model.

| Model | SIZE | PHOTO | Average error |
|---|---|---|---:|
| Carefully matched model | OK | OK | 3.2 px |
| The same, 18% longer | FIX | FIX | 22.5 px; 36.3 px with the camera locked |
| The same, 5% longer | OK | FIX | 7.4 px; 10.6 px locked |
| The same, 5% wider | FIX | OK | 5.6 px; locked: FIX, 7.6 px |
| The same, windshield 7% lower | OK | FIX | 12.7 px; 17.5 px locked |
| The same, mirrored left to right | OK | FIX | 126.7 px |
| Another model, 9% too long | FIX | OK | 6.2 px |
| A weaker model, windshield far too low | FIX | FIX | 72.1 px |

The 9% case shows why SIZE is checked separately: a freshly solved camera can absorb a wrong length.

## Limits and points to review

- Tested on one real photo and one made-up cart. The subsequent character experiment below used the complete proposed patch; DeepSeek has not yet been rerun on the same vehicle.
- The matched model was built from the same photo, so its result is not independent.
- The limits (6%, 0.6%, 1.5%) are judgment calls. They are at the top of `photo_check.py`.
- The tool cannot read letters. It relies on the AI reading the close-ups honestly.
- A part must have its own name to be used as a point; merged parts need `model_glTF`.
- Making the check required adds steps, and may cost cheap models more time and tokens.

Written and tested by Claude, directed by steveonw. DeepSeek's run supplied the evidence.

## Independent implementation and human workflow check (ChatGPT)

- The proposed cart smoke test passed: wrong dimensions, mirror errors, camera locking, entered lettering mismatch, and malformed plan checks.
- Original alpine ranger, master front concept plus master-derived profile/rear and face/hand construction views. Parts, lofts, FastCut buckles, local SDF hands, continuous donor face and embedded textures; inspected actual exports from eight body views and local front, obliques and profiles. This is a design-target experiment, not measured reconstruction.
- Optional human photo-check diagnostic identified both cuff button locations as off. First export: 127 named modules, 533,292 triangles, 15.92 s build/export, 12.4 px RMS landmark error, 29.6 px worst, 81.18% outline overlap. Two bounded repairs: correct sleeves/cuffs, hair/face and attachments; then supported collar drape over actual torso and sleeves. Final: 129 modules, 535,156 triangles, 15.29 s build/export, 5.4 px RMS, 10.0 px worst, 81.94% overlap. Camera solved anew on first repair and then locked; final repair retained that camera. No known measured size for the fictional subject (SIZE SKIP); no lettering (TEXT OK). Landmark error improvements partly include camera fitting and are not independent accuracy measures.
- Original Studio CPU turntable: 72 frames, 720×1080, 8 s playback, 5.261 s render+encode; actual exported geometry inspected, not a render-engine upgrade. These are local execution times after authoring, not total AI time.
- Remaining stylized anatomy, hair/cloth seams and minor collar contact defects. No rig, print-readiness or photorealism claim. Character check is optional; preserve the existing character, multisurface and silhouette review. No controlled v1.9.1 versus v1.9.2 human comparison. No private character model or reference art is distributed.
- User approved v1.9.2 after this experiment. Four rough runs are a maximum, not a target; unresolved photo results are disclosed, not endless repair gates.
