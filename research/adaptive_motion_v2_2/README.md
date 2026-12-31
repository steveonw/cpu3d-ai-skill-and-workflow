# Adaptive motion v2.2 evidence

Approved December 31, 2026. This is the actual parameterized three-layout mannequin research fixture, not a second renderer or general animation engine. The production implementation is in scripts/stable/motion_adaptive.py and the usage guide is references/adaptive-motion.md. The older byte-key cache in adaptive_motion_candidate/adaptive_motion.py is retained **as experimental evidence**, not the stable helper. The production repeat imports the stable tuple cache and checked route helper instead.

From repository root, set `CPU3D_SKILL="$PWD"` and `PYTHONDONTWRITEBYTECODE=1`. Run from this research directory. Python, NumPy, SciPy, Pillow and existing CPU3D native raster required, FFmpeg for movie. Eight CPU workers used in measured experiments; optional taskset on Linux for eight available CPUs. The runtime recreates temporary output directories; copy to a fresh scratch directory for runs if you want the recorded JSON unchanged.

```sh
export CPU3D_SKILL="$PWD"
export PYTHONDONTWRITEBYTECODE=1
cd research/adaptive_motion_v2_2
python release_v2_2/integration_check.py
cd adaptive_motion_candidate
python test_cache.py
python experiment.py qc open left_detour staggered blocked far_mug
python experiment.py bench open left_detour staggered
python experiment.py render staggered
python paired_raster.py
```

The results.json records the original experiments, integration-results.json records the production replay and paired timing. All three routes and the mesh/RGB equality checks repeated, the blocked route and far mug rejected. Normal use does not require these fixture scripts. For numerical scope and limits see [release notes](../../docs/CPU3D_HYBRID_V2_2.md). Authored chair docking and exit, no balance solver or general behavior planner. Existing procedural rig is a test mannequin, not a production anatomical likeness. Data includes no user private references or chat file IDs.
