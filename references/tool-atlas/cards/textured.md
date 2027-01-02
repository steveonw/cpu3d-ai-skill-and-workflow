# textured — Appearance / optional

**Operation:** Export named mesh groups plus UV charts/images in a GLB; track texture coverage and intended wrap.
**Look for it when:** Combine embedded UV texture charts with named colored parts
**Returns / produces:** Embedded-texture GLB
**Limits / fallback:** Unique clamp charts for labels; repeat only as intended
**Transfer ideas:** Low-poly label, paint, grain, fabric or chart. Use existing texture-preserving exporter rather than share-only exporter for UV details.
**Read:** `scripts/stable/textured.py`; `references/uv-material-finishing.md`

```python
Textured.image(s, key, picture, wrap='repeat')
Textured.add(s, name, p, f, uv, image, n=None, rough=0.8, metal=0.0, tint=(255, 255, 255))
Textured.export(s, path, groups=None)
uv_report(p, f, uv, pixels, repeat=True)
front_chart(p, f, rect, back_from=0.0, n=None)
```

**Adjacent candidates:** `construction_reuse`, `finish`, `lettering`, `multi_camera`, `parts`, `portable`, `preview`, `preview_uv`, `texture_multiview`, `uv_local`.

**Runnable optional fixtures:** [texture_label.py](../examples/texture_label.py)

