# character_refine — Character / optional

**Operation:** Local anatomically motivated fields/patches for feature roots, facial relief, hand transition and wrist twist.
**Look for it when:** Refine palm, digit-root, face relief and wrist
**Returns / produces:** Local shape, field or face surface refinement
**Limits / fallback:** Inspect seams and anatomy; no auto-rigging
**Transfer ideas:** Flexible organic mascot, glove, sleeve transition; inspect contact and protect unaffected geometry.
**Read:** `scripts/stable/character_refine.py`; `references/character-anatomy-and-drape.md`

```python
front_relief(theta, z, features)
digit_root_union(palm, digits, xyz)
wrist_roll(points, angle_deg)
feathered_face(rgb, mask, x, y, base, angular_weight=1.0, shade_correction=0.0, feather_px=16.0, blur_px=15.0)
```

**Adjacent candidates:** `face_kit`, `garment_drape`, `hair_locks`, `skin_join`.

