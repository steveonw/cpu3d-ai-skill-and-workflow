# CPU3D Hybrid — A Short Project History

*December 2026*

## From an experiment to a tool

CPU3D began with a question: could a general-purpose AI create and render useful, editable 3D models on an ordinary CPU, without relying on a dedicated 3D-generation neural network or GPU?

The project drew on alparn's original JavaScript CPU renderer (https://alparn.github.io/cpu3d/) and developed a Python implementation with a native C acceleration path, reproducible tests and a growing collection of rendering tools.

Development took place across three extended OpenAI ChatGPT sessions. The first two ran until their conversation context windows were exhausted. Repository documentation, test results and Markdown/PDF handoffs carried the work into subsequent sessions rather than starting again.

The project creator, steveonw, directed the research, proposed experiments, evaluated visual results and decided which approaches to retain; AI assistants wrote and tested the code.

## A collaborative research process

The project also used OpenRouter to gather independent perspectives from five model families:

- Google Gemini Pro
- Anthropic Claude Fable
- xAI Grok
- OpenAI GPT Astra
- Meta Muse Wonder

The documented December 15 review supplied ideas about rasterization, clipping, scene identity, incremental rendering and workload profiling. These ideas were treated as hypotheses to test, not automatically accepted as facts.

Claude also provided separate bug-fixing help, independent technical review and a second opinion on the skill. Comparing different assistants helped reveal weaknesses that a single conversation could overlook.

Early reconstruction experiments used a synthetic mug and an original character, Kai, to test silhouette carving, calibrated cameras, depth, color projection and localized refinement. The Reference-to-3D Studio skill provided another approach to compare against. Later experiments explored protected geometry, evidence consistency and reversible edits.

## The turning point: CPU3D Hybrid v1.0

The H.9 and H.10 experiments demonstrated a fundamental limitation: generated reference images can disagree even when a proposed model looks convincing.

Rather than repeatedly pursuing perfect reconstruction gates for every artistic model, the project creator proposed building recognizable parts first and treating difficult details as separately carved components, such as a facial mask, recessed vent or garment insert.

On December 19, 2026, this approach became the stable CPU3D Hybrid v1.0 workflow.

Models are assembled from named, editable parts, selectively carved where useful, exported as real geometry and inspected with the clean original Studio CPU rasterizer. Strict evidence-led reconstruction remains available separately.

Tests progressed to human characters, an open bar with a bartender, a detailed starship, forest environments with animals, vehicles and continuous camera flythroughs.

In a later exploratory run, a 60-second forest camera tour was rendered at 720p in approximately 95 seconds using six CPU workers.

The result is a reusable, human-directed, AI-assisted production workflow rather than a fully autonomous neural 3D generator.

## Since v1.0

- **December 20, 2026 — free cameras.** At steveonw's request, Claude added `scripts/stable/inspect_views.py` and `references/camera-and-environment.md` in a separate session: perspective cameras placed anywhere, part close-ups, building plan and room views, outdoor/studio/dim lighting with shadows, and a per-part visibility report, all rendered with the CPU3D Python engine. The original orbit preview is unchanged.
- **December 20, 2026 — first neighborhood test.** In the Claude session, a suburban cul-de-sac of six colonial houses was built from three user-supplied images (layout plan, house turnaround, overall look), following the image-first workflow; the user's review led to side-entry garages for the two middle houses.

- **December 25, 2026 — Hybrid v1.1.** FastCut local profile experiments, fox cross-section lofts, and a complex dragon combining all four methods demonstrated a practical integrated construction approach. The creator approved the four-method workflow as the new production baseline. Original SDF carving, the Studio CPU raster and evidence-led research remain unchanged.

- **December 26, 2026 — Hybrid v1.7.** Accepted two optional face workflows: retain a reference-guided sculpt with grafted eyelids and separate eyes/ears/brows, or reshape Claude’s continuous donor face with fixed indices and UVs. Adopted Claude’s tested optional face-kit, embedded UV material exporter and per-pixel preview while leaving the original CPU raster and four construction methods unchanged. Retained the bounded camera inspection and repair workflow; the original face remains the fallback.

- **December 26, 2026 — Hybrid v1.8.** steveonw proposed connecting corresponding grid lines across reference views into shared cross-section rings. The optional registered ring fit refines existing loft curvature, with softened fitting favored over exact angular matching. A character and text-prompt fox exercise supported the workflow; the four constructors, renderer, face/texture options and bounded camera repairs remain unchanged.

- **December 26, 2026 — Hybrid v1.9.** DeepSeek independently used v1.8 through an OpenRouter/Hugging Face environment, contributed wheel/lathe/ring/profile helpers and reported camera, geometry and documentation friction. A subsequent private ChatGPT-controlled expedition vehicle experiment demonstrated optional measured art-fit, template reuse, rotational sockets and one-load camera inspection. The creator approved the optional helpers and task router; all four original methods, character features and Studio raster remain unchanged. In that authored-code test the warm median build decreased from 0.398 to 0.334 s, triangles from 101,382 to 78,834, five-view camera setup/render from 2.177 to 0.569 s. These are scoped experiments, not end-to-end AI speed or independent reconstruction accuracy.
- **December 26, 2026 — Hybrid v1.9.1.** Claude tested v1.9 on the Jeep photo and wrote fixes: a perspective photo camera for reference_fit.py, crisp-edge kit helpers, a corrected left/right rule, a markings check, and setup and version-label corrections.
- **December 26, 2026 — Hybrid v1.9.2.** In a photo-only rerun on v1.9.1, DeepSeek skipped the optional photo overlay and never compared its known real size with the model. Claude turned size, photo match and lettering into one required command, photo_check.py. ChatGPT independently ran the smoke test and a two-repair human character diagnostic; the user approved the patch. Human use remains optional and landmark error is not anatomical or measured accuracy.
- **December 27, 2026 — Hybrid v1.9.3.** On v1.9.2 DeepSeek matched the photo's shape well (91.9% outline overlap) but used at least a third of its time drawing letters by hand and ran out of time. Following ChatGPT's scope and test advice, Claude wrote lettering.py as a small helper and tested it on that vehicle, a barrel and a storefront.
- **December 27, 2026 — Hybrid v1.9.4.** steveonw picked three items from a wishlist and left the rest out as bloat: real materials with see-through glass, an option for rounded edges, and a check for parts that float. Claude wrote and tested them.
- **December 27, 2026 — Hybrid v1.9.5.** steveonw asked that the skill never depend on Blender or on one kind of machine. Claude removed the need for a C++ compiler, a system GEOS library and ffmpeg, and tested it on an empty machine.
- **December 27, 2026 — Hybrid v1.9.6.** GPT Sol built a circulatory system model with the skill and needed Blender for one step, joining the skin. Claude added a join tool, so that step stays inside the skill.

- **December 27, 2026 — Hybrid v1.9.7.** After skin-join wrist comparisons and paired normal/tilted ring neck/foot tests, the creator asked the AI to consult real anatomical references when uncertain. Adopted targeted research, part-local section choice and joint-specific camera checks; no new engine, global template or extra repair pass. The foot trial improved some landmarks but still had imperfect toe transitions.

- **December 27, 2026 — Hybrid v1.9.7.1.** A separately reviewed skin-join maintenance patch extends each distance band to the largest remaining blend. The old implementation failed the new mixed-blend regression; the patched implementation passed, with unchanged descending-blend controls. No new workflow, dependency or renderer change.

- **December 28, 2026 — Hybrid v1.9.8.** Added Claude’s general named-landmark fit and fitted-cover/approximate gravity-drape helpers after fixing missing-point reporting and stacked-layer clearance, with character and trading-post trials. Keep automatic deformation experimental, validate with locked cameras, and retain manual shape if matching worsens. No fifth construction method, renderer modification or new required gate.

- **December 28, 2026 — Hybrid v1.9.9.** Added optional visibility-masked multi-view texture baking with direct projection preferred, independent charts, protected unseen/overlapping texels and bounded landmark correction.
- **December 29, 2026 — Hybrid v2.0.** steveonw directed CPU motion research across analytic IK, controlled rings, rest, sparse follower cloth, clip compilation and the general one-rule weighted-frame idea. Claude independently reviewed the 06 bundle and proposed structured shading and adaptive corner widths. Experiment 06b retained exact structured normals, tested an earlier 130-degree return to the original width, removed sampled collision fallback and kept replay optional. Creator approved the motion workflow; four construction methods, texture workflow and renderers are unchanged.

- **December 29, 2026 — Hybrid v2.1.** The creator approved optional spatial scene assembly after a tavern, large forest and animated tavern experiment. Added bounded placement, spatial indexing, static footprint routing and named grip/support transform helpers. Kept the four construction methods, renderer, IK/controlled rings and two-round camera review unchanged. The animated tavern test improved contact quality at roughly unchanged rendering time; no general collision-free or real-time claim.

## Acknowledgments

Thanks to alparn for the original CPU3D renderer; steveonw for the research direction and creative decisions; and the three OpenAI sessions and the OpenRouter, Claude and DeepSeek reviewers for helping challenge assumptions, diagnose bugs and refine the approach.

This project demonstrates what can be achieved through sustained collaboration between a human creative director and multiple AI systems.

## Project repositories

- CPU3D Python Renderer: https://github.com/steveonw/cpu3d-phyon
- Text and Reference to 3D Model: https://github.com/steveonw/text-and-jpeg-reffence-to-3d-model
- Original JavaScript CPU3D (alparn): https://alparn.github.io/cpu3d/

- **December 31, 2026 — Hybrid v2.2.** The project director approved optional adaptive motion after limb-envelope, seated foot/hand, dormant-limb, floor-mug, cane and three-layout combined experiments. Preserve v2.1 spatial assembly, v2.0 IK and renderer; add exact per-rig dependency caching, cheap radial reach, checked route preparation and selective contact-aware action guidance. 33.5% fewer limb evaluations in the combined fixtures; timing savings varied. No autonomous action or physics claim.

## CPU3D Hybrid v2.3 — digital puppeteer (December 31, 2026)

The director approved B as the everyday acting layer (focus, breath, motivated stillness) and C for selective weight/effort/expression. The story-to-beats-to-rehearsal workflow and tested local math build on v2.2, rather than replacing the motion or modeling foundation. The Keep the Light benchmark and the production release distinguish pose overhead from variable render timing; the authored cue-player fixture remains research, not a universal parser. The original engine is unchanged.


## CPU3D Hybrid v2.4 — reusable geometry floor maps (December 31, 2026)
Claude supplied an optional original triangle-derived floor mapper in the People Actions + Floor Map handoff. steveonw selected the mapper alone, not the separate people-actions system. Independent experiments found shorter/more reachable routes but also a false path inside a tall solid. Corrected closed-component cross-sections preserve real holes; an exact distance-transform broad phase accelerates the existing FootprintRouter with conservative bounds and fallback. Approved after 34/34 legal standard requests, 8/8 deliberate difficult tavern probes, 5/5 invalid requests rejected, and 36,000 clearance parity queries. Median matched route CPU time 16.22 s boxes vs 6.12 s repaired map (62.3% less; eight workers, three trials; excludes build/render). Test tavern map 2,378 bytes, reload reproduced route and rejects stale geometry signatures. Remains optional, static single flat level, not full collision or motion capture. All established modeling and motion foundations remain unchanged.

- **January 1, 2027 — Hybrid v2.7.** steveonw approved one optional unified modeling planning layer: visual questions/storyboard, named construction/placement and exact regional fitting dependencies, then actual inspection and bounded repair. Desk lamp, organic character and tank tests informed the helper. In matched eight-worker repairs, regional vs whole graph saved 63.2% CPU on the mechanic and 74.0% on the tank combined edit (model rebuild + GLB export, not authorship/render time); exact exports, visual positive controls and conservative fallback. The four constructors, player, motion library and renderer stay unchanged.


## January 2, 2027 — v2.8 graph reuse lock

Consolidated the marketplace and cross-model linkage experiments into optional immutable project-local template reuse and independent instance repair. The original plan, exact fit scopes and four geometry constructors remain unchanged. Validation replayed 100 NPCs / 5,399 named mesh instances (18 templates), and the 236-component robot/wagon/windmill portfolio. A fresh railway-platform scene demonstrated shared posts, independent lamp variation and actual-export parity. Eighteen smoke checks passed. Keep model quality first; the tool atlas is a separate next review. Arbitrary nested assemblies, persistent universal asset library and renderer-level instancing remain research, not production functionality.


## January 2, 2027 — v2.9 optional Tool Atlas lock

The director approved a gentle invitation to peek in the toolbox when unsure,
not a prescribed construction sequence. The capability-first Atlas describes
43 existing modules, 188 selected source-verified signatures and 26 discovery
routes, with individual cards, four executable examples and a release-time
drift check. It preserves creative transfer and all v2.8 modeling, planning,
reuse, renderer and player implementations. Independent timer and fan A/B
trials yielded usable outputs in both conditions; the corrected Atlas helped
tool discovery but did not prove a universal time, visual-quality or CPU
advantage. Maintain the Atlas with source review. Asset shelving is the next
separate experiment, not part of this release.

## January 2, 2027 — v2.10 optional workshop pocket notes lock

The director chose transferable craftsmanship over a stock-asset shelf. Keep a
550-word optional set of problem-first techniques (down from 1,595 words):
changing sections, genuine openings, complete-carrier fit, selective organic
joins, local bend, orientation, safe reuse and repair, camera diagnosis, detail
and braid patterns. Use the existing tools and original designs; no mandatory
reading or recipe. The sewing-machine and horse A/B trials yielded usable
models in both conditions. In the horse pair, elapsed time was 341 vs 338 s,
build/export CPU 82.96 vs 62.15 s, both used two repair rounds, and the notes
model had 26.7% more triangles. Mixed tradeoffs are not causal performance
proof. The graph, Tool Atlas and pocket notes are distinct complementary
layers; no engine, renderer, motion or dependency changes. Detailed research
remains separate; no universal asset shelf or renderer instancing promoted.
