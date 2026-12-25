# CPU3D Hybrid v1.2 workflow

The CPU construction engine and original Studio CPU rasterizer remain frozen. This is an AI operating procedure layered on the existing tools.

```mermaid
flowchart TD
    A[Prompt and accepted visual anchor] --> B[Named module plan and proportions]
    B --> C[Simple parts and continuous forms]
    B --> D[Flag difficult modules]
    D --> E[Two or three targeted views where useful]
    E --> F[Fit geometry to local landmarks and sections]
    C --> G[Assemble editable named GLB]
    F --> G
    G --> H[Render actual export and inspect both 45-degree views]
    H --> I{Material defect found?}
    I -->|Yes| J[One targeted repair; preserve other modules]
    J --> K[Repeat matched camera checks]
    I -->|No| L[Deliver model and previews]
    K --> L
```

1. **Design anchor**: obtain and inspect at least one consistent reference before artistic construction. Generated images are design hypotheses, not calibrated measurements.
2. **Parts plan**: identify shared scale, pose, interfaces, attachment points, negative spaces, and difficult regions. Assign readable module names.
3. **Construct**: use parts first, lofts for continuity, FastCut for suitable profiles and original SDF for difficult 3D shape. Picture lofting supplies reference-derived sections to existing tools, not a fifth engine. Use local reference silhouettes/profile depth and matching landmarks; apply color separately. Preserve the accepted source.
4. **Assemble**: export named meshes as GLB; retain authoring files if useful. Avoid unnecessary global mesh density.
5. **Inspect**: use standard CPU Studio hero/turntable. For complex parts, inspect actual-export front, both ±45°, profiles and further views as appropriate, including interactions and interfaces. Use neutral geometry to separate paint from shape. Report occlusion or inspection limitations.
6. **Repair**: make one bounded correction pass to the affected modules, recheck the same cameras, and preserve original/last valid versions. Do not chase arbitrary numerical gates. If calibrated evidence is explicitly required, use the separate historical lab and preserve its existing gates.
7. **Deliver**: actual model, hero, turntable if useful, reference assumptions, camera observations and unresolved limitations. Label comparisons as design-target agreement unless independent metric evidence exists.

**Example requests:** a human head and hands might need close profiles and palm views; a boot needs width and toe/heel depth; a mechanical vent needs opening and recess geometry; a chair leg normally needs no additional picture. For a scene, one whole-scene image may anchor layout and additional targeted images resolve important actors or interactions.

Read [SKILL.md](SKILL.md) for the exact agent instructions and [local multi-view](references/local-multi-view.md) for practical details. No specialized 3D neural model is required; the assistant authors design-specific geometry using the utilities. A successful visual preview is not a topology, printability, rigging or measured-accuracy certificate.
