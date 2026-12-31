# Digital puppeteer: B by default, C only where motivated

Use for meaningful character acting, not static modeling. This is an optional authored direction layer over the unchanged CPU3D motion/contact system, not a new solver or autonomous actor.

## Turn the story into a rehearsal

1. Interpret the user's story as a director: what does each actor want, notice and physically do? Break it into beats, then named actor/prop/support contacts and time intervals. Identify stillness, anticipation, gaze target, acquisition, handoff, release and recovery. Record the cause of each change. Author a simple readable cue table/JSON; compile the paths and test contact feasibility before rendering. Keep scene layout/ownership and camera direction separate from acting.
2. Plan routes and supports with scene assembly and adaptive motion. Resolve actual reach, feet, grip and ownership first. Do not let attention or expression override physical contact.
3. **B — ordinary acting (default):** head focus before hand action; turn toward relevant objects, partners or route targets; smooth bounded local head angles; subtle chest-local breath only if visible; deliberate pause/rest, delayed response and passive local limbs. Leave inactive limbs alone unless balance, contact or story calls for movement. Use head orientation as a proxy, not measured eye gaze. A simple non-character mechanical action can remain at baseline.
4. **C — selective expressive effort:** add to B only during motivated lifts, carrying/weight, careful placement, urgency or strong acting beats. Author small bounded hip dip/torso lean, restrained passive swing, anticipation and monotone intra-phase timing. Keep onset/end, ownership, world grips, feet and routes consistent. Re-solve affected arms/legs when hip/shoulder changes. Return to B afterward. No random “sloppy” path jitter, gratuitous movement, or extra physical simulation.
5. Rehearse the complete scene with cheap previews and contact samples, then render. Inspect the actual sequence at pickup, transfer, placement and transitions; watch the video for intention, stillness, foot slide, intersection, unnatural reach and timing. Keep the simpler result when C adds little. Use the existing two focused repair limit.

## Implementation

Use `scripts/stable/motion_puppeteer.py` with named rest frames, rig-specific limits and the existing contact/cache helpers. It provides head target angles (Z-up, -Y forward), shortest-angle blending, chest-local breathing scale/normal transformation, a bounded posture envelope and endpoint-preserving effort timing. Angles returned are radians. For moving targets evaluate current world positions, not fixed screen pixels. Near-coincident or undefined targets should hold the preceding valid head pose. Use authored focus intervals; hold a target until a reason to switch. The fixture used ±55° yaw, 13° up/30° down and 1.2%/3.4% lateral/depth chest expansion; adapt to each rig and camera, not universal anatomy.

For example (caller supplies local torso rotation, rest meshes, clock, named support/grip anchors):
```python
from motion_puppeteer import target_angles, blend_angles, smoothstep
from motion_puppeteer import breath_cycle, chest_scale, breathe_mesh_local
from motion_puppeteer import posture_window, effort_progress

look = blend_angles(target_angles(eye, target_a, torso_R),
                    target_angles(eye, target_b, torso_R), smoothstep(focus_u))
sc = chest_scale(breath_cycle(t, period=3.0, phase=0.5))
shirt = breathe_mesh_local(rest_shirt, chest_center, sc)
# Only for a C beat:
q = posture_window(t, (start, full, release, end))
# Apply authored dip/lean times q; recompute affected chains from world targets.
progress = effort_progress(contact_phase_u, power=1.18)
```
Use complete per-component cache keys: local breathing depends on scale, rest mesh, and root/torso transform; head uses current neck location and head rotation; an active contact depends on parent origin, world target and pole. Do not replace actual skeletal anchors with deformed garment points. A chest-only scale must not move neck, shoulder, hip or prop attachments; choose an appropriately isolated mesh. Rebuild from neutral instead of accumulating deformation. Validate exact cache-on/off geometry and representative raster pixels if changing cache logic. Store authored cue timing, action/ownership data and camera separately; keep recording/replay optional.

## Evidence and limits

Keep the Light compared A (original), B and C on the same 276-frame, 24 fps scene. Three rotated paired 8-worker trials: mean pose CPU 8.518 s / 8.976 s / 10.354 s (+5.4% B, +21.6% C versus A). 48-frame pose+raster sample means 79.584 / 82.284 / 71.793 worker CPU-s; timings vary and do not establish a renderer speedup. Head-target directional error fell at pickup, handoff and placement. All 551 half-frame samples per variant retained the tested contact/foot constraints, no sampled clamping/intersection/ground hits; cache-on/off exact geometry and seven paired raster samples. This is one authored stylized scene, not dynamic balance or swept mesh/self-collision proof. The fixture preserves named ownership and times, but B/C use later approach onset and C changes within-phase timing. No full EMOTE, facial performance, dialogue, muscle, physical weight or automatic language-to-cue parser. See canonical v2.3 release and research fixture for measured scope.

Research inspiration: [Bunraku manipulation](https://www2.ntj.jac.go.jp/unesco/bunraku/en/performer/performer3.html), [puppetry education pack](https://openairtheatre.com/uploads/pdfs/Puppetry-Pack.pdf), [War Horse education pack](https://images.nationaltheatre.org.uk/uploads/2023/10/2024_War-Horse_Education-Pack.pdf), [Jonathan David Martin](https://www.jonathan-david-martin.com/puppeteering), [EMOTE](https://graphics.cs.cmu.edu/nsp/course/15-464/Fall05/papers/chi00emote.pdf).
