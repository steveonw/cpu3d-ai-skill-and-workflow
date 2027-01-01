# CPU3D Hybrid v2.6 — Virtual Film Set
January 1, 2027. Approved by the project director after the Alpine Express experiments. The v2.5 modeling and directed studio foundations, motion library, original scene-led player and Studio raster remain unchanged. Added optional render-submission helpers and workflow, not a new engine or default global culling.

## What is locked
- Named, intact scene modules and authored camera-only cutaway masks (camera-facing wall/roof out, opposite wall retained; closed shots remain closed). Physical geometry, actor state, route/support/contact calculations, edits and exports are not camera-dependent.
- Conservative early perspective frustum rejection of bounded geometry before its mesh is built/transformed.
- Optional cached local depth mask of **actual retained opaque** triangles, using the original raster depth-only path. For a camera rigidly attached to a room, carriage or moving chassis, reuse the mask in that same frame. Erode and bias occluder depth, require strict full padded rectangle blockage, and keep uncertain objects.
- Explicit camera/geometry/opacity/visibility-state dependency. Invalidate/rebuild on relative camera, lens, resolution, near plane, wall, door or blocker changes; default to submitting if uncertain. Never apply to shadows, reflection/transmission or incomplete geometry.
- Choose the cheap appropriate mode. Frustum normally; opaque cache selectively indoors. Do not force the per-part bounds variant or replace the player with the unapproved batched IK experiment.

[Reusable guide](../references/virtual-film-set.md) · [helper](../scripts/stable/visibility_map.py) · [regression](../scripts/stable/smoke_visibility_map.py).

## Evidence: previous camera-stage experiment
Frozen 100 active walkers in eight original modeled carriages, unchanged animation and native RGB raster. Thirty matched camera/time combinations at 960×540, eight CPU workers, rotated order; CPU sums for geometry submission + raster, not elapsed or full production pipeline. A all geometry (complete), B shot masks (intentional cutaway), C B + frustum.

| Mode | CPU s | Mean triangles submitted | Mean actors submitted |
|---|---:|---:|---:|
| A | 49.018 | 2,066,214 | 100 |
| B | 47.113 | 1,918,886 | 100 |
| C | 21.849 | 824,214 | 41.53 |

C used 55.4% less CPU than A overall, 80.7% less on the 20 side-view frames alone (A 31.939 s, B 29.237 s, C 6.179 s). Mean 12.30 submitted people in side shots. B vs C zero changed raw pixels over 30×960×540; repeated separate bounds/visual check also zero violations/changes. A vs B intentionally different images. Closed aisle/wide views still submitted all 100. Original camera stage's 18 s film rendered at 12 fps in 18.26 elapsed render seconds, not a matched comparison to earlier 24 fps film.

## Evidence: opaque visibility experiments
Thirty-six matched camera/time combinations across six angles (long/reverse aisle, through windows, side cutaway, high/low exterior), eight workers, same original recording. Separate paired C baseline in each round to account for execution variation.

| Run | Variant | CPU s | Actors submitted (sum) | Change vs same C |
|---|---|---:|---:|---:|
| Depth | C ordinary frustum | 40.60 | 1,933 | baseline |
| Depth | D recompute opaque depth, whole-body bounds | 39.93 | 1,691 | 1.7% lower |
| Depth | E recompute opaque depth, grouped bounds | 41.73 | 1,613 | 2.8% higher |
| Cache | C ordinary frustum | 35.37 | 1,933 | baseline |
| Cache | F cached camera-local opaque depth | 33.23 | 1,766 | 6.1% lower |
| Cache | G F plus static module rejection | 31.89 | 1,766 | 9.8% lower |

G rejected 92 additional static submissions. Six cache maps cost 0.142 s extra one-time CPU; include that if comparing short shots. Aisle subset C 20.83 → G 16.97 CPU s (18.5% lower). All D/E/F/G comparisons against their own C raw outputs: 0 changed pixels in 36×960×540 per comparison. E eliminated more render geometry but cost more; retained as research only. Grouped-bound audit covered 11,842,048 actor triangles, zero uncovered in eight sampled whole poses/100 actors. Cached mask audit: 48 fresh vs cached local camera/time combinations, 11,075,024 finite guarded pixels, zero over-occlusion violations. In one frame C prepared 100 walkers, D 34, E 28, G 38; rendered image identical. Actual 18-second playback (12 fps) used G on aisle shots and C elsewhere; maximum 76 walkers rejected by opaque obstacles in one frame. All 100 continued recorded movement. The film took 51.83 elapsed render s (different shot mixture from prior film; not comparable whole-film speed).

## Extracted helper regression
The promoted generic helper was plugged back into the actual moving-train assembly without altering its renderer, geometry or motion. Twelve matched raw image comparisons across six angles, two times each, eight workers: 6,220,800 pixels compared, zero changed. The small portable regression checks real window/door gaps, hidden/visible/outside bounds, exact RGB, rigid owner movement, different camera, changed state, removed blocker, unsupported passes and near-plane fallback. Existing motion, assembly, floor-map, adaptive-motion, puppeteer and directed-studio smoke tests are retained. No new third-party assets or motion data. Six-camera train and source bundles are private experiment records, not required for skill use.

## Limits and next research
This is direct opaque visibility under Studio's compatible perspective/near/inverse-depth rules, not universal occlusion, GPU rendering, accurate shadows, transparency or reflection simulation. Use actual conservative enclosing bounds; keep possible visible geometry. Rebuild cache or fail open after edits; verify equal raw pixels on representative frames in new scenes. Camera freedom and motion correctness are separate. Existing cutaway characters are stylized; no claim of autonomous crowd behavior or physics.
Keep the local moving-world (boats, Bellwick, train) and batch IK research separate: shared wave evaluation, local contact frames and batching are promising, but do not promote unvalidated replacements to the motion core. Preserve the findings rather than restarting closed comparisons. Earlier camera-stage experiment's post-run source import typo was corrected in the second experiment's copy; existing measured results predate the typo. User-approved narrow lock: Virtual Film Set.
