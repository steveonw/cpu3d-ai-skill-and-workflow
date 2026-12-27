# Photo check: size, photo match, lettering (v1.9.3)

One tool, one plan file, three plain answers. Use it for every job that must match a perspective photo or picture of an object, vehicle, building or piece of furniture. It is optional and diagnostic for humans; use the flat reference overlay route for genuinely orthographic drawings.

    python scripts/stable/photo_check.py --start photo.png --out check
    python scripts/stable/photo_check.py --start photo.png --out check --zoom 100 100 300 250
    python scripts/stable/photo_check.py --parts model.glb
    python scripts/stable/photo_check.py model.glb photo.png check/plan.json --out check
    python scripts/stable/photo_check.py model.glb photo.png check/plan.json --out check --final

`--start` writes `grid.png`, the photo with pixel numbers on it, and an empty `plan.json`. Use `--zoom X0 Y0 X1 Y1` for a close-up; its numbers are still photo pixels.

## Fill in the plan

    {
      "real_size": {"length": 4.2, "width": 1.8, "height": null},
      "size_unknown_reason": "",
      "leave_out_of_size": ["Mirror left"],
      "points": [
        {"part": "Wheel front left", "at": "left", "photo_px": [612, 540]},
        {"part": "Windshield frame", "at": "top right", "photo_px": [401, 188]},
        {"name": "corner of a merged part", "model_glTF": [0.9, 0.5, 1.6], "photo_px": [333, 420]}
      ],
      "markings": [
        {"text": "AB-1234", "sure": true, "photo_box": [700, 300, 790, 340], "read_photo": "", "read_model": ""}
      ],
      "no_markings": false
    }

- **real_size**, in the model's units: use known figures for the real thing. One is enough; two are better. If the subject is invented, leave them empty and say so in `size_unknown_reason`. `leave_out_of_size` drops parts the published figure does not count, such as mirrors.
- **points**, 6 to 12: places you can see clearly in the photo that sit on a named part. The example shows only three. Spread them over at least two sides and near and far. Good ones: wheel hubs, windshield corners, bumper ends, table corners, chair feet. Give each wheel its own part name.
- **at** picks the real corner or face of that part: any of `left right top bottom front back`, combined as needed. Left and right are the **subject's own** sides (+X is its own left). Leave it out for the middle of the part. A part name can be shortened if it still matches only one part.
- **markings**: every letter, number and symbol group in the photo, with a tight box around it. Zoom in first. Use `?` for a hidden or unreadable character and set `sure` to false if you are guessing. A character that another part cuts into is not sure: compare it with the same character elsewhere on the subject first. An odd-looking letter may be a symbol. If there are none, set `no_markings` to true.

## Read the answers

| Line | OK means | If it says FIX |
|---|---|---|
| SIZE | within 6% of the real size | Correct the named dimension first; the other checks depend on it. |
| PHOTO | average error within 0.6% of the photo's longer side and no point beyond 1.5% | Each listed part says which way it is off in the picture. If one point is far worse than the rest, check you picked the right spot and side. |
| TEXT | notes, photo and model read the same | Look closer at the photo, then correct the notes or the model. |

Use at most four rough alignment runs and stop sooner when adequate. Never treat a passing landmark score as proof of geometry between landmarks or anatomy, and do not exceed the two detailed visual repair rounds.

Then open `check/sheet.png`: photo, model through the same camera, outline overlay, and a close-up pair for each marking. The noted text is left off the sheet on purpose, so the second reading is a fresh one.

- **The camera locks itself** once SIZE and PHOTO are both OK. Before that it is solved again each run and can hide part of an error, so correct SIZE first. After that, keep the same `--out` folder. Changing a photo point solves it again, and the PHOTO line says so.
- Outline overlap is shown when the photo has a transparent or plain background. It is only a hint: a model with wrong proportions can still score high.
- `history.json` keeps every run. `report.json` has the numbers.
- The exit code is 1 while anything says FIX, and 2 if the plan itself has a mistake.

## Place the markings

Once the camera is locked, `lettering.from_photo()` turns each marking box into real letters of the right size in the right place. See [lettering](lettering.md).

## Limits

This shows agreement with one picture and the sizes you supplied. It is not a measurement. It cannot judge the unseen side, shapes between the points, or whether you filled in the readings honestly. Lens distortion is not modeled, and an uncropped photo is assumed. For flat side or front drawings, or full camera control, use `reference_fit.py` in the [hard-surface guide](hard-surface-and-inspection.md).
