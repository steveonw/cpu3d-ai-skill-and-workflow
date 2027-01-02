# garment_drape — Character / optional

**Operation:** Sample supported open cloth-like radial panels over a carrier, respecting radial outline and supported region.
**Look for it when:** Drape supported garment panels over shoulders or waist
**Returns / produces:** Garment panels and diagnostic information
**Limits / fallback:** VTK; geometric supported drape, not cloth dynamics; inspect carrier
**Transfer ideas:** Loose banner draped over a curved machine, canopy shroud, apron or garment; static supported geometry not cloth dynamics.
**Read:** `scripts/stable/garment_drape.py`; `references/character-anatomy-and-drape.md`

```python
RadialSupport(self, vertices, faces, center=(0, 0))
build_drape(support, theta, z, minimum_radius, clearance=0.01, thickness=0.0015, inward_relax=0.006, fold_amplitude=0.006, fold_count=12, smoothing=(1.2, 1.6), passes=5)
check_drape(support, inner)
```

**Adjacent candidates:** `character_refine`, `cover`, `face_kit`, `fit_points`, `hair_locks`, `multi_camera`, `skin_join`, `spatial_inspect`.

