# Checking a model with cameras: single-load Studio and optional CPU3D engine

For directed large scenes, optionally use [Virtual Film Set](virtual-film-set.md) to remove an explicitly selected camera-facing wall only from the render pass, frustum-filter geometry before construction, and reuse conservative opaque depth from a matching local camera and fixed blockers. Keep physical world/contact state and the original model complete. This helper does not replace actual model inspection or the existing renderer.

For ordinary multi-angle and focused orthographic checks without the separate engine, use `multi_camera.py` (one GLB load and original Studio rasterizer). See [hard-surface and inspection](hard-surface-and-inspection.md) for exact camera/overlay usage. Use `inspect_views.py` for perspective, interior/free cameras and visibility diagnostics.

`preview.py` orbits the whole model for the standard hero/side/rear/turntable. It cannot move the camera to a spot,
zoom on one part, stand inside a room or look underneath. `scripts/stable/inspect_views.py` can: it renders the
exported GLB with the CPU3D engine (cpu3d-phyon), with real perspective cameras placed anywhere, and asks the engine's
Framer how much of each named part is actually visible and what blocks it. Use it after previewing the actual export when a targeted close-up, interior or occlusion diagnosis matters and the engine is available. A second renderer is not required for ordinary work; another available renderer of the actual exported GLB can provide the same genuine camera checks.

## Use an existing engine, or install only when appropriate

    python -m pip install https://github.com/steveonw/cpu3d-phyon/archive/8964d6c64120c3ebf0af1abe59921fd68b05f81b.zip   # optional; needs a C compiler

Prefer an already available compatible installation. If environment access or installation is unavailable, use multi_camera.py for orthographic close-ups and the original preview for orbit; disclose unavailable perspective/interior checks. Alternatively use a checkout: `git clone https://github.com/steveonw/cpu3d-phyon`, then `python build_native.py` inside it, and pass
`--engine PATH` or set `CPU3D_ENGINE=PATH`. Without a compiled backend it runs slower in NumPy. If no engine is found the
tool runs the kit's orbit preview into `OUT/fallback/`, writes `report.json` with `skipped`, and exits 3: say so in the handoff.

Do not import the kit's `preview.py` in the same Python process as the engine: both are called `preview`, and the
engine's Framer then loads the wrong one. Run `inspect_views.py` as its own command.

## Standard checks

    python inspect_views.py model.glb --out inspect --checks object      # 6 whole-model views incl. above
    python inspect_views.py model.glb --out inspect --checks character   # whole views incl. below (soles) + close-ups
    python inspect_views.py model.glb --out inspect --checks building --env outdoor   # + straight-down plan + room views

- **character:** one close-up per part whose name contains `CARVED` (up to six), then one group close-up each for
  face, head and hair, hands, feet (whole-word name matches: `face` does not match `surface`).
- **building:** a straight-down plan, then candidate eye-level views above named floor slabs: a flat slab whose name starts with
  `Floor` or `Room` gets a camera 1.6 units above it (`--eye`) in a free corner, looking at the opposite corner. Corners
  inside object bounding boxes are skipped. This is a heuristic for rectangular rooms, not a collision or walkability proof.
- Parts named with `ground`, `lawn` or `terrain` are drawn but left out when framing whole views (`--frame-ignore`).

Then open `inspect/sheet.png` (every view, labelled) and read `inspect/report.json`.

## Your own cameras

    --part "boot@below"                      close-up on parts whose name contains "boot", camera below
    --part "Front door@front"                an exact name wins over partial matches
    --cam door 9.7 1.6 2.2  9.7 1.1 -3.2  70  name, eye x y z, look-at x y z, vertical field of view

Sides: `front` (+Z in the exported glTF; when using the Z-up parts.py builder, author front along -Y), `back`, `left` (-X) and `right` (+X), which are the **viewer's** sides facing the front (+X is the subject's own left), `hero` (front-right,
above), `above`, `below`. Coordinates are the exported model's units, Y up. An explicit @SIDE retains that viewing direction; a request without @SIDE may search for a clearer view.

Camera rules (engine): eye and target must differ; `up` defaults to +Y and must not be parallel to the view (the tool
uses up = -Z for straight down and +Z for straight up); `fov` is vertical, in degrees: about 35 for a whole model, 30 for
part close-ups, 60-75 inside a room; `near` must be small (0.05) inside rooms or nearby walls get cut away.

## Matched inspection at both 45-degree angles

For a complex object, inspect front, rear, both side profiles and both front obliques. For a difficult module, select its actual local target center T=(x,y,z), an appropriate distance d, and vertical FOV. For a +Z-facing exported object, use eyes T+(0,0,d), T+(-d/sqrt(2),0,d/sqrt(2)) and T+(d/sqrt(2),0,d/sqrt(2)); look at T, Y up. These are front, left -45° and right +45° by camera location. Rotate the offsets by the module orientation if it has a different local front. For example, with T=(0,1.65,0.04), d=0.4:

    --cam face-front 0 1.65 0.44 0 1.65 0.04 40
    --cam face-left45 -0.282843 1.65 0.322843 0 1.65 0.04 40
    --cam face-right45 0.282843 1.65 0.322843 0 1.65 0.04 40

Frame the whole part including fingertips/soles/attachments; if a prescribed oblique is occluded, record it and inspect an additional outward or rear angle. Do not silently substitute a one-sided hero for both obliques. Inspect actual rendered images, not just file names or automated visibility values. Hold camera, light, scale and render mode fixed on before/after views; where shape is unclear, check clay or a temporary neutral-color copy without changing source geometry. Original Studio preview.py supports --mode clay; if localized neutral views are unavailable in the installed inspector, use a compatible GLB renderer and preserve the original file. A fixed view list is diagnostic, not a quality gate; record the views actually checked.

## Reading report.json

Each view has `label`, `file`, `camera` (reuse it to render the same shot again) and `shadows`. Part views add:

| Field | Meaning |
|---|---|
| `ok`, `reason` | Single part: the engine's verdict. `occluded`/`obstructed` = something hides it (see `blockers`); `clipped`/`margin` = cut by the frame edge; `too_small`; `outside`/`no_coverage` = not in view; `no part name matches` = bad pattern. |
| `parts[].visible_fraction` | Pixels won after the depth test / pixels the part covers when drawn alone from the same camera. |
| `parts[].blockers` | Which parts take its pixels, largest first. |
| `group_visible`, `hidden` | Group close-ups have no overall pass verdict: they are informational; layered pieces (hair under a bun, buckles) hide each other by design. `hidden` lists group members with no visible pixel. |

A single part the Framer cannot show from any of its tried angles is buried, or sealed inside another part. That is a
finding about the model, not the camera. The engine tries about 14 directions; failing them all does not prove that no
angle exists.

## Environment

`--env studio` (default: neutral grey, key + fill + back light), `outdoor` (sky, sun), `dim` (night or interior), or a
JSON file holding an engine environment:

```json
{"background": {"top": "#9fc3e6", "bottom": "#e8eef4"},
 "light": {"direction": [0.6, 0.6, 0.55], "color": "#fff3e0", "intensity": 1.0, "softness": 0},
 "lights": [{"direction": [-0.4, 0.5, -0.6], "color": "#dfe8ff", "intensity": 0.45}],
 "fog": null, "ground": false}
```

- `direction` points from the model toward the light: y > 0 lights it from above.
- `light` is the key light, the one that casts shadows; `lights` are extra fills without shadows.
- Always keep `"fog": null` and `"ground": false` unless you want them. If they are left out, the engine adds fog from 16
  to 45 units and a 40 x 40 checkerboard floor. The tool sets both off unless your file sets them.
- `background` takes one colour or a top/bottom gradient.

## Shadows

`--shadows auto` (default) turns shadows on for whole-model views and the plan, and off for close-ups and room views.
The engine's shadow map uses a fixed bias, so walls lit at a shallow angle near the camera speckle ("shadow acne").
That is a renderer artefact, not a model defect. Use `--shadows on|off` to force either.

## What it does not do

It renders static GLBs: no skins, morph targets or animation, and no PBR or transparency (glass draws opaque). The GLB adapter samples textures at vertices and uses the engine’s shading, so it is not a pixel-equivalent replacement for the original Studio raster. Room
detection needs `Floor`/`Room` names, and character groups need plain part names (face, hair, hand, boot). It shows
problems; it does not fix them.
