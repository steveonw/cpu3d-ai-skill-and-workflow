# CPU3D Hybrid v2.9 — optional Tool Atlas
January 2, 2027. Approved by the project director after workshop exploration,
independent review, an initial A/B trial, documentation repairs and a harder
A/B retest. This is a documentation release, not a new modeling engine.

## What is locked
- [Tool Atlas](../references/tool-atlas/TOOL_ATLAS.md): capability-first discovery,
  26 routes, 43 existing implementation modules and 188 selected
  source-verified API signatures. Open only useful individual cards.
- Practical inputs, outputs, limitations, fallback options, coordinate
  conventions and creative transfers; four optional executable technical examples.
- A lightweight source/guide/inventory/signature drift check and reproducible
  maintenance generator. Run the check at release time, not at modeling time.
- A gentle reminder in SKILL.md: peek in the toolbox if unsure or about
  to invent a helper; skip it if the route is already clear.
- Preserve the four constructors, v2.7 planning, v2.8 exact graph reuse,
  original CPU renderer, player, motion data and all prior checks. No runtime
  registration, server, new dependencies, mandated workflow, or full-card
  context load. Unconventional combinations remain encouraged.

## Evidence and limits
Fresh same-model agents received matching instructions and a matching master
for each pair; one had the normal skill and one the atlas. First a timer, then
a more difficult desk fan with open guard, blade clearance, angled head,
label and actual multi-view inspection. The second trial used the corrected Atlas.

| Measure | Existing skill | Atlas |
|---|---:|---:|
| Timer agent elapsed | 110 s | 131 s |
| Timer repair rounds | 1 | 1 |
| Fan agent elapsed | 216 s | 205 s |
| Fan repair rounds | 2 | 2 |
| Fan named nodes | 67 | 54 |
| Fan triangles | 40,704 | 52,164 |
| Fan blade-to-front-guard gap | 8.99 mm | 14.46 mm |
| Fan radial blade/guard gap | 5.00 mm | 8.80 mm |

Both conditions produced usable models, and the fan exports had no invalid
indices, zero-area triangles or loose-part advisory failures; the baseline
fan's blade and rear silhouette were slightly closer to the master. Actual
matched camera rendering was visually inspected. The Atlas helped the agents
discover existing APIs and the rounded-shell example. Timing includes agent
reasoning, tooling and reporting; one trial per condition, different output
geometry, no reliable token counter. The results do not establish a universal
quality, elapsed-time or CPU advantage. Do not count a documentation change
as runtime optimization. Static clearance checks do not certify rotor safety.
The Atlas is useful even if the agent already knows the right tool.

After the first trial, corrected practical notes for FastCut nested layers,
frames, chamfer vs smooth fillet, export preview names and shared meshes.
The maintenance check detects stale source/signatures; the four optional
fixtures run against the unchanged stable APIs. See [maintenance](../references/tool-atlas/MAINTENANCE.md).

## Next, separately
Graph lock and toolbox lock are complete. Explore a bounded asset shelf for
common reusable parts/objects only as an isolated new experiment. A possible
future documentation example is named local-frame clearance or curved blades;
do not add another constructor or turn this into a mandatory recipe.
Keep asset library expansion, runtime instancing, nested assembly compilation,
and other research shelved absent a concrete production need. The separate
text-to-3d research repository remains read-only.
