# CPU3D AI Skill & Workflow

**CPU3D Hybrid v2.11 — optional selective spatial inspection, workshop notes, Tool Atlas and stable CPU production (2027-01-02)**

A human-directed, AI-assisted workflow for creating real, editable 3D models and scenes from prompts or visual references. Geometry construction and the standard preview renderer run on an ordinary CPU; no specialized neural 3D generator or 3D-model training is required. An AI assistant interprets references and authors geometry using the supplied utilities. Image generation, if used, is a separate service and is not claimed to be CPU-only.

**Start here:** [v2.11 release](docs/CPU3D_HYBRID_V2_11.md) · [Selective spatial inspection (optional)](references/spatial-inspection.md) · [SKILL.md](SKILL.md) · [Workflow](WORKFLOW.md) · [Workshop pocket notes (optional)](references/workshop-notes.md) · [v2.10 release](docs/CPU3D_HYBRID_V2_10.md) · [Tool Atlas (optional)](references/tool-atlas/TOOL_ATLAS.md) · [v2.9 release](docs/CPU3D_HYBRID_V2_9.md) · [Unified modeling plan](references/construction-planning.md) · [v2.8 release](docs/CPU3D_HYBRID_V2_8.md) · [v2.7 release](docs/CPU3D_HYBRID_V2_7.md) · [Geometry floor maps](references/floor-maps.md) · [v2.4 release](docs/CPU3D_HYBRID_V2_4.md) · [Digital puppeteer](references/digital-puppeteer.md) · [v2.3 release](docs/CPU3D_HYBRID_V2_3.md) · [Adaptive motion](references/adaptive-motion.md) · [v2.2 release](docs/CPU3D_HYBRID_V2_2.md) · [AI handoff](docs/AI_HANDOFF.md) · [Scene assembly](references/scene-assembly.md) · [v2.1 release](docs/CPU3D_HYBRID_V2_1.md) · [Construction methods](references/four-method-construction.md) · [Finishing](references/finishing.md) · [Local multi-view refinement](references/local-multi-view.md) · [Camera inspection](references/camera-and-environment.md) · [UV and material finishing](references/uv-material-finishing.md) · [Three-point orientation](references/three-point-orientation.md) · [Character anatomy and drape](references/character-anatomy-and-drape.md) · [Hair and braids](references/hair-and-braids.md) · [Feature-level face hybrids](references/face-hybrid.md) · [Multi-view rings](references/multi-view-rings.md) · [Hard-surface and efficient inspection](references/hard-surface-and-inspection.md) · [Photo check](references/photo-check.md) · [Lettering](references/lettering.md) · [v1.9.3 changes](docs/CPU3D_HYBRID_V1_9_3.md) · [v1.9.2 changes](docs/CPU3D_HYBRID_V1_9_2.md) · [v1.9.1 fixes](docs/CPU3D_HYBRID_V1_9_1.md) · [v1.9 handoff and results](docs/CPU3D_HYBRID_V1_9.md) · [Historical v1.8 handoff and results](docs/CPU3D_HYBRID_V1_8.md) · [Historical v1.7 handoff and results](docs/CPU3D_HYBRID_V1_7.md) · [Historical v1.6 hair results](docs/CPU3D_HYBRID_V1_6.md) · [Historical v1.5 anatomy and drape](docs/CPU3D_HYBRID_V1_5.md) · [Historical v1.4 benchmarks](docs/CPU3D_HYBRID_V1_4.md) · [Historical v1.3 and Nora evidence](docs/CPU3D_HYBRID_V1_3.md) · [Fen experiment](docs/FEN_LOCAL_MULTI_VIEW_EXPERIMENT.md)

## Motion data and attribution

The optional library contains 33 recorded recipes plus six reusable mixes using the original player. Its 52,005-byte motion payload (including one internal mix ingredient and two fitted primitive sets) is based on [HOLD](https://github.com/rai-opensource/hold), RAI Institute and Boston Dynamics, performer Jonathan Foster, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and the [Open Motion Project, ACCAD / The Ohio State University](https://accad.osu.edu/research/motion-lab/system-data), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Trimmed, retargeting-relative regional conversion, applicable capture-floor leveling, compression, mixes and derived feature fits. Original twelve HOLD cut payloads unchanged. Credits, source checksums and selection: [data folder](assets/motion/MOTION_SOURCES.md) · [provenance policy](docs/MOTION_DATA_PROVENANCE.md). No raw BVH, CMU motion or alternate player shipped.

## Added in v2.11 — optional selective spatial inspection

Use bounds, sparse samples and bounded refinement for selected hidden contacts; reuse unchanged local fields, or fit a panel to actual posed carrier samples. The workshop caught five of five injected faults versus four with sparse inspection; adaptive used 85.5% less query CPU than dense in that fixture (field construction excluded). This is advisory, not comprehensive collision or cloth physics. [Guide](references/spatial-inspection.md) · [Evidence and limitations](docs/CPU3D_HYBRID_V2_11.md). No changes to the original player, renderer or motion library.

## Added in v2.10 — optional workshop pocket notes

Borrow craftsmanship, not stock assets. The original v2.10 [pocket notes](references/workshop-notes.md) describe useful problem-first methods and limits learned through workshops, elephant transfer and independent sewing-machine/horse trials. They complement the existing planning graph and optional Tool Atlas; no required reading, fixed designs, new constructor, player or renderer. The horse A/B showed essentially equal end-to-end times (341 vs 338 s) and two repairs each, with B's build/export CPU 25.1% lower but larger geometry. The paired results are descriptive, not proof of a universal speedup. [Release evidence and limits](docs/CPU3D_HYBRID_V2_10.md).

## Added in v2.9 — optional Tool Atlas

Take a peek in the toolbox if you are unsure which operation fits or are about to invent a helper. The [Atlas](references/tool-atlas/TOOL_ATLAS.md) maps 26 capabilities to 43 existing modules, 188 selected API signatures, individual cards and four examples. Use only relevant cards and combine tools creatively; skip when unnecessary. No engine or motion change. [Release evidence and limits](docs/CPU3D_HYBRID_V2_9.md) · [Release-time synchronization check](references/tool-atlas/MAINTENANCE.md).

## Added in v2.8 — optional exact graph reuse

Reuse immutable local geometry across independent placements and matching model recipes. Preserve names, colors, positive scale and copy-on-write variants; selectively rebuild fitted shapes or reposition attachments. Optional ordinary static RGB GLB sharing reduces duplicate storage without replacing the renderer. All 18 smoke checks passed, including existing modeling and motion; earlier marketplace and linkage tests replayed, plus a new railway-platform model. [Release evidence](docs/CPU3D_HYBRID_V2_8.md) · [planning guide](references/construction-planning.md).

## Added in v2.7 — one unified modeling planning layer

[Guide and helper](references/construction-planning.md) · [release and benchmark evidence](docs/CPU3D_HYBRID_V2_7.md) · [AI handoff](docs/AI_HANDOFF.md).

Treat visual storyboard, unresolved questions, named parts, placement and regional fit relationships as one living model plan; scale it to task complexity. Reuse the four existing constructors, exact ComponentCache and actual-export inspection. Optional construction_plan.py validates separate placement and shape graphs, exact fit inputs and conservative whole-dependency fallback. In the matched eight-worker repairs, mechanic 18→8 components (63.2% lower build+export CPU than whole graph); tank combined 29→8 (74.0% lower). Identical exports, not a measured AI authoring or rendering gain. Inspect real fit, use positive controls and correct missing relationships. No new modeling engine, renderer or player. Run python scripts/stable/smoke_construction_plan.py.

## Added in v2.6 — optional Virtual Film Set

[Virtual Film Set guide](references/virtual-film-set.md) · [v2.6 release and evidence](docs/CPU3D_HYBRID_V2_6.md) · [current continuation handoff](docs/AI_HANDOFF.md).

Separate complete world and recorded performance from camera submission. Keep editable walls and contacts, hide the facing wall/roof only for an intentional cutaway, reject conservative bounds outside the view before meshing, and selectively reuse an actual opaque depth mask in a matching rigid camera-local room. Invalidate on door/wall/camera/geometry changes; fail open on uncertainty or indirect visibility. The 100-walker train test measured 55.4% lower submission+render CPU with frustum filtering; cached opaque visibility gave a further 9.8% in a separate six-angle sample. Actual matched baseline pixels were unchanged by these filters. Not a new renderer or player, and not a full-pipeline speed claim. Run `python scripts/stable/smoke_visibility_map.py`.

## Added in v2.5 — optional directed studio

[Directed studio guide](references/directed-studio.md) · [v2.5 release and evidence](docs/CPU3D_HYBRID_V2_5.md) · [current continuation handoff](docs/AI_HANDOFF.md).

Use story → script → named physical beats → cheap guarded rehearsal → old scene-led player → independent camera and visual inspection. Use compact regional guidance only where it helps, procedural fallback for bad regions, finite world-anchored feet/paws, and exact affected-component reuse. Shared mathematical motifs B and selective residual C are optional, not a replacement for contact/IK. Rehearsal patterns include late resource choices, coordinated traffic, preservation of valid prefixes and local repairs. The village and stolen-flag tests are authored integration fixtures, not an autonomous crowd simulator. No geometry or rasterizer replacement; static workflows remain unchanged. Run `python scripts/stable/smoke_directed_studio.py`.

## Added in v2.4 — optional reusable floor maps

For complex static flat rooms, derive a compact occupied-cell map from real world-space triangles, preserve genuine passages and courtyards, and reuse the unchanged FootprintRouter. Closed-component slice filling fixes false open interiors; conservative distance bounds with exact fallback accelerate clearance checks. Explicit measured body radius, exact destinations by default, optional reported nearest-reachable approximation, and geometry/configuration signature for persistent caches. In the matched 8-worker test, 34/34 ordinary valid requests and 8/8 deliberately hard tavern targets were reachable, all 5 impossible requests rejected; median 16.22 to 6.12 CPU seconds (62.3% lower, route planning only; three trials). Tavern map 2,378 bytes, build 130 ms in the test. Static flat level only; no full-body collision, moving crowd or stair claim. [Guide](references/floor-maps.md) · [release and scope](docs/CPU3D_HYBRID_V2_4.md) · [reproducible fixture](research/floor_map_v2_4/README.md). Existing box/circle routing and all modeling/animation/renderer tools stay available.

## Added in v2.3 — digital puppeteer

For character acting, direct the story into named beats and physical cues. **B is the ordinary acting layer** (focus, subtle local breathing, motivated stillness); **C is selective**, for weight/effort/stronger expression (bounded posture and timing). Preserve every required contact, ownership and foot target. In one paired eight-worker comparison, B added 5.4% pose CPU and C added 21.6% versus baseline; both improved head-target direction. Render-inclusive timings varied. No autonomous actor, physical weight solver, new renderer or extra work for static models. [Guide](references/digital-puppeteer.md) · [release and scope](docs/CPU3D_HYBRID_V2_3.md) · [reproducible fixture](research/digital_puppeteer_v2_3/README.md).

## Added in v2.2 — optional adaptive motion

Use proven static footprint routing, cheap radial limb reach checks, exact per-component dependency reuse, world contact anchors and parent-local passive motion. The stable helper uses straightforward tuple keys; no new renderer, rig engine, mandatory dependency or automatic balance/behavior solver. In three new scene arrangements, 33.5% fewer limb evaluations produced identical mesh geometry. The stable helper repeated the three exact checks and saved 30.0% pose CPU in two paired trials on the staggered route; earlier rendering timings were variable. [Guide](references/adaptive-motion.md) · [release and evidence](docs/CPU3D_HYBRID_V2_2.md) · [continuation handoff](docs/AI_HANDOFF.md).

## Added in v2.1 — optional spatial scene assembly and action contacts

For multi-object scenes and environmental interactions, plan fixed structures, movable assets, walkways, named anchors and intended contacts. The AI authors the scene from the user's description; no mandatory asset library or animation setup for a single object.

- `BoxIndex`: named world AABBs, spatial hashing, bounded movable placement and an exhaustive comparison mode.
- `FootprintRouter`: bounded 2D footprint routing around box/circle proxies, sampled clearance and truthful failure when a route is unavailable.
- Named support and attachment transforms: grip alignment, support placement, world-space planted feet and contacts with the existing motion helpers.
- [Scene assembly guide](references/scene-assembly.md) · [v2.1 release and scoped evidence](docs/CPU3D_HYBRID_V2_1.md). Development smoke: `python scripts/stable/smoke_scene_assembly.py`.

The four modeling methods, original Studio CPU renderer, v2.0 motion, prior finishing tools and bounded visual repairs are retained. Proxies and sampled contact checks are not full mesh collision detection or a physical simulation. The experimental world-motion director is not part of this release.

## Added in v2.0 — optional CPU procedural motion

The four construction methods and original Studio preview are unchanged. Only when motion is requested, use named pivots and frame hierarchies, fixed-length analytic IK, controlled rings, rigid support rolling and sparse secondary cloth following. Exact structured ring normals are the fast path; adaptive bend width is optional, original width remains the fallback, and shot replay is optional and validated separately. The AI authors actions and contacts; users can still simply describe the requested model or motion.

- [Motion guide](references/motion.md) · [v2.0 release and measured results](docs/CPU3D_HYBRID_V2_0.md) · [Reproducible Experiment 06b source](research/motion_06b/README.md).
- Motion-only benchmark (one numeric thread, render excluded): human 36.544 → 18.239 ms/frame; dog 13.833 → 8.230 ms/frame. Replay setup is separate.
- Native glTF skeleton/animation export, full physics, universal collision safety and new renderer features are not implied. Static GLB poses and procedural motion source are distinct outputs.
- Development smoke: `python scripts/stable/smoke_motion.py`.

## Added in v1.9.9
- Optional CPU multiview texture baking: named UV charts, whole-object visibility, material masks, angle-weighted blending and bounded color correction. No geometry changes.
- Direct projection is preferred. Optional smooth landmark correction needs support from reserved points; otherwise stay with direct projection. Unseen surfaces and conflicting UVs retain original appearance.
- Compiler-free fallback, no new dependencies, no changes to renderer, construction methods or two-repair limit. See [multi-view texture guide](references/multi-view-texture.md) and [v1.9.9 test results](docs/CPU3D_HYBRID_V1_9_9.md).

## Added in v1.9.8

- **Optional shared landmarks:** fit identifiable points across calibrated views, verify on reserved observations and locked cameras, and keep the original if the fit makes it worse.
- **Optional cloth and fitted covers:** conform bands, garments, cushions and draped covers to named surfaces; check adjacent obstacles, layer spacing and coverage.
- The four geometry methods, original Studio renderer and existing repair limit remain unchanged. These are targeted quality tools, not speedups or new mandatory gates. See [cover and landmark guide](references/cover-and-landmarks.md) and [v1.9.8 test results](docs/CPU3D_HYBRID_V1_9_8.md).

## Maintenance patch v1.9.7.1

- Fixed a skin-join distance-band truncation bug when a wider blend follows a narrower one. Added a regression that fails on the old implementation and passes on the patched one. Descending-blend controls are unchanged; no new engine, dependency, workflow requirement or renderer change. See [v1.9.7.1 maintenance notes](docs/CPU3D_HYBRID_V1_9_7_1.md).

## Added in v1.9.7

- **Research when uncertain:** use credible real-world views and technical sources to resolve consequential local geometry while preserving the locked master.
- **Choose rings locally:** ordinary perpendicular sections first, tilted or secondary-axis sections only as useful; prioritize continuous joint carriers and camera checks at wrists, neck and feet.
- No new engine, dependency, numeric gate or extra repair round. See [research and joint repair](references/research-and-joint-repair.md) and [v1.9.7 release notes](docs/CPU3D_HYBRID_V1_9_7.md).

## Added in v1.9.6

- **Optional skin join:** overlapping closed body parts can become one continuous surface, without Blender. Exact source part buffers are backed up to a separate NPZ; invalid input/output cannot replace the original. See [skin join](references/skin-join.md) and the [v1.9.6 notes](docs/CPU3D_HYBRID_V1_9_6.md).

## Added in v1.9.5

- **Portable basic workflow:** Python, NumPy, SciPy and Pillow suffice for parts, lofts and preview. No mandatory Blender, compiler or GPU. VTK is needed for carving/joining; advanced FastCut needs GEOS (system or Shapely).
- `python scripts/stable/portable.py` shows what a machine has and what is used instead of anything missing.
- See the [v1.9.5 notes](docs/CPU3D_HYBRID_V1_9_5.md).

## Added in v1.9.4

- **Materials:** mark parts as glass, metal, rubber, wood, cloth and more. Glass is see-through in Blender and game engines.
- **Rounded edges:** `bevel=` on boxes and panels.
- **Loose parts:** one command lists pieces that float and which way to move them.
- See [finishing](references/finishing.md) and the [v1.9.4 notes](docs/CPU3D_HYBRID_V1_9_4.md).

## Added in v1.9.3

- **Real lettering:** `lettering.py` puts text and simple emblems on any part: painted, stencil, raised, engraved, wrapped round a barrel or along an arc.
- **Straight from the photo:** give it the marking's box and it works out the size, place and tilt.
- **Ready-made looks:** plain, modern, military, industrial, western and decorative.
- **No guessing:** unreadable or missing characters stop it, and letters cannot come out mirrored or hang over an edge.
- See the [v1.9.3 notes](docs/CPU3D_HYBRID_V1_9_3.md).

## What's new in v1.9.2

- **Three required checks for photo builds**, all in one new command, `photo_check.py`: real size, photo match and lettering. It answers OK or FIX and names the part that is off.
- **Easier photo matching:** pick points by part name. The camera locks itself once size and match are right.
- **Lettering is read twice**, from close-ups of the photo and the model side by side.
- Everything else from v1.9.1 is kept. See the [v1.9.2 notes](docs/CPU3D_HYBRID_V1_9_2.md).

## What's new in v1.9.1

- **Photo matching now works on photos:** `reference_fit.py` has a perspective camera solved from 6 to 12 matched points. Solve it once, then lock it for later exports.
- **Crisp edges by default:** `add_box`, `add_prism` and `add_hull` in the hard-surface kit.
- **Clear sides:** +X is the subject's own left. Earlier guides called it "right" in places.
- **Markings check:** copy lettering exactly at the start and compare it with the original picture before handoff.
- **Setup:** VTK is now in `requirements.txt`, and exports carry the current version label. See the [v1.9.1 notes](docs/CPU3D_HYBRID_V1_9_1.md).

## What's new in v1.9

- **DeepSeek-inspired hard-surface templates:** optional parametric wheels, lathe sockets, rings, profile plates and angular hull lofts. Build reusable local geometry and place it in named parts. Choose the simplest real geometric method; retain local SDF for difficult 3D cavities.
- **Reference-matched camera inspection:** compare the rough model against the locked artwork before detailing when useful, using a camera, optional silhouette and landmarks. This is artistic fit, not calibrated reconstruction or a mandatory numeric gate.
- **Single-load multi-camera inspection:** open the exported GLB and construct the original Studio CPU renderer once for multiple signed views, zoom and clay; keep the separate optional CPU3D engine for perspective and interiors.
- **Task router:** concise shared workflow with detailed character, creature, hard-surface and scene guidance on demand. All v1.8 methods, rings, anatomy, hair, UV, original preview and bounded two-repair policy are retained.

In a private expedition truck implementation control, seven interleaved warm builds took median 0.398 s (baseline) and 0.334 s (combined), with 101,382 versus 78,834 triangles. Five matched camera outputs took median 2.177 s with repeated loads/compiles and 0.569 s with one load/compile. The two rotational sockets were 23.5× faster to construct with a lathe than an SDF carve in that test. These are scoped CPU execution benchmarks after authoring, not AI end-to-end speedups; camera savings are setup reuse rather than a new rasterizer. See [v1.9 handoff](docs/CPU3D_HYBRID_V1_9.md).

## Retained v1.8 and earlier methods

The four existing construction methods remain unchanged:

| Method | Best use |
|---|---|
| Parts | Named assemblies, hardware, props and individual components |
| Cross-section lofts | Continuous organic forms, swept limbs and tapered hulls |
| FastCut | Planar profiles, holes, recesses and repeated relief details |
| Local SDF carving | Difficult genuinely three-dimensional forms and recesses |

v1.8 adds optional **shared multi-view rings** to the existing loft method: match registered front/profile stations and use obliques to constrain rounded curvature. Prefer softened curvature over exact silhouette matching, keep local sculpt and UVs, and inspect actual exported views. In a private character test the selected oblique contour error fell from 7.82 px to 2.48 px (softened); a text-prompt fox torso test fell from 13.68 px to 6.30 px. These measure agreement with input artwork, not real-world accuracy. See [v1.8 handoff](docs/CPU3D_HYBRID_V1_8.md).

v1.7 introduced and v1.8 retains the master-led four-method workflow, continuous sculpted face, Hand E, supported drape, optional hair locks and braids, and two-repair maximum. Retain **feature-level face hybrids and embedded UV pictures**. Hybrid A retains the original sculpted nose, lips and planes with actual grafted donor eyelids, separate eyes, ears and optionally textured brows; Hybrid B fits a reusable donor mesh to the sculpt with the donor face indices and UVs unchanged. Select by purpose; retain a better original. Neither is mandatory or a rigging claim.

Optional Claude-contributed `face_kit.py`, `textured.py`, `preview_uv.py` and `raster_uv.cpp` support reusable donor geometry, mixed textured/vertex-colored GLBs and per-pixel base-color texture inspection. The original parts exporter and Studio rasterizer remain the default and are unchanged. Skin pigment is aligned to actual geometry, separately modeled features are not double-painted, and color and clay are checked at matched cameras.

In one private character experiment, A had 148,826 face triangles and B 22,182 (85.1% fewer); local face edit steps 3.63 s and 1.67 s after input preparation. A was preferred for likeness, B for lower polygon count and reusable topology. Both retain visual limitations; these are not general accuracy or speed benchmarks. See the [v1.7 handoff](docs/CPU3D_HYBRID_V1_7.md) for measured results and the [v1.6 handoff](docs/CPU3D_HYBRID_V1_6.md) for prior hair evidence. Keep all four methods and existing historical evidence-led routes separate. 

## Give this repository to an AI

Ask an AI assistant with a Python environment and file access to read [SKILL.md](SKILL.md) first and follow the linked references as needed. Supply at least one relevant reference image, or permit the assistant to generate/acquire one. Have it author and run the construction scripts, export a GLB and inspect the actual preview. The repository itself is not a one-click text-to-3D service.

Clone the repository or use GitHub's **Code → Download ZIP** option. The root is the complete portable CPU3D skill (named `cpu3d-prompt-to-model-lab` in its frontmatter); keep its scripts, references and metadata together. To install it in a compatible skill host, use that host's skill-import procedure and retain the skill name. For another AI, the README and SKILL.md give a clear starting point.

```sh
git clone https://github.com/steveonw/cpu3d-ai-skill-and-workflow.git
cd cpu3d-ai-skill-and-workflow
python -m pip install -r requirements.txt
# Smallest install, enough to build, look at and check models: python -m pip install numpy scipy Pillow
# Extra: shapely for recesses with FastCut (brings GEOS along), vtk for local SDF carving, supported drape and hair filling.
# See what this machine has, and what is used instead of anything missing:
python scripts/stable/portable.py
# Check optional orientation and chart utilities:
python scripts/stable/orientation.py
python scripts/stable/uv_local.py
# Optional registered ring fitting check:
python scripts/stable/ring_fit.py
# Optional character checks:
python scripts/stable/character_refine.py
python scripts/stable/garment_drape.py
python scripts/stable/hair_locks.py
# Optional donor and embedded image checks:
python scripts/stable/face_kit.py /tmp/face-fixture.glb
python scripts/stable/textured.py /tmp/texture-fixture.glb
python scripts/stable/preview_uv.py --selftest
# Check the basic construction, local carve, actual export and preview:
python scripts/stable/smoke.py --out /tmp/cpu3d-basic-smoke
# Full four-method smoke (requires VTK and GEOS >= 3.10, system or Shapely):
python scripts/stable/smoke_four_methods.py --out /tmp/cpu3d-four-method-smoke
# Optional hard-surface and camera overlay smoke (VTK and GEOS required):
python scripts/stable/smoke_hard_surface.py --out /tmp/cpu3d-hard-surface-smoke
# Single-load actual-export inspection:
python scripts/stable/multi_camera.py model.glb --out inspect
# Optional master-reference overlay using project-specific camera JSON:
python scripts/stable/reference_fit.py model.glb master.png camera.json --out fit
# Required for photo builds: size, photo match and lettering (test, then use):
python scripts/stable/smoke_photo_check.py --out /tmp/cpu3d-photo-check
python scripts/stable/photo_check.py --start photo.png --out check
python scripts/stable/photo_check.py model.glb photo.png check/plan.json --out check
# Lettering self-test:
python scripts/stable/smoke_lettering.py --out /tmp/cpu3d-lettering
python scripts/stable/smoke_finish.py --out /tmp/cpu3d-finish
python scripts/stable/smoke_skin_join.py --out /tmp/cpu3d-skin
python scripts/stable/finish.py model.glb --out look
# Preview an actual model:
python scripts/stable/preview.py model.glb --out preview --frames 72
```

Use Python 3.10+, NumPy, SciPy and Pillow (10.1+ for the built-in scalable lettering font, or supply a supported TrueType font). Everything else is optional: a C++17 compiler makes pictures faster, GEOS 3.10+ (from the system or `pip install shapely`) adds FastCut recesses, VTK adds local SDF carving, supported drape, hair filling and the complete smoke, and FFmpeg gives MP4 instead of a GIF. Use parts/local SDF if layered FastCut is unsuitable. The utilities have been exercised in a Linux environment; native prerequisites vary by host. The original raster is a deterministic static triangle preview, not full PBR/path tracing. The separate CPU3D Python engine is optional for free-camera inspection; see the [camera guide](references/camera-and-environment.md).

## Layout

- `SKILL.md`, `references/`, `agents/`, `assets/`: the portable skill and its guidance.
- `scripts/stable/`: original parts, loft, FastCut, SDF, raster, preview and optional inspection utilities, plus optional orientation.py, uv_local.py, character_refine.py, garment_drape.py and hair_locks.py, face_kit.py, textured.py, preview_uv.py, raster_uv.cpp (Claude contributions), and ring_fit.py (optional registered loft input), plus v1.9 hard_surface_kit.py, multi_camera.py, reference_fit.py and smoke_hard_surface.py, and v1.9.2 photo_check.py and smoke_photo_check.py, v1.9.3 lettering.py and smoke_lettering.py, v1.9.4 finish.py and smoke_finish.py, v1.9.5 portable.py and soft_raster.py, and v1.9.6 skin_join.py and smoke_skin_join.py.
- `scripts/lab.py`, `scripts/hybrid/`: opt-in historical evidence-led reconstruction and repair; distinct from artistic workflow.
- `dependencies/reference-to-3d-studio/`: frozen optional companion skill for that historical route; pass `--studio dependencies/reference-to-3d-studio` to relevant lab commands. It is not required for ordinary parts-first construction. Read the [legacy lab guide](references/legacy-lab.md) for pinned public research-kit dependencies.
- `docs/`: concise experiment notes, not private art or model assets.

The skill and companion snapshot are listed in `SHA256SUMS`; use `sha256sum -c SHA256SUMS` on a suitable host to verify their bytes.

## Related repositories

| Repository | Role |
|---|---|
| **This repository** | Clean, canonical public skill and workflow distribution |
| [text-and-jpeg-reffence-to-3d-model](https://github.com/steveonw/text-and-jpeg-reffence-to-3d-model) | Reference-to-model tools, construction research, results and historical H/NS studies |
| [cpu3d-phyon](https://github.com/steveonw/cpu3d-phyon) | CPU engine, free-camera rendering and renderer research |

The skill identifies when to use each method, how to work from references, and how to check and repair a visual model. It does not certify real-world dimensions, rigging, watertightness, printability or measured reconstruction. See [history and credits](references/history.md) for the project story. Created and directed by steveonw with ChatGPT and independent AI reviewers including Claude and DeepSeek; credit to alparn for the original JavaScript CPU3D engine. See [LICENSE](LICENSE) and [upstream notice](LICENSE-cpu3d).
