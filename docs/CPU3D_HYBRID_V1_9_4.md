# CPU3D Hybrid v1.9.4 — Finishing

2026-12-27. Three small additions, chosen by steveonw from a longer wishlist. Nothing is replaced, and existing build scripts give the same shapes as before.

| Addition | What it does |
|---|---|
| Materials | `finish.export` marks parts as glass, metal, rubber, wood, cloth and so on. Glass is see-through. |
| Rounded edges | `bevel=` on `add_box` and `add_prism`. |
| Loose parts | `finish.py model.glb` lists pieces that float, with the gap and the direction to move them. |

## Files

| File | Change |
|---|---|
| `scripts/stable/finish.py` | New. Materials, see-through pictures, loose-parts check. |
| `scripts/stable/smoke_finish.py` | New. Its test. |
| `references/finishing.md` | New. The guide. |
| `scripts/stable/hard_surface_kit.py` | `bevel` option, off by default; `rounded_box_geo` and `rounded_prism_geo`. |
| `scripts/stable/parts.py` | Remembers the category of each piece, so a wheel can be rubber and metal. Version label. |
| `SKILL.md` and guides | One route line, one step, version. |

## Loose-parts check on earlier models

| Model | Loose pieces | Largest gap |
|---|---:|---:|
| Jeep, Opus | 1 | 3 cm |
| Jeep, Sonnet with v1.9.2 | 0 | none |
| Jeep, Haiku with v1.9.2 | 7 | 9 cm |
| Jeep, Haiku with v1.8 | 9 | 6 cm |
| Jeep, Terra | 6 | 14 cm |

Not every finding is a mistake: some are inferred parts that nobody would see. The check only reports; it does not block delivery.

## Limits

- Materials set how a surface behaves. They do not add wood grain or fabric weave; use textures for that.
- The see-through preview blends one layer of glass and has no reflections.
- Rounded edges are a single 45 degree cut with smooth shading, not a true curve.

Left out on purpose: a furniture kit, automatic reading of letters, and hinges.

## Independent candidate review (ChatGPT, 2026-12-27)

Two regression fixes: material presets now set alpha explicitly (including OPAQUE when changing glass to metal); the loose checker defaults to grounded components rather than exempting the largest body. Standalone flying/space assets can explicitly select --anchor largest. The diagnostic is optional and is not an acceptance gate.

All six smoke tests passed in a local copy: original raster, four methods, hard surface, photo check, lettering, and finishing with new glass-to-metal and floating-largest-body regressions.

A private master-reference cafe experiment used 94 named modules and 54,292 triangles, with 17 alpha-blended primitives and ten material presets. The same authoring script with bevels disabled exported 50,804 triangles: +3,488 (6.87%). Single local build/export measurements: sharp 1.506 s, finished 1.361 s (not evidence of a speedup). One detailed repair round corrected chair orientation, espresso machine feet, and plant support. Final ground diagnostic reported no loose components at its approximately 3.46 cm tolerance in 2.19 s; the isolated test with bottle 5 raised by 14 cm reported a 0.14 m gap to the shelf, move down, in 8.45 s. One earlier perturbation of a different bottle did not trigger (in a more crowded area). Peak process RSS was approximately 1.6 GiB for the lifted case; this is not a constant-memory or exact-contact test.

Inspection of actual exported GLB confirms the glass is see-through, text readable and furniture grounded; perspective/layered glass, physical refraction, reflections, wood grain and full PBR lighting were not evaluated. The original Studio renderer remains unchanged and renders the glass solid; the separately labeled finish.py preview is simple alpha compositing. No private assets or AI session traces are in the release patch. Approved by steveonw on 2026-12-27 as the stable v1.9.4 modeling release after review. Renderer runtime remains unchanged.
