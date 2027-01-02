"""Build CPU3D v2.11 capability atlas into an explicitly chosen review directory."""
import ast,json,re,os,hashlib
from pathlib import Path
ROOT=Path(os.environ["CPU3D_ATLAS_OUT"]).resolve()
ROOT.mkdir(parents=True,exist_ok=True)
SK=Path(os.environ["CPU3D_SKILL"]).resolve()
if ROOT == SK or SK in ROOT.parents:
    raise ValueError("Generate outside the skill tree; review first")
BASE=Path(os.environ.get("CPU3D_V27_CATALOG",str(Path(__file__).resolve().parent/"cpu3d_v27_tool_catalog.json")))
OLD=json.loads(BASE.read_text())
cards={x["module"]:x.copy() for x in OLD["tools"]}
cards["construction_reuse"]={"module":"construction_reuse","stage":"Planning / geometry reuse","role":"optional","use_when":"Separate immutable local geometry from named rigid placements, reuse a template across independent assets and regenerate only changed shape keys.","source":"scripts/stable/construction_reuse.py","entrypoints":["ReuseBank.template()","ReuseBank.instance()","ReuseBank.bake()","ReuseBank.prune()","export_shared()"],"outputs":"Immutable Mesh and independently named Instance records; shared static GLB; optional baked arrays.","limits_and_fallback":"Geometry key includes all constructor inputs, baked color, resolution, fit scopes. Uniform tint independent only when Mesh.c is None; no UV/skin/animation/transparency or arbitrary material features in shared exporter. Use parts/textured exporters where needed; do not confuse storage with render savings.","guide":"references/construction-planning.md"}
cards["spatial_inspect"]={"module":"spatial_inspect","stage":"Inspection / fitting","role":"optional","use_when":"Inspect a named suspected intersection, hidden hinge travel or support a posed panel using actual carrier surfaces.","source":"scripts/stable/spatial_inspect.py","entrypoints":["Solid()","Solid.info()","Pose()","pose()","bbox_overlap()","directional_query()","query()","support_panel()"],"outputs":"Advisory status, sampled depth and world witness, counts and budgets; shifted support grid and row offsets.","limits_and_fallback":"Closed target fields (optional VTK); source-only can be open. HIT is sampled, disjoint bounds alone are clear, other outcomes indeterminate. No exact or continuous collision or cloth physics; static local reuse only, rebuild changed geometry. Inspect and escalate as warranted.","guide":"references/spatial-inspection.md"}
# Fields: additional entrypoints, transferable operation description, possible transfers (not prescriptions).
updates={
"spatial_inspect":("","Reject disjoint world bounds, sample actual posed source geometry into reusable local closed Carrier fields, refine overlapping triangle regions under a budget, or support a panel from nearby actual carrier samples.","Fingers/box, lid/lamp, hinge swing, clothing/armor/padded belts. Use directional source checks with a fixed target; no full-field dynamic cloth solver."),
"portable":("","Check dependencies and choose an existing render/video fallback; stream rendered frames to a video encoder or GIF.","A synthetic diagnostic or an authored animation can use the same output pipeline."),
"construction_plan":("ConstructionPlan.solve;ConstructionPlan.audit;ConstructionPlan.descendants","Represent named local geometry, visual questions, anchors, world rotations and scoped dependencies. Diff snapshots and isolate shape rebuilds from pose changes.","A limb mount, bevel plate, sliding cupboard, overhead camera mount, or a carrier layer can be a component; graph relation is not a physics solver. Audit checks declared anchors; independently check the actual mating geometry and pivot against its counterpart, because a wrong declaration can pass audit."),
"construction_reuse":("Mesh;Instance;ReuseBank","Cache immutable local meshes by complete geometry keys, independently vary proper transform and uniform material color, share buffer/accessor payloads in normal static GLB.","One leg template for a beetle or chair, lantern globes at different positions/scales, repeated stall and NPC components. Reuse alone does not optimize rendering."),
"orientation":("node_transform;author_to_gltf;gltf_to_author","Find proper rigid transform between explicit non-collinear O/F/U frames; transform point sets or GLB node transforms; convert axis conventions explicitly.","Belt pouch, tire belt, tool socket, tilted camera reference, boat fitting. A swinging bag needs a separate rotation policy, not just parent rotation."),
"parts":("reset;tube;capsule;lathe_rows","Accumulate named editable meshes, flat or vertex normals, colored pieces, sweep tubes, ellipsoids and rods; export GLB with one axis conversion.","A rod can be a limb, rivet, wire, branch or camera rail; a capsule can be an organic connector or bumper."),
"loft":("Profile.rings;Profile.sdf_grid;closed_strip","Interpolate registered radial or elliptical cross sections; generate surfaces or evaluate the same profile as an implicit stock field.","Hull, neck, casing, eccentric grip, or bounded region to pass to local SDF; split branches and concavity."),
"fastcut":("rectangle;circle","Create explicit 2.5D profile stock minus depth-labelled outline regions, or sample a closed curved panel between two single-valued depth functions.","Barcode cutout, hinge bracket, gate, ornamental relief, armor plate, bent shell using row_shell; not whole 3D Boolean."),
"carve":("","Evaluate padded bounded fields and subtract volumetric cutters to extract a local isosurface.","Mask relief, asymmetric socket, organic grip, model defect that explicitly requires volumetric cut; expensive where fine grids not needed."),
"hard_surface_kit":("box_geo;lathe_geo;ring_geo;prism_geo;section_loft_geo;rounded_box_geo;rounded_prism_geo;rotation;rounded_rect","Generate parameterized explicit box/bevel, axisymmetric profiles, torus, planar cut prism, angled section hull and template wheels.","Lathe: lighthouse, lens, lantern or hinge pin; ring: braid guide, decorative cage, wrist trim; prism: trouser buckle, gear plate, model hinge."),
"ring_fit":("","Register cross-section outline constraints from multiple known axes and compare reserved silhouette views.","Fit ellipsoid-like machine housing or creature trunk; preserve extent and uncertain oblique measurements."),
"character_refine":("","Local anatomically motivated fields/patches for feature roots, facial relief, hand transition and wrist twist.","Flexible organic mascot, glove, sleeve transition; inspect contact and protect unaffected geometry."),
"face_kit":("","Construct parameterized facial feature geometry and corresponding local surface/texture resources.","Use stock face for stylized human-like automaton if appropriate; don't force stock topology on an unusual creature."),
"hair_locks":("","Construct strand groups, locks, broad hair volume, braid geometry and optional filler; visually inspect gaps.","Decorative rope, cloth fringe, fiber bundles if intersection acceptable. Braid may visibly approximate weaving yet strands intersect; not mechanical cable topology."),
"garment_drape":("","Sample supported open cloth-like radial panels over a carrier, respecting radial outline and supported region.","Loose banner draped over a curved machine, canopy shroud, apron or garment; static supported geometry not cloth dynamics."),
"skin_join":("","Join selected closed overlapping solids into one smooth outer skin; retain original source arrays.","Blend a mascot limb root or smooth external manifold junction; not hollow bore/pressure fitting or exact sharp interface."),
"cover":("","Fit a shell or thick covering to the complete closed carrier assembly; drop a sheet with stated obstacles/anchors; diagnose sampled penetrations.","Padded tire belt, robot shell, armor, clothing, case liner or supported cloth. Include every relevant protrusion; sampled checks are not global clearance guarantees."),
"fit_points":("bend;lift;fit_slow","Fit parameter values or local vertex displacements from named correspondence observations. Lock reference frame; reserve checks; protect unaffected region.","Align sleeve end to socket, match housing profile or mask landmarks. Point error is not whole-surface accuracy; local warp helpers experimental."),
"lettering":("text_geo;quad","Build real text geometry or texture, from authored content or readable reference crop; map wrapped or engraved markings.","Control plate, flag, cloth tag, instrument scale, tire lettering. Use texture for cheap fine paint; don't invent illegible text."),
"finish":("Look.draw","Assign named material behavior and optionally inspect transparency or loose groups. Look supplies approximate transparent preview.","Verify a cup or clear specimen cover exposes contents; transparent visual approximation not full refraction or layered PBR."),
"textured":("front_chart","Export named mesh groups plus UV charts/images in a GLB; track texture coverage and intended wrap.","Low-poly label, paint, grain, fabric or chart. Use existing texture-preserving exporter rather than share-only exporter for UV details."),
"uv_local":("","Use compatible landmark correspondences to warp a local chart.","Label on a flat low-poly enclosure, picture of a painted shield, face island; not generic unwrap or metric reconstruction."),
"texture_multiview":("","Project multiple registered references onto existing unique static UV charts with visibility/confidence handling.","Multi-sided painted housing, garment, vehicle panel or face; do not use as geometry repair."),
"photo_check":("","Conditional photo-match plan, rough alignment and final marking verification across actual rendered model and supplied photo.","Required for matching actual non-character object/vehicle/building/furniture picture per skill; loose inspiration/reference is a different task, state that distinction."),
"reference_fit":("","Project into a locked orthographic or perspective camera and overlay reference observations on geometry.","A diagram against a lamp profile, local mechanical contact alignment, or consistent character proportion views."),
"preview":("","Draw actual GLB vertex colors via original cheap CPU orbit rasterizer.","Fast visual passes for geometry and shape; sparse meshes can hide painted labels, never treat absence as geometry failure."),
"multi_camera":("Camera.fit_scale;Camera.project","Single-loaded actual GLB orthographic named-angle and focus inspection; clay, unlit, shaded or mask modes, matched scale.","Reverse and underside closeups, joint silhouette, repairs in fixed view; cannot truly put camera inside a room."),
"inspect_views":("read_parts;load_engine","Read static GLB world meshes and use optional CPU3D perspective engine to frame named parts, inspect visibility and place arbitrary interior/low/rolled cameras.","Camera under a roof, behind furniture or inside moving local set; first check free camera position; never delete a blocker just to pass a shot."),
"preview_uv":("Scene;RasterUV","Read actual embedded base-color textures per pixel; use matched projection where testing lettering or paint.","12-triangle label invisible in vertex-sampled preview but clear per-pixel; don't subdivide unchanged geometry to repair a renderer limitation."),
"scene_assembly":("","Place named bounded objects, plan static footprint routes, solve translation for coincident child/parent anchors or lowest support.","A belt pouch, contact switch from grip to tray, mechanical hinge, camera carried by cabin; supply rotation separately and check real contact."),
"floor_map":("","Rasterize static 2D collision occupancy over an explicit vertical band; reuse signed map and route with conservative radius.","Short cart passes under beam, tall cart detours, local crawl plane on moving vehicle if appropriate; full volume envelope and stale map checks."),
"contact_steps":("","Create finite timed, local step/paw contact targets and phases along prechecked flat route; no full skeleton motion.","Human feet, quadruped paws, mechanical crawler on rigidly transformed wall-local plane. No full-body balance or gallop physics."),
"motion_adaptive":("sample_route;reach_interval","Cache exact pure subproblems, preserve still components, gate simple reach, and sample prepared paths.","Solve one identical local rig pose for many rigid placements; not across different local targets or stateful actor histories."),
"motion_math":("rot_axis;smooth;smoother","Analytic two-bone IK with lengths, pole and limits; small math for interpolation, proper rotation and normals.","Human limb, robotic manipulator, two-link mechanical legs or bird-inspired joint chain; not collision planner."),
"motion_frames":("","Compile/evaluate explicit weighted local-frame deformation; preserve bind offsets and topology.","Bend known limb/sleeve or flexible mechanical section with declared weights; no arbitrary imported rigging."),
"motion_rig":("","Evaluate explicit authored procedural rig records and pose named components via original player.","Humanoid, custom articulated creature or mechanically authored chain if compatible; don't infer full rig from GLB."),
"motion_rings":("","Pose controlled ring grids, structured normals, and rigid rolling support; require topology and physical hypotheses.","Bent sleeve, tentacle section, rolling barrel or wheel; no dynamics/collision guarantee."),
"motion_follow":("","Cheap sparse secondary follower for authored cloth accessory and replayable trace.","Cape, strap, flag, tassel; limited fixed authored protocol, not complete collision cloth sim."),
"motion_puppeteer":("","Apply local acting cues to motivated focus, breath and stillness; selective bounded timing/posture.","Person listening, mechanical mascot with expressive attention, character holding position; B normally, C when warranted, anchor checks."),
"motion_recipes":("","Load recorded compact regional moves in trusted library and existing player, blend body regions selectively with procedural fallback.","Biped repertoire and transferable regional movement hints where compatible; preserve attribution, clip-specific limitations and contacts."),
"motion_primitives":("","Retrieve normalized scalar phase-feature motifs and search authored guarded transitions.","A reach progress curve can guide a crane arm; a guarded event can mark crate release. No autonomous event sensing or complete world pose."),
"visibility_map":("relative_frame;geometry_key","Conservatively skip camera-frustum invisible submissions and exact reusable rigid-local opaque depth maps with validity checks.","Train, cabin or repeated moving set; keep world state complete. Camera and geometry must match, fail open for dynamic/transparent/uncertain parts."),
"native":("","Internal original native raster interface; reuse loaded renderer as appropriate.","Use via preview/multi_camera; not a subject-specific authoring tool."),
"soft_raster":("","Software fallback for drawing/texture without compiled backend.","Use documented previews rather than calling internal raster primitives unnecessarily.")
}
# Friction notes collected from the held independent A/B case; reusable, not rules.
practical={
"parts": "lathe_rows(rows, N) joins and caps equally sized ordered 3D contours; supply distinct rings with consistent winding, not duplicate rings. Build name groups with grp; add uses author-space metres, Z up/-Y front. tube requires one radius per distinct path point and adds to the current group. For a modest part, use the existing contour and sweep tools instead of inventing a new constructor.",
"hard_surface_kit": "rounded_box_geo is a 44-triangle single-chamfer box, not a sampled round fillet. rounded_prism_geo also uses one bevel band. For a smooth rounded enclosure, combine rounded_rect (full width/height, radius, samples per corner) with parts.lathe_rows and multiple offset sections; see smooth_enclosure.py. lathe_geo profile tuples are (radius, signed axial offset from center), axis string or vector; axis -Y is toward the author-space front. closed=True requires positive radii and no repeated endpoint. prism_geo depth cuts are ([outline1, ...], floor_or_None) entries; None is a through-cut.",
"lettering": "For existing flat front support with known author-space surface point, add_text('WORD', (25,25,25), height=.006, center=(0,-.03,.04), side='front', exact=True) places true glyphs in the current group. surface= is for projecting onto a named carrier when needed; inspect offset/occlusion. For fine markings on sparse meshes use label_image + quad + Textured and preview_uv.",
"multi_camera": "Run python scripts/stable/multi_camera.py model.glb --out inspect --camera underside 30 -65 to add a lower camera to default views; --only-custom omits defaults. Output sheet.png and report.json. Focus is in glTF world coordinates. Use preview for turntable only if needed.",
"preview": "Default CLI outputs hero.png, side.png, rear.png, clay.png and turntable.mp4 (or fallback GIF), plus audit.json. Avoid looking for orbit.mp4: rename/copy the actual returned orbit_file when a delivery requires that filename. Use --frames 0 for stills-only; --yaw/--pitch set hero orientation. For matched view comparisons choose consistent scale and neutral lighting.",
"finish": "finish.export(path, materials={'part-name prefix':'paint','Brass*':'metal'}) preserves names and applies materials. Match case-insensitive substring or a wildcard; inspect matched names. Original Studio preview shows approximate vertex color, not PBR reflections. finish.py model.glb gives advisory loose-part checks.",
"portable": "Run python scripts/stable/portable.py once. For measured process time when /usr/bin/time is absent, use Bash time -p or Python time.perf_counter/process_time. Keep end-to-end agent time separate from build/export and renderer timings."
}
# A capability can point to multiple independent alternatives; never an exhaustive required chain.
routes=[
("Suspected hidden intersection, hinge travel or changing panel support","spatial_inspect cover garment_drape multi_camera","Bounds first; refine selected actual mesh pairs, reuse closed local fields, fit panels to actual posed supports. Indeterminate is not clear."),
("Build discrete parts, sweep a tube, make a named assembly","parts hard_surface_kit loft","Use simplest adequate shape; keep editable names and axes."),
("Continuous sections, changing cross section or smoothly rounded edges","loft parts hard_surface_kit ring_fit","Use registered rings; distinguish a cheap single chamfer from sampled curved fillets; split branching shapes."),
("Planar profile, real hole, slot or recess","fastcut hard_surface_kit lettering","Choose depth-labelled profiles, not full 3D carving for a planar plate."),
("Curved thin panel or relief on known width","fastcut loft cover","Row shell is valid for single-valued depth; cover if fitting a carrier rather than drawing a panel."),
("Complex local socket/cavity or organic cut","carve loft hard_surface_kit","Bound only relevant stock/cutter; estimate grid cost. Direct geometry first."),
("Known points don't line up / proportions disagree","fit_points reference_fit ring_fit orientation","Lock views and correspondence; determine if shape or pose should change."),
("A covering collides, or loose panel needs support","cover garment_drape fit_points","Include complete relevant carrier, inspect gaps and use only where geometry needs it."),
("Closed overlapping pieces need a smooth single outer skin","skin_join carve loft","Preserve exact unjoined source; do not destroy deliberate mechanical seams."),
("Hands, face, hair, garment detail","character_refine face_kit hair_locks garment_drape skin_join","Choose local helpers, not generic full character reconstruction."),
("Repeat shape but vary transform / material / size","construction_plan construction_reuse hard_surface_kit motion_adaptive","Template keys complete; placement independent; share GLB only supported features."),
("Repair one component without rebuilding others","construction_plan construction_reuse fit_points orientation","Scoped shape dependencies vs pose relationships; verify untouched outputs."),
("Apply real text, paint, or detail on sparse geometry","lettering textured uv_local preview_uv texture_multiview","Real glyph geometry is fine for short embossed text; use UV texture for fine paint and its per-pixel renderer."),
("Finish material, transparent cover, find loose parts","finish textured preview_uv multi_camera","Inspect actual appearance, geometry and contacts independently."),
("Match specific non-character supplied reference","photo_check reference_fit fit_points lettering","Existing conditional required rough/final checks apply."),
("Place/support or align named pivot/contact","scene_assembly orientation construction_plan","Position vs full frame vs separately solved swing; origin/front/up; contact checks."),
("Route over a static surface, under or around obstacles","floor_map scene_assembly contact_steps","Explicit height band, complete envelope, static world. Use simple router if sufficient."),
("Reach target with joint limits, move only what needs to move","motion_math motion_adaptive motion_rig motion_frames","Two-bone solve and selected active limbs; verify poles, limits and contacts."),
("Foot/paw contact schedule or motion on a plane inside a moving frame","contact_steps motion_math orientation motion_adaptive","Solve in local frame then transform; validate plane and rig."),
("Acting, recorded move, regional blend or procedural alternative","motion_recipes motion_puppeteer motion_primitives motion_rig","Use trusted source, old player, contacts; natural stillness default."),
("A secondary swinging/cloth follower or rolling feature","motion_follow motion_rings scene_assembly orientation motion_math","Choose attachment rotation policy; rolling distance and actual support; not full physics."),
("Same local pose many independent rigid placements; replay","motion_adaptive motion_primitives construction_reuse","Only identical stateless local inputs; do not cache distinct actor state."),
("Measure geometry, silhouette or inspect changed region","multi_camera preview reference_fit","Same projection / neutral shading; inspect rear and below when useful."),
("Interior, under a roof, camera behind prop or attached to moving frame","inspect_views orientation scene_assembly visibility_map","Real perspective camera with position/target/up; retain hidden geometry. Optional engine."),
("Texture, fine markings, transparent/material preview","preview_uv finish lettering textured","Per-pixel or approximate transparency as required; not a full material renderer."),
("Many camera shots of same scene / moving set","inspect_views visibility_map multi_camera native","Use cached prepared static scene where valid, preview for blocking; don't alter world state."),
("Check environment, render, export editable model or video","portable parts construction_reuse textured finish preview multi_camera","Pick supported export and renderer; preserve originals and replay where needed.")
]
def all_api(tree):
    out={}
    for n in tree.body:
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):out[n.name]=n
        if isinstance(n,ast.ClassDef):
            out[n.name]=next((x for x in n.body if isinstance(x,ast.FunctionDef) and x.name=="__init__"),None)
            for a in n.body:
                if isinstance(a,ast.FunctionDef):out[n.name+"."+a.name]=a
    return out
for module,r in cards.items():
    extra,operation,transfer=updates[module];r["operation"]=operation;r["transfer_ideas"]=transfer
    if module in practical:r["practical_note"]=practical[module]
    source=SK/r["source"];assert source.is_file()
    apis=all_api(ast.parse(source.read_text()))
    names=list(dict.fromkeys([x.split("(",1)[0] for x in r["entrypoints"]]+extra.split(";") if extra else [x.split("(",1)[0] for x in r["entrypoints"]]))
    entries=[]
    for name in names:
        if name not in apis:raise RuntimeError(f"Missing API {module}.{name}")
        n=apis[name];entries.append(name+"("+ast.unparse(n.args)+")" if n else name+" (class; inspect constructor/fields)")
    r["entrypoints"]=entries;assert (SK/r["guide"]).is_file(),r["guide"]
    r["see_also"]=sorted({a for _,c,_ in routes if module in c.split() for a in c.split() if a!=module})
stable=SK/"scripts/stable";inv={p.stem for p in stable.glob("*.py") if not p.name.startswith("smoke")}
assert inv==set(cards),(inv-set(cards),set(cards)-inv)
for _,c,_ in routes:assert set(c.split())<=set(cards)
data={"status":"approved optional production documentation","skill_version":"CPU3D Hybrid v2.11","usage":"Capability index, not enforced workflow, service, executable schema or exhaustive selection. Existing SKILL.md and reference guides authoritative.","validation":"Source-path, guide-path, inventory and selected callable signatures checked with AST. Individual operations still need actual task validation.","routes":[{"need":t,"candidates":c.split(),"decision":d} for t,c,d in routes],"tools":list(cards.values()),"optional_external_renderer":{"project":"cpu3d-phyon","url":"https://github.com/steveonw/cpu3d-phyon","capabilities":"Perspective, static and dynamic snapshots, native fast Preview, Framer, named camera, shadows, visibility; separate optional engine.","examples":"StaticView(scene,W,H,shadows=True).frame(camera); Preview(scene,W,H).frame(camera,time=t); Framer(scene,W,H).inspect(camera,ids)","boundaries":"Distinct from original Studio preview. inspect_views bridge vertex-samples textures; not full GLB PBR. Availability/version check. StaticView preparation reused only while scene/light unchanged."},"smoke_tests":sorted("scripts/stable/"+p.name for p in stable.glob("smoke*.py")),"cpp_backend_sources":sorted("scripts/stable/"+p.name for p in stable.glob("*.cpp"))}
(ROOT/"tool_atlas.json").write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
def code(x):return "`"+x+"`"
md=["# CPU3D v2.11 — detailed tool cards", "", "Optional production reference; verified against the stable API inventory. Tool names link to source paths relative to the installed skill root. These are source signatures, not ready-to-run calls. Class signatures may show self/s/cls; omit that when calling an instance. Read source docstring and linked guide for argument meanings, coordinate spaces, units, return shapes and environment. A transfer idea is not a proven general use or a restriction.", "", f"**{len(cards)} implementation modules.** Internal backend modules are identified, not presented as authoring APIs.", ""]
card_dir=ROOT/"cards";card_dir.mkdir(exist_ok=True)
example_links={
    "fastcut":["flat_cut.py"],"hard_surface_kit":["flat_cut.py","smooth_enclosure.py"],"parts":["smooth_enclosure.py"],
    "construction_plan":["local_reuse.py"],"construction_reuse":["local_reuse.py"],
    "lettering":["texture_label.py"],"textured":["texture_label.py"],"preview_uv":["texture_label.py"]}
for r in cards.values():
    before=len(md)
    md += [f"## {r['module']} — {r['stage']} / {r['role']}","",f"**Operation:** {r['operation']}", f"**Look for it when:** {r['use_when']}", f"**Returns / produces:** {r['outputs']}", f"**Limits / fallback:** {r['limits_and_fallback']}",f"**Transfer ideas:** {r['transfer_ideas']}",f"**Read:** {code(r['source'])}; {code(r['guide'])}", "", "```python",*r["entrypoints"],"```"]
    if r.get("practical_note"):md += ["","**Practical notes:** "+r["practical_note"]]
    if r.get("cli_example"):md += ["", "CLI example from skill root:", "```sh",r["cli_example"],"```"]
    md += ["", "**Adjacent candidates:** "+", ".join(map(code,r["see_also"]))+".",""]
    if r["module"] in example_links:
        md += ["**Runnable optional fixtures:** "+", ".join("[%s](../examples/%s)"%(x,x) for x in example_links[r["module"]]),""]
    (card_dir/(r["module"]+".md")).write_text("#"+ "\n".join(md[before:])[2:]+"\n")
md+=["## Separate optional CPU3D perspective engine","",data["optional_external_renderer"]["capabilities"],data["optional_external_renderer"]["boundaries"],"Examples: "+data["optional_external_renderer"]["examples"],"See `references/camera-and-environment.md` and `references/virtual-film-set.md`.","", "## Development / regression inventory","", "Smoke scripts (not general authoring instructions):",*["- "+code(p) for p in data["smoke_tests"]],"","Backend sources (not separate user tools):",*["- "+code(p) for p in data["cpp_backend_sources"]]]
(ROOT/"TOOL_CARDS.md").write_text("\n".join(md)+"\n")
header="""# CPU3D v2.11 — Tool Atlas

**Discover capabilities, not categories.** The atlas is a compact map to the existing workshop. It does not add runtime code, a server, a mandatory pipeline, a replacement player/renderer or a new construction method. Read the stable SKILL.md for the actual task and applicable required checks. Use the atlas when the next problem is unclear; skip it when you already know what to do. For simple tasks with an obvious existing skill route, do not reread equivalent guides and cards just to use the atlas. The artist/AI is free to combine tools in ways not listed.

## Working with the atlas

1. Identify what needs to change or be understood (shape, fit, relationship, movement, view, appearance, or cost). The object type is secondary.
2. Find a capability below, choose the cheapest adequate candidate, then open only that tool's card. Read the applicable required guidance and targeted source/guide sections for argument details rather than loading every adjacent card or full source file. Candidates are alternatives and possible combinations, not a checklist.
3. Keep local geometry, named anchors, placement, visual evidence, surface/material and motion policy separate when useful. Model first; film second.
4. Execute and look at actual exported geometry or footage. Verify attachment, clearance and meaning with relevant views. A number alone is not visual quality.
5. Repair locally; don't use texture to hide bad geometry, rebuild the whole world for one change or create a new tool merely because a listed example looks unfamiliar. Preserve the best prior output and disclose unresolved flaws. Follow skill's scoped repair policy.

Open only the linked individual cards needed for the next operation. Each includes source paths, selected exact signatures, outputs, evidence/limits and creative transfer examples. The [card index](cards/INDEX.md) lists all modules. [Optional runnable examples](examples/README.md) cover a few less obvious interfaces. The complete [tool cards](TOOL_CARDS.md) and [JSON index](tool_atlas.json) are archival/programmatic alternatives; do not load them by default. Source paths in cards are relative to the installed skill root. No runtime registration.

## Find an operation
| I need to… | Existing candidates (select, combine, or skip) | How to choose |
|---|---|---|
"""
rows=["| "+t+" | "+", ".join(f"[`{m}`](cards/{m}.md)" for m in c.split())+" | "+d+" |" for t,c,d in routes]
tail="""

## Select the layer

- **Construction:** four established methods only: parts-first, cross-section lofts, FastCut and local SDF. Prefer explicit cheap geometry where adequate. A useful ring profile may transfer directly to a bounded SDF stock. Hard-surface and character helpers orchestrate those operations rather than supplanting them.
- **Relationship:** a named graph is useful for visual questions, repeated components, local repair and anchor coincidence. A geometry-content key is different from pose. A parent's rotation might be inherited, solved independently around a pivot, or left fixed; translation alone cannot describe a strapped bag. Audit checks declared anchors, not whether the declarations are physically correct: independently verify the actual mating geometry and pivot against its counterpart. Exact anchors do not prove surface contact, balance or collision clearance.
- **Motion:** a geometric route is not a performance. Use finite contact schedules, small local IK and regional recordings/phase primitives, with stillness in unused regions. Preserve original player and procedural fallback. Reuse a local solve only if all relevant stateless inputs match; do not share independent actor state. A support/grip ownership switch must agree at its boundary.
- **View:** a camera is an observer, not merely an orbit. Choose the question and appropriate view (neutral silhouette, side, reverse, under, between, inside, macro, or cinematic). Check camera free space, not just target visibility. Cameras can follow a named rigid frame; transform position, target and up. Preserve complete geometry unless intentional cutaway; visual masks must not erase world interactions.
- **Render:** original vertex-sampled preview for geometry; per-pixel for embedded markings, approximate transparency (Look) for clear parts; perspective fast Preview for blocking, full StaticView for lit shots when optional engine available. Static geometry/light can reuse preparation for different cameras. Renderer choices affect appearance and CPU; never treat different-quality output as pixel-equivalent speedup.

## Boundaries worth remembering
- Use author Z-up/-Y forward and glTF Y-up/+Z forward consciously; convert once. Named O/F/U frames are proper rotations, not reflections. Ordinary transforms work for simple parts.
- If an operation requires an optional engine, GEOS, VTK, etc., check availability (`portable.py`) and choose documented fallback. Do not pretend a substitute image was rendered by missing tools.
- Reused static GLB geometry/accessors do not automatically imply memory/runtime savings; shared exporter is deliberately untextured static geometry, not arbitrary PBR, UV or animation. Use `parts` or `textured` exports when those features matter.
- Preserve source attribution for motion libraries and exact license boundaries. Preserve editable names, original source, known constraints and inspectable outputs.
- Use applicable photo-match and reference workflow; distinguish generated inspiration from independent measured ground truth.
- Never impose every suggested camera, module or benchmark on every task. User intent and visual evidence choose.

## Evidence behind the recommendations (not universal performance claims)
| Workshop | Specific observation | Lesson |
|---|---|---|
| Geometry | Explicit FastCut plate retained its holes and used far fewer triangles than fine sampled SDF; oblique camera revealed recessed pocket | Choose by geometry, not subject or tool count |
| Fitting | Including protruding boss prevented sampled cover penetrations; braid looked woven but strands overlapped | Include complete carrier; looks and measurements both matter |
| Movement | Height-band map let small cart pass under beam while tall cart detoured; identical local arm pose reused across moving frames | Model constraints once in appropriate local space; keep state distinct |
| Cameras | Under-roof shot revealed previously hidden vendor; putting camera inside table failed until moved; matched seven static shots reused geometry/shadow preparation | Camera clearance and actual visibility; no need to remove solid geometry |
| Appearance | Vertex preview hid label on 12-triangle box; per-pixel viewer showed it | Pick renderer before changing the geometry |
| Spatial inspection | Actual workshop: 5/5 adaptive vs 4/5 sparse injected faults; 85.5% less query CPU than dense, excluding field construction | Refine locally; defer costly dynamic fields; inspect unresolved results |
| Lantern tram | 548 named pieces / 217 templates; shared GLB 60.1% smaller with exactly equal expanded geometry; crate rigid, lamp pendulum, camera carried with cabin | Separate shape, relation and rotation policy; adapt methods creatively |

These are workshop evidence, not proof that all models or all CPUs behave the same. See archived workshop notes for conditions. The Atlas remains optional documentation with examples and a maintenance validator; v2.11 adds only the separate optional spatial inspection helper. No new mandatory runtime stage.
"""
(ROOT/"TOOL_ATLAS.md").write_text(header+"\n".join(rows)+tail)
(card_dir/"INDEX.md").write_text("# CPU3D individual tool cards\n\nRead only what the task requires. The atlas is optional, and the stable skill is authoritative.\n\n"+"\n".join(f"- [{m}]({m}.md) — {r['operation']}" for m,r in cards.items())+"\n")
snapshot={p:hashlib.sha256((SK/p).read_bytes()).hexdigest() for p in sorted({r[k] for r in cards.values() for k in ("source","guide")}|set(data["smoke_tests"])|set(data["cpp_backend_sources"]))}
(ROOT/"source_snapshot.json").write_text(json.dumps(snapshot,indent=2)+"\n")
print(f"Verified {len(cards)} modules / {sum(len(r['entrypoints']) for r in cards.values())} selected source entrypoints / {len(routes)} routes / {len(data['smoke_tests'])} smoke scripts / {len(data['cpp_backend_sources'])} C++ source files.")
