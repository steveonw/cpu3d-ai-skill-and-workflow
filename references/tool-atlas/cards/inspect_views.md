# inspect_views — Inspection / optional

**Operation:** Read static GLB world meshes and use optional CPU3D perspective engine to frame named parts, inspect visibility and place arbitrary interior/low/rolled cameras.
**Look for it when:** Inspect actual GLB from interior, perspective or arbitrary camera
**Returns / produces:** Views and visibility diagnostics
**Limits / fallback:** Optional separate CPU3D Python engine; use multi_camera/preview otherwise
**Transfer ideas:** Camera under a roof, behind furniture or inside moving local set; first check free camera position; never delete a blocker just to pass a shot.
**Read:** `scripts/stable/inspect_views.py`; `references/camera-and-environment.md`

```python
main()
whole_view(lo, hi, side, aspect, fov=35, fill=1.1)
rooms(parts, eye)
read_parts(path)
load_engine(path)
```

CLI example from skill root:
```sh
python scripts/stable/inspect_views.py model.glb --out inspect_free --checks character --engine /path/to/cpu3d-phyon
```

**Adjacent candidates:** `multi_camera`, `native`, `orientation`, `scene_assembly`, `visibility_map`.

