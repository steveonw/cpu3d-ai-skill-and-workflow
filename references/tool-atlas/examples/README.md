# Small executable API examples (optional)
Run each from any working directory with the installed skill scripts on PYTHONPATH:
```sh
PYTHONPATH="$CPU3D_SKILL/scripts/stable" python examples/flat_cut.py /tmp/cpu3d-cut
PYTHONPATH="$CPU3D_SKILL/scripts/stable" python examples/local_reuse.py /tmp/cpu3d-reuse
PYTHONPATH="$CPU3D_SKILL/scripts/stable" python examples/texture_label.py /tmp/cpu3d-label
PYTHONPATH="$CPU3D_SKILL/scripts/stable" python examples/smooth_enclosure.py /tmp/cpu3d-enclosure
```
These are isolated technical fixtures, not required construction recipes.
Use a fresh output directory. All use author metres, Z-up/front -Y; exporters convert once.
- **flat_cut.py**: XZ external polygon and through-hole; Y depth, GEOS backend.
  A hole must be inside the outer profile; through-hole cuts differ from blind pockets. An invalid polygon or missing backend is a reason to use another method. Assert closed edge incidence; not full manifold certification.
- **local_reuse.py**: named graph, exact constructor key, immutable mesh and independent placements. Do not reuse for unequal shape inputs, scoped fitting without complete dependencies, or textured/animated exports.
- **texture_label.py**: actual text on clamp UVs, direct front view of real GLB. Normal/offset matter; change preview before increasing tessellation. The vertex-sampled preview may miss the mark.

- **smooth_enclosure.py**: sampled round fillets around a rounded rectangle, using parts.lathe_rows and kit.rounded_rect. Not a single chamfer, hollow case or general Boolean. Validates bounds and nonzero triangles; inspect the actual GLB view.
