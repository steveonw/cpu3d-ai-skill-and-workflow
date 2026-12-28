# CPU3D Hybrid v1.9.8 — optional fitted covers and named landmarks

**December 28, 2026 | Creator-approved production release.** Claude supplied the cover/drape and general named-landmark helpers; ChatGPT reviewed, fixed, tested and integrated them under steveonw's direction. These tools supplement rather than replace the four existing methods (parts, cross-section lofting, FastCut, localized SDF carving), and preserve the original Studio CPU preview, all prior character/UV/finishing tools, v1.9.7.1 skin-join fix and bounded repair policy.

## Changes

- `scripts/stable/fit_points.py`: bounded parameter fit from named image points and camera projection; ignore completely unobserved landmarks in validation and score, retain partial coordinates, validate view/settings, and bound pitch as well as yaw. The weak-constrained parameter report is a heuristic. Keep `lift`, `bend`, and `fit_slow` experimental; do not auto-deform finished meshes. Use appropriate perspective/flat cameras, known or explicitly assumed scale, reserved points and locked camera checks. This supplements, not replaces, photo_check.
- `scripts/stable/cover.py`: fitted closed layers on closed triangle carriers; local mask, thickness, gap, hem and bridging; approximate gravity/constraint cloth drape, pinning and floor. Fixed accumulated-layer clearance by clamping the effective gap to at least 0.75 grid step after Carrier.add; report requested and actual gap. First-layer contact unchanged. Validate grid, band and cloth controls, adapt sampled coverage rays to actual mesh height. Require sufficient thickness and include neighboring collisions. This is not a general self-collision/dynamic cloth solver.
- `scripts/stable/smoke_cover_landmarks.py`: synthetic known table dimensions, missing/partial landmark regression, layer closure/clearance and undersized-layer warning, undersampled thickness rejection, dropped cloth over stacked crates.
- Optional task route: [cover and landmarks](../references/cover-and-landmarks.md). No new dependency (VTK already used for local carving and skin join), renderer runtime, evidence gate, or repair round. Use cheap ordinary lofts and authored drape when adequate.

## Experiment evidence

One original quartermaster character and one furnished trading-post still life used new generated two-view references, manually selected corresponding points, CPU affinity 0–7, same underlying original Studio renderer and matched comparison inspection views. No external model or GPU construction. Character build timings were concurrent with the first scene repair on the same affinity; final scene rerun sequential. Times are code construction and GLB export only; not total AI/modeling time, isolated speed benchmarks, or proof of general accuracy.

| Diagnostic | Manual baseline | Fit + cover/drape |
| --- | ---: | ---: |
| Character fitted-point mean miss (34 observations) | 5.32 px | 3.69 px |
| Character reserved-point mean miss (9 observations) | 7.40 px | 5.51 px |
| Character same locked candidate-camera reserved point miss | 7.33 px | 5.51 px |
| Character upper-trouser tunic intersection samples >1 mm | 165 / 5,440 | 0 / 9,000 |
| Character triangles | 305,772 | 655,544 |
| Character build/export wall time | 12.89 s | 25.24 s |
| Scene fitted-point miss (15 observations) | 7.22 px | 6.34 px |
| Scene reserved feet, per-variant cameras (2 observations) | 25.18 px | 23.38 px |
| Scene reserved feet with same locked candidate camera | 16.43 px | 23.38 px |
| Crate proxy sampled top coverage | 100% | 100% |
| Crate proxy sampled tarp penetration >1 mm | 14 | 0 |
| Actual upper crate pieces/table planks sampled penetrations, final placement | 0 | 0 |
| Scene triangles | 29,676 | 94,980 |
| Scene build/export wall time | 1.66 s | 30.31 s |

Fitted character tunic and layered sash are visibly better; original face/hands remain stylized, cape authored in both. More triangles do not establish quality. Scene reserved points were reused when revising parameter bounds after first fit failed: not independent; locked-camera feet worsened. Do not adopt the fitted table dimensions as a truth target. Keep manually justified proportions when a fit regresses. Cloth visual repair added battens and neighboring table as obstacles and adjusted placement. The candidate's approximate drape creates free folds but costs more computationally (runner 12.61 s, tarp 14.91 s; cushion cover 1.27 s). Sampled penetrating vertices are not a complete intersection certificate; no global manifold, print-ready, or rigging claim. The trial master, GLBs, comparison images and detailed replay are private, not committed.

Original sub-grid failure: 0.5 mm requested gap on 2 mm grid produced 26 advisory ray warnings and one independently sampled true signed penetration (1.068 mm). Raising to 1.5 mm cleared this fixture; patched tool applies the floor only for stacked layers. This is local regression evidence, not a universal guarantee. Synthetic table test recovers dimensions within 1.1 mm in a noisy known-camera fixture; hidden landmarks cannot inflate observed count.

## Usage

```sh
python scripts/stable/smoke_cover_landmarks.py
python scripts/stable/smoke_four_methods.py --out /tmp/cpu3d-four
python scripts/stable/smoke_skin_join.py --out /tmp/cpu3d-skin
```

Reference acquisition, evidence boundaries, required object photo checks, at most two detailed visual repairs, original/Combined Renderer separation and no forced external 3D software remain unchanged. Keep private models and reference art out of public repositories.
