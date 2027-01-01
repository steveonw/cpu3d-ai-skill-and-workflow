# Virtual Film Set (v2.6, optional)
Choose a camera's required geometry independently of the complete editable scene and its movement/contact state. Do not remove collision geometry, stop off-camera people, or alter an authored event because it is not visible. Use the unchanged Studio CPU raster; this layer is optional scene submission.

## Direct a cutaway
- Keep named floor, side walls, roof, furniture, and other structural modules in their own stable local frames. Treat the stage mask as a per-shot list for the render pass only. Retain the wall opposite the camera; hide the facing wall and roof only when a deliberately open-set shot calls for it. Switch the hidden side at a cut or explicit transition. Keep normal walls for ordinary exterior/interior shots. Never attach scenery to walking actors.
- Before transforming/generating a mesh, test a conservative enclosing bound in its own frame against the camera frustum. Keep unknown, changing or uncertified bounds. Separate large scenes into coherent modules/cells, preserve winding, triangle order, materials and normals. Avoid silently applying render filters to asset exports, floor maps or contact planning.
- In dense indoor scenes, if many objects remain in the cone but are behind opaque structure, optionally pre-rasterize just the actual retained opaque blocking triangles. Do not use made-up solid boxes over windows or doorways. Reuse the guarded depth map if its camera and blockers share the same rigid local frame. Same actual direct opaque camera path only. If the camera moves relative to blockers, a door moves, the wall mask changes, geometry changes, or the lens/resolution/near conditions change, invalidate/rebuild or fall back to the frustum. Do not cull a required shadow/reflection/transmission pass; unknown visibility remains eligible. Keep blockers themselves eligible for the actual RGB pass.
- Do not calculate the mask when few candidates remain or the view is open. Benchmark the simplest method before adding cost; detailed per-limb occlusion and always refreshing complex depth masks lost much of the saving in the train test.

## Helpers in scripts/stable/visibility_map.py
```python
from visibility_map import Camera, VisibilityMap, bounds, geometry_key, relative_frame, submission

# Camera and selected opaque blocker triangles in the stationary / moving room's local frame.
cam = Camera(eye=[0,0,1.6], target=[0,4,1.1], fov=52, width=960, height=540)
# opaque_v: Nx3 local vertices; opaque_f: Mx3 triangle indices from retained real blockers.
# Recompute key on an actual edit or wall/door state change; the key includes exact arrays.
current_key = geometry_key(opaque_v, opaque_f, visibility_state="door-open; both walls")
depth = VisibilityMap.build(cam, opaque_v, opaque_f, visibility_state="door-open; both walls")
# In a moving room, invert its common rigid parent. For a static room use identity.
R, t = relative_frame(owner_R, owner_t, object_R, object_t)
# b = bounds(mesh_vertices) once for static modules or an enclosing bound of the actual posed actor.
# Use the same coordinates, camera and direct RGB projection as the final render.
reason = submission(cam, b, R, t, visibility=depth, current_key=current_key,
                    direct_opaque=True)
if reason == "submit":
    build_or_transform_and_submit_full_mesh()
# 'outside' / 'occluded': skip only for this pass; continue simulation.
```
For frustum only, omit visibility/current_key. Default direct_opaque=False is fail-open. A stale key disables the depth test (the compatible camera may still frustum-cull). Key actual opacity/mode and retained triangle geometry; do not reuse a key after an edit, and treat Camera fields as immutable. For moving owners the same cache is usable without re-rasterizing because both blockers and camera remain in that local frame. Use a new camera when switching shots. Build maps once per shot or on a justified state change, not once per actor. Do not use conservative bounds for an object unless they cover its full current pose, props and attachments. If a bound is unknown use None and submit.

Depth maps use the existing native Raster depth-only path, with reciprocal-depth perspective, Z-up camera, positive near (default .075 m) and triangle admission only when all three depths are greater than near. Match the actual renderer's projection and admission rules, including screen margins. A different camera system, clipping or depth convention requires a separately verified adapter; otherwise do not use this helper. The cached map is eroded one pixel and biased farther away; a padded projected box must have strictly closer blocking depth at every covered pixel. Outside, uncertain near-plane and stale/unsupported cases fail open for occlusion. Matched direct-RGB images are the test; sample visibility counts alone are not proof. No universal visibility, self-collision, physics, reflectivity or shadow system.

## Validate
Run `python scripts/stable/smoke_visibility_map.py` for a real opaque wall/open doorway, moving rigid owner, changing lens/state, unsupported passes, unknown bounds and exact RGB comparison. For a new large scene, compare identical camera/time/lighting outputs against the ordinary renderer, exercise both door states and reverse angles, include all query/setup CPU costs, inspect the encoded video and keep the smaller worthwhile method. Initial train study used eight workers: ordinary camera filter saved 55.4% submission+render CPU overall vs all geometry (80.7% on side shots); cached owner-depth plus static filtering saved a further 9.8% on a separate six-angle sample (18.5% on aisle subset). Not whole-pipeline or general real-time claims. Keep body-part visibility envelopes and batched IK as separate research until independently justified.
