# construction_reuse — Planning / geometry reuse / optional

**Operation:** Cache immutable local meshes by complete geometry keys, independently vary proper transform and uniform material color, share buffer/accessor payloads in normal static GLB.
**Look for it when:** Separate immutable local geometry from named rigid placements, reuse a template across independent assets and regenerate only changed shape keys.
**Returns / produces:** Immutable Mesh and independently named Instance records; shared static GLB; optional baked arrays.
**Limits / fallback:** Geometry key includes all constructor inputs, baked color, resolution, fit scopes. Uniform tint independent only when Mesh.c is None; no UV/skin/animation/transparency or arbitrary material features in shared exporter. Use parts/textured exporters where needed; do not confuse storage with render savings.
**Transfer ideas:** One leg template for a beetle or chair, lantern globes at different positions/scales, repeated stall and NPC components. Reuse alone does not optimize rendering.
**Read:** `scripts/stable/construction_reuse.py`; `references/construction-planning.md`

```python
ReuseBank.template(self, signatures, component, build, counts=None)
ReuseBank.instance(self, plan, component, build, *, signatures=None, frames=None, scale=(1, 1, 1), color=(255, 255, 255), counts=None)
ReuseBank.bake(self, namespace, instance, counts=None)
ReuseBank.prune(self, namespace, active_names)
export_shared(path, instances, *, share=True)
Mesh (class; inspect constructor/fields)
Instance (class; inspect constructor/fields)
ReuseBank(self)
```

**Adjacent candidates:** `construction_plan`, `finish`, `fit_points`, `hard_surface_kit`, `motion_adaptive`, `motion_primitives`, `multi_camera`, `orientation`, `parts`, `portable`, `preview`, `textured`.

**Runnable optional fixtures:** [local_reuse.py](../examples/local_reuse.py)

