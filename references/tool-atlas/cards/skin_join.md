# skin_join — Character / optional

**Operation:** Join selected closed overlapping solids into one smooth outer skin; retain original source arrays.
**Look for it when:** Blend selected overlapping closed parts into continuous skin
**Returns / produces:** Joined mesh and optionally preserved source
**Limits / fallback:** VTK; preserve source before UV, keep parts separate if not needed
**Transfer ideas:** Blend a mascot limb root or smooth external manifold junction; not hollow bore/pressure fitting or exact sharp interface.
**Read:** `scripts/stable/skin_join.py`; `references/skin-join.md`

```python
join(pieces, blend=0.006, step=None, triangles=60000)
join_group(name, color, blend=0.006, step=None, triangles=60000, *, source_path)
```

**Adjacent candidates:** `carve`, `character_refine`, `face_kit`, `garment_drape`, `hair_locks`, `loft`.

