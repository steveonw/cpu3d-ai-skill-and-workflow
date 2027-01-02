# soft_raster — Rendering / backend

**Operation:** Software fallback for drawing/texture without compiled backend.
**Look for it when:** Drawing fallback without compiler
**Returns / produces:** Raster image buffers
**Limits / fallback:** Internal; prefer preview or preview_uv
**Transfer ideas:** Use documented previews rather than calling internal raster primitives unnecessarily.
**Read:** `scripts/stable/soft_raster.py`; `references/camera-and-environment.md`

```python
draw(q, f, shape, colors=None)
Textures.draw(s, q, f, shape, tint, uv, tex, light, back)
```

**Adjacent candidates:** .

