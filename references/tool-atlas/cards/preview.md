# preview — Inspection / core

**Operation:** Draw actual GLB vertex colors via original cheap CPU orbit rasterizer.
**Look for it when:** Render actual GLB stills and orbit with CPU raster
**Returns / produces:** Stills and video
**Limits / fallback:** Default vertex-color raster; NumPy fallback; not full PBR
**Transfer ideas:** Fast visual passes for geometry and shape; sparse meshes can hide painted labels, never treat absence as geometry failure.
**Read:** `scripts/stable/preview.py`; `references/camera-and-environment.md`

```python
main()
read_glb(src)
```

**Practical notes:** Default CLI outputs hero.png, side.png, rear.png, clay.png and turntable.mp4 (or fallback GIF), plus audit.json. Avoid looking for orbit.mp4: rename/copy the actual returned orbit_file when a delivery requires that filename. Use --frames 0 for stills-only; --yaw/--pitch set hero orientation. For matched view comparisons choose consistent scale and neutral lighting.

CLI example from skill root:
```sh
python scripts/stable/preview.py model.glb --out preview --frames 72
```

**Adjacent candidates:** `construction_reuse`, `finish`, `multi_camera`, `parts`, `portable`, `reference_fit`, `textured`.

