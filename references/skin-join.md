# Joining parts into one skin (v1.9.7.1)

For a body, animal, glove or soft toy that must be **one** smooth closed surface: a see-through skin, or shoulders without visible seams. It replaces the trip to Blender for this job. Needs VTK (`pip install vtk`), like local carving.

    parts.grp('Skin')
    parts.add(p,f,SKIN,'torso'); parts.add(p,f,SKIN,'arm'); parts.add(p,f,SKIN,'finger')     # closed parts that overlap
    import skin_join
    print(skin_join.join_group('Skin',SKIN,blend={'finger':.001,'toe':.001,'*':.012}, source_path='skin-source.npz'))

- `blend` is how softly parts flow together, in metres. About .01 to .02 for shoulders and hips, .001 for fingers and toes so that they stay apart.
- `step` is the detail size. The default is 1/700 of the largest side; a 1.8 m body needs about .0025 for good fingers.
- `triangles` is the budget, 60,000 by default. Use about 190,000 for a full body with fingers.
- The answer says how many separate `bodies` came out. More than 1 means that a part does not overlap its neighbor.
- Use a fresh source_path ending in .npz. The helper stores the exact original per-part positions, triangle indices, normals, colors and category labels before replacing the selected group; it refuses an existing backup. Keep the source/replay with the deliverable. For a pure trial, use join(pieces, ...) directly; it does not edit parts.GROUPS.
- Recover an individual original part from the backup with numpy.load(..., allow_pickle=False), using positions_0, faces_0, normals_0, colors_0 (and subsequent indices); metadata is JSON text. The original author axes are Z-up.
- Only the joined group changes. Vessels, clothes and other groups keep their exact geometry. Invalid input/output is rejected without replacing source geometry. A triangle budget is approximate if decimation would break closure.
- Blend depends on assembly order: enter torso/main masses first, then overlapping limb roots, fingertips/toes and small details last. Different strengths and order are not interchangeable. The v1.9.7.1 distance-band fix preserves the range required by later, wider blends, preventing the former truncation ridge in narrow-to-wide sequences. It does not make unequal-strength joins order-independent. Wider bands can increase temporary work or memory; keep blends local and use appropriately sized groups.
- Joining fills enclosed cavities, is single-color, and does not retain UVs or riggable individual parts. Never use for shells with required interior cavities, machine assemblies, or already textured parts. Check clearance for ALL enclosed organs and vessels, not only one group.

Skip it when separate named parts are fine, which is most models: joining removes the separate parts. It rounds away details smaller than the step. Open sheets are refused. When organs or vessels belong inside a skin, check that they do not stick out.
