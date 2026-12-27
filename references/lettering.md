# Lettering (v1.9.3)

Use `scripts/stable/lettering.py` for any text or simple emblem. Do not draw letters by hand. It is a helper on top of parts, FastCut and textures, not another construction method.

    import parts, lettering as L
    parts.grp('Marking door')
    L.add_text('KX 407', (240,238,225), height=.09, center=(.46,-.2,.6), side='left', surface='Body')

`side` is the subject's own side you read it from: `front back left right top`. It can never come out mirrored. `height` and `width` are the visible size of the whole block; give one to keep the proportions, or both to squeeze it. `surface` names the part it lies on, so it follows the shape and stops with a message if it would hang over an edge. Build that part first.

## Pick the look

Add `style=` to any call: `plain` (default), `modern`, `military` (narrow cut stencil), `industrial` (narrow and solid), `western`, `decorative`. `military` and `industrial` have capitals only. Anything you set yourself wins, such as `weight=`, `spacing=`, `stencil=True` or `font='/path/to/font.ttf'`. The bundled fonts are unmodified, free to use, and have their licenses beside them in `assets/fonts`.

## Pick the kind

| Need | Use |
|---|---|
| Painted markings, plates, stencils | `add_text(...)`, with `style='military'` for cut-stencil letters |
| Raised sign letters, badges | `add_text(..., depth=.05, weight=.05)` |
| Curved part seen from one side: hood, helmet, body panel | `surface='Part name'` |
| Round a barrel, pipe or tank | `cylinder=dict(base=(0,0,0), axis='z', radius=.3)`; text can also run along the axis |
| Sloped or turned surface | `right=` and `up=` directions instead of `side`, or `turn=` degrees |
| Round emblem, lid | `arc=.2` over the top, `arc=-.2` under the bottom, around `center` |
| Engraved plaque | `add_engraved(text, plate_color, paint_color, panel_width=, panel_height=, thickness=, cut=, height=, center=, side=)`; needs GEOS |
| Many small letters: menus, labels | `label_image()` and `quad()` with textured.py; far fewer triangles |

Symbols that always work: `★ ☆ ▲ △ ● ○ ✪ ■ ½ ¼ ¾ ⅓ ⅔ ⅛`. `✪` is a star in a ring. New lines work. The built-in font covers plain English characters; for others pass your own font file and check its license.

## Straight from a photo

After `photo_check.py` has locked its camera, let the photo box set the size and place. Do this last, once all other parts exist:

    for m, part, side in ((plan['markings'][0], 'Body', 'left'), ...):
        parts.grp('Marking ' + m['text'])
        info = L.add_text(m['text'], WHITE, **L.from_photo(m['text'], m['photo_box'], 'check', part, side, style='military'))
        print(m['text'], info.get('note', 'as in photo'))

If the model differs from the photo there, the lettering slides or shrinks to the nearest place that is on the part and not covered by another part, and `note` says how far. A large move means the part itself is wrong; fix the part, not the letters. Draw tight photo boxes around the lettering only; a loose box is reported, because the shape no longer fits. Then compare both sides of the photo check sheet as usual.

**If the camera is not locked,** the last solved one is used and `note` says the place is approximate. **If there is no photo camera at all,** lettering is never blocked: use plain `add_text(...)` with `center=` and `height=`, or give `from_photo` a `fallback=dict(center=(x,y,z), height=h)` to use when the photo cannot place it.

## Do not guess

Reading a marking and drawing it are separate jobs. The tool draws exactly what you give it. A `?` stops it: zoom in again, or choose `unknown='gap'` to leave a space, and say so in the handoff. `unknown='draw'` is for a real question mark. A character the font lacks also stops it instead of printing an empty box. If only a look-alike is available, such as △ for a Greek Δ or a plain hyphen for a long dash, it is drawn and listed in `info['replaced']`; check it against the photo, or pass `exact=True` to refuse look-alikes.

## Limits

- Letters are about 100 to 160 triangles each, and about 300 in the western style. Use pictures for long text.
- Presets come close to common looks. They are not exact copies of a real marking.
- `surface` projects straight in from the reading side. Letters stretch where the surface turns far away; the info has a warning above 60 degrees. Use `cylinder` there.
- `from_photo` fits the outer box, so letters partly hidden in the photo come out a little narrow. It cannot see parts added later.
