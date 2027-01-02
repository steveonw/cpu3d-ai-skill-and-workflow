# texture_multiview — Appearance / optional

**Operation:** Project multiple registered references onto existing unique static UV charts with visibility/confidence handling.
**Look for it when:** Project reference views onto existing unique static UV charts
**Returns / produces:** Textured GLB and projection diagnostics
**Limits / fallback:** Mask visibility; direct projection first; keep source; no geometry edits
**Transfer ideas:** Multi-sided painted housing, garment, vehicle panel or face; do not use as geometry repair.
**Read:** `scripts/stable/texture_multiview.py`; `references/multi-view-texture.md`

```python
run(model, plan, output, landmarks=False)
choose_registration(control, target, size)
```

CLI example from skill root:
```sh
python scripts/stable/texture_multiview.py model.glb plan.json --out projected.glb
```

**Adjacent candidates:** `lettering`, `preview_uv`, `textured`, `uv_local`.

