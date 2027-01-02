# preview_uv — Inspection / optional

**Operation:** Read actual embedded base-color textures per pixel; use matched projection where testing lettering or paint.
**Look for it when:** Inspect embedded texture detail per pixel
**Returns / produces:** Per-pixel previews
**Limits / fallback:** Label alternate renderer; NumPy fallback
**Transfer ideas:** 12-triangle label invisible in vertex-sampled preview but clear per-pixel; don't subdivide unchanged geometry to repair a renderer limitation.
**Read:** `scripts/stable/preview_uv.py`; `references/uv-material-finishing.md`

```python
main()
Scene.draw(s, yaw, pitch, w, h, mode='shaded', ss=2, zoom=1.0, focus=(0, 0, 0))
Scene(s, path)
RasterUV(s, images=())
```

CLI example from skill root:
```sh
python scripts/stable/preview_uv.py model.glb --out preview --frames 72
```

**Adjacent candidates:** `finish`, `lettering`, `multi_camera`, `texture_multiview`, `textured`, `uv_local`.

**Runnable optional fixtures:** [texture_label.py](../examples/texture_label.py)

