# native — Rendering / backend

**Operation:** Internal original native raster interface; reuse loaded renderer as appropriate.
**Look for it when:** Original CPU raster wrapper
**Returns / produces:** Raster image buffers
**Limits / fallback:** Not authoring tool; prefer preview or multi_camera
**Transfer ideas:** Use via preview/multi_camera; not a subject-specific authoring tool.
**Read:** `scripts/stable/native.py`; `references/camera-and-environment.md`

```python
Raster(self)
```

**Adjacent candidates:** `inspect_views`, `multi_camera`, `visibility_map`.

