# floor_map — Scene planning / optional

**Operation:** Rasterize static 2D collision occupancy over an explicit vertical band; reuse signed map and route with conservative radius.
**Look for it when:** Plan repeated routes around complex static meshes
**Returns / produces:** Reusable flat floor map and route
**Limits / fallback:** One flat floor; stale signature rejection; simple router when sufficient
**Transfer ideas:** Short cart passes under beam, tall cart detours, local crawl plane on moving vehicle if appropriate; full volume envelope and stale map checks.
**Read:** `scripts/stable/floor_map.py`; `references/floor-maps.md`

```python
FloorMap(self, meshes, bounds, cell=0.05, low=0.1, high=1.75, fast=True)
FloorMap.route(self, start, goal, *, radius=0.29, step=0.14, sample=0.035, corner=0.08, snap_goal=False, max_nodes=16000)
FloorMap.save(self, path)
FloorMap.load(cls, path, expected_signature, fast=True)
```

**Adjacent candidates:** `contact_steps`, `scene_assembly`.

