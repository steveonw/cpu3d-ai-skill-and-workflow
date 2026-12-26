# CPU3D Hybrid v1.3 workflow

The four-method CPU geometry engine and original Studio CPU rasterizer remain frozen. v1.3 is the AI operating procedure: master references, parts first, local sculpting, UV/material finishing, and actual camera inspection.

```mermaid
flowchart TD
    A[Prompt or supplied art: lock master reference] --> B[Named parts plan, scale and attachments]
    B --> C[Build primary parts and cross-section lofts]
    C --> D[FastCut planar details as useful]
    D --> E{Difficult local shape?}
    E -->|Yes| F[Master-derived construction-pose references]
    F --> G[Local loft, sculpt or bounded SDF carve]
    E -->|No| H[Assemble named geometry]
    G --> H
    H --> I[UV and material finishing]
    I --> J[Inspect actual GLB, clay and both 45-degree views]
    J --> K{Consequential defect?}
    K -->|Yes| L[Bounded targeted repair and refresh affected UVs]
    L --> M[Recheck matched cameras]
    K -->|No| N[Deliver model, previews and limitations]
    M --> N
```

1. **Design anchor**: obtain at least one inspected master; attach it to each derived reference. Preserve accepted bytes.
2. **Parts plan**: identify shared scale, pose, interfaces, negative spaces and difficult modules. Build primary masses with parts first; use lofts for continuity and FastCut for suitable planar/relief details.
3. **Local sculpt**: for consequential ambiguity, request multiple useful master-derived views. Two or three are a starting point, not a maximum. Neutral construction poses (face hair back, hand flat with fingers spread; palm/back/side) expose shape; use matching landmarks and side depth; pose or fit the part back to the master. Use bounded local SDF where simpler methods do not suffice.
4. **Compose and finish**: retain named editable geometry, then map UVs or procedural materials to fitted surfaces. Real geometry carries silhouette, thickness, separation and physical relief; texture carries color and fine detail. UV is a surface capability, not a fifth geometry engine. The stock parts exporter remains vertex-color based; use a suitable textured GLB exporter when needed.
5. **Inspect actual export**: keep original CPU Studio hero/turntable; inspect close front, left/right 45-degree, profiles and rear as useful. Use clay to reveal shape and a separately labeled compatible per-pixel UV renderer to inspect fine texture if necessary.
6. **Repair**: bounded local correction, additional useful master-derived references only when needed, refresh affected UV charts and recheck the same camera. Keep previous valid exports; no endless acquisition or perfection gates. The separate evidence-led route retains its historical gates.
7. **Deliver**: editable GLB, hero, useful turntable, assumptions, actual checks, known limitations. Generated references are not calibrated measurements.

See [SKILL.md](SKILL.md), [image plan](references/image-plan.md), [local multi-view](references/local-multi-view.md), [UV/material finishing](references/uv-material-finishing.md), and [v1.3 evidence and handoff](docs/CPU3D_HYBRID_V1_3.md). The assistant authors actual geometry; no single-command neural reconstruction, generic automatic UV unwrapping, rigging, printability or accuracy certification is implied.
