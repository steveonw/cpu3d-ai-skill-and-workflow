# lettering — Appearance / optional

**Operation:** Build real text geometry or texture, from authored content or readable reference crop; map wrapped or engraved markings.
**Look for it when:** Add genuine lettering from photo box, wrapped or engraved
**Returns / produces:** Text mesh or texture label
**Limits / fallback:** Read actual text; never invent unreadable characters
**Transfer ideas:** Control plate, flag, cloth tag, instrument scale, tire lettering. Use texture for cheap fine paint; don't invent illegible text.
**Read:** `scripts/stable/lettering.py`; `references/lettering.md`

```python
from_photo(text, box, camera, surface, side, fallback=None, **k)
add_text(text, color, **k)
add_engraved(text, color, fill=None, *, panel_width, panel_height, thickness, cut, **k)
label_image(text, width, height, color, background, pixels_per_unit=600, margin=0.08, border=0.0, **k)
text_geo(text, *, height=None, width=None, center=(0, 0, 0), side=None, right=None, up=None, turn=0.0, surface=None, cylinder=None, arc=None, depth=None, note=None, **look)
quad(width, height, center, offset=0.001, **place)
```

**Practical notes:** For existing flat front support with known author-space surface point, add_text('WORD', (25,25,25), height=.006, center=(0,-.03,.04), side='front', exact=True) places true glyphs in the current group. surface= is for projecting onto a named carrier when needed; inspect offset/occlusion. For fine markings on sparse meshes use label_image + quad + Textured and preview_uv.

**Adjacent candidates:** `fastcut`, `finish`, `fit_points`, `hard_surface_kit`, `photo_check`, `preview_uv`, `reference_fit`, `texture_multiview`, `textured`, `uv_local`.

**Runnable optional fixtures:** [texture_label.py](../examples/texture_label.py)

