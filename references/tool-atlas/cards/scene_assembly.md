# scene_assembly — Scene planning / optional

**Operation:** Place named bounded objects, plan static footprint routes, solve translation for coincident child/parent anchors or lowest support.
**Look for it when:** Place named objects; plan flat routes and align contact/support
**Returns / produces:** Placement, static route and contact translation
**Limits / fallback:** Named proxies, broad phase/2D; no dynamic physics
**Transfer ideas:** A belt pouch, contact switch from grip to tray, mechanical hinge, camera carried by cabin; supply rotation separately and check real contact.
**Read:** `scripts/stable/scene_assembly.py`; `references/scene-assembly.md`

```python
BoxIndex.place_near(self, name, local_box, preferred, domain, step=0.1, maxring=10, method='hash', exclude=())
FootprintRouter.plan(self, start, goal, radius=0.3, step=0.12, method='hash', sample=0.045, max_nodes=50000)
attached_translation(parent_R, parent_t, parent_anchor, child_R, child_anchor)
support_translation(vertices, R, xy, height)
```

**Adjacent candidates:** `construction_plan`, `contact_steps`, `floor_map`, `inspect_views`, `motion_follow`, `motion_math`, `motion_rings`, `orientation`, `visibility_map`.

