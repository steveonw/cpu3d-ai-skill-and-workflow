# Unified modeling planning layer (v2.8)

The visual storyboard and construction graph are **one living model plan**, not two tools or a new geometry engine. Scale its detail to the job: a mug may need only a few notes and named parts; complex characters, clothing, machinery and buildings benefit from a full plan. No compulsory format or separate gate.

## Plan, construct, inspect, repair

1. Lock and inspect the master before constructing. Record design, views, assumptions, markings, scale, important silhouettes, local reference needs and their reasons. Identify consequential questions: what does the back of the garment do, where is the wrist cuff seated, what fits the skirt over the wheel? Request only useful master-derived views. Record resolved questions, accepted observations, conflicts and inferred detail. Start rough primary masses; preserve required object-photo checks separately.
2. In the same plan, map named editable components, choice of existing constructor, neutral geometry, placement frames/anchors, actual fit and clearance relationships, references, and intended inspection views. Distinguish intrinsic shape/material from placement. For direction-sensitive pieces retain O/F/U and proper handed frames; model in Z-up, -Y forward, +X subject left; export once. Use shared profiles rather than separate guesses for fitted counterparts.
3. Build actual geometry with the existing four methods. For each material/geometry recipe declare **all** inputs including baked appearance, local anchors if used by the constructor, resolution, source identity, and any other dependencies. If a parent changes only placement, reapply its rigid transform to unchanged local geometry. Preserve valid parts and their names.
4. Inspect actual exports: matched front/rear/profile/oblique and difficult close-ups, neutral shading when useful. For obstructed anatomy, use a diagnostic-only isolated/hide view and recheck the assembled model. Check both real fit and anchor coincidence. Repair geometry first. Update the plan's resolved question, affected component or missing relationship itself as well as the recipe. One or two focused repairs, then stop.
5. For uncertain geometry dependencies use the conservative whole-component edge or rebuild; never use a guessed region to skip needed work. Verify edited output against a full build for new fit contracts; test an unrelated edit (preserve) AND a relevant fit edit (regenerate). Cache only when useful; a direct small model script is fine.

## Optional helper: construction_plan.py

Run python scripts/stable/smoke_construction_plan.py.

Use ConstructionPlan(records, storyboard=metadata, recipe_revision="my-recipe-v1"). Record local origin or parent attachment and **authored world rotation** (not parent-relative rotation). For moving rigs use the existing motion system; this is static placement, not an articulated/closed-loop solver.

Each record:
- id, kind (chosen constructor), parameters (finite JSON-like intrinsic input values), rotation (proper 3×3 matrix), anchors (named local vectors); root origin (world vector).
- Optional parent, parent_anchor, own_anchor, relationship for coincident placement. The shape DAG is separate: build_dependencies lists actual upstream local-geometry dependencies (not every placement edge).
- A root shape provider may publish interfaces by name: version, known_inputs, and exact value containing the analytical profile/region/contact parameters its dependent actually consumes. The consumer explicitly opts in via dependency_scopes={provider_id: interface_name} on an existing shape edge. known_inputs lists every provider parameter classified for this port (including intentionally irrelevant inputs); derive value from those inputs, include anything affecting fit. Do not substitute approximate boxes, coordinate rounding, or hashes of arbitrary mesh patches for an actual construction interface.
- Ordinary edges depend on the complete effective geometry key; explicit scopes narrow only that edge. Unknown provider inputs, missing/invalid ports or upstream shape dependencies on a scoped provider fall back to the complete provider key. This first implementation supports root shape publishers; keep nested/complex fits whole-dependent. Fallback recomputes the consumer; it does not invent a missing fitting recipe.
- Preserve separate plan snapshots; do not mutate records or keys after creating a plan/signature. Set a new recipe revision when implementation, external geometry/material inputs or schema changes; invalidate existing application caches and finalized buffers when necessary. Include placement-dependent effects in intrinsic inputs or do not reuse local geometry. Keep cache scoped to this model/recipe, not unrelated objects or independent states.

Example (illustrative dimensions):
```python
from construction_plan import ConstructionPlan
from motion_adaptive import ComponentCache

I = [[1,0,0],[0,1,0],[0,0,1]]
records = [
    dict(id="forearm", kind="loft",
         parameters={"elbow_radius":.04, "wrist_roll":.3},
         rotation=I, origin=[0,0,0],
         anchors={"elbow":[0,0,0]},
         interfaces={"elbow_fit": {
            "version":"1", "known_inputs":["elbow_radius","wrist_roll"],
            "value":{"radius":.04}}}),
    dict(id="cuff", kind="lathe", parameters={"clearance":.006},
         rotation=I, anchors={"seat":[0,0,0]},
         parent="forearm", parent_anchor="elbow", own_anchor="seat",
         build_dependencies=["forearm"], dependency_scopes={"forearm":"elbow_fit"})
]
plan = ConstructionPlan(records, {"master":"master.png",
    "questions":[{"part":"cuff","question":"How does the cuff seat?",
                  "decision":"Follow proximal forearm profile"}]},
    recipe_revision="garment-v1")
frames = plan.solve()
keys = plan.signatures()             # "whole" for conservative comparison
cache = ComponentCache()
# In build loop: cache.evaluate(part_id, keys.key(part_id), local_constructor, counts).
# The cuff constructor reads plan.by_id["forearm"]["interfaces"]["elbow_fit"]["value"].
# Apply frames to local geometry, export with parts/textured, inspect actual export.
audit = plan.audit(frames)            # coincidence only, not mesh contact
sidecar = plan.sidecar(frames)        # JSON-ready storyboard AND named components
# new_plan.changes(plan) -> regenerate, repose (includes regen), preserve, removed, scope_events
```

changes() compares exact keys and exact authored placements, so unchanged finalized buffers can be retained if every relevant input is represented. It does not generate meshes, diagnose defects, or automatically discover causal edges. Shape order and parent placement order are validated separately. Read smoke_construction_plan.py for executable construction/cache/export parity; use existing ComponentCache rather than a new cache. The helper's default scoped mode uses complete effective keys on ordinary edges; narrowing requires explicit opt-in. No overhead when omitted.

## What the experiments established

The desk lamp showed named attachment repair and placement-only edits; ordinary selective cache control was comparably fast. A clothed mechanic used a locked front master and targeted side/rear/head/pouch sheet: the storyboard identified missing information, graph retained relationships, and two focused repairs improved the result. Regional fit signatures eliminated redundant vest/pocket/cuff rebuilds: 18→8 of 43 modules, 855→315 ms median build + GLB export, 63.2% less CPU vs whole graph. A stylized tank combined several edits: 29→8 of 30 modules, 602→156 ms, 74.0% less. All matched full builds exactly. Eight workers, paired timings; not AI authoring time, rendering, or a universal speed guarantee. Small wrist-only edit slightly slower overall; widening a track rebuilt the same four necessary components. Sleeve/cuff positive-control inspection caught a missing fit edge despite passing anchor/radial checks. Keep visual inspection and fallback; authored fit values are not a universal collision/garment solver.


## Optional immutable mesh reuse (v2.8)

Use this only when repeated geometry or selective repairs warrant it. The existing graph is unchanged. A recipe revision plus exact intrinsic parameters/declared fit dependencies determines a local mesh key, not the asset name or scene location. Reuse the same authored recipe and module-role IDs across separately scoped model plans; ordinary dependency keys still include provider IDs. Do not canonicalize unrelated dependencies or share unknown inputs. A different local shape or baked appearance needs a different key; independent placement, positive scale and uniform material color do not. Keep the bank bounded to the current project; clear it on recipe/code/source changes, and prune removed named placed instances.

```python
from construction_reuse import Mesh, ReuseBank, Instance, export_shared
bank = ReuseBank()
sig, frames = plan.signatures(), plan.solve()
instances = []
for name in plan.shape_order:
    # constructor returns the existing parts.add local buffers (P,F,N,C)
    # or omit C for independent uniform material color.
    def build(name=name):
        P,F,N,C = construct_local_mesh(plan, name)
        return Mesh(P,F,N,C)
    instances.append(bank.instance(plan, name, build,
        signatures=sig, frames=frames))
# If exported with the existing parts.py, bake per independent model namespace:
for instance in instances:
    P,F,N,C = bank.bake("model-A", instance)
    # append validated finalized arrays to named parts groups, then parts.export
# Or, for ordinary static untextured RGB geometry:
export_shared("asset.glb", instances)
```

Mesh stores author-space positions, face indices, unit normals and optional baked 0..255 sRGB per vertex; buffers are immutable and locally owned. Instance takes a named mesh, proper world rotation, translation, strictly positive scale and optional uniform sRGB color (white if baked RGB present). Both geometry and placement are independently editable via new records; do not mutate cached data. Build signatures and frames from the same plan snapshot. Fit-aware scaling must be expressed in the plan/recipe; external presentation scale is safe only when it does not change required fits. For repeated same-role assemblies, give scene instances distinct fully qualified names when combining plans. Use explicit independent namespaces for bank.bake. No arbitrary nested assembly compiler, persistent asset database, UV/textures, skinning, animations, transparency, arbitrary PBR or renderer-level instancing is added. Export shares ordinary mesh/accessor data, not render work; unchanged CPU renderer expands it. Use the established parts/textured export if the compact exporter is unsuitable. Compare with a full rebuild and inspect actual fit; exact output alone does not prove physical contact. Test with smoke_construction_reuse.py.
