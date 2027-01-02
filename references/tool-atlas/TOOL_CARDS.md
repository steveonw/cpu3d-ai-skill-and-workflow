# CPU3D v2.11 — detailed tool cards

Optional production reference; verified against the stable API inventory. Tool names link to source paths relative to the installed skill root. These are source signatures, not ready-to-run calls. Class signatures may show self/s/cls; omit that when calling an instance. Read source docstring and linked guide for argument meanings, coordinate spaces, units, return shapes and environment. A transfer idea is not a proven general use or a restriction.

**44 implementation modules.** Internal backend modules are identified, not presented as authoring APIs.

## portable — Setup / operator

**Operation:** Check dependencies and choose an existing render/video fallback; stream rendered frames to a video encoder or GIF.
**Look for it when:** Check optional dependencies and rendering availability
**Returns / produces:** Environment report; MP4/GIF
**Limits / fallback:** NumPy/SciPy/Pillow required; compiler optional; fallback GIF and simpler geometry when appropriate
**Transfer ideas:** A synthetic diagnostic or an authored animation can use the same output pipeline.
**Read:** `scripts/stable/portable.py`; `references/production-patterns.md`

```python
main()
video(path, frames, size, rate)
```

**Practical notes:** Run python scripts/stable/portable.py once. For measured process time when /usr/bin/time is absent, use Bash time -p or Python time.perf_counter/process_time. Keep end-to-end agent time separate from build/export and renderer timings.

CLI example from skill root:
```sh
python scripts/stable/portable.py
```

**Adjacent candidates:** `construction_reuse`, `finish`, `multi_camera`, `parts`, `preview`, `textured`.

## construction_plan — Planning / optional

**Operation:** Represent named local geometry, visual questions, anchors, world rotations and scoped dependencies. Diff snapshots and isolate shape rebuilds from pose changes.
**Look for it when:** Record named parts and meaningful visual questions; scope repairs to affected fit dependencies
**Returns / produces:** Exact keys, change/pose/keep information, sidecar
**Limits / fallback:** Complete exact inputs; whole-key fallback; no automatic geometry, physical fit or clearance
**Transfer ideas:** A limb mount, bevel plate, sliding cupboard, overhead camera mount, or a carrier layer can be a component; graph relation is not a physics solver. Audit checks declared anchors; independently check the actual mating geometry and pivot against its counterpart, because a wrong declaration can pass audit.
**Read:** `scripts/stable/construction_plan.py`; `references/construction-planning.md`

```python
ConstructionPlan.signatures(self, mode='scoped')
ConstructionPlan.changes(self, previous, mode='scoped')
ConstructionPlan.sidecar(self, frames=None)
SignatureGraph.key(self, id)
ConstructionPlan.solve(self)
ConstructionPlan.audit(self, frames, tolerance=0.001)
ConstructionPlan.descendants(self, ids)
```

**Adjacent candidates:** `construction_reuse`, `fit_points`, `hard_surface_kit`, `motion_adaptive`, `orientation`, `scene_assembly`.

**Runnable optional fixtures:** [local_reuse.py](../examples/local_reuse.py)

## orientation — Planning / optional

**Operation:** Find proper rigid transform between explicit non-collinear O/F/U frames; transform point sets or GLB node transforms; convert axis conventions explicitly.
**Look for it when:** Align parts from known origin/front/up anchors
**Returns / produces:** Rigid transform and transformed points
**Limits / fallback:** Noncollinear anchors; preserve handedness; simple known transform if adequate
**Transfer ideas:** Belt pouch, tire belt, tool socket, tilted camera reference, boat fitting. A swinging bag needs a separate rotation policy, not just parent rotation.
**Read:** `scripts/stable/orientation.py`; `references/three-point-orientation.md`

```python
frame(origin, front=(0, 0, 1), up=(0, 1, 0), span=0.12)
rigid_transform(source, target)
transform_points(points, r, t)
node_transform(r, t)
author_to_gltf(points)
gltf_to_author(points)
```

**Adjacent candidates:** `construction_plan`, `construction_reuse`, `contact_steps`, `fit_points`, `inspect_views`, `motion_adaptive`, `motion_follow`, `motion_math`, `motion_rings`, `reference_fit`, `ring_fit`, `scene_assembly`, `visibility_map`.

## parts — Geometry / core

**Operation:** Accumulate named editable meshes, flat or vertex normals, colored pieces, sweep tubes, ellipsoids and rods; export GLB with one axis conversion.
**Look for it when:** Build named discrete meshes, mechanical parts and assemblies
**Returns / produces:** Vertex-color geometry and GLB
**Limits / fallback:** Z-up authorship, one export conversion; no global remeshing
**Transfer ideas:** A rod can be a limb, rivet, wire, branch or camera rail; a capsule can be an organic connector or bumper.
**Read:** `scripts/stable/parts.py`; `references/four-method-construction.md`

```python
grp(name)
add(p, f, c, cat='part', flat=False)
ellipsoid(cen, r, c, cat='organic', N=28, M=18, rot=None, jitter=0, colorfun=None, flat=False, seed=1)
rod(a, b, r, c, cat='branch', N=10)
export(path, glossy_modules=())
reset()
tube(pts, radii, c, N=16, steps=6, cat='swept part', aspect=1.0, bark=False, colorfun=None)
capsule(a, b, r1, r2, c, cat='limb', N=18)
lathe_rows(rows, N=16)
```

**Practical notes:** lathe_rows(rows, N) joins and caps equally sized ordered 3D contours; supply distinct rings with consistent winding, not duplicate rings. Build name groups with grp; add uses author-space metres, Z up/-Y front. tube requires one radius per distinct path point and adds to the current group. For a modest part, use the existing contour and sweep tools instead of inventing a new constructor.

**Adjacent candidates:** `construction_reuse`, `finish`, `hard_surface_kit`, `loft`, `multi_camera`, `portable`, `preview`, `ring_fit`, `textured`.

**Runnable optional fixtures:** [smooth_enclosure.py](../examples/smooth_enclosure.py)

## loft — Geometry / core

**Operation:** Interpolate registered radial or elliptical cross sections; generate surfaces or evaluate the same profile as an implicit stock field.
**Look for it when:** Build continuous tapered/organic forms, hulls or necks
**Returns / produces:** Section or sweep mesh
**Limits / fallback:** Single star-shaped profile; split branches; local carving for concavity
**Transfer ideas:** Hull, neck, casing, eccentric grip, or bounded region to pass to local SDF; split branches and concavity.
**Read:** `scripts/stable/loft.py`; `references/four-method-construction.md`

```python
Profile(self, z, center, radius)
Sweep.skin(self, rows=64, angles=32, ripple=0)
build_loft(profile, rows=48, n=48)
Profile.rings(self, z, n)
Profile.sdf_grid(self, axes)
closed_strip(rows)
```

**Adjacent candidates:** `carve`, `cover`, `fastcut`, `hard_surface_kit`, `parts`, `ring_fit`, `skin_join`.

## fastcut — Geometry / core

**Operation:** Create explicit 2.5D profile stock minus depth-labelled outline regions, or sample a closed curved panel between two single-valued depth functions.
**Look for it when:** Make planar through-holes, panels, recesses and repeated profiles
**Returns / produces:** 2.5D mesh
**Limits / fallback:** Layered profiles need GEOS >=3.10; row shells or parts/carve otherwise; not arbitrary 3D CSG
**Transfer ideas:** Barcode cutout, hinge bracket, gate, ornamental relief, armor plate, bent shell using row_shell; not whole 3D Boolean.
**Read:** `scripts/stable/fastcut.py`; `references/four-method-construction.md`

```python
row_shell(z, widths, field, nx)
layered_profiles(outer, cut_layers, bottom, top)
rectangle(x0, x1, z0, z1)
circle(x, z, r, n=64)
```

**Adjacent candidates:** `cover`, `hard_surface_kit`, `lettering`, `loft`.

**Runnable optional fixtures:** [flat_cut.py](../examples/flat_cut.py)

## carve — Geometry / core

**Operation:** Evaluate padded bounded fields and subtract volumetric cutters to extract a local isosurface.
**Look for it when:** Make genuinely complex local sockets or organic transitions
**Returns / produces:** Local SDF mesh
**Limits / fallback:** VTK; positive-inside padded bounded stock; no whole-model carving by default
**Transfer ideas:** Mask relief, asymmetric socket, organic grip, model defect that explicitly requires volumetric cut; expensive where fine grids not needed.
**Read:** `scripts/stable/carve.py`; `references/four-method-construction.md`

```python
grid(bounds, step)
carve(stock, cutters, axes, smooth=0.52)
smooth_union(a, b, k)
```

**Adjacent candidates:** `hard_surface_kit`, `loft`, `skin_join`.

## hard_surface_kit — Geometry / optional

**Operation:** Generate parameterized explicit box/bevel, axisymmetric profiles, torus, planar cut prism, angled section hull and template wheels.
**Look for it when:** Reuse parameterized wheels, rings, boxes, and crisp profiles
**Returns / produces:** Reusable local meshes or named parts
**Limits / fallback:** Existing four constructors underneath; use simplest sufficient method
**Transfer ideas:** Lathe: lighthouse, lens, lantern or hinge pin; ring: braid guide, decorative cage, wrist trim; prism: trouser buckle, gear plate, model hinge.
**Read:** `scripts/stable/hard_surface_kit.py`; `references/hard-surface-and-inspection.md`

```python
wheel_template(radius, width, segments=44, lugs=28, lug_count=6, colors=None)
place_template(template, name, center=(0, 0, 0), rot=None)
add_box(center, size, color, cat='box', rot=None, bevel=0.0)
add_prism(outer, low, high, color, plane='xz', cuts=(), cat='panel', bevel=0.0)
padded_grid(stock_bounds, step, border_voxels=3)
box_geo(center, size, rot=None)
lathe_geo(profile, center=(0, 0, 0), axis='x', segments=40, closed=False)
ring_geo(center, normal, major_radius, minor_radius, segments=40, section_segments=12)
prism_geo(outer, low, high, plane='xz', cuts=())
section_loft_geo(stations)
rounded_box_geo(center, size, bevel, rot=None)
rounded_prism_geo(outer, low, high, bevel, plane='xz', cuts=())
rotation(axis, angle)
rounded_rect(cx, cy, width, height, radius, arc_segments=4)
```

**Practical notes:** rounded_box_geo is a 44-triangle single-chamfer box, not a sampled round fillet. rounded_prism_geo also uses one bevel band. For a smooth rounded enclosure, combine rounded_rect (full width/height, radius, samples per corner) with parts.lathe_rows and multiple offset sections; see smooth_enclosure.py. lathe_geo profile tuples are (radius, signed axial offset from center), axis string or vector; axis -Y is toward the author-space front. closed=True requires positive radii and no repeated endpoint. prism_geo depth cuts are ([outline1, ...], floor_or_None) entries; None is a through-cut.

**Adjacent candidates:** `carve`, `construction_plan`, `construction_reuse`, `fastcut`, `lettering`, `loft`, `motion_adaptive`, `parts`, `ring_fit`.

**Runnable optional fixtures:** [flat_cut.py](../examples/flat_cut.py), [smooth_enclosure.py](../examples/smooth_enclosure.py)

## ring_fit — Geometry / optional

**Operation:** Register cross-section outline constraints from multiple known axes and compare reserved silhouette views.
**Look for it when:** Register front/profile/oblique silhouette sections
**Returns / produces:** Local ring observations and loft profiles
**Limits / fallback:** Require registered camera/axis; reject contradictory evidence; simple loft fallback
**Transfer ideas:** Fit ellipsoid-like machine housing or creature trunk; preserve extent and uncertain oblique measurements.
**Read:** `scripts/stable/ring_fit.py`; `references/multi-view-rings.md`

```python
Rings(self, rows, z, front_exp, back_exp)
Rings.profile(self, nstations=81, n=180)
fit(rows, observations, *, base=2.18, soft=True, regularization=0.02, control_supports=None)
```

**Adjacent candidates:** `fit_points`, `hard_surface_kit`, `loft`, `orientation`, `parts`, `reference_fit`.

## character_refine — Character / optional

**Operation:** Local anatomically motivated fields/patches for feature roots, facial relief, hand transition and wrist twist.
**Look for it when:** Refine palm, digit-root, face relief and wrist
**Returns / produces:** Local shape, field or face surface refinement
**Limits / fallback:** Inspect seams and anatomy; no auto-rigging
**Transfer ideas:** Flexible organic mascot, glove, sleeve transition; inspect contact and protect unaffected geometry.
**Read:** `scripts/stable/character_refine.py`; `references/character-anatomy-and-drape.md`

```python
front_relief(theta, z, features)
digit_root_union(palm, digits, xyz)
wrist_roll(points, angle_deg)
feathered_face(rgb, mask, x, y, base, angular_weight=1.0, shade_correction=0.0, feather_px=16.0, blur_px=15.0)
```

**Adjacent candidates:** `face_kit`, `garment_drape`, `hair_locks`, `skin_join`.

## face_kit — Character / optional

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

## hair_locks — Character / optional

**Operation:** Construct strand groups, locks, broad hair volume, braid geometry and optional filler; visually inspect gaps.
**Look for it when:** Create broad hair volume, locks and woven braids
**Returns / produces:** Hair meshes and surface resources
**Limits / fallback:** Filling needs VTK; no strand simulation
**Transfer ideas:** Decorative rope, cloth fringe, fiber bundles if intersection acceptable. Braid may visibly approximate weaving yet strands intersect; not mechanical cable topology.
**Read:** `scripts/stable/hair_locks.py`; `references/hair-and-braids.md`

```python
HairVolume(self, rows, power=2.25)
lock(volume, points, width, profile=(0.4, 0.7, 0.9, 1, 1, 1, 0.9, 0.7, 0.3), depth=0.55, lift=0.0, flat_start=0.3, ridges=5, ridge=0.05, out=None, sides=48, step=0.0022, texture_length=0.12)
braid(centre, half_width, spacing=1.0, side=(1, 0, 0), phase=0.6, ridges=5, ridge=0.05, sides=48, step=0.0016, texture_length=0.12)
filling(pieces, scalp, keep, bounds, step=0.0024, join=0.008)
gaps(volume, pieces, keep, reach=0.007, count=6000)
```

**Adjacent candidates:** `character_refine`, `face_kit`, `garment_drape`, `skin_join`.

## garment_drape — Character / optional

**Operation:** Sample supported open cloth-like radial panels over a carrier, respecting radial outline and supported region.
**Look for it when:** Drape supported garment panels over shoulders or waist
**Returns / produces:** Garment panels and diagnostic information
**Limits / fallback:** VTK; geometric supported drape, not cloth dynamics; inspect carrier
**Transfer ideas:** Loose banner draped over a curved machine, canopy shroud, apron or garment; static supported geometry not cloth dynamics.
**Read:** `scripts/stable/garment_drape.py`; `references/character-anatomy-and-drape.md`

```python
RadialSupport(self, vertices, faces, center=(0, 0))
build_drape(support, theta, z, minimum_radius, clearance=0.01, thickness=0.0015, inward_relax=0.006, fold_amplitude=0.006, fold_count=12, smoothing=(1.2, 1.6), passes=5)
check_drape(support, inner)
```

**Adjacent candidates:** `character_refine`, `cover`, `face_kit`, `fit_points`, `hair_locks`, `multi_camera`, `skin_join`, `spatial_inspect`.

## skin_join — Character / optional

**Operation:** Join selected closed overlapping solids into one smooth outer skin; retain original source arrays.
**Look for it when:** Blend selected overlapping closed parts into continuous skin
**Returns / produces:** Joined mesh and optionally preserved source
**Limits / fallback:** VTK; preserve source before UV, keep parts separate if not needed
**Transfer ideas:** Blend a mascot limb root or smooth external manifold junction; not hollow bore/pressure fitting or exact sharp interface.
**Read:** `scripts/stable/skin_join.py`; `references/skin-join.md`

```python
join(pieces, blend=0.006, step=None, triangles=60000)
join_group(name, color, blend=0.006, step=None, triangles=60000, *, source_path)
```

**Adjacent candidates:** `carve`, `character_refine`, `face_kit`, `garment_drape`, `hair_locks`, `loft`.

## cover — Fitting / optional

**Operation:** Fit a shell or thick covering to the complete closed carrier assembly; drop a sheet with stated obstacles/anchors; diagnose sampled penetrations.
**Look for it when:** Fit thick armor, clothes, padding or cloth over carrier
**Returns / produces:** Cover meshes, dropped cloth, poke checks
**Limits / fallback:** Validated closed carriers, VTK; inspect actual clearance; use loft when adequate
**Transfer ideas:** Padded tire belt, robot shell, armor, clothing, case liner or supported cloth. Include every relevant protrusion; sampled checks are not global clearance guarantees.
**Read:** `scripts/stable/cover.py`; `references/cover-and-landmarks.md`

```python
Carrier(s, meshes, step=0.002, band=0.03, box=None, pad=None)
Carrier.cover(s, where, gap=0.001, thick=0.003, bridge=0.0, edge=None, round=0.5, triangles=None, smooth=0.8)
Carrier.add(s, *meshes)
drop(carrier, sheet, pinned=None, thick=0.004, steps=260, floor=0.0, rub=0.6, stiff=0.25, settle=3, film=None, small=8)
pokes(inner, outer, base=None, limit=0.0005, look=0.03)
```

**Adjacent candidates:** `fastcut`, `fit_points`, `garment_drape`, `loft`, `multi_camera`, `spatial_inspect`.

## fit_points — Fitting / optional

**Operation:** Fit parameter values or local vertex displacements from named correspondence observations. Lock reference frame; reserve checks; protect unaffected region.
**Look for it when:** Fit authored settings to corresponding visible named landmarks
**Returns / produces:** Fitted settings and residual/camera information
**Limits / fallback:** Reserved points, locked camera, known/assumed scale; no metric reconstruction; lift/bend/fit_slow experimental
**Transfer ideas:** Align sleeve end to socket, match housing profile or mask landmarks. Point error is not whole-surface accuracy; local warp helpers experimental.
**Read:** `scripts/stable/fit_points.py`; `references/cover-and-landmarks.md`

```python
View(s, name, size, pixels, yaw=0.0, pitch=5.0, yaw_free=25.0, flat=False, weight=1.0, pitch_free=12.0)
fit(points, start, limits, views, fixed=None, loose=0.35, tolerance=2.0, tries=5, seed=1, focal=1.6, extra=None)
project(c, P, size, flat=False)
Result.report(s)
bend(p, source, target, reach=None, stiff=0.0)
lift(names, result, views=None, keep=0.02)
fit_slow(points, start, limits, views, rounds=3, workers=1, step=0.08, **k)
```

**Adjacent candidates:** `construction_plan`, `construction_reuse`, `cover`, `garment_drape`, `lettering`, `orientation`, `photo_check`, `reference_fit`, `ring_fit`.

## lettering — Appearance / optional

**Operation:** Build real text geometry or texture, from authored content or readable reference crop; map wrapped or engraved markings.
**Look for it when:** Add genuine lettering from photo box, wrapped or engraved
**Returns / produces:** Text mesh or texture label
**Limits / fallback:** Read actual text; never invent unreadable characters
**Transfer ideas:** Control plate, flag, cloth tag, instrument scale, tire lettering. Use texture for cheap fine paint; don't invent illegible text.
**Read:** `scripts/stable/lettering.py`; `references/lettering.md`

```python
from_photo(text, box, camera, surface, side, fallback=None, **k)
add_text(text, color, **k)
add_engraved(text, color, fill=None, *, panel_width, panel_height, thickness, cut, **k)
label_image(text, width, height, color, background, pixels_per_unit=600, margin=0.08, border=0.0, **k)
text_geo(text, *, height=None, width=None, center=(0, 0, 0), side=None, right=None, up=None, turn=0.0, surface=None, cylinder=None, arc=None, depth=None, note=None, **look)
quad(width, height, center, offset=0.001, **place)
```

**Practical notes:** For existing flat front support with known author-space surface point, add_text('WORD', (25,25,25), height=.006, center=(0,-.03,.04), side='front', exact=True) places true glyphs in the current group. surface= is for projecting onto a named carrier when needed; inspect offset/occlusion. For fine markings on sparse meshes use label_image + quad + Textured and preview_uv.

**Adjacent candidates:** `fastcut`, `finish`, `fit_points`, `hard_surface_kit`, `photo_check`, `preview_uv`, `reference_fit`, `texture_multiview`, `textured`, `uv_local`.

**Runnable optional fixtures:** [texture_label.py](../examples/texture_label.py)

## finish — Appearance/QC / optional

**Operation:** Assign named material behavior and optionally inspect transparency or loose groups. Look supplies approximate transparent preview.
**Look for it when:** Assign materials, bevel edges or identify floating parts
**Returns / produces:** Finished GLB and advisory gap checks
**Limits / fallback:** Inspect intentional overlap; no global watertightness guarantee
**Transfer ideas:** Verify a cup or clear specimen cover exposes contents; transparent visual approximation not full refraction or layered PBR.
**Read:** `scripts/stable/finish.py`; `references/finishing.md`

```python
apply(path, materials=None, cats=None, sizes=None)
export(path, materials=None, textured=None)
loose(path, ignore=(), cells=260, smallest=0.01, anchor='ground')
Look.draw(s, yaw, pitch, size=(960, 640), zoom=1.0, ss=2)
```

**Practical notes:** finish.export(path, materials={'part-name prefix':'paint','Brass*':'metal'}) preserves names and applies materials. Match case-insensitive substring or a wildcard; inspect matched names. Original Studio preview shows approximate vertex color, not PBR reflections. finish.py model.glb gives advisory loose-part checks.

CLI example from skill root:
```sh
python scripts/stable/finish.py model.glb --out look
```

**Adjacent candidates:** `construction_reuse`, `lettering`, `multi_camera`, `parts`, `portable`, `preview`, `preview_uv`, `textured`.

## textured — Appearance / optional

**Operation:** Export named mesh groups plus UV charts/images in a GLB; track texture coverage and intended wrap.
**Look for it when:** Combine embedded UV texture charts with named colored parts
**Returns / produces:** Embedded-texture GLB
**Limits / fallback:** Unique clamp charts for labels; repeat only as intended
**Transfer ideas:** Low-poly label, paint, grain, fabric or chart. Use existing texture-preserving exporter rather than share-only exporter for UV details.
**Read:** `scripts/stable/textured.py`; `references/uv-material-finishing.md`

```python
Textured.image(s, key, picture, wrap='repeat')
Textured.add(s, name, p, f, uv, image, n=None, rough=0.8, metal=0.0, tint=(255, 255, 255))
Textured.export(s, path, groups=None)
uv_report(p, f, uv, pixels, repeat=True)
front_chart(p, f, rect, back_from=0.0, n=None)
```

**Adjacent candidates:** `construction_reuse`, `finish`, `lettering`, `multi_camera`, `parts`, `portable`, `preview`, `preview_uv`, `texture_multiview`, `uv_local`.

**Runnable optional fixtures:** [texture_label.py](../examples/texture_label.py)

## uv_local — Appearance / optional

**Operation:** Use compatible landmark correspondences to warp a local chart.
**Look for it when:** Warp a local texture chart with compatible landmarks
**Returns / produces:** Local texture chart
**Limits / fallback:** Visible corresponding landmarks; no global unwrap
**Transfer ideas:** Label on a flat low-poly enclosure, picture of a painted shield, face island; not generic unwrap or metric reconstruction.
**Read:** `scripts/stable/uv_local.py`; `references/uv-material-finishing.md`

```python
warp_map(U, V, uv, xy)
texture_chart(rgb, uv, xy, mask, base, width=640, height=640, feather=18)
```

**Adjacent candidates:** `lettering`, `preview_uv`, `texture_multiview`, `textured`.

## texture_multiview — Appearance / optional

**Operation:** Project multiple registered references onto existing unique static UV charts with visibility/confidence handling.
**Look for it when:** Project reference views onto existing unique static UV charts
**Returns / produces:** Textured GLB and projection diagnostics
**Limits / fallback:** Mask visibility; direct projection first; keep source; no geometry edits
**Transfer ideas:** Multi-sided painted housing, garment, vehicle panel or face; do not use as geometry repair.
**Read:** `scripts/stable/texture_multiview.py`; `references/multi-view-texture.md`

```python
run(model, plan, output, landmarks=False)
choose_registration(control, target, size)
```

CLI example from skill root:
```sh
python scripts/stable/texture_multiview.py model.glb plan.json --out projected.glb
```

**Adjacent candidates:** `lettering`, `preview_uv`, `textured`, `uv_local`.

## photo_check — Inspection / conditional required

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

## reference_fit — Inspection / optional

**Operation:** Project into a locked orthographic or perspective camera and overlay reference observations on geometry.
**Look for it when:** Overlay actual GLB on locked drawing/photo camera
**Returns / produces:** Overlay and camera record
**Limits / fallback:** No metric certification; lock camera and inspect image
**Transfer ideas:** A diagram against a lamp profile, local mechanical contact alignment, or consistent character proportion views.
**Read:** `scripts/stable/reference_fit.py`; `references/hard-surface-and-inspection.md`

```python
solve_camera(model_points, pixels, size, center, extent, principal=None, focal_px=None, yaw=None, weights=None, tolerance=4.0)
fit_overlay(source, image, config, out, mask_path=None)
Perspective.record(self)
```

CLI example from skill root:
```sh
python scripts/stable/reference_fit.py model.glb master.png camera.json --out fit
```

**Adjacent candidates:** `fit_points`, `lettering`, `multi_camera`, `orientation`, `photo_check`, `preview`, `ring_fit`.

## preview — Inspection / core

**Operation:** Draw actual GLB vertex colors via original cheap CPU orbit rasterizer.
**Look for it when:** Render actual GLB stills and orbit with CPU raster
**Returns / produces:** Stills and video
**Limits / fallback:** Default vertex-color raster; NumPy fallback; not full PBR
**Transfer ideas:** Fast visual passes for geometry and shape; sparse meshes can hide painted labels, never treat absence as geometry failure.
**Read:** `scripts/stable/preview.py`; `references/camera-and-environment.md`

```python
main()
read_glb(src)
```

**Practical notes:** Default CLI outputs hero.png, side.png, rear.png, clay.png and turntable.mp4 (or fallback GIF), plus audit.json. Avoid looking for orbit.mp4: rename/copy the actual returned orbit_file when a delivery requires that filename. Use --frames 0 for stills-only; --yaw/--pitch set hero orientation. For matched view comparisons choose consistent scale and neutral lighting.

CLI example from skill root:
```sh
python scripts/stable/preview.py model.glb --out preview --frames 72
```

**Adjacent candidates:** `construction_reuse`, `finish`, `multi_camera`, `parts`, `portable`, `reference_fit`, `textured`.

## multi_camera — Inspection / optional

**Operation:** Single-loaded actual GLB orthographic named-angle and focus inspection; clay, unlit, shaded or mask modes, matched scale.
**Look for it when:** Inspect multiple orthographic views, clay and closeups from one load
**Returns / produces:** Named views and contact sheet
**Limits / fallback:** For perspective/interiors, use inspect_views if available
**Transfer ideas:** Reverse and underside closeups, joint silhouette, repairs in fixed view; cannot truly put camera inside a room.
**Read:** `scripts/stable/multi_camera.py`; `references/hard-surface-and-inspection.md`

```python
Camera.draw(self, yaw, pitch, scale, center=None, size=(960, 640), mode='shaded', pixel_origin=None)
Camera.stats(self)
contact_sheet(images, title='Studio CPU inspection', tile=(420, 280), cols=3)
Camera.fit_scale(self, size, views=VIEWS, center=None)
Camera.project(self, points, yaw, pitch, scale, center=None, size=(960, 640), pixel_origin=None)
```

**Practical notes:** Run python scripts/stable/multi_camera.py model.glb --out inspect --camera underside 30 -65 to add a lower camera to default views; --only-custom omits defaults. Output sheet.png and report.json. Focus is in glTF world coordinates. Use preview for turntable only if needed.

CLI example from skill root:
```sh
python scripts/stable/multi_camera.py model.glb --out inspect
```

**Adjacent candidates:** `construction_reuse`, `cover`, `finish`, `garment_drape`, `inspect_views`, `native`, `parts`, `portable`, `preview`, `preview_uv`, `reference_fit`, `spatial_inspect`, `textured`, `visibility_map`.

## inspect_views — Inspection / optional

**Operation:** Read static GLB world meshes and use optional CPU3D perspective engine to frame named parts, inspect visibility and place arbitrary interior/low/rolled cameras.
**Look for it when:** Inspect actual GLB from interior, perspective or arbitrary camera
**Returns / produces:** Views and visibility diagnostics
**Limits / fallback:** Optional separate CPU3D Python engine; use multi_camera/preview otherwise
**Transfer ideas:** Camera under a roof, behind furniture or inside moving local set; first check free camera position; never delete a blocker just to pass a shot.
**Read:** `scripts/stable/inspect_views.py`; `references/camera-and-environment.md`

```python
main()
whole_view(lo, hi, side, aspect, fov=35, fill=1.1)
rooms(parts, eye)
read_parts(path)
load_engine(path)
```

CLI example from skill root:
```sh
python scripts/stable/inspect_views.py model.glb --out inspect_free --checks character --engine /path/to/cpu3d-phyon
```

**Adjacent candidates:** `multi_camera`, `native`, `orientation`, `scene_assembly`, `visibility_map`.

## preview_uv — Inspection / optional

**Operation:** Read actual embedded base-color textures per pixel; use matched projection where testing lettering or paint.
**Look for it when:** Inspect embedded texture detail per pixel
**Returns / produces:** Per-pixel previews
**Limits / fallback:** Label alternate renderer; NumPy fallback
**Transfer ideas:** 12-triangle label invisible in vertex-sampled preview but clear per-pixel; don't subdivide unchanged geometry to repair a renderer limitation.
**Read:** `scripts/stable/preview_uv.py`; `references/uv-material-finishing.md`

```python
main()
Scene.draw(s, yaw, pitch, w, h, mode='shaded', ss=2, zoom=1.0, focus=(0, 0, 0))
Scene(s, path)
RasterUV(s, images=())
```

CLI example from skill root:
```sh
python scripts/stable/preview_uv.py model.glb --out preview --frames 72
```

**Adjacent candidates:** `finish`, `lettering`, `multi_camera`, `texture_multiview`, `textured`, `uv_local`.

**Runnable optional fixtures:** [texture_label.py](../examples/texture_label.py)

## scene_assembly — Scene planning / optional

**Operation:** Place named bounded objects, plan static footprint routes, solve translation for coincident child/parent anchors or lowest support.
**Look for it when:** Place named objects; plan flat routes and align contact/support
**Returns / produces:** Placement, static route and contact translation
**Limits / fallback:** Named proxies, broad phase/2D; no dynamic physics
**Transfer ideas:** A belt pouch, contact switch from grip to tray, mechanical hinge, camera carried by cabin; supply rotation separately and check real contact.
**Read:** `scripts/stable/scene_assembly.py`; `references/scene-assembly.md`

```python
BoxIndex.place_near(self, name, local_box, preferred, domain, step=0.1, maxring=10, method='hash', exclude=())
FootprintRouter.plan(self, start, goal, radius=0.3, step=0.12, method='hash', sample=0.045, max_nodes=50000)
attached_translation(parent_R, parent_t, parent_anchor, child_R, child_anchor)
support_translation(vertices, R, xy, height)
```

**Adjacent candidates:** `construction_plan`, `contact_steps`, `floor_map`, `inspect_views`, `motion_follow`, `motion_math`, `motion_rings`, `orientation`, `visibility_map`.

## floor_map — Scene planning / optional

**Operation:** Rasterize static 2D collision occupancy over an explicit vertical band; reuse signed map and route with conservative radius.
**Look for it when:** Plan repeated routes around complex static meshes
**Returns / produces:** Reusable flat floor map and route
**Limits / fallback:** One flat floor; stale signature rejection; simple router when sufficient
**Transfer ideas:** Short cart passes under beam, tall cart detours, local crawl plane on moving vehicle if appropriate; full volume envelope and stale map checks.
**Read:** `scripts/stable/floor_map.py`; `references/floor-maps.md`

```python
FloorMap(self, meshes, bounds, cell=0.05, low=0.1, high=1.75, fast=True)
FloorMap.route(self, start, goal, *, radius=0.29, step=0.14, sample=0.035, corner=0.08, snap_goal=False, max_nodes=16000)
FloorMap.save(self, path)
FloorMap.load(cls, path, expected_signature, fast=True)
```

**Adjacent candidates:** `contact_steps`, `scene_assembly`.

## contact_steps — Motion / optional

**Operation:** Create finite timed, local step/paw contact targets and phases along prechecked flat route; no full skeleton motion.
**Look for it when:** Schedule finite human or quadruped foot/paw anchors
**Returns / produces:** Contact targets and phase state
**Limits / fallback:** Prechecked flat route, rig-specific offset; no dynamic balance/gallop
**Transfer ideas:** Human feet, quadruped paws, mechanical crawler on rigidly transformed wall-local plane. No full-body balance or gallop physics.
**Read:** `scripts/stable/contact_steps.py`; `references/directed-studio.md`

```python
Steps(self, arc, a, b, off, cycle, phases, swing, lift)
Steps.anchor(self, s, i)
Steps.state(self, s, i)
```

**Adjacent candidates:** `floor_map`, `motion_adaptive`, `motion_math`, `orientation`, `scene_assembly`.

## motion_adaptive — Motion / optional

**Operation:** Cache exact pure subproblems, preserve still components, gate simple reach, and sample prepared paths.
**Look for it when:** Reuse exact components; bound reach or prepare routes
**Returns / produces:** Cache, reach diagnostics and route samples
**Limits / fallback:** Full exact keys; reevaluate planted limb if parent moves; no collision certificate
**Transfer ideas:** Solve one identical local rig pose for many rigid placements; not across different local targets or stateful actor histories.
**Read:** `scripts/stable/motion_adaptive.py`; `references/adaptive-motion.md`

```python
ComponentCache.evaluate(self, name, dependencies, compute, counts=None, counter=None)
dependency_key(*values)
check_reach(root, target, l1, l2, flex_max=math.pi, reserve=0.0, tol=1e-09)
prepare_route(router, start, goal, stage=None, *, radius=0.57, clearance=None, step=0.1, sample=0.025, corner=0.24, start_heading=None, end_heading=None, max_nodes=50000)
sample_route(path, lengths, yaw, progress)
reach_interval(l1, l2, flex_max=math.pi, reserve=0.0)
```

**Adjacent candidates:** `construction_plan`, `construction_reuse`, `contact_steps`, `hard_surface_kit`, `motion_frames`, `motion_math`, `motion_primitives`, `motion_rig`, `orientation`.

## motion_math — Motion / operator helper

**Operation:** Analytic two-bone IK with lengths, pole and limits; small math for interpolation, proper rotation and normals.
**Look for it when:** Analytic two-bone IK and mesh normal calculation
**Returns / produces:** Joint/end/bend state diagnostics and mesh arrays
**Limits / fallback:** Authored pole, appropriate joint limits and contacts; no arbitrary loops
**Transfer ideas:** Human limb, robotic manipulator, two-link mechanical legs or bird-inspired joint chain; not collision planner.
**Read:** `scripts/stable/motion_math.py`; `references/motion.md`

```python
solve2(o, t, l1, l2, pole, state=None, dt=1 / 30, flex_max=np.pi)
limb_pose(root, target, l1, l2, pole)
normals(p, f)
rot_axis(axis, theta)
smooth(x)
smoother(x)
```

**Adjacent candidates:** `contact_steps`, `motion_adaptive`, `motion_follow`, `motion_frames`, `motion_rig`, `motion_rings`, `orientation`, `scene_assembly`.

## motion_frames — Motion / restricted helper

**Operation:** Compile/evaluate explicit weighted local-frame deformation; preserve bind offsets and topology.
**Look for it when:** Evaluate authored weighted local frame deformation
**Returns / produces:** Posed vertex buffers
**Limits / fallback:** Bind compensation; weights nonnegative sum to one; not imported-mesh auto-rig
**Transfer ideas:** Bend known limb/sleeve or flexible mechanical section with declared weights; no arbitrary imported rigging.
**Read:** `scripts/stable/motion_frames.py`; `references/motion.md`

```python
Kernel.frame(self, name)
Kernel.compile(self)
Kernel.set(self, name, R, t)
Kernel.pose(self, T=None)
```

**Adjacent candidates:** `motion_adaptive`, `motion_math`, `motion_rig`.

## motion_rig — Motion / optional

**Operation:** Evaluate explicit authored procedural rig records and pose named components via original player.
**Look for it when:** Load/evaluate authored procedural rig for existing player
**Returns / produces:** Named posed geometry and diagnostics
**Limits / fallback:** Authored rig JSON; no generic imported GLB auto-rig
**Transfer ideas:** Humanoid, custom articulated creature or mechanically authored chain if compatible; don't infer full rig from GLB.
**Read:** `scripts/stable/motion_rig.py`; `references/motion.md`

```python
Rig(self, d, L=DefaultMath)
Rig.pose(self, act, t)
load(path, L=DefaultMath)
```

**Adjacent candidates:** `motion_adaptive`, `motion_frames`, `motion_math`, `motion_primitives`, `motion_puppeteer`, `motion_recipes`.

## motion_rings — Motion / restricted helper

**Operation:** Pose controlled ring grids, structured normals, and rigid rolling support; require topology and physical hypotheses.
**Look for it when:** Controlled ring pose, exact structured normals, rigid rolling
**Returns / produces:** Ring poses/normals or rolling transforms
**Limits / fallback:** Known topology; generic normals fallback; deep bend can intersect; no force simulation
**Transfer ideas:** Bent sleeve, tentacle section, rolling barrel or wheel; no dynamics/collision guarantee.
**Read:** `scripts/stable/motion_rings.py`; `references/motion.md`

```python
ControlledLimb.pose(self, root, target, pole, adaptive=False)
RingNormals(self, nr, na, faces, loft=M.loft, slow=M.normals)
support_roll(points, angles)
```

**Adjacent candidates:** `motion_follow`, `motion_math`, `orientation`, `scene_assembly`.

## motion_follow — Motion / restricted helper

**Operation:** Cheap sparse secondary follower for authored cloth accessory and replayable trace.
**Look for it when:** Sparse cape/scarf secondary motion and replay
**Returns / produces:** Follower state or prepared trace
**Limits / fallback:** Authored 24fps protocol; not cloth dynamics
**Transfer ideas:** Cape, strap, flag, tassel; limited fixed authored protocol, not complete collision cloth sim.
**Read:** `scripts/stable/motion_follow.py`; `references/motion.md`

```python
ClothFollower.step(self, g)
compile_trace(trace, ranks=(2, 4, 6, 8, 10, 12, 16, 24, 32, 64, 120), rms_mm=1.0, max_mm=3.0)
```

**Adjacent candidates:** `motion_math`, `motion_rings`, `orientation`, `scene_assembly`.

## motion_puppeteer — Acting / optional

**Operation:** Apply local acting cues to motivated focus, breath and stillness; selective bounded timing/posture.
**Look for it when:** Apply focus, breath, motivated stillness and bounded effort
**Returns / produces:** Local angle, breath, effort cues
**Limits / fallback:** B normal; C selective; preserve anchors and original player
**Transfer ideas:** Person listening, mechanical mascot with expressive attention, character holding position; B normally, C when warranted, anchor checks.
**Read:** `scripts/stable/motion_puppeteer.py`; `references/digital-puppeteer.md`

```python
target_angles(eye, target, torso_R, yaw_deg=55.0, up_deg=13.0, down_deg=30.0)
breath_cycle(t, period, phase=0.0)
posture_window(t, times)
effort_progress(u, power=1.0)
```

**Adjacent candidates:** `motion_primitives`, `motion_recipes`, `motion_rig`.

## motion_recipes — Motion / optional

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

## motion_primitives — Motion / optional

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

## visibility_map — Rendering / optional

**Operation:** Conservatively skip camera-frustum invisible submissions and exact reusable rigid-local opaque depth maps with validity checks.
**Look for it when:** Conservatively filter geometry submission to camera and cache opaque depth
**Returns / produces:** Submission decisions and optional map
**Limits / fallback:** Fail open; matching rigid camera/geometry; preserve complete world and contacts
**Transfer ideas:** Train, cabin or repeated moving set; keep world state complete. Camera and geometry must match, fail open for dynamic/transparent/uncertain parts.
**Read:** `scripts/stable/visibility_map.py`; `references/virtual-film-set.md`

```python
Camera.may_see(self, b, R=_ID, t=_ZERO)
VisibilityMap.build(cls, camera, vertices, faces, *, visibility_state, raster=None)
VisibilityMap.valid_for(self, camera, current_key)
submission(camera, b, R=_ID, t=_ZERO, *, visibility=None, current_key=None, direct_opaque=False)
relative_frame(owner_R, owner_t, object_R, object_t)
geometry_key(vertices, faces, visibility_state)
```

**Adjacent candidates:** `inspect_views`, `multi_camera`, `native`, `orientation`, `scene_assembly`.

## native — Rendering / backend

**Operation:** Internal original native raster interface; reuse loaded renderer as appropriate.
**Look for it when:** Original CPU raster wrapper
**Returns / produces:** Raster image buffers
**Limits / fallback:** Not authoring tool; prefer preview or multi_camera
**Transfer ideas:** Use via preview/multi_camera; not a subject-specific authoring tool.
**Read:** `scripts/stable/native.py`; `references/camera-and-environment.md`

```python
Raster(self)
```

**Adjacent candidates:** `inspect_views`, `multi_camera`, `visibility_map`.

## soft_raster — Rendering / backend

**Operation:** Software fallback for drawing/texture without compiled backend.
**Look for it when:** Drawing fallback without compiler
**Returns / produces:** Raster image buffers
**Limits / fallback:** Internal; prefer preview or preview_uv
**Transfer ideas:** Use documented previews rather than calling internal raster primitives unnecessarily.
**Read:** `scripts/stable/soft_raster.py`; `references/camera-and-environment.md`

```python
draw(q, f, shape, colors=None)
Textures.draw(s, q, f, shape, tint, uv, tex, light, back)
```

**Adjacent candidates:** .

## construction_reuse — Planning / geometry reuse / optional

**Operation:** Cache immutable local meshes by complete geometry keys, independently vary proper transform and uniform material color, share buffer/accessor payloads in normal static GLB.
**Look for it when:** Separate immutable local geometry from named rigid placements, reuse a template across independent assets and regenerate only changed shape keys.
**Returns / produces:** Immutable Mesh and independently named Instance records; shared static GLB; optional baked arrays.
**Limits / fallback:** Geometry key includes all constructor inputs, baked color, resolution, fit scopes. Uniform tint independent only when Mesh.c is None; no UV/skin/animation/transparency or arbitrary material features in shared exporter. Use parts/textured exporters where needed; do not confuse storage with render savings.
**Transfer ideas:** One leg template for a beetle or chair, lantern globes at different positions/scales, repeated stall and NPC components. Reuse alone does not optimize rendering.
**Read:** `scripts/stable/construction_reuse.py`; `references/construction-planning.md`

```python
ReuseBank.template(self, signatures, component, build, counts=None)
ReuseBank.instance(self, plan, component, build, *, signatures=None, frames=None, scale=(1, 1, 1), color=(255, 255, 255), counts=None)
ReuseBank.bake(self, namespace, instance, counts=None)
ReuseBank.prune(self, namespace, active_names)
export_shared(path, instances, *, share=True)
Mesh (class; inspect constructor/fields)
Instance (class; inspect constructor/fields)
ReuseBank(self)
```

**Adjacent candidates:** `construction_plan`, `finish`, `fit_points`, `hard_surface_kit`, `motion_adaptive`, `motion_primitives`, `multi_camera`, `orientation`, `parts`, `portable`, `preview`, `textured`.

**Runnable optional fixtures:** [local_reuse.py](../examples/local_reuse.py)

## spatial_inspect — Inspection / fitting / optional

**Operation:** Reject disjoint world bounds, sample actual posed source geometry into reusable local closed Carrier fields, refine overlapping triangle regions under a budget, or support a panel from nearby actual carrier samples.
**Look for it when:** Inspect a named suspected intersection, hidden hinge travel or support a posed panel using actual carrier surfaces.
**Returns / produces:** Advisory status, sampled depth and world witness, counts and budgets; shifted support grid and row offsets.
**Limits / fallback:** Closed target fields (optional VTK); source-only can be open. HIT is sampled, disjoint bounds alone are clear, other outcomes indeterminate. No exact or continuous collision or cloth physics; static local reuse only, rebuild changed geometry. Inspect and escalate as warranted.
**Transfer ideas:** Fingers/box, lid/lamp, hinge swing, clothing/armor/padded belts. Use directional source checks with a fixed target; no full-field dynamic cloth solver.
**Read:** `scripts/stable/spatial_inspect.py`; `references/spatial-inspection.md`

```python
Solid(self, name, p, f, step=0.004, band=0.036, make_grid=True)
Solid.info(self)
Pose (class; inspect constructor/fields)
pose(s, R=None, t=(0, 0, 0))
bbox_overlap(a, b)
directional_query(a, b, threshold=0.002, adaptive=True, budget=10000)
query(a, b, threshold=0.002, adaptive=True, budget=10000)
support_panel(grid, carrier_vertices, longitudinal, outward, window=0.046, lateral_window=0.065, gap=0.017, smooth=1.3, chunk=64)
```

**Adjacent candidates:** `cover`, `garment_drape`, `multi_camera`.

## Separate optional CPU3D perspective engine

Perspective, static and dynamic snapshots, native fast Preview, Framer, named camera, shadows, visibility; separate optional engine.
Distinct from original Studio preview. inspect_views bridge vertex-samples textures; not full GLB PBR. Availability/version check. StaticView preparation reused only while scene/light unchanged.
Examples: StaticView(scene,W,H,shadows=True).frame(camera); Preview(scene,W,H).frame(camera,time=t); Framer(scene,W,H).inspect(camera,ids)
See `references/camera-and-environment.md` and `references/virtual-film-set.md`.

## Development / regression inventory

Smoke scripts (not general authoring instructions):
- `scripts/stable/smoke.py`
- `scripts/stable/smoke_adaptive_motion.py`
- `scripts/stable/smoke_construction_plan.py`
- `scripts/stable/smoke_construction_reuse.py`
- `scripts/stable/smoke_cover_landmarks.py`
- `scripts/stable/smoke_directed_studio.py`
- `scripts/stable/smoke_finish.py`
- `scripts/stable/smoke_floor_map.py`
- `scripts/stable/smoke_four_methods.py`
- `scripts/stable/smoke_hard_surface.py`
- `scripts/stable/smoke_lettering.py`
- `scripts/stable/smoke_motion.py`
- `scripts/stable/smoke_photo_check.py`
- `scripts/stable/smoke_puppeteer.py`
- `scripts/stable/smoke_scene_assembly.py`
- `scripts/stable/smoke_skin_join.py`
- `scripts/stable/smoke_spatial_inspect.py`
- `scripts/stable/smoke_texture_multiview.py`
- `scripts/stable/smoke_visibility_map.py`

Backend sources (not separate user tools):
- `scripts/stable/raster.cpp`
- `scripts/stable/raster_uv.cpp`
- `scripts/stable/texture_atlas.cpp`
