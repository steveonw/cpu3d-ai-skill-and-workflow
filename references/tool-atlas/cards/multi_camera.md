# multi_camera — Inspection / optional

**Operation:** Single-loaded actual GLB orthographic named-angle and focus inspection; clay, unlit, shaded or mask modes, matched scale.
**Look for it when:** Inspect multiple orthographic views, clay and closeups from one load
**Returns / produces:** Named views and contact sheet
**Limits / fallback:** For perspective/interiors, use inspect_views if available
**Transfer ideas:** Reverse and underside closeups, joint silhouette, repairs in fixed view; cannot truly put camera inside a room.
**Read:** `scripts/stable/multi_camera.py`; `references/hard-surface-and-inspection.md`

```python
Camera.draw(self, yaw, pitch, scale, center=None, size=(960, 640), mode='shaded', pixel_origin=None)
Camera.stats(self)
contact_sheet(images, title='Studio CPU inspection', tile=(420, 280), cols=3)
Camera.fit_scale(self, size, views=VIEWS, center=None)
Camera.project(self, points, yaw, pitch, scale, center=None, size=(960, 640), pixel_origin=None)
```

**Practical notes:** Run python scripts/stable/multi_camera.py model.glb --out inspect --camera underside 30 -65 to add a lower camera to default views; --only-custom omits defaults. Output sheet.png and report.json. Focus is in glTF world coordinates. Use preview for turntable only if needed.

CLI example from skill root:
```sh
python scripts/stable/multi_camera.py model.glb --out inspect
```

**Adjacent candidates:** `construction_reuse`, `cover`, `finish`, `garment_drape`, `inspect_views`, `native`, `parts`, `portable`, `preview`, `preview_uv`, `reference_fit`, `spatial_inspect`, `textured`, `visibility_map`.

