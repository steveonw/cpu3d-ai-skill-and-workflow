# CPU3D Hybrid v1.9.9 — optional multiview texture finishing
December 28, 2026. Creator-approved production update. Builds on v1.9.8; previous four methods, cover/drape, landmark shape fitting, skin join, materials, renderer and bounded repair policy remain. No new dependencies.

## Why
Direct projection into unique UV charts with visibility and masks produced a visibly richer character garment and vehicle finish with no additional triangles. Unrestricted landmark warping worsened held-out alignment. Smooth limited correction recovered most of that loss but did not outperform ordinary projection overall. Preserve useful appearance improvements; do not mandate a new warp or a global UV system.

## Experiment (prior v1.9.8, one bounded correction)
| Diagnostic | Cartographer | Lunar rover |
|---|---:|---:|
| Triangles, fixed across all variants | 171,168 | 90,576 |
| Editable named modules | 63 | 107 |
| References including local head pair | 5 | 3 |
| Direct holdout mean miss (body/vehicle, inside control hull) | 16.33 px (14) | 19.80 px (12) |
| Unrestricted local warp | 18.94 px | 20.71 px |
| Smooth restricted warp | 16.78 px | 19.81 px |
| Repaired bake, including both projection controls | 26.25 s | 40.37 s |

Generated concept references, authored points and masks, approximate orthographic fits, CPU affinity 0–7; concurrent processing, not a controlled performance comparison. No independent scan or general accuracy rating. Color and clay inspection: six signed angles plus head closeups. Clothing folds and marks improved; missing opposite-side rover evidence, paint/shadow artifacts and imperfect geometry/face remained. Source image lighting is not physical albedo.

## Release hardening and tests
- New `texture_multiview.py`, `texture_atlas.cpp`, `smoke_texture_multiview.py`, [guide](../references/multi-view-texture.md). Static flat CPU3D embedded texture exports only; unique material, normalized clamp TEXCOORD_0, all-world depth and authored masks. Optional six-plane authoring helper; no automatic global unwrapping. Default direct projection; no destructive overwrite. Geometry accessors, original binary buffer, node/mesh definitions and unselected materials checked unchanged.
- Conflicting UV texels are protected rather than relying on last triangle wins. The trial head chart had extensive UV overlap; its original face texture was retained by the release. Uncovered vehicle parts were not assigned needless replacement textures.
- Optional smooth registration is accepted per view only with at least three reserved points and >5% mean improvement, after train-only leave-one-out strength selection. That is validation, not independent post-selection proof.
- Synthetic masked panel with occluder verified visible transfer, masked and hidden texels held at original color, unchanged nonselected material, overlapping UV rejection, no overwrite and reserved-point fallback, both C++ and compiler-disabled NumPy paths passed.
- Release rerun: character 13 materials, 12.98 s, all 5 corrections declined; vehicle 12 materials, 20.31 s, one rear-oblique correction accepted. These are single-candidate wall times in concurrent runs, not directly comparable with both-output experiment. Actual exported models inspected in six views and clay; triangle counts identical. Four-method smoke passed. Original Studio renderer unchanged.
- Known limitations: flat cameras only, no reliable invisible-side synthesis, no dynamic PBR/normal maps/rigging, no transparent-depth support (transparent objects occlude); intentionally collapsed or repeated charts need separately authored charts or remain procedural. A texture cannot fix bad anatomy or silhouette.

Do not publish private model/reference files. For next steps, prioritize IK/meaningful motion, mesh scene composition and print-specific validation; add texture features only when a real task needs them.
