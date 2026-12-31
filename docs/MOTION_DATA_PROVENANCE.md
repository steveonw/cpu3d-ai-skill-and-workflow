# Motion data provenance and attribution

Established December 31, 2026, before the HOLD motion-data experiments. This policy records intended sources and credit; the existing v2.3 release was authored procedurally, not derived from HOLD, and no HOLD or CMU motion files are bundled by this documentation-only commit.

## Primary motion source: HOLD

CPU3D's upcoming motion-capture research will use the **Humanoid Omniskill Loco-manipulation Dataset (HOLD)**, collected by **RAI Institute and Boston Dynamics**; the recorded human performer is Jonathan Foster.

- Dataset and upstream citation: [RAI Institute and Boston Dynamics, HOLD (2026)](https://github.com/rai-opensource/hold).
- License: [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/); [upstream license](https://github.com/rai-opensource/hold/blob/main/LICENSE).
- Motion-data files and their derivatives retain applicable third-party licensing and credit, separately from CPU3D's own code. No endorsement by the source institutions is implied.
- When an experiment actually uses HOLD data, record the upstream repository revision, exact clip path, original author/source, license link, and modifications (e.g. coordinate conversion, retargeting, trimming, interpolation or compression) alongside the results. Carry attribution and modification notices with any distributed clips/derived data and credited outputs as appropriate. Do not claim a clip was used before verifying it.
- Prefer a small, optional, source-linked catalog and CPU-only converters over bundling the entire dataset. No mandatory new runtime or large download.

Suggested credit for outputs that actually use HOLD:

> Motion data: RAI Institute and Boston Dynamics, Humanoid Omniskill Loco-manipulation Dataset (HOLD), 2026 (https://github.com/rai-opensource/hold), licensed CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Adapted for CPU3D; see the accompanying clip provenance for changes.

## Supplementary reference: CMU

Carnegie Mellon University Graphics Lab Motion Capture Database (https://mocap.cs.cmu.edu/), created with support from NSF EIA-0196217. The project's published terms permit commercial use but forbid direct resale of motion data, even in converted form. For this project, use CMU as an observation/research reference only: study movement quality and independently author procedural improvements, do not retain, bundle, distribute or build a reusable CMU clip library. The earlier review inspected two public BVH file headers/metadata; no CMU motion files were saved in the project. Credit the source in relevant research notes. Do not treat mirror labels as overriding CMU's own terms.

## First acquisition

Seven original full-scale HOLD BVH files were acquired for local research and checked against upstream SHA-256 and byte counts; 47.3 MB in total. The [selection and provenance records](../research/hold_mocap/README.md) identify their exact source paths and revision. Sampled poses were inspected via forward kinematics. No raw motion files were put in the repository, and no production motion was changed. The CMU supplementary comparison inspected four files in memory; no CMU motion data was retained.

## Research and release boundary

Motion templates, retargeting and compact representations are experiments, not production features. Keep them isolated until visually reviewed, benchmarked against the existing CPU3D tools under matched conditions, and approved by the project director. Preserve v2.3 B-default / C-selective acting, physical contacts, geometry, and existing rendering methods. This note changes documentation only.
