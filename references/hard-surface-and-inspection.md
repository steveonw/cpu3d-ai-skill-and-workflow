# Hard-surface assembly and efficient camera inspection (v1.9.1)

Use when building vehicles, machinery, buildings, repeated functional hardware or any asset with useful fixed-camera reference comparisons. Keep the four original methods and Studio rasterizer. These optional helpers are adapted from DeepSeek's independent v1.8 Jeep build and the subsequent expedition-truck experiment, not a new neural model or general CSG system.

## Workflow

- Lock a visual master and record author Z-up, -Y forward, one export conversion to glTF Y-up, +Z forward. Establish primary dimension/anchor estimates and mechanical interfaces. Fit major masses first, then doors, cut profiles, small hardware and finish. For complex assets, use a rough GLB and corresponding reference view to compare silhouette, wheel centers, body extent, attachment location and clearances before detailing. Do not pretend generated/perspective views are calibrated. Preserve the master; infer hidden details and explain disagreements.
- Build the least expensive adequate real geometry. A circular lamp bowl, hub, collar, ring, pulley, nozzle or connector often needs a lathe/turned profile rather than volumetric carving. Use cross-section lofts for hulls, FastCut through-holes/recesses for planar plates and original padded local SDF for genuinely 3D negative space (e.g. concave/irregular winch housing). No mandatory quota.
- Reuse local templates of repeated components; scale the dimensions at template creation, rotate in proper handed frame, place using measured anchors. Do not impose a fixed Jeep wheel size or merely mirror a transform. Keep components in named groups. Fit fenders to actual tire envelope and carrier, preserve wheel clearance; seat handles, ladders and window trim against actual body surfaces. For sloped glass, sample actual loft plane; a panel can be buried even when it looks correct in profile. Keep opaque preview glass labeled; alpha/PBR is a renderer feature outside this addition.
- Inspect real GLB in matched shaded/neutral cameras, including both sides/obliques and useful closeups. One bounded repair or at most two total; stop when adequate. A failed pre-export build is a technical retry; don't relabel repairs to a visually inspected export as unlimited "initial" work.

## Optional hard_surface_kit.py

Import from scripts/stable after adding its folder to sys.path. All coordinates below are author space (front -Y, up Z, so **+X is the subject's own left**), lengths in the model's own units, colors 0–255 sRGB. Geometry functions return vertices and faces; use parts.add to put them in a named group. Existing parts.py, loft.py, fastcut.py and carve.py remain unchanged.

    import numpy as np
    import parts, hard_surface_kit as hw
    parts.reset()
    parts.grp("HULL | primary shell")
    hw.add_hull([(-1,.75,.85,.7,1.2,1.35,.10),
                 (1,.75,.85,.7,1.2,1.35,.10)],(185,115,45))
    parts.grp("CRATE | crisp edges")
    hw.add_box((0,.4,1.5),(.5,.4,.3),(150,105,60))
    # same template for both sides; +X-facing wheel, actual radius includes treads
    wheel=hw.wheel_template(.50,.30,segments=40,lugs=24)
    hw.place_template(wheel,"Wheel +X",(.94,0,.5))
    hw.place_template(wheel,"Wheel -X",(-.94,0,.5),hw.rotation('z',np.pi))
    parts.grp("TURN | socket")
    p,f=hw.lathe_geo([(0,-.1),(.12,-.1),(.15,0),(.13,.08),
                     (.10,.07),(.08,-.025),(0,-.025)],(0,-1.1,1.0),'y',40)
    parts.add(p,f,(80,85,90),"socket")
    parts.export("fixture.glb")

- **add_box(center,size,color)**, **add_prism(outer,low,high,color,plane,cuts)**, **add_hull(stations,color)**: add crisp, flat-shaded parts to the current group. Prefer these for boxes, panels, grilles, tabletops and angular bodies. The matching *_geo functions return bare geometry; adding that with plain parts.add makes boxes look soft and melted unless you pass flat=True.
- **rotation(axis, angle)**: proper right-handed radians; x/y/z or nonzero axis vector. **box_geo(center,size,rot=None)**: flat-shade with parts.add(..., flat=True). **lathe_geo(profile,center,axis,segments,closed=False)**: profile (radius, axial position) ordered around simple outline; nonnegative radii; exact axis poles at ends, capped when endpoints are positive; for closed profile use positive radii only (no repeated closing point). **ring_geo(center,normal,major_radius,minor_radius,segments,section_segments)**: torus, require 0 < minor < major radius.
- **rounded_rect(cx,cy,width,height,radius,arc_segments)** returns an ordered open point list; **prism_geo(outer,low,high,plane='xz',cuts=())** wraps FastCut layered_profiles. Plane xz -> thickness y; yz -> x; xy -> z. Cuts are ordered deepest first: list of (list of simple polygons, floor or None for through-cut). Use flat normals. Check valid, non-self-intersecting profiles with no repeated closure vertices or zero-width features; don't blindly sort concave points. GEOS >=3.10 required for this path; fallback to simplest other available method if unsuitable.
- **section_loft_geo(stations)**: piecewise faceted hull; stations increasing in y, each (y, bottom halfwidth, shoulder halfwidth, base z, shoulder z, roof z, bevel). Select valid positive bevel, shoulder width >= bottom width, roof above shoulder. For curved lofts use loft.py and ring_fit.py. Avoid forcing an angular hull shape onto organic subjects.
- **wheel_template(radius,width,segments,lugs,lug_count,colors)**: generalized tire core, real tread blocks, rim, hub and nuts based on DeepSeek's design. Width is tire width; hardware may extend slightly. Choose physical dimensions and resolution, verify tire envelope and fender clearance. Color keys tire/tread/rim/hub/nut. Returned local records include geometry, color, category, flat flag. **place_template(template,name,center,rot)** copies into named parts group with proper rigid rotation (not nonuniform scale or reflection). It does not create glTF hardware instances; exported geometry is duplicated so the modules remain individually editable.
- **padded_grid(stock_bounds,step,border_voxels=3)** expands known bounds in all three dimensions before original carve.grid. Evaluate stock and cuts on returned sparse coordinates, keep original carve.carve boundary/finite checks. Invalid or too-large stock still needs correct domain; not a guarantee against boundary issues.

## Single-load orthographic camera

Default hero/turntable remains preview.py. For cheap multi-angle and zoom checks use the unchanged Studio renderer through multi_camera.py. It opens the exported GLB once and constructs one Raster rather than rerunning a CLI/compiler/loader for each angle. Actual rendering is orthographic vertex-shaded, not perspective, alpha, PBR, ray tracing or camera movement through rooms. Use separately labeled preview_uv.py for detailed per-pixel texture; for arbitrary perspective/interior/visibility use inspect_views.py if CPU3D engine available.

    python scripts/stable/multi_camera.py model.glb --out inspect
    python scripts/stable/multi_camera.py model.glb --out detail --only-custom \
      --camera front 0 0 --camera oblique_a 45 12 --camera oblique_b -45 12 \
      --focus 0 1.5 2.0 --zoom 2.5
    python scripts/stable/multi_camera.py model.glb --out clay --mode clay

Default: front, both front ±45°, both profiles ±90°, rear, rear obliques and matched clay; output images, sheet.png, report.json. Open the sheet; don't treat metadata alone as inspection. All camera focus values are **exported glTF coordinates**, Y up. Positive yaw +90 sees the model's +X side (the subject's own left), negative yaw the -X side (its own right). Pitch in degrees, positive downward view from above. --scale explicit pixels/world-unit allows consistent comparisons; --focus centers the chosen 3D point, --zoom magnifies relative to fitted whole-model scale. Use identical camera/scale/resolution/center for matched before-after images. The loader checks finite vertex attributes/index validity and reports exact-zero area, tiny cross-product vectors and zero normals; these are diagnostics, not topology or printability certificates.

## Reference-matched overlay (optional)

`reference_fit.py` draws the actual export over the master. **Pick the camera that fits the picture:**

| Master | Setting |
|---|---|
| Photo, or any three-quarter or perspective picture | `"projection": "perspective"` |
| Flat side, front or top drawing | orthographic (default) |

Do not use the orthographic camera on a photo. In one test the same well-matched vehicle overlapped its photo by 94% with the perspective camera and at best about 84% with the orthographic one. Chasing that gap would spoil correct proportions.

### Photos: perspective

1. Pick 6 to 12 clear points visible in both picture and model: wheel hubs, windshield corners, bumper ends, lamp centers. Spread them out over at least two sides and different depths. Four is the minimum. Use the correct side: +X is the subject's own left.
2. Write each model point in **exported glTF coordinates** and each picture point in **crop-local pixels**. The example shows two of the six or more you need.

        {
          "projection": "perspective",
          "estimate_mask": true,
          "landmarks": [
            {"name": "front left hub", "model_glTF": [0.72, 0.37, 1.00], "reference_px": [508, 566]},
            {"name": "rear left hub",  "model_glTF": [0.72, 0.37, -1.03], "reference_px": [807, 463]}
          ]
        }

3. Run it on the rough model, then read `overlay.png` and the largest landmark errors in `report.json`. Errors above roughly 0.4% of the picture width (4 px at 1080), or a few points far worse than the rest, usually mean a misplaced point, swapped sides or wrong proportions. A high overlap alone does not prove the shape is right.
4. **Then lock the camera.** Pass the written `camera_solved.json` as the config for every later export. Update `model_glTF` in it if a landmark part moved. Do not solve again after each repair: a new camera can hide the error. In the same test a vehicle stretched 10% too long still overlapped 93.5% when solved again, but fell to 87.7% with the camera locked.

One photo cannot fully separate size, depth and lens. Use a known real dimension, such as the wheelbase, when you have one. Optional inputs: `yaw` (rough starting direction), `focal_px` (if known), landmark `weight`, `principal_px` (optical center, if the photo was cropped before you got it), and `"solve": true` to force a new solve. Lens distortion is not modeled. If the picture has transparency, `estimate_mask` uses it as the outline.

### Flat drawings: orthographic

Set the camera by hand. If source panels have scale differences, correct only justified ones and keep the primary. Crops, pixel origins and reference landmarks are in **crop-local image pixels**; model landmarks and camera center are **exported glTF coordinates**. Example camera.json:

    {
      "crop": [40, 615, 1015, 990],
      "yaw": 90,
      "pitch": 0,
      "pixels_per_unit": 134.0,
      "center_glTF": [0, 0, 0],
      "pixel_origin": [495, 370],
      "estimate_mask": true,
      "landmarks": [
        {"name": "example wheel center",
         "model_glTF": [1.0, 0.55, 2.25],
         "reference_px": [193, 298]}
      ]
    }

Replace all example values with project-specific targets. Neither mode recovers 3D from the picture; use visual judgment. Use a supplied binary silhouette mask (white foreground) if accurate segmentation is available; otherwise optional approximate border-color threshold uses assumption of plain background and may include shadows/exclude light shapes. Leave estimate_mask false to use only actual model outline/landmarks, or omit landmark pairs entirely if inappropriate. Correct framing by hand from inspected fixed reference.

    python scripts/stable/reference_fit.py model.glb master.png camera.json --out fit
    # optionally add --mask source_mask.png (same image size or crop size)

Outputs reference_crop.png, matched_model.png, overlay.png, model_mask.png, optional reference_mask.png, sheet.png and report.json. Cyan = model silhouette, orange = supplied/estimated reference silhouette, green = shared edge. Landmark errors use Euclidean pixel displacement. Optional silhouette IoU and landmark RMSE quantify **input artwork design-target fit**, dependent on annotations/mask/camera; no numerical acceptance threshold, no independent real-world metric accuracy. If using fit targets to construct geometry, in-sample agreement is expected. Assess shape and visual detail across actual views, not just these metrics.

## Development checks (optional)

    python scripts/stable/smoke_hard_surface.py --out /tmp/cpu3d-hard-surface
    python scripts/stable/smoke_four_methods.py --out /tmp/cpu3d-four-methods

First tests the new template components, exact-axis caps, angular loft, profile-plane transforms, padding and original carve, crisp-edge helpers, named editable placements, valid GLB, both overlay cameras on synthetic pictures, and input preservation. Requires VTK + system GEOS for full fixture. Second is the existing four-method smoke. Neither is a production requirement or evidence of artistic fidelity. Preserve original methods/renderer and prefer appropriate method selection; timings of execution are not end-to-end agent time.
