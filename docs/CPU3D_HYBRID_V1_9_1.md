# CPU3D Hybrid v1.9.1 — Photo Camera and Clarity Fixes

2026-12-26. A small fix release. The four construction methods, the original rasterizer and all v1.9 tools are kept.

## What was wrong

- `reference_fit.py` had only an orthographic camera. On a real three-quarter photo it marked down correct proportions.
- Some guides called +X "right". With the front along -Y and Z up, +X is the subject's own left.
- Boxes looked soft unless the author remembered `flat=True`.
- Nothing asked for lettering to be checked against the original picture. DeepSeek's first jeep kept a misread hood number to the end.
- `parts.py` labeled every export "CPU3D Hybrid v1.0", and `requirements.txt` left out VTK.

## What changed

| File | Change |
|---|---|
| `scripts/stable/reference_fit.py` | Perspective camera solved from landmarks, saved to `camera_solved.json` for reuse; transparent pictures supply their own outline. Orthographic settings work as before. |
| `scripts/stable/hard_surface_kit.py` | New `add_box`, `add_prism`, `add_hull` with flat shading on. Existing functions unchanged. |
| `scripts/stable/parts.py` | Version label only. Geometry is unchanged. |
| `scripts/stable/smoke_hard_surface.py` | Tests for the new camera and helpers. |
| `requirements.txt` | Adds VTK. |
| `SKILL.md`, `WORKFLOW.md`, guides | Side rule, markings check, which camera to use, solve once then lock. |

## Test results

One jeep photo, 1080 x 810, and a model already matched to it:

| Test | Outline overlap | Landmark error |
|---|---:|---:|
| Orthographic camera, best found by search | 84.5% | - |
| Perspective camera, 8 landmarks | 94.2% | 0.9 px |
| Perspective camera, 18 landmarks | 94.3% | 1.7 px |
| Same model 10% too long, camera solved again | 93.5% | 4.7 px |
| Same model 10% too long, camera locked | 87.7% | 29.1 px |

Synthetic check: 60 random cameras with 6 to 11 landmarks and 1 px of noise. Points not used for solving landed a median 1.1 px from the truth (95th percentile 3.8 px). Too few, flat or bunched-up landmarks are refused with a message.

## Limits

This is one photo and one model, and most landmarks were also used when that model was built, so it is not an independent accuracy test. One photo cannot fully separate size, depth and lens. Lens distortion is not modeled. The overlay stays optional and is not a pass mark.

Tests and fixes by Claude, directed by steveonw.

## Integration regression (ChatGPT)

All three existing smoke suites passed, including the four-method geometry regression, the legacy orthographic test (100% identity silhouette overlap), and the new perspective fixture (100% overlap; 0.00073 px landmark RMSE).

An additional controlled check used the project's existing v1.9 expedition truck GLB and a synthetic rendered reference, with eight corresponding model vertices. A temporary GLB was stretched by 10% along its length, keeping the original unchanged. Landmark coordinates were updated to follow the stretched geometry.

| Controlled truck test | Outline overlap | Landmark RMSE |
|---|---:|---:|
| Original model, solved camera | 99.99% | 0.004 px |
| 10% longer, same locked camera | 89.00% | 19.346 px |
| 10% longer, camera re-solved | 91.75% | 3.788 px |

This is a synthetic regression, not independent real-photo reconstruction evidence. The original construction and renderer code are unchanged apart from the parts export version stamp; no renderer performance or real-photo generalization claim is made.
