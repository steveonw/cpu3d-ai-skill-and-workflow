# Digital Puppeteer: three-way lighthouse comparison

Isolated CPU3D research; original released skill and prior lighthouse fixture unchanged.
This experiment draws on traditional puppetry (focus, breathing, apparent weight and
intentional stillness), Bunraku's division of manipulation, and Laban/EMOTE-style
motion qualities. References researched in the preceding discussion:
- Japan Arts Council: https://www2.ntj.jac.go.jp/unesco/bunraku/en/performer/performer3.html
- Puppetry education pack: https://openairtheatre.com/uploads/pdfs/Puppetry-Pack.pdf
- National Theatre War Horse: https://images.nationaltheatre.org.uk/uploads/2023/10/2024_War-Horse_Education-Pack.pdf
- Jonathan David Martin: https://www.jonathan-david-martin.com/puppeteering
- Chi et al. EMOTE (2000): https://graphics.cs.cmu.edu/nsp/course/15-464/Fall05/papers/chi00emote.pdf

## Methods

A is the original Keep the Light scene; copied source, rig, geometry and script.
B adds authored gaze targets and transitions, look before reach, attention around the
crate, object focus at the handoff/placement, an intentional pause, and subtle torso-only
breath (local shirt deformation, 1.2% lateral and 3.4% depth expansion). Shoulders and
hips do not move for breathing, and idle limbs stay local. C adds the same B layers,
plus bounded whole-body lean and dip near tasks (recalculate only when dependencies
change), more compact passive arm swing and monotone within-phase timing changes
to show decisive vs careful actions. This is not an implementation of full EMOTE
or physical load simulation. All are authored variants. Same camera, geometry,
24 fps / 11.5 s / 1280x720, lights, named supports, route, handover/acquisition/release
times and exact foot targets. B/C approach intervals begin slightly later to lead with
gaze. C retimes interpolation within fixed prop segments. No random jitter.

## Reproduction

Available installed CPU3D v2.2 skill, Python NumPy/SciPy/Pillow, C++ native raster,
FFmpeg; set CPU3D_SKILL if default path differs. Run from this directory with eight
available CPU cores:

    taskset -c 0-7 python experiment.py preview
    taskset -c 0-7 python experiment.py
    python attention_check.py

The first command does direct preview, 551 half-frame samples per variant,
cache-on/off exact geometry equality for all 276 integer frames, and exact
baseline raw image comparison to the previous fixture when supplied. The second
command runs the same cached pose+render paths for A/B/C across three rotated paired
measured trials (one warmup excluded), pose-only 276 frames, pose+raster 48 frames per
trial, same eight CPU workers, aggregate worker process CPU seconds. Encoding, initial
build/route compilation, QA and AI authoring excluded. Movie B and C are full rendered
720p 24fps; A's previous movie was reused after eight raw image samples matched
exactly. In the comparison video all three are identically downscaled and labeled.
Colors and stage not changed across variants. Original fixture rig and renderer reused.

attention_check.py measures angular difference between the head forward axis and the
desired lantern point over three authored intervals; this is a directional proxy, not
an audience perception measurement or actual eye-tracking data. Coarse vertex/AABB
samples do not guarantee swept or self-collision freedom. No motion-capture source,
lip sync, advanced hands, muscle, facial affect or physically solved weight.
No production changes or release recommendation without human review.

## Production decision (December 31, 2026)

The project director selected B as the ordinary acting layer, C only when a beat
needs weight/effort/stronger expression. See [production guide](../../references/digital-puppeteer.md)
and [release](../../docs/CPU3D_HYBRID_V2_3.md). Original source and measured raw
results are retained here. `integration_check.py` substitutes the stable local
primitives into the original B/C fixture and asserts exact mesh-array equality
across all integer frames (eight workers). Use available CPU IDs, not necessarily
0–7. Set CPU3D_SKILL to the real installed or checked-out skill folder.
