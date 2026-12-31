# Optional CPU scene assembly and action contacts (v2.1)

Use for multi-object scenes and actions involving the environment. A user can
simply describe a scene or action; the AI authors the layout, contacts and
camera. Reuse a master picture, the four existing constructors and named
editable assets. For a single object or unconstrained motion, skip the planner.

1. Plan in author metres, Z-up, -Y forward, +X subject left. Keep the master,
   a named asset bank, transforms, local bounds, named support/grip/pivot
   landmarks and action beats. Assemble complete semantic modules; don't
   treat connected subparts as obstacles to each other. Separate fixed
   structures, movable furniture, walkways, intentional contact pairs and
   dynamic actors. Build each asset only once where practical.
2. Use `scene_assembly.BoxIndex(cell=.65,dim=3)` to store immutable named
   world AABBs ([minX,minY,minZ,maxX,maxY,maxZ]). Extend the index incrementally
   with `add(name,bounds)`; rebuild when objects move. Query `conflicts(bounds,
   exclude=names)` for proxy overlaps; large boxes are handled separately.
   Check actual geometry for uncertain/intentional overlaps. For movable
   objects only, `place_near(name,local_box,preferred,domain,step=.1,maxring=10)`
   tries deterministic bounded XY offsets and returns (translation, stats),
   or None and stats. It never changes dimensions or silently relocates a
   fixed item. Reserve walkways first, seat chairs at appropriate tables,
   query only relevant neighbors. Round and organic proxies may need
   shape-specific narrow-phase checks; no packing or collision certificate.
3. When an actor must walk around static furniture, use
   `FootprintRouter([xmin,ymin,xmax,ymax],cell=.6)` with `add_box(name,xy_bounds)`
   or `add_circle(name,center,radius)`. `plan(start,goal,radius=.3,step=.12)`
   returns a sampled-clearance path in XY and diagnostics, or None if those
   endpoints/search bounds do not admit a route. Use a measured footprint,
   include personal/prop extents and obstacle clearances, check the actual
   walk sequence. This is bounded 2D A* plus sampled line simplification, not
   locomotion or full mesh collision. Do not hide unreachable destinations.
   Smooth timing without cutting into obstacles. Static index alone cannot
   model other moving agents; use time-aware reservations or explicit staged
   moves when necessary.
4. Use named local anchors with explicit frames. For a held prop,
   `attached_translation(parent_R,parent_t,parent_anchor,child_R,child_anchor)`
   aligns the two anchors in world space, preserving the authored child
   rotation. For static support, `support_translation(vertices,R,xy,height)`
   places the lowest vertex at the flat plane height. For tilted/curved
   supports compute the actual contact point. While held, the prop follows
   the *solved* hand; set down at a reachable surface target before detaching,
   preserve world transform continuously, then withdraw. Plant stance feet
   in world coordinates, swing to the next reachable anchor. Use the stable
   analytic IK / controlled rings per [motion](motion.md); try a bounded
   alternate elbow pole only when local sampled intersections occur. Never
   move the prop to conceal an unreachable target. Do not bake motion into
   rest geometry, and do not assume all articulated meshes are collision-free.
5. Watch actual encoded motion, not only contact scores. Inspect key approach,
   contact, release, return, feet, furniture and gestures with the actual
   camera plus close or reverse angles. Recheck after at most two repair
   rounds. Keep named editable parts, manifest, action code, and GLB pose
   snapshots (clearly label as static unless native animation exported).
   Use the original Studio CPU raster or an explicitly labeled alternate.
   Do not require animation setup for static scenes.

Development: `python scripts/stable/smoke_scene_assembly.py`. Use
`method='all'` for an exhaustive local-query comparison with the same rules;
separate planner timings from motion, raster and encoding. The tavern
experiment reduced body-proxy clearance failures 53 to 0 in 288 frames,
ring-slab samples 2003 to 42, and selected fingertip penetration samples
16928 to zero; rendering changed 15.50 to 14.82 s on eight workers. This
is one authored scene; not proof of full collision freedom or general speed.
Use visual inspection and honest limitations rather than a new gate.

For optional route rounding, radial reach preflight and selective component reuse with authored action/contact phases, see [adaptive motion (v2.2)](adaptive-motion.md). The scene spatial index and footprint router remain unchanged.


## Optional geometry-derived floor map (v2.4)
For complex static flat rooms, use [floor maps](floor-maps.md) to derive an occupied-cell map from actual world-space triangles. Preserve narrow/irregular spaces that object boxes hide; compile once and reuse across routes, with a measured actor radius. Use the unchanged FootprintRouter search; save a signed geometry/configuration cache and verify its current signature on load. Keep box/circle proxies for simple layouts and uncertain/open geometry. No automatic body shrinkage, silent start relocation, stairs, crowd planning, limb contact or complete collision claim.
