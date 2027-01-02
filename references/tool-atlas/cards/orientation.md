# orientation — Planning / optional

**Operation:** Find proper rigid transform between explicit non-collinear O/F/U frames; transform point sets or GLB node transforms; convert axis conventions explicitly.
**Look for it when:** Align parts from known origin/front/up anchors
**Returns / produces:** Rigid transform and transformed points
**Limits / fallback:** Noncollinear anchors; preserve handedness; simple known transform if adequate
**Transfer ideas:** Belt pouch, tire belt, tool socket, tilted camera reference, boat fitting. A swinging bag needs a separate rotation policy, not just parent rotation.
**Read:** `scripts/stable/orientation.py`; `references/three-point-orientation.md`

```python
frame(origin, front=(0, 0, 1), up=(0, 1, 0), span=0.12)
rigid_transform(source, target)
transform_points(points, r, t)
node_transform(r, t)
author_to_gltf(points)
gltf_to_author(points)
```

**Adjacent candidates:** `construction_plan`, `construction_reuse`, `contact_steps`, `fit_points`, `inspect_views`, `motion_adaptive`, `motion_follow`, `motion_math`, `motion_rings`, `reference_fit`, `ring_fit`, `scene_assembly`, `visibility_map`.

