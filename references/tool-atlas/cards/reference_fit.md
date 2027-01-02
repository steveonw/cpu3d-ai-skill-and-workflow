# reference_fit — Inspection / optional

**Operation:** Project into a locked orthographic or perspective camera and overlay reference observations on geometry.
**Look for it when:** Overlay actual GLB on locked drawing/photo camera
**Returns / produces:** Overlay and camera record
**Limits / fallback:** No metric certification; lock camera and inspect image
**Transfer ideas:** A diagram against a lamp profile, local mechanical contact alignment, or consistent character proportion views.
**Read:** `scripts/stable/reference_fit.py`; `references/hard-surface-and-inspection.md`

```python
solve_camera(model_points, pixels, size, center, extent, principal=None, focal_px=None, yaw=None, weights=None, tolerance=4.0)
fit_overlay(source, image, config, out, mask_path=None)
Perspective.record(self)
```

CLI example from skill root:
```sh
python scripts/stable/reference_fit.py model.glb master.png camera.json --out fit
```

**Adjacent candidates:** `fit_points`, `lettering`, `multi_camera`, `orientation`, `photo_check`, `preview`, `ring_fit`.

