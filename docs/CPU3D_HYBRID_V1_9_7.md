# CPU3D Hybrid v1.9.7 — Research-guided local geometry

2026-12-27. A workflow refinement on v1.9.6, not a fifth construction engine. The stable four methods, the original Studio CPU renderer, source-preserving optional skin join, existing character/UV/three-point tools, photo checks and two-repair limit remain intact. The exporter version stamp is updated; no geometry or renderer algorithm changed.

## Promote

- When consequential anatomy, a mechanism or an attachment is uncertain, consult targeted credible photographic/technical references rather than guessing or generating endless views. Lock the subject's master for identity and proportions; document source links and decisions. Population dimensions are plausibility guides, not exact reconstruction.
- Prefer ordinary perpendicular rings in a local frame. Tilt selectively for genuinely curved/oblique transitions; use a second registered section family only when one cannot recover important shape. These are optional applications of the existing loft/carve tools.
- For a continuous joint, prefer a carrier spanning the transition, preserving digits and good neighboring parts; use selective source-backed skin join only if appropriate. Inspect wrist/palm, head/neck/collar and ankle/foot close-ups with matched clay/color cameras, both profiles and obliques; add heel, dorsal and sole where useful. Correct significant defects within the existing two-round maximum.

## Evidence (private test assets; no private models or imagery published)

**Standalone forearm/wrist:** same normalized frame and 0.75 mm join resolution; all three exports contained 100,000 triangles, with valid indices and no zero-area faces. Original wrist width 49.65 mm, Claude plan 62.54 mm, continuous carrier 48.00 mm. Join times 10.14, 21.20 and 10.39 s respectively (continuous carrier generation 0.63 s). The carrier retained our original digit geometry. Visual wrist quality improved in the full character, but its initial neck and feet were still disproportionately rounded. Section-slope diagnostics depend on sample phase and decimation; not anatomical validation.

**Normal vs tilted ring experiment:** same character, contour schedules, targeted calf/toes, pose, scale and cameras; 8 CPU affinity. Normal rings were approximately as useful in this case. Timing is geometry-only single-run subtotal, not a renderer benchmark or statistical speed result.

| Variant | Geometry time (approx. s) | Forefoot top sample (mm) | Medial arch sample (mm) | Lateral arch sample (mm) |
| --- | ---: | ---: | ---: | ---: |
| Adaptive Y tilted | 20.8 | 25.88 | 17.53 | 12.59 |
| Adaptive Y normal | 19.8 | 25.88 | 17.30 | 12.33 |
| Hybrid XY tilted | 28.6 | 25.94 | 16.59 | 6.73 |
| Hybrid XY normal | 26.2 | 25.94 | 16.54 | 6.68 |

All four final character exports: 929,744 triangles, zero degenerate triangles. Compared with the initial continuous carrier, the new normal-ring profiles reduced forefoot height at the diagnostic sample from 73.33 mm to about 26 mm; collar protrusions were reduced. The normal single-axis neck and normal two-axis foot were reasonable local choices, not universal winners. Axis labels are local to the test.

**Research-guided feet:** previous normal XY versus anatomically informed local research, same character/pose, 8 CPU affinity. One camera repair narrowed an over-wide first pass, extended toe roots, lowered lateral arch and softened dorsal relief.

| Diagnostic | Previous | Research-guided |
| --- | ---: | ---: |
| Foot length (mm) | 252.58 | 254.63 |
| Max width (mm) | 96.42 | 98.11 |
| Heel width sample (mm) | 62.78 | 64.31 |
| Medial arch sample (mm) | 16.54 | 23.97 |
| Lateral arch sample (mm) | 6.68 | 7.63 |
| Full-model triangles | 929,744 | 959,744 |

The final research build took about 30 seconds of local geometry work (ring generation, secondary-field fusion, join and relief), not end-to-end AI or render time. Both foot modules changed; eleven unrelated module accessor arrays including wrists and neck were verified unchanged. Valid finite meshes, zero invalid indices/degenerate triangles. Actual export was inspected with shaded/clay close-ups and a 96-frame orbit. Ankle and arch landmarks improved, but some toe joins still look angular; the earlier toe transition was smoother. Do not freeze this character-specific foot mesh or its numeric dimensions as a universal template. The workflow, not the experimental foot recipe, is promoted.

Research sources consulted during the foot test:
- [TeachMeAnatomy: foot arches](https://teachmeanatomy.info/lower-limb/misc/foot-arches/) — unequal longitudinal arches and transverse curvature.
- [Taiwanese adult foot shape classification using 3D scanning data](https://www.researchgate.net/publication/272713369_Taiwanese_adult_foot_shape_classification_using_3D_scanning_data) — population ratios and medial/lateral ball station plausibility only.
- [Surface anatomy of lower limb](https://medical.mu.edu.iq/wp-content/uploads/2021/10/surface-anatomy-of-lower-limb.pdf#page=17) — malleoli, Achilles and tendons.
- [Dorsal topography](https://www.myfootshop.com/blogs/articles/dp-foot-mod-topography-labeled) and [plantar topography](https://www.myfootshop.com/blogs/articles/plantar-foot-mod-topography-labeled) — visible anatomy and staggered ball positions.

## Validation and boundaries

Personal skill validation, four-method smoke, and skin-join smoke passed on the installed v1.9.7 files. Production scripts unchanged apart from GLB generator version metadata. No Blender, GemPy, VTK-m, or new dependency is required. No new default multi-axis field solver, medical validation, automatic foot template, rigging or printability claim. Experimental adaptive/multi-axis research is not promoted as a mandatory engine or numeric gate. Keep Combined Renderer 1.0 separate and unchanged; nested transparency remains a deferred renderer issue.

Use [the targeted research guide](../references/research-and-joint-repair.md), [multi-view rings](../references/multi-view-rings.md), [character workflow](../references/character-workflow.md) and [the previous release](CPU3D_HYBRID_V1_9_6.md).
