# hair_locks — Character / optional

**Operation:** Construct strand groups, locks, broad hair volume, braid geometry and optional filler; visually inspect gaps.
**Look for it when:** Create broad hair volume, locks and woven braids
**Returns / produces:** Hair meshes and surface resources
**Limits / fallback:** Filling needs VTK; no strand simulation
**Transfer ideas:** Decorative rope, cloth fringe, fiber bundles if intersection acceptable. Braid may visibly approximate weaving yet strands intersect; not mechanical cable topology.
**Read:** `scripts/stable/hair_locks.py`; `references/hair-and-braids.md`

```python
HairVolume(self, rows, power=2.25)
lock(volume, points, width, profile=(0.4, 0.7, 0.9, 1, 1, 1, 0.9, 0.7, 0.3), depth=0.55, lift=0.0, flat_start=0.3, ridges=5, ridge=0.05, out=None, sides=48, step=0.0022, texture_length=0.12)
braid(centre, half_width, spacing=1.0, side=(1, 0, 0), phase=0.6, ridges=5, ridge=0.05, sides=48, step=0.0016, texture_length=0.12)
filling(pieces, scalp, keep, bounds, step=0.0024, join=0.008)
gaps(volume, pieces, keep, reach=0.007, count=6000)
```

**Adjacent candidates:** `character_refine`, `face_kit`, `garment_drape`, `skin_join`.

