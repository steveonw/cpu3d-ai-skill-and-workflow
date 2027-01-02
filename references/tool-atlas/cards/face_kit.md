# face_kit — Character / optional

**Operation:** Construct parameterized facial feature geometry and corresponding local surface/texture resources.
**Look for it when:** Build parameterized stock face and facial features
**Returns / produces:** Head/feature geometry and texture resources
**Limits / fallback:** Stock topology; local sculpt/donor fallback
**Transfer ideas:** Use stock face for stylized human-like automaton if appropriate; don't force stock topology on an unusual creature.
**Read:** `scripts/stable/face_kit.py`; `references/face-hybrid.md`

```python
build(F, look, T=None, scale=0.12, at=(0, 0, 0), name='')
Face(s, **k)
ear(F, g)
eye_picture(iris, size, pupil, n=768, white=(248, 246, 240))
```

**Adjacent candidates:** `character_refine`, `garment_drape`, `hair_locks`, `skin_join`.

