# Optional named landmarks and fitted covers (v1.9.8)

Use these CPU helpers only for a useful local constraint or a difficult surface. The four construction methods remain primary. Ordinary parts, lofted clothing and supported garment drape are often faster and sufficient.

## Named landmark fitting — fit_points.py

Use matching, named points on parameterized geometry (vehicle corners, furniture joints, facial landmarks, anatomical attachments, or any model with a cheap `points(settings)` function). Use author Z-up, front -Y, subject's own left +X. A picture alone cannot establish absolute scale; fix one physically known dimension or clearly label the assumed size. Record local O/F/U and the master reference.

```python
from fit_points import View, fit, project
# points(s) returns dict of semantic names -> (x,y,z) in author-space metres.
# Match 6–12 or more informative visible points across the image; include non-collinear points.
# Use None for a missing pixel coordinate, (None,None) for a wholly unseen point.
views = [View("front", (width, height), front_pixels, yaw=0, pitch=0, flat=True),
         View("side", (width2, height2), side_pixels, yaw=90, pitch=0, flat=True)]
r = fit(points, start, limits, views, fixed={"height": known_height})
print(r.report())
# r.settings: fitted parameters; r.cameras: corresponding cameras.
# evaluate withheld named points with project(camera, points3d, view.size, view.flat).
```

- Use flat only for near-orthographic art; perspective images need perspective mode. Give reasonable yaw/pitch and bounded parameter ranges; set yaw_free/pitch_free to reflect credible uncertainty. Filter unobserved points rather than treating them as perfect matches. Partial coordinates remain usable; the implementation requires at least four observed names and six finite coordinates per view, which is only a minimum—not enough to determine arbitrary shape.
- Fit rough primary masses first. Preserve baseline parameters, camera and export. Reserve informative visible checks that are not used to fit; compare under matched, locked camera parameters rather than letting each shape hide mistakes by moving the camera. If points contradict the master or the locked-camera checks, preserve the better supported baseline and disclose the uncertainty. Reusing validation points to tune bounds makes them no longer independent.
- Use the required photo_check workflow for object photo matching; fit_points is a supplementary helper, not a substitute or new mandatory gate. Character matching remains diagnostic. Fit residuals are image-space distances, not measured 3D accuracy; weak-parameter output is a heuristic, not confidence bounds.
- Keep `lift`, `bend` and `fit_slow` experimental; do not automatically deform arbitrary finished meshes in production. Prefer changing named dimensions and rebuilding the relevant parts. Preserve original UVs/geometry where unchanged; refresh altered charts.

## Fitted covers and layers — cover.py

Carrier takes one or more finite, closed triangle meshes (p,f) in metres and uses the existing VTK/skin-join distance utilities. The input remains separate; export each new cover as its own module.

```python
from cover import Carrier, pokes, covered
body = Carrier([(p, f)], step=.002, band=.03)
# where(x,y,z) > 0 specifies the covered region; gap/thick are m.
where = lambda x,y,z: .12 - abs(z - .4)
inner = body.cover(where, gap=.003, thick=.006)
outer_carrier = body.add(inner)
outer = outer_carrier.cover(where, gap=.0005, thick=.006)
# Inspect outer_carrier.last_clearance for the effective gap.
# Use pokes(inner, outer, body) only as an advisory sampled diagnostic.
```

Choose a grid appropriate to thickness; cover needs at least 1.9 grid steps of thickness and the measured distance band must accommodate gap plus thickness. Use a cropped box around the relevant region and leave padding; do not let layers extend past the carrier grid. For stacked covers after add(), the effective gap is at least 0.75 grid step (first-layer requests unchanged). This reduces sub-grid collisions, not a universal guarantee. For fitted cloth, padding, leather, armor or hoops, model the shape carrier with ordinary methods, then define masks, variable thickness, bridge or edge settings as appropriate. Check fit around openings, hems, joints, and actual exported surfaces.

## Loose fabric — approximate gravity/constraint drape

`drop(carrier, sheet, pinned=..., thick=..., steps=..., floor=...)` takes a rectangular (m,n,3) author-space grid, optionally pinned boolean grid (m,n), and returns vertices, faces, final grid. `shell(grid, thick)` thickens an authored sheet; use ordinary drape where sufficient. Cloth can be pinned at attachments (or left free for a tarp); plan its rest dimensions, fall direction, obstacles and floor. Include nearby furniture, trim/battens, props, second layers and any other potential collisions in the field; use adequate band and pad/box. Do not assume contact with a simplified body or crate proves contact with its full assembly.
- Prefer coarse preview grids and local carriers. Finer steps increase cost and mesh density; no GPU or full physics solver is required. VTK is needed for carrier construction (already used for carving and skin join). There is no general self-collision or dynamic simulation/rigging guarantee.
- Inspect actual GLB front/profile/both obliques/rear, contact views and clay if helpful. Check sampled pokes/coverage and actual meshes against all relevant neighboring parts; coverage alone can miss penetration and a closed layer can still intersect. Do not present sampled collision results as certification.
- Repair at most twice under existing policy; retain separately named carrier, cover, source and baseline. Export/texture/pose as usual. For readily authored fabrics choose existing garment_drape or lofted surfaces rather than spending unnecessary simulation time.

Optional development smoke: `python scripts/stable/smoke_cover_landmarks.py`. No new required acceptance gate.
