# UV and material finishing (v1.3)

Surface finish is a fifth production capability, not a fifth construction engine. Parts, cross-section lofts, FastCut and local SDF remain the geometry methods. Decide which features must change silhouette, relief, depth, separation or contact; build those first. Color, fine grain, freckles, fabric knit, paint markings and similar surface details belong in texture/materials.

## Choose a local mapping technique

- Simple primitive or loft: retain its angular/height or cross-section parameterization for cylindrical, radial or planar UVs; duplicate seam vertices when required and preserve their normals. Procedural repeat textures are useful for wood/cloth/hair/leather.
- Face mask or local sculpt: use frontal landmark contours and profile depth to define actual relief; evaluate image coordinates on that surface. Use compatible reference features from the locked master-derived shots, protect eyes/brow/lip geometry, feather a frontal texture toward consistent side skin rather than abruptly projecting it onto rear geometry. Exclude reference background/hair from skin charts; avoid copying cast shadows or baked highlights when feasible. A colored eye patch is not a rigged eyeball.
- Flat, spread-finger hand: segment the palm outline or trace individual digits and web gaps, use side view for rounded thickness and local carve/loft; preserve the standalone neutral module, fit at the wrist and pose it, and then project compatible palm and dorsal details. If views disagree, use neutral skin on uncertain sides. Add meaningful nail geometry if necessary.
- Complex assembly: apply detail charts to individual named modules, preserving editability. Bake/projection is appearance, not recovered 3D. Don't use one flat image as a substitute for an actual object.

## Export and inspect

1. Establish actual local geometry and finalize mesh reduction/repair before generating final UVs. If a later camera check changes geometry, refresh affected UVs from the original reference/landmarks. Retain source geometry, textures and chart/attachment data in the replay bundle if useful.
2. The stock parts exporter writes vertex colors. For textures, use a compatible glTF exporter or task-specific authoring script that really writes TEXCOORD_0, embedded base-color image and assigned material/sampler. Verify finite UVs, index bounds, decoded image and material assignments; preserve node transforms and named parts. Do not promise general automated unwrapping, calibrated multiview projection, rigging, or PBR completeness.
3. The original Studio preview remains default for actual-export inspection; it samples image color at vertices, so dense image detail may be lost. When fine appearance matters, also use an available renderer supporting perspective-correct per-pixel UV sampling (e.g. a compatible external CPU renderer) and clearly label the renderer. Do not install or promote an experimental renderer without instruction.
4. Compare direct, ±45-degree and profile views with a clay/neutral version where paint could hide faults. Check silhouette, physical recesses, attachment, seams and color stretch, then correct affected modules in one bounded pass. Keep the better valid export with limitations. No fixed image count or accuracy gate.

The demonstrated method is local, authored and CPU geometry-based. High-quality general UV unwrapping, seamless automatic multi-view blending, normal/tangent maps, animation and print certification are separate work; do not infer these from a successful static model.
