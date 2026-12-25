# Fen — local multi-view construction experiment

**Date:** 2026-12-25. This isolated artistic experiment motivated the v1.2 workflow update. At test time the four-method skill and renderer were unchanged. No private reference images or geometry files are published here.

The baseline was an editable character constructed using a six-view generated turnaround. The experiment retained 24 named mesh groups byte-for-byte in their primitive data (including major clothing/body modules, hair cap and shoulder strap) and revised only the head/neck, hands, boots and hip pouch. Three generated detail views per category guided local cross-sections, profile depth, curved shapes, straps and buckles. They were interpretations of the same design, not calibrated photographs. After the first free-camera inspection caught a bulbous nose, one focused correction replaced the independent nose spheres with a continuous profile-guided surface. Both versions were rendered at 26 matched camera positions, plus 15 matched neutral-color camera checks per version, and 96-frame original Studio turntables.

| Dimension / agreement with generated design targets | Baseline | Local multi-view | Approx. target |
|---|---:|---:|---:|
| Face mean absolute profile-landmark deviation, model-scale mm (10 rows) | 8.356 | 0.226 | 0 |
| Pouch body depth / width | 1.354 | 0.647 | 0.481 |
| Boot length / height | 0.858 | 0.764 | 0.765 |
| Palm thickness / hand length | 0.252 | 0.222 | 0.270 |

These are approximate fits to the same manually selected synthetic design targets used in construction, **not independent accuracy, photogrammetry, or real-world mm precision**. The hands looked improved but palm thickness moved farther from the rough reference. The reduced pouch depth and boot shape were also visible in neutral geometry, not just color. Facial identity remained stylized; there are unresolved hairline, ear/eye relief, beard/neck transition, hand proportion and strap attachment limitations. Both hands remained single connected meshes; the face has a main connected component plus a tiny six-vertex island.

The mesh increased from 658,918 to 1,142,562 triangles (331,075 to 575,025 vertices; 47 to 49 groups). The original Studio CPU 1000 × 1000, 96-frame, eight-second turntable logged 8.125 s for the earlier asset and 14.005 s for the local-reference asset while other audit work ran. This is not a controlled speed or end-to-end generation benchmark. Local detail carries a cost.

The existing four-method smoke was rerun when v1.2 was adopted: six named modules, 15,452 triangles, successful export/preview, original source unchanged; PASS. No construction scripts or renderer changed in v1.2. The experiment supports adaptive local references and focused camera-guided repair, not requiring every part to have several pictures or restarting lengthy acceptance cycles.
