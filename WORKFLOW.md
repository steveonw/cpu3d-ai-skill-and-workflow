# CPU3D Hybrid v1.5 workflow

The unchanged four-method CPU geometry engine and original Studio CPU rasterizer remain the foundation. v1.5 retains optional orientation metadata and local hybrid UV charts; adds integrated face, selective hand roots and supported drape as character patterns, without new acceptance gates.

```mermaid
flowchart TD
    A[Prompt or supplied art: lock master reference] --> B[Named parts, scale, interface and local O/F/U frames]
    B --> C[Build primary parts and cross-section lofts]
    C --> D[FastCut planar detail as useful]
    D --> E{Difficult local shape?}
    E -->|Yes| F[Master-derived neutral construction-pose views]
    F --> G[Local loft, sculpt or bounded SDF carve]
    E -->|No| H[Finish local geometry and UV/materials]
    G --> H
    H --> I[Rigid pose and attach named parts; drape loose garments where useful]
    I --> J[Inspect actual GLB, clay, profile and both 45-degree views]
    J --> K{Consequential defect?}
    K -->|Yes| L[Bounded targeted repair and refresh affected UVs]
    L --> M[Recheck matched cameras]
    K -->|No| N[Deliver model, previews and limitations]
    M --> N
```

1. **Design anchor**: inspect a locked master first; derive each optional local reference from it. Preserve accepted bytes. Avoid fixed image quotas and chained altered designs.
2. **Plan**: establish shared scale, pose, interfaces, negative spaces and named modules. For direction-sensitive modules or unknown roll, record three non-collinear O (origin/pivot), F (front), U (independent up) points in source and target frames. Use wider practical baselines for noisy estimates; right = up cross front. Author Z-up and -Y front; export once to glTF Y-up and +Z front. Known full transforms remain sufficient for simple modules.
3. **Build parts first, sculpt locally**: use parts, cross-section lofts, FastCut, or bounded local SDF as appropriate. Use enough compatible construction-pose views for difficult parts (hair-back face; flat spread-finger palm/dorsal/side hand). Build the shape in a neutral frame. For detailed characters, use continuous facial planes and compact relief; Hand E shaped palms and tapered digit roots with spatially limited smooth joins.
4. **Finish local surfaces, then pose**: geometry and topology first. Use ordinary UVs, procedural texture, or masked inverse landmark warp feathered into base material. Finish neutral modules before rigid rotation; preserve local UV coordinates and named module identity. Transform vertices or node only once. When face geometry is sound, recenter/feather its chart (not resculpt); apply reference-directed wrist roll about the pivot, not a fixed angle. Drape a loose cape over actual shoulder/body support with folds, clearance and thickness; this is not dynamic cloth. Store labeled anchors in metadata; separate optional guide geometry from clean export.
5. **Inspect actual export**: original Studio hero/turntable; inspect actual front, rear, profiles and both 45-degree views, target local frames when useful. Clay reveals shape; fine texture may require a separately labeled compatible per-pixel renderer. Inspect isolated exported modules if assembled surfaces are occluded; inspect contact in assembly.
6. **Repair**: one bounded consequential local correction, additional master-derived views only when useful, refresh affected UV charts and recheck same camera. Keep previous valid models; no perfection loop. Legacy evidence-led route retains its gates.
7. **Deliver**: editable GLB, hero, useful turntable, assumptions, actual camera checks, frame convention, limitations. Generated pictures are design evidence, not calibrated measurements.

See [SKILL.md](SKILL.md), [three-point orientation](references/three-point-orientation.md), [image plan](references/image-plan.md), [local multi-view](references/local-multi-view.md), [UV/material finishing](references/uv-material-finishing.md), and [character anatomy and drape](references/character-anatomy-and-drape.md), [v1.5 evidence and handoff](docs/CPU3D_HYBRID_V1_5.md), and [historical v1.4 evidence](docs/CPU3D_HYBRID_V1_4.md). The optional helpers `scripts/stable/orientation.py`, `scripts/stable/uv_local.py`, `scripts/stable/character_refine.py` and `scripts/stable/garment_drape.py` have standalone self-tests; none is a neural generator or automatic global unwrapping/reconstruction tool. Rigging, printability and metric accuracy require separate verification.
