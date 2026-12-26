# UV and material finishing (v1.4)

Surface finish is a fifth production capability, not a fifth construction engine. Parts, cross-section lofts, FastCut and local SDF remain the geometry methods. Decide which features must change silhouette, relief, depth, separation or contact; build those first. Color, fine grain, freckles, fabric knit, paint markings and similar surface details belong in texture/materials.

## Choose a local mapping technique

- Simple primitive or loft: retain its angular/height or cross-section parameterization for cylindrical, radial or planar UVs; duplicate seam vertices when required and preserve their normals. Procedural repeat textures are useful for wood/cloth/hair/leather.
- Face mask or local sculpt: use frontal landmark contours and profile depth to define actual relief; evaluate image coordinates on that surface. Use compatible reference features from the locked master-derived shots, protect eyes/brow/lip geometry, feather a frontal texture toward consistent side skin rather than abruptly projecting it onto rear geometry. Exclude reference background/hair from skin charts; avoid copying cast shadows or baked highlights when feasible. A colored eye patch is not a rigged eyeball.
- Flat, spread-finger hand: segment the palm outline or trace individual digits and web gaps, use side view for rounded thickness and local carve/loft; preserve the standalone neutral module, project compatible palm and dorsal details before rigidly posing the finished module into the wrist. If views disagree, use neutral skin on uncertain sides. Add meaningful nail geometry if necessary.
- Complex assembly: apply detail charts to individual named modules, preserving editability. Bake/projection is appearance, not recovered 3D. Don't use one flat image as a substitute for an actual object.

## Hybrid local chart transfer (optional)
- Set final local UV coordinates with an ordinary loft, planar, radial or authored chart. Match useful features between that chart and the master-derived source image; these are (u,v) and source image (x,y) coordinates, not physical 3D points.
- Use an inverse piecewise affine warp of reference pixels to the existing UV chart, rather than warping the 3D geometry. scripts/stable/uv_local.py provides the CPU helper. Keep landmark targets distinct, non-collinear and distributed across the feature; reject invalid inputs. A source mask excludes hair/background/occluders. Feather the valid patch into a base texture at boundaries; outside covered areas use the compatible base, not extrapolation. Inspect both obliques and clay.
- For hands, build/sculpt in the neutral flat pose, map palm and dorsal charts there, then rotate the textured module with its three-point frame; do not reproject a palm-forward photo onto a side-posed hand. Same principle applies to masks, clothing panels and moving accessories.
- Iona paired two 640x640 charts (7 interleaved warm runs): projection 0.475 s, hybrid 0.390 s (18.0% lower); 33 authored input-landmark residual 9.308 to 2.846 px. These are chart-specific, in-sample measurements, not held-out likeness or whole-build speed. No automatic global unwrap or independent geometry recovery was tested.

## Export and inspect

1. Establish actual local geometry and finalize mesh reduction/repair before generating final UVs. If a later camera check changes geometry, refresh affected UVs from the original reference/landmarks. Retain source geometry, textures and chart/attachment data in the replay bundle if useful.
2. The stock parts exporter writes vertex colors. For textures, use a compatible glTF exporter or task-specific authoring script that really writes TEXCOORD_0, embedded base-color image and assigned material/sampler. Verify finite UVs, index bounds, decoded image and material assignments; preserve node transforms and named parts. Do not promise general automated unwrapping, calibrated multiview projection, rigging, or PBR completeness.
3. The original Studio preview remains default for actual-export inspection; it samples image color at vertices, so dense image detail may be lost. When fine appearance matters, also use an available renderer supporting perspective-correct per-pixel UV sampling (e.g. a compatible external CPU renderer) and clearly label the renderer. Do not install or promote an experimental renderer without instruction.
4. Compare direct, ±45-degree and profile views with a clay/neutral version where paint could hide faults. Check silhouette, physical recesses, attachment, seams and color stretch, then correct affected modules in one bounded pass. Keep the better valid export with limitations. No fixed image count or accuracy gate.

The demonstrated method is local, authored and CPU geometry-based. High-quality general UV unwrapping, seamless automatic multi-view blending, normal/tangent maps, animation and print certification are separate work; do not infer these from a successful static model.
