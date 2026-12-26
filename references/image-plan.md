# Adaptive reference requests

Require at least one inspected, relevant reference picture before constructing any new artistic asset or scene. The user's supplied images are the primary anchor; do not regenerate or replace them silently. Keep the picture and its source in the working directory as the locked master. Attach that exact master as image input to every generated derivative wherever supported; do not chain altered generations as the identity anchor.

## Select the route

- **Text prompt:** generate one useful concept picture with an available image tool, or use an appropriate existing visual reference when permitted. The workflow is not tied to a specific AI provider.
- **Supplied image or distinctive asset:** inspect the main image and build from it. If matching a specific reference and it is unavailable, ask rather than inventing that reference.
- **Rooms/buildings/scenes:** start with one overview image that shows the intended composition, major objects, characters and their interactions. Use a layout or plan when scale, circulation or placement matters. Do not request a picture for each generic chair. Use targeted close-ups of important characters, equipment or physical contacts if the overview leaves materially uncertain details.
- **Complex whole object:** prefer useful consistent full-object front/profile/back or oblique references when available; do not require a fixed total.
- **Targeted extra views:** for each difficult region, obtain distinct views that answer a geometric question (front/profile/opposite profile for a face, front/profile/underside for a boot, front/side/back for a bag). Two or three views are a reasonable start, not a limit; use more if they materially resolve the geometry. Anchor each generation to the accepted primary image; use close crops with recognizable landmarks and attachment points. A turnaround sheet can be efficient but generated panels are not calibrated/independent evidence. Aim for useful detail and identity consistency, not an arbitrary count. Do not ration images so severely that avoidable shape ambiguity forces a poor result. See [local multi-view refinement](local-multi-view.md).

## Construction-pose references

- **Face:** keep identity, proportions and expression compatible with the master; temporarily pull hair back/expose ears, request unobstructed frontal, profiles and both 45-degree views, with dedicated close-ups of brow, eyelids, nose and lips when helpful. Use diffuse even light, near-orthographic scale, clean outlines.
- **Hands:** request an isolated flat open palm with all five fingers visibly spread, dorsal/back, true side profile and wrist. Build the neutral hand with separate digit silhouettes and genuine thickness, then place or pose it at the original wrist. Do not require a hand to turn through a 3D orbit in one image.
- **Other modules:** separate a wing or paw, expose the sole of a boot, open a mechanical housing, show an attachment or unfolded clothing component where more legible. Track any differences from final design; reconnect at the master attachment points. Construction poses are not a change to the target design.
- Do not force inconsistent generated views into a false calibrated reconstruction. If the host lacks image generation, ask for only the consequential missing pictures; if optional pictures cannot be obtained, infer transparently.

## If the user needs to provide an image

Make a short request, with at most five prioritized items. For each give the purpose/view, a ready-to-paste prompt or photo request, a suggested filename and what will be inferred if omitted. Ask for consistent proportions and design; preserve final pose in the master and allow explicitly described neutral construction poses in local references. Keep references immutable once accepted.

If the primary picture is missing and no available image tool or permitted existing visual reference can supply it, request one specific picture and defer construction; provide the proposed design or image prompt if useful. Once the primary image is accepted, infer missing angles and details where reasonable instead of waiting for optional views. Reuse the accepted reference for revisions and rerenders. Technical smoke-test fixtures do not need a picture. Compare the actual model preview against the reference, inspect both 45-degree obliques of difficult parts, and make one bounded correction pass if useful; the reference guides artistic quality, not metric certification. Do not impose fixed acquisition rounds or reopen a build indefinitely. For an explicit measured reconstruction, use the separate evidence-led workflow.
