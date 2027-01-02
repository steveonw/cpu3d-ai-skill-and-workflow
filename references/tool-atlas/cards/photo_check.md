# photo_check — Inspection / conditional required

**Operation:** Conditional photo-match plan, rough alignment and final marking verification across actual rendered model and supplied photo.
**Look for it when:** Match size, photo and exact markings on non-character object build
**Returns / produces:** Plan, contact sheet, SIZE/PHOTO/TEXT checks
**Limits / fallback:** Before geometry, rough and final checks per skill; character diagnostic optional; inspect sheet
**Transfer ideas:** Required for matching actual non-character object/vehicle/building/furniture picture per skill; loose inspiration/reference is a different task, state that distinction.
**Read:** `scripts/stable/photo_check.py`; `references/photo-check.md`

```python
main()
run(model, photo, plan_path, out, final=False)
```

CLI example from skill root:
```sh
python scripts/stable/photo_check.py --start photo.png --out check
```

**Adjacent candidates:** `fit_points`, `lettering`, `reference_fit`.

