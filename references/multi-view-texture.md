# Optional multi-view texture finishing (v1.9.9)

Use when photographs or compatible master-derived art contain material detail beyond the procedural finish. This is a post-geometry CPU texture bake, not a new construction method, automatic unwrap, neural model, or measured reconstruction. Ordinary local UVs and procedural materials remain the default for simple assets. Geometry, silhouettes, relief and physical attachment must be right before projecting appearance.

## Practical workflow

1. Lock the master image. Acquire genuinely useful complementary views and local crops from that same design; generated views may conflict. Prefer approximately orthographic views; do not flatten a perspective photograph to excuse geometry errors. First resolve the geometry and neutral orientation with the established three-point and camera workflow.
2. Author independent 0–1 UV charts with clamp sampling and meaningful base colors. Use the existing chart or `texture_multiview.atlas_uv(p,f,n)` to split a suitable mesh into six simple dominant-plane charts before exporting with `textured.Textured`. This convenience is not a general unwrap: concave/self-overlapping charts can conflict. Retain separate named modules. Existing repeat UVs, tint/vertex-color combinations or shared materials must first be explicitly reauthored as unique clamp charts if they need the bake.
3. For each view match at least six spread, named 3D points (author coordinates, Z up, front -Y, +X subject left) to image pixel coordinates (origin top-left). Use points on the actual exported model or its source, not imagined correspondences. Reserve at least three unused points if contemplating optional local alignment. Use the correct camera direction and review the registration; orthographic only. Provide an already locked fit_points camera array when available to avoid refitting.
4. Draw material-specific include/exclude polygons in that image; omit background, shadowed holes, hair, eyes, lettering and hardware already modeled separately. Give each selected model module a mask key. Include only observations of that actual surface. Do not copy an unseen side by symmetry unless justified by the master.
5. Run default projection. The tool projects unique UV texels, tests front-facing normals and full exported opaque-scene depth, weights by view angle and mask-edge distance, blends observations, applies bounded color matching and subtracts a fraction of low-frequency shading. Uncovered texels retain their base material; overlapping texels with conflicting positions are protected. Color correction is a heuristic, not recovered physical albedo. For closer face texture, first ensure a distinct nonoverlapping face chart and physically correct face, not a pasted photograph.
6. Inspect actual GLB in original Studio and, for fine material detail, `preview_uv.py`: front, both 45° angles, profiles, rear, close-ups and clay. Compare the original and projection under identical cameras. Check seams, lighting that is painted twice, mask leakage, duplicated graphics, brief one-sided appearance and hidden parts. Preserve the original when the candidate is worse; bounded two-repair policy unchanged.

## Run

    python scripts/stable/texture_multiview.py original.glb plan.json --out projected.glb
    python scripts/stable/texture_multiview.py original.glb plan.json --out optional_aligned.glb --landmarks
    python scripts/stable/preview_uv.py projected.glb --out look --frames 0
    python scripts/stable/smoke_texture_multiview.py

No compiler required (NumPy fallback is slower for dense models); Python, NumPy, SciPy and Pillow already required. The input must be the static flat CPU3D textured export with baked transforms, one triangle primitive per selected node, unique opaque un-tinted embedded base-color material and clamp TEXCOORD_0. It rejects transformed/animated/skinned/hierarchical files rather than silently using wrong coordinates; glass is not a valid selected layer, and transparent occluders are treated as opaque by the depth pass. No automatic chart generation on existing GLB, normal maps, PBR light recovery, motion or glass compositing. Use a fresh output path; the original is never overwritten. The report records the input/output hashes, per-module UV coverage, protected conflicting texels, camera warnings and time. Coverage is not geometric surface area.

## Minimal plan illustration

For an actual planar one-metre front panel at y=0, with a 128x128 orthographic picture, these coordinates illustrate the JSON schema. Replace with actual annotations and appropriate depth tolerance in the model's metres. Mask polygons list vertices in image pixels. The optional locked camera array is yaw/pitch/roll, log focal/log distance, target x/y/z; omit to fit from points. Do not reuse this example camera on unrelated images.

```json
{
  "modules": {"Panel": "paint"},
  "depth_tol": 0.003,
  "mask_feather": 5,
  "weight_full": 0.48,
  "max_blend": 0.85,
  "remove_light": 0.25,
  "match_color": 0.4,
  "views": [{
    "name": "front", "image": "front.png", "yaw": 0, "pitch": 0,
    "camera": [0,0,0,4.605170186,0,0,0,0],
    "model_points": {
      "TL": [-0.5,0,0.5], "TR": [0.5,0,0.5],
      "BL": [-0.5,0,-0.5], "BR": [0.5,0,-0.5],
      "top": [0,0,0.5], "bottom": [0,0,-0.5],
      "mid": [0,0,0], "left": [-0.25,0,0], "right": [0.25,0,0]
    },
    "pixels": {
      "TL": [14,14], "TR": [114,14], "BL": [14,114], "BR": [114,114],
      "top": [64,14], "bottom": [64,114], "mid": [64,64],
      "left": [39,64], "right": [89,64]
    },
    "hold": ["mid","left","right"],
    "masks": {"paint": {"include": [[[14,14],[114,14],[114,114],[14,114]]],
                         "exclude": []}}
  }]
}
```

Use `--landmarks` only if residual misregistration is actually visible and correspondences are reliable. The restricted correction uses smoothed local residuals with strength selected by leave-one-out training, then applies it only if at least three reserved observations improve mean miss by more than 5%; direct projection otherwise. Reserved-point selection is validation, not independent post-selection proof. No unrestricted piecewise warp of every part, no editing geometry by forcing texture landmarks. Reacquire or omit inconsistent imagery instead.

## Evidence and limits

Two original design trials (cartographer 171,168 triangles and lunar rover 90,576): richer fabric folds, seams, panel markings, and surface variation with unchanged geometry; face likeness and unsupported opposite-side surfaces remained limited. Unrestricted warp worsened held-out alignment; restricted warp approximately tied the direct projection across the whole models. Release code additionally rejects UV collisions; the trial face's shared/collapsed chart was unsuitable, so its original face texture was retained. Use direct projection first, not an automatic warp. Per-run diagnostics are not general accuracy or speed claims.
