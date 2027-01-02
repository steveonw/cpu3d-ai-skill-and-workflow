# motion_recipes — Motion / optional

**Operation:** Load recorded compact regional moves in trusted library and existing player, blend body regions selectively with procedural fallback.
**Look for it when:** Use trusted compact regional recordings with original player
**Returns / produces:** Recorded regional features and player ingredients
**Limits / fallback:** Bundled trusted data; attribution; procedural fallback for bad region
**Transfer ideas:** Biped repertoire and transferable regional movement hints where compatible; preserve attribution, clip-specific limitations and contacts.
**Read:** `scripts/stable/motion_recipes.py`; `references/directed-studio.md`

```python
load(path=DATA / 'regional-recipes.bin')
names(lib)
sample(lib, clip, part, t)
play(lib, name, t)
recorded(lib, name, t)
```

**Adjacent candidates:** `motion_primitives`, `motion_puppeteer`, `motion_rig`.

