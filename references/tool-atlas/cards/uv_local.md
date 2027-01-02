# uv_local — Appearance / optional

**Operation:** Use compatible landmark correspondences to warp a local chart.
**Look for it when:** Warp a local texture chart with compatible landmarks
**Returns / produces:** Local texture chart
**Limits / fallback:** Visible corresponding landmarks; no global unwrap
**Transfer ideas:** Label on a flat low-poly enclosure, picture of a painted shield, face island; not generic unwrap or metric reconstruction.
**Read:** `scripts/stable/uv_local.py`; `references/uv-material-finishing.md`

```python
warp_map(U, V, uv, xy)
texture_chart(rgb, uv, xy, mask, base, width=640, height=640, feather=18)
```

**Adjacent candidates:** `lettering`, `preview_uv`, `texture_multiview`, `textured`.

