# CPU3D continuation handoff — Hybrid v2.7

## Current production direction

Model first, film second. Use the existing four geometry constructors and the stable CPU renderer and player. The newly approved modeling planning layer combines the reference storyboard, named component graph and regional fitting relationships. It is one plan, scaled to the asset's complexity, not three mandatory tools.

Read [the skill](../SKILL.md), [workflow](../WORKFLOW.md), [construction planning guide](../references/construction-planning.md) and [v2.7 release](CPU3D_HYBRID_V2_7.md). Use the prior handoff and release history in Git for earlier decisions. Preserve source credits, the approved motion library and the earlier directed studio and Virtual Film Set capabilities.

## Build and inspect

1. Lock the visual master; identify consequential uncertainty and obtain consistent additional views as needed.
2. Write down named parts, geometry methods, frames, true fit relationships and intended inspection views. Make rough masses before detail.
3. Build with the existing constructors. Use exact geometry and material inputs, separate intrinsic shape from placement, and narrow a fit dependency only when its complete inputs are understood. Otherwise use whole-component dependency.
4. Inspect actual exported geometry from multiple angles, including close-ups and neutral shading. Repair the geometry and missing plan relationships together; preserve unchanged components.
5. Test actual edits and compare with a complete rebuild. Identical output establishes parity, not physical fit. Keep simple models simple.

## Approved findings

The optional construction_plan.py helper and its smoke test are production. In matched mechanic and tank experiments regional fit dependencies reduced unnecessary regeneration while preserving exact exports. Eleven edit cases were replayed on the promoted helper; all 33 exports reproduced their original hashes. Ten selected smoke checks passed. The helper is not a new constructor, renderer, player, physical solver or automated reference-analysis system.

## Working agreement

Discuss, isolate a prototype, benchmark equivalent work (usually eight CPU workers), visually inspect, make focused repairs, decide together, and lock changes only with explicit approval. Prefer worthwhile visual improvements and inexpensive, portable techniques over unnecessary complexity. Continue actual modeling and use films to reveal production needs. Further research is parked; do not resume broad tool expansion without a concrete reason. Companion repositories point to the canonical workflow; the separate text-to-3d research repository is read-only.
