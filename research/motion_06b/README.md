# CPU3D Motion Lab — Experiment 06b
Archived frozen-v1.9.9 experiment, follow-up to Experiment 06 and Claude's independent review. No production skill, renderer, or GitHub changes were made during the original experiment. v2.0 subsequently promoted the selected reusable helpers. The existing four geometry methods remain intact.

## Reproduce
From the extracted archive root:
```sh
export CPU3D_SKILL="$PWD/cpu3d_dependency"
python -m pip install numpy scipy pillow vtk
python motion_lab_final/rig_regression.py
python motion_lab_final/smoke_bundle.py
python motion_lab_final/sweep.py
python motion_lab_final/shading_probe.py
python motion_lab_final/benchmark.py
```
Use ordinary Python invocation (not isolated mode -I, which removes the script's import directory). The supplied stable snapshot includes garment_drape.py, cover.py **and its skin_join.py dependency**, as well as all earlier base geometry/preview files. Installed skill is not needed. FFmpeg with libx264 and DejaVu Sans are needed for video/caption production. Original Studio renderer uses C++17 when available; NumPy fallback remains. No GPU. One numerical thread, video encoder separately threaded. The full benchmark runs for several minutes.

## Decisions
- Retain Experiment 06's rig loader fixes and weighted frames kernel; no changed skeleton.
- Test an exact structured ring normal evaluator using each triangle area vector, direct local ring-grid additions, exact end caps and a winding check. Unrecognized topology uses generic normals. This is inspired by the cloak's structured-surface trick, but does not approximate the normals. Float accumulation order differs.
- Test a narrower 8 cm normalized bend trim through 118 degrees, scaled to adjacent bone lengths; smooth blend back to original width by 130 degrees. The initially proposed 138-degree return was rejected after the knee showed backward axial edges at 135 degrees. Use original for tail. The adaptive width is a geometry option, not a skeleton change or a universal collision guarantee.
- Live default recommendation avoids shot preparation and computes exact cloth each frame. Optional shot-specific modal compiler is replay only: its coefficients are computed from already solved cloth, not predicted. Exact coarse trace fallback remains for detected normal reversals; the old sampled collision fallback is not used.
- Timing includes geometry and normals and all per-frame live IK/cloth calculations, not rendering/encoding; fixed authored control signals are shared by all variants. Replay setup and validation are reported separately. No full physics or glTF animation track claim.
- Human is the same technical fixture as Experiment 06 (four motions, 480 frames/pass); dog is the previously built Labrador-like fixture (24-phase four-beat gait, 120 frames/pass timing). Dog reference in prior test: https://www.tailtracker.org/breeds/dog/labrador-retriever.html and https://veteriankey.com/canine-locomotive-behavior/. These are preexisting test models, not newly reconstructed likenesses.
- Geometry exports are representative static posed GLBs. CPU Studio raster views and the comparison movie show both original and revised options from matching cameras.
- The split-half VTK contact test excludes adjacent center rings, and backward-edge tests are not full self-intersection detection. Very deep flexion can still intersect in both variants; old cloth intersections are also not fixed.

## Contents
`motion_lab_final/`: modified experimental engine, exact ring normal helper, quadruped candidate, bench and bend sweep, preserved rig regression, results. Other motion lab directories contain original dependencies. `cpu3d_dependency/` is an unmodified stable-tool snapshot.

This public archive contains only code, dependency snapshot and numerical records. Camera sheets, GLB snapshots and MP4 are private; they can be regenerated from the included source.
