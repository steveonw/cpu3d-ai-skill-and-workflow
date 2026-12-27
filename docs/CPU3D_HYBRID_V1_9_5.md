# CPU3D Hybrid v1.9.5 — Portability

2026-12-27. Built on the released v1.9.4, including ChatGPT's two fixes. No new modeling features, and `raster.cpp` and `raster_uv.cpp` are unchanged.

## Why

steveonw's rule: the skill must finish the job by itself. If every model needs a trip to Blender, the skill has no point.

Basic parts/loft and previews require Python 3.10+, NumPy, SciPy and Pillow. VTK remains required for carving/joining, and advanced FastCut requires GEOS via system or Shapely. Blender is not required; external interoperability checks remain optional.

| Missing on the machine | Before | Now |
|---|---|---|
| C++ compiler | No pictures, so the AI could not see its model | NumPy draws the same picture, in 1 to 3 seconds instead of 0.2 to 0.3 |
| System GEOS library | No panels or cutouts from FastCut, and Linux only | Flat panels and separate through-holes always work. Recesses and engraved letters use the copy of GEOS inside the Python package shapely |
| ffmpeg | The orbit video stopped with an error | Animated GIF |

`python scripts/stable/portable.py` shows what a machine has.

## Files

| File | Change |
|---|---|
| `scripts/stable/portable.py` | New. Finds a compiler, GEOS and ffmpeg, and picks the substitute. |
| `scripts/stable/soft_raster.py` | New. Both drawing engines in NumPy. |
| `scripts/stable/native.py`, `preview.py`, `preview_uv.py`, `fastcut.py` | Use portable.py. |
| `scripts/stable/hard_surface_kit.py` | Panels without GEOS. Holes that touch each other or the edge are refused on that route. |
| `scripts/stable/parts.py` | Extremely thin triangles get a proper normal. Before, some exports failed the strict glTF checker. |
| `scripts/stable/smoke_finish.py` | Tests for the above. |
| `requirements.txt` | Adds shapely. |
| `SKILL.md`, `README.md` and guides | What is required and what is optional. Version. |

## Claude’s original tests (reported by contributor)

- **Pictures:** both engines compared on models with 3,408, 45,222 and 125,572 triangles. Two were identical; the textured one was within 1 of 255.
- **Empty machine:** Python 3.12 in a slim Linux container, no compiler, GEOS, ffmpeg or Blender. With only NumPy, SciPy and Pillow, the finishing, photo check, orientation, UV, texture and preview tests passed. After `pip install shapely vtk`, the hard surface, four methods and original smokes passed too. This ran just before the merge with the released v1.9.4.
- **Old scripts:** an earlier jeep script gives the same parts and triangle counts, and its strict glTF checker errors went from 216 to 0.

## Independent release verification

ChatGPT repeated the seven core smoke tests on Linux with the installed base and corrected patch; all passed. C++ and NumPy UV self-tests passed; photo-check also passed without a compiler. Forced missing system GEOS: separate through-hole plate passed and unsupported recess failed explicitly. The no-FFmpeg branch produced a three-frame GIF in a controlled dependency-absence test. CLI previews accurately label the actual backend and video filename. Shapely-bundled GEOS and Windows/macOS are not independently verified.

## Limits

- Not run on Windows or Mac. The code has routes for both, but nobody has tried them yet.
- Local SDF carving still needs VTK, which pip installs.
- inspect_views.py still uses the separate CPU3D engine, and falls back to the normal preview without it.
