# CPU3D Hybrid v1.9.3 — Lettering

2026-12-27. The new code is one helper and its test, plus three small open-license fonts. No construction method, renderer or earlier tool is replaced.

## Why

Three AI models built the same vehicle from one photo with v1.9.2, one run each:

| Model | Outline overlap | Lettering |
|---|---:|---|
| Sonnet | 93.1% | All right, drawn with its own code |
| DeepSeek Flash | 91.9% | Thin and squashed. At least 14 of its 40 minutes went on it, and it ran out of time |
| Haiku | 83.9% | None |

The skill had no text tool, so each model had to invent one or skip it.

## What changed

| File | Change |
|---|---|
| `scripts/stable/lettering.py` | New. Flat, raised, engraved, cylinder, draped and arc text; emblems; label pictures; placing from a photo box. |
| `scripts/stable/smoke_lettering.py` | New. Its test. |
| `references/lettering.md` | New. The guide. |
| `assets/fonts/` | New. Bebas Neue, Rye and Oleo Script, unmodified, with their SIL Open Font Licenses (280 KB). |
| `scripts/stable/photo_check.py` | One message now points to the lettering tool. |
| `scripts/stable/parts.py` | Version label only. |
| `SKILL.md` and guides | One route line and one step. |

## Changes after ChatGPT's review

ChatGPT ran the tests, tried serif, engineering and monospace fonts, and asked for three changes:

1. **Font presets:** `style=` plain, modern, military, industrial, western or decorative.
2. **Fallback placement:** without a locked camera the last solved one is used and noted; without any, `fallback=` or plain `add_text` places by hand. Lettering is never blocked.
3. **Exact characters:** look-alikes are used only if the font lacks the real character, and are always listed in `info['replaced']`; `exact=True` refuses them.

## DeepSeek on its own

Same photo, model and 40-minute limit as the v1.9.2 run, before the last fix below. A first attempt was cut off by an expired login on the test machine and is not counted.

| | v1.9.2 | v1.9.3 |
|---|---|---|
| Finished | No, stopped at 40 min | Yes, 29 min |
| Requests | 211 | 139 |
| Cost | $0.25 | $0.12 |
| Model time on steps that discuss lettering | 13.8 min | 9.7 min |
| Final checks | not run | SIZE OK, PHOTO FIX (18.6 px), TEXT OK |
| Outline overlap | 91.9% | 89.0% |

- It used `from_photo` for 8 of 9 markings, with clean letters.
- Two markings were misread: T for 7 in the hood number, and A for a triangle. TEXT still said OK, since the tool cannot read.
- It never passed PHOTO, so the camera stayed unlocked and places were approximate.
- It found a bug: with a loose box, a star came out as a sliver. Fixed: emblems keep their shape, letters stay within 1.7 times the font's proportions, and a box that does not fit is reported.

## How it works

- Outlines come from a font (Pillow's built-in Aileron, a preset, or your own file) by tracing a large picture of each character, so any font or symbol works and no font library is needed.
- Letters are closed solids added with parts.py. Engraving uses FastCut. Label pictures use textured.py.
- Letters laid on a part are projected onto it and get extra points at creases.
- `from_photo` uses the locked photo-check camera. If the model differs from the photo, it picks the nearest size and place that is on the part and not covered by another part, and reports the change.

## Tests

- 210 character cases, plain and stencil: closed, with the right volume.
- Rendered on front, back, left, right and top, and compared with the wanted letters and their mirror image: never mirrored.
- Cylinder, both text directions; arc; crease; engraving; refusals; photo placing with a known answer, recovered within 1 cm on a 2 m block.
- **Vehicle:** DeepSeek's unfinished v1.9.2 script, with only the lettering step replaced. Eight photo boxes: two markings landed exactly, five were moved or shrunk because that model differs from the photo there, and the small side "US" was refused because that model has a door opening where its panel should be. All seven placed markings read correctly in the check sheet. The whole build, lettering included, takes about 6 seconds.
- **Barrel:** two wrapped lines, one draped, two arcs on the lid.
- **Storefront:** raised sign, text on a sloped awning, door sign, engraved plaque with painted letters, picture menu.

## Limits and points to review

- DeepSeek has used it on its own once. One run cannot separate the tool from luck.
- It cannot judge whether a marking was read correctly. DeepSeek read two wrong and the check passed, because it read them wrong both times.
- One photo was tested.
- About 100 to 160 triangles per letter, about 300 in the western style. The seven vehicle markings add about 7,600.
- `from_photo` keeps the whole text visible in the photo view, so a marking partly hidden in the photo, such as one behind a lamp, may shift a little.
- The size search tries fixed steps, so the result can be slightly smaller than the largest possible.

Scope and test plan by ChatGPT, written and tested by Claude, directed by steveonw. DeepSeek's run supplied the evidence.
