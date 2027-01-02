# Atlas maintenance — release-time check
The atlas is optional documentation, not a runtime dependency. Before every
release, from the skill root:
```sh
python references/tool-atlas/verify_atlas.py --skill .
```
The validator checks module, smoke and backend inventories, selected AST
signatures, source and guide SHA-256 hashes, card presence, routes and example
syntax. It exits nonzero on drift, never edits the skill and does not certify
visual quality or semantic correctness. A disposable changed FastCut.circle
default previously triggered source and signature failures.

On drift, review the actual changed APIs, guides and limitations; update the
generator as appropriate. The canonical GitHub repository preserves the
generator and its seed catalog in `maintenance/tool-atlas/`. From its root,
generate into a fresh directory for review:
```sh
CPU3D_SKILL="$PWD" CPU3D_ATLAS_OUT=/tmp/cpu3d-atlas-review python maintenance/tool-atlas/build_atlas.py
```
Compare generated documentation and hashes before deliberately replacing them.
Keep the examples, validator and this maintenance guide. Run the four
fixtures and relevant existing smoke checks against changed code. Never
silently refresh hashes. The release-time check is mandatory for maintainers,
not for AI modeling tasks.
