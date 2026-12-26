# CPU3D AI Skill & Workflow

**CPU3D Hybrid v1.3 — stable artistic production (2026-12-25)**

A human-directed, AI-assisted workflow for creating real, editable 3D models and scenes from prompts or visual references. Geometry construction and the standard preview renderer run on an ordinary CPU; no specialized neural 3D generator or 3D-model training is required. An AI assistant interprets references and authors geometry using the supplied utilities. Image generation, if used, is a separate service and is not claimed to be CPU-only.

**Start here:** [SKILL.md](SKILL.md) · [Workflow](WORKFLOW.md) · [Construction methods](references/four-method-construction.md) · [Local multi-view refinement](references/local-multi-view.md) · [Camera inspection](references/camera-and-environment.md) · [UV and material finishing](references/uv-material-finishing.md) · [v1.3 handoff and Nora evidence](docs/CPU3D_HYBRID_V1_3.md) · [Fen experiment](docs/FEN_LOCAL_MULTI_VIEW_EXPERIMENT.md)

## What's new in v1.3

The four existing construction methods remain unchanged:

| Method | Best use |
|---|---|
| Parts | Named assemblies, hardware, props and individual components |
| Cross-section lofts | Continuous organic forms, swept limbs and tapered hulls |
| FastCut | Planar profiles, holes, recesses and repeated relief details |
| Local SDF carving | Difficult genuinely three-dimensional forms and recesses |

The new behavior is **locked master references, adaptive construction-pose references, parts-first local sculpting, UV/material finishing, and actual camera inspection**. Build primary parts first; obtain enough local master-derived views for ambiguous shapes, including neutral spread-finger palm/back/side hand images and hair-back face profiles and both 45° views. Fit or pose the locally sculpted geometry, then finish surface color and fine detail with UV or procedural materials. UV is a fifth production capability, not a fifth geometry engine. Inspect the actual export from matched angles and in clay when needed; make one bounded repair and preserve the last valid model. The stable parts exporter and original Studio CPU preview remain unchanged; fine texture judgment can use a separately labeled compatible per-pixel UV renderer.

## Give this repository to an AI

Ask an AI assistant with a Python environment and file access to read [SKILL.md](SKILL.md) first and follow the linked references as needed. Supply at least one relevant reference image, or permit the assistant to generate/acquire one. Have it author and run the construction scripts, export a GLB and inspect the actual preview. The repository itself is not a one-click text-to-3D service.

Clone the repository or use GitHub's **Code → Download ZIP** option. The root is the complete portable CPU3D skill (named `cpu3d-prompt-to-model-lab` in its frontmatter); keep its scripts, references and metadata together. To install it in a compatible skill host, use that host's skill-import procedure and retain the skill name. For another AI, the README and SKILL.md give a clear starting point.

```sh
git clone https://github.com/steveonw/cpu3d-ai-skill-and-workflow.git
cd cpu3d-ai-skill-and-workflow
python -m pip install -r requirements.txt
# Only if using local SDF carving or the complete four-method smoke:
python -m pip install vtk
# Check the basic construction, local carve, actual export and preview:
python scripts/stable/smoke.py --out /tmp/cpu3d-basic-smoke
# Full four-method smoke (requires VTK and system GEOS >= 3.10):
python scripts/stable/smoke_four_methods.py --out /tmp/cpu3d-four-method-smoke
# Preview an actual model:
python scripts/stable/preview.py model.glb --out preview --frames 72
```

Use Python 3.10+, a C++17 compiler (`c++`), NumPy, SciPy and Pillow; FFmpeg is needed for MP4. The complete smoke also needs VTK; layered FastCut needs the system GEOS C library (Linux shared library `libgeos_c.so.1`, GEOS 3.10+ with constrained Delaunay triangulation). Use parts/local SDF if layered FastCut is unsuitable. The utilities have been exercised in a Linux environment; native prerequisites vary by host. The original raster is a deterministic static triangle preview, not full PBR/path tracing. The separate CPU3D Python engine is optional for free-camera inspection; see the [camera guide](references/camera-and-environment.md).

## Layout

- `SKILL.md`, `references/`, `agents/`, `assets/`: the portable skill and its guidance.
- `scripts/stable/`: unchanged parts, loft, FastCut, SDF, raster, preview and optional inspection utilities.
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

The skill identifies when to use each method, how to work from references, and how to check and repair a visual model. It does not certify real-world dimensions, rigging, watertightness, printability or measured reconstruction. See [history and credits](references/history.md) for the project story. Created and directed by steveonw with ChatGPT and independent AI reviewers including Claude; credit to alparn for the original JavaScript CPU3D engine. See [LICENSE](LICENSE) and [upstream notice](LICENSE-cpu3d).
