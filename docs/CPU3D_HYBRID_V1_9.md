# CPU3D Hybrid v1.9 — Hard-Surface and Inspection Update

2026-12-26. Stable artistic workflow, approved by the project creator.

## Why this release

DeepSeek independently ran v1.8 through OpenRouter in a Hugging Face environment, built a Jeep, and supplied reusable wheel, lathe, ring, rounded-profile and section helpers plus camera and documentation feedback. A subsequent original eight-wheel expedition truck experiment compared two implementations using the same locked reference, original Studio renderer and four original construction methods. Both received the same two bounded visual correction rounds; the combined build used reference-matched side landmarks, cached wheel geometry and a turned socket rather than SDF for the axisymmetric headlamps. SDF was retained for the irregular recessed winch housing. This is not an independent benchmark of two AI models.

## Experimental evidence (before promotion)

| Scoped measurement | v1.8 implementation control | Combined experimental workflow |
| --- | ---: | ---: |
| Warm geometry + GLB export median, 7 interleaved runs | 0.3981 s | 0.3336 s |
| Triangles | 101,382 | 78,834 |
| Named modules | 44 | 44 |
| Authored pieces | 860 | 977 |
| Identical wheel template regeneration vs reuse, 9 placements | 0.1264 s | 0.0851 s |
| Two headlamp sockets, SDF vs rotational lathe | 0.04801 s / 37,880 triangles | 0.00204 s / 1,400 triangles |
| Five matched views, repeated loads and native compile vs one load/compile | 2.1770 s | 0.5687 s |
| Fixed side approximate silhouette overlap | 84.38% | 85.23% |
| Seven fitted landmark/extent targets RMSE | 9.35 px | 1.34 px |

CPU-only geometry and standard preview; nine logical CPUs visible, OpenBLAS threads=1, requested VTK cap=8, no fixed affinity. Build time excludes AI authoring, image generation, initial runtime imports and repairs. Camera timing includes parse, compile, and draw, not file writes. Socket shapes serve a similar purpose but are not identical; this is a method-choice comparison, not a new carver performance claim. Silhouette mask derived from plain-background artwork is approximate and shadow-sensitive. Landmark targets were used for construction, so RMSE is in-sample agreement, not independent reconstruction accuracy. Whole silhouette gain is modest; major useful changes are cleaner rim/tread geometry, better fit and setup reuse. Initial actual-export camera inspection identified buried windshield, orange grille backing and wheelhouse daylight; two bounded repairs resolved consequential issues. No blind preference study. Glass is opaque painted shading, fine trim simplified, no PBR/rigging/print-readiness claims. Private artwork and GLBs are intentionally not distributed.

## Promoted functionality

- `scripts/stable/hard_surface_kit.py`: generalized geometry helpers based on DeepSeek's designs, including parameterized wheel templates, proper rigid placements, exact-axis lathe caps, torus, rounded FastCut profiles, angular lofts and padding helper. The production helper has safer parameterization/caps than the initial experimental Jeep-derived code; benchmark above is for the earlier controlled experiment, not a guaranteed production speedup.
- `scripts/stable/multi_camera.py`: one GLB read and one unchanged original Studio Raster, signed orthographic front/rear/profile/oblique views, zoom/focus, clay, report and contact sheet.
- `scripts/stable/reference_fit.py`: explicitly specified fixed orthographic camera, crop-local image points and optional silhouette/landmark overlay; no acceptance threshold.
- `scripts/stable/smoke_hard_surface.py`: targeted technical regression fixture for geometry, exact-axis caps, template reuse, FastCut plane mapping, SDF padding, GLB parse, identity overlay and preservation.
- [Hard-surface and inspection guide](../references/hard-surface-and-inspection.md) and [character task route](../references/character-workflow.md): shorter shared instructions while preserving the detailed character tools.

## Release verification

The unchanged four-method smoke passed; the new helper smoke passed with finite positions, valid indices, zero exactly-zero-area triangles, zero zero-length normals and identity synthetic mask IoU 1.0, landmark error 0.0 pixels. The new multi-camera path reopened the actual private 78,834-triangle/44-module truck and rendered nine views. These checks establish compatibility on the tested CPU environment; they are not artist-quality acceptance criteria. Existing parts.py, loft.py, fastcut.py, carve.py, raster.cpp and preview.py remain unchanged; orientation, registered rings, face, Hand E, drape, hair, texture and legacy tools retained. No new required gate, renderer feature, transparent material change, or fifth modeling engine.

Credits: project direction by steveonw, implementation and controlled experiment with ChatGPT; independent feedback/helpers from DeepSeek via OpenRouter/Hugging Face; retain prior contributions from Claude and other reviewers and alparn's original CPU3D work.
