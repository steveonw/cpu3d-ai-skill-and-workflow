# CPU3D workshop pocket notes — optional
Borrow the trick, not the previous design. Use only what helps the current
master; the Toolbox/Atlas and existing guides explain the actual APIs.

| When you see… | Try this | Check / limit |
|---|---|---|
| T01 • Changing curves or volume | Sketch a local centerline and a few corresponding sections. Add stations where curvature changes; use the same profile as bounded SDF stock only if needed. | Check front/profile AND oblique silhouettes; split branches rather than forcing one section through them. |
| T02 • A real hole, recess or shell | Draw the empty space: cut a depth profile, revolve an annulus, or use paired surface depths. Carve only when the shape demands it. | Look through or obliquely into it; a dark disc is not a bore. |
| T03 • A covering, sleeve or fitted lid | Fit to the complete carrier including bumps, joints and fasteners, not just the largest mass. Separate gap from thickness. | Inspect the inner fit against actual geometry; sampled clearance is not complete collision proof. |
| T04 • Separate organic pieces look stuck together | Blend only closed overlapping forms that need a continuous skin. Keep exact originals and leave intentional seams, hooves, sockets, details alone. | Check the resulting silhouette and joint volume from both sides; blending may erase a cavity or sharpened form. |
| T05 • A soft end misses its anchor | Local smooth bend with fixed unaffected points; recompute normals. | Check distortion and the unchanged region; don't bend rigid components. |
| T06 • A joint or accessory is seated but wrong | Match origin, local direction and independent up. Choose body-fixed, hinged or swinging orientation according to meaning. | Coincident anchors alone can still twist or bury a part. Inspect reverse view. |
| T07 • A shape or method repeats | Reuse the operation and exact local matches, not the appearance. Change proportions, profile, color and placement to suit this design. | Independent variants for real shape changes; no renderer speed guarantee. |
| T08 • A small repair causes a large rebuild | Distinguish local shape, placement and actual fit envelope. Preserve unaffected parts. | Narrow dependencies only when relevant inputs are complete; compare with a full rebuild. |
| T09 • Something looks missing or wrong | Move camera close, behind, underneath; use clay for shape and per-pixel preview for fine paint. | Don't remodel a lighting/visibility artifact or silently remove blockers. |
| T10 • Tempted to add surface detail | Large silhouette, actual openings and contacts first. Use fine painted/colored detail at relevant scale; geometry for shape/contact. | Never let color hide broken geometry. |
| T11 • Need woven hair or ornament | Phased strands along a centerline can read as a braid. | Inspect crossing/overlap; decorative weave isn't a nonintersecting mechanical cable. |
| T12 • Hidden fit or moving contact | Reject separated bounds; use sparse then adaptive probes in a reusable local closed field. For a panel over changing geometry, fit to sampled actual carrier support before rebuilding fields. | Inspect witnesses; indeterminate is not clear. Escalate consequential cases, not every frame. |

**Evidence trail (not universal guarantees):** geometry workshop (T01/02);
refinement workshop and character repairs (T03/04/05/11);
lamp, pouch and tram (T06); marketplace/linkage (T07);
tank/human graph edits (T08); camera/label and timer/fan (T09/10).
Elephant transfer: complete-carrier lid 0/3,400 sampled intrusions vs 1,287;
same annular rim target direct profile 1.76 ms vs local SDF 31.52 ms.
Spatial tests: workshop head/table and apron/thigh repair; 5/5 adaptive vs 4/5 sparse injected faults; query CPU only, not field build. [Guide](spatial-inspection.md).
Long-form evidence and parked animation tips remain in the separate research records.
