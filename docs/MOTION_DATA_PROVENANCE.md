# Motion data provenance and attribution

**v2.5 production update (2026-12-31).** The director approved the curated optional library after isolated tests and integrated films. See [exact shipped inventory, credit and modification records](../assets/motion/MOTION_SOURCES.md), [selection](../assets/motion/selection.json) and [release scope](CPU3D_HYBRID_V2_5.md). The release uses selected HOLD (CC BY 4.0) and ACCAD Open Motion Project (CC BY 3.0) regional cuts and derived feature fits; original twelve HOLD bytes retained. Historical experiment manifests include excluded cuts, not a second approved inventory. CMU remains observation only. No raw BVH. The initial intake policy below is preserved as historical context.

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

## Second approved source: ACCAD Open Motion Project

Added December 31, 2026, for the experimental 30-move pilot. Ohio State University's Advanced Computing Center for the Arts and Design (ACCAD) publishes its Open Motion Project under [CC BY 3.0 Unported](https://creativecommons.org/licenses/by/3.0/). See the [official dataset and license page](https://accad.osu.edu/research/motion-lab/mocap-system-and-data).

- Credit: Open Motion Project by ACCAD/The Ohio State University.
- `Female1_bvh.zip`: 81 BVH entries; received for local research, with 16 movement types proposed for extraction. The received archive is 5,171,377 bytes; SHA-256 `84543297a24fe9900449675837b5b7758c5208d0f56b699d10a3eb362a46530a` (local archive identity, not a verified upstream checksum).
- `Male2_bvh.zip`: two proposed movement types (bow and cheer); acquisition and clip inspection pending. Do not claim these recipes have been created or used yet.
- Expected adaptations: selected time windows, skeleton mapping, coordinate/unit conversion, body-relative normalization, contact metadata, compression and retargeting. Record actual changes and exact clip ranges in the per-recipe manifest.
- The pilot currently has 12 HOLD-derived recipes; the 18 ACCAD additions are proposed, not integrated. Keep the existing scene-led V2 player and original research boundary. No raw or derived motion data is included in this documentation update.

Suggested credit for outputs that actually use ACCAD:

> Motion data: Open Motion Project by ACCAD/The Ohio State University (https://accad.osu.edu/research/motion-lab/mocap-system-and-data), CC BY 3.0 (https://creativecommons.org/licenses/by/3.0/). Adapted for CPU3D; see accompanying clip provenance for changes.

Keep source credits separate, and carry a `MOTION_SOURCES.md` register alongside the compact recipe library and any future distributed library. Record each new source before import; maintain per-recipe dataset, creator/performer where known, source URL, license link, revision or archive hash, exact file and time interval, and actual modifications. CMU remains observation-only.

## Supplementary reference: CMU

Carnegie Mellon University Graphics Lab Motion Capture Database (https://mocap.cs.cmu.edu/), created with support from NSF EIA-0196217. The project's published terms permit commercial use but forbid direct resale of motion data, even in converted form. For this project, use CMU as an observation/research reference only: study movement quality and independently author procedural improvements, do not retain, bundle, distribute or build a reusable CMU clip library. The earlier review inspected two public BVH file headers/metadata; no CMU motion files were saved in the project. Credit the source in relevant research notes. Do not treat mirror labels as overriding CMU's own terms.

## First acquisition

Seven original full-scale HOLD BVH files were acquired for local research and checked against upstream SHA-256 and byte counts; 47.3 MB in total. The [selection and provenance records](../research/hold_mocap/README.md) identify their exact source paths and revision. Sampled poses were inspected via forward kinematics. No raw motion files were put in the repository, and no production motion was changed. The CMU supplementary comparison inspected four files in memory; no CMU motion data was retained.

## Research and release boundary

Motion templates, retargeting and compact representations are experiments, not production features. Keep them isolated until visually reviewed, benchmarked against the existing CPU3D tools under matched conditions, and approved by the project director. Preserve v2.3 B-default / C-selective acting, physical contacts, geometry, and existing rendering methods. This note changes documentation only.
