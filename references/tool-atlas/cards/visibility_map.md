# visibility_map — Rendering / optional

**Operation:** Conservatively skip camera-frustum invisible submissions and exact reusable rigid-local opaque depth maps with validity checks.
**Look for it when:** Conservatively filter geometry submission to camera and cache opaque depth
**Returns / produces:** Submission decisions and optional map
**Limits / fallback:** Fail open; matching rigid camera/geometry; preserve complete world and contacts
**Transfer ideas:** Train, cabin or repeated moving set; keep world state complete. Camera and geometry must match, fail open for dynamic/transparent/uncertain parts.
**Read:** `scripts/stable/visibility_map.py`; `references/virtual-film-set.md`

```python
Camera.may_see(self, b, R=_ID, t=_ZERO)
VisibilityMap.build(cls, camera, vertices, faces, *, visibility_state, raster=None)
VisibilityMap.valid_for(self, camera, current_key)
submission(camera, b, R=_ID, t=_ZERO, *, visibility=None, current_key=None, direct_opaque=False)
relative_frame(owner_R, owner_t, object_R, object_t)
geometry_key(vertices, faces, visibility_state)
```

**Adjacent candidates:** `inspect_views`, `multi_camera`, `native`, `orientation`, `scene_assembly`.

