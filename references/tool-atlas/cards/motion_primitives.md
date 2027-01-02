# motion_primitives — Motion / optional

**Operation:** Retrieve normalized scalar phase-feature motifs and search authored guarded transitions.
**Look for it when:** Use shared phase features and selective residual guidance
**Returns / produces:** Normalized feature curves and graph path
**Limits / fallback:** Not full world poses; retain contacts and existing player
**Transfer ideas:** A reach progress curve can guide a crane arm; a guarded event can mark crate release. No autonomous event sensing or complete world pose.
**Read:** `scripts/stable/motion_primitives.py`; `references/directed-studio.md`

```python
load(mode='B')
sample(tracks, name, phase)
graph_path(a, b, flags, graph=GRAPH)
```

**Adjacent candidates:** `construction_reuse`, `motion_adaptive`, `motion_puppeteer`, `motion_recipes`, `motion_rig`.

