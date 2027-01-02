# motion_adaptive — Motion / optional

**Operation:** Cache exact pure subproblems, preserve still components, gate simple reach, and sample prepared paths.
**Look for it when:** Reuse exact components; bound reach or prepare routes
**Returns / produces:** Cache, reach diagnostics and route samples
**Limits / fallback:** Full exact keys; reevaluate planted limb if parent moves; no collision certificate
**Transfer ideas:** Solve one identical local rig pose for many rigid placements; not across different local targets or stateful actor histories.
**Read:** `scripts/stable/motion_adaptive.py`; `references/adaptive-motion.md`

```python
ComponentCache.evaluate(self, name, dependencies, compute, counts=None, counter=None)
dependency_key(*values)
check_reach(root, target, l1, l2, flex_max=math.pi, reserve=0.0, tol=1e-09)
prepare_route(router, start, goal, stage=None, *, radius=0.57, clearance=None, step=0.1, sample=0.025, corner=0.24, start_heading=None, end_heading=None, max_nodes=50000)
sample_route(path, lengths, yaw, progress)
reach_interval(l1, l2, flex_max=math.pi, reserve=0.0)
```

**Adjacent candidates:** `construction_plan`, `construction_reuse`, `contact_steps`, `hard_surface_kit`, `motion_frames`, `motion_math`, `motion_primitives`, `motion_rig`, `orientation`.

