# construction_plan — Planning / optional

**Operation:** Represent named local geometry, visual questions, anchors, world rotations and scoped dependencies. Diff snapshots and isolate shape rebuilds from pose changes.
**Look for it when:** Record named parts and meaningful visual questions; scope repairs to affected fit dependencies
**Returns / produces:** Exact keys, change/pose/keep information, sidecar
**Limits / fallback:** Complete exact inputs; whole-key fallback; no automatic geometry, physical fit or clearance
**Transfer ideas:** A limb mount, bevel plate, sliding cupboard, overhead camera mount, or a carrier layer can be a component; graph relation is not a physics solver. Audit checks declared anchors; independently check the actual mating geometry and pivot against its counterpart, because a wrong declaration can pass audit.
**Read:** `scripts/stable/construction_plan.py`; `references/construction-planning.md`

```python
ConstructionPlan.signatures(self, mode='scoped')
ConstructionPlan.changes(self, previous, mode='scoped')
ConstructionPlan.sidecar(self, frames=None)
SignatureGraph.key(self, id)
ConstructionPlan.solve(self)
ConstructionPlan.audit(self, frames, tolerance=0.001)
ConstructionPlan.descendants(self, ids)
```

**Adjacent candidates:** `construction_reuse`, `fit_points`, `hard_surface_kit`, `motion_adaptive`, `orientation`, `scene_assembly`.

**Runnable optional fixtures:** [local_reuse.py](../examples/local_reuse.py)

