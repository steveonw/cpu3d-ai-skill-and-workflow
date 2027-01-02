# finish — Appearance/QC / optional

**Operation:** Assign named material behavior and optionally inspect transparency or loose groups. Look supplies approximate transparent preview.
**Look for it when:** Assign materials, bevel edges or identify floating parts
**Returns / produces:** Finished GLB and advisory gap checks
**Limits / fallback:** Inspect intentional overlap; no global watertightness guarantee
**Transfer ideas:** Verify a cup or clear specimen cover exposes contents; transparent visual approximation not full refraction or layered PBR.
**Read:** `scripts/stable/finish.py`; `references/finishing.md`

```python
apply(path, materials=None, cats=None, sizes=None)
export(path, materials=None, textured=None)
loose(path, ignore=(), cells=260, smallest=0.01, anchor='ground')
Look.draw(s, yaw, pitch, size=(960, 640), zoom=1.0, ss=2)
```

**Practical notes:** finish.export(path, materials={'part-name prefix':'paint','Brass*':'metal'}) preserves names and applies materials. Match case-insensitive substring or a wildcard; inspect matched names. Original Studio preview shows approximate vertex color, not PBR reflections. finish.py model.glb gives advisory loose-part checks.

CLI example from skill root:
```sh
python scripts/stable/finish.py model.glb --out look
```

**Adjacent candidates:** `construction_reuse`, `lettering`, `multi_camera`, `parts`, `portable`, `preview`, `preview_uv`, `textured`.

