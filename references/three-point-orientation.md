# Three-point orientation (v1.4)

A low-cost rigid placement aid, not an additional geometry method. A pivot and one axis leave roll undetermined. Three non-collinear corresponding points establish a right-handed frame. Set a shared root and local frames for ambiguous or independently posed modules before constructing them, particularly hands, face, feet, straps, accessories and moving rigid assemblies. Ordinary known transforms remain sufficient for simple objects.

## Record and use a frame

- O: origin (e.g. wrist, hinge, neck attachment).
- F: a second point in the intended forward direction (e.g. palm normal, nose direction).
- U: a third point in an independent up direction (e.g. fingers toward their tips).
- Points all use the same coordinate space and units. A local glTF convention has +Z front and +Y up; the side axis is up cross front = +X, which is the subject's **own left** (on the right of a front view). Authoring convention for parts.py is Z-up and -Y forward; conversion is (x,y,z) -> (x,z,-y), once. Never assume that an arbitrary imported asset uses the same front.
- Preserve O, F, U with their semantic labels and corresponding target points. Form F-O; remove its projection from U-O and normalize the two axes. Reject coincident or nearly collinear anchors. Derive the side axis via cross product, not component swapping or reflection. Choose wide, observable separation when estimating anchors; short spans are sensitive to noise. Do not require anchors on the visible skin.
- Build, sculpt and texture the module in neutral local pose using compatible reference views. Map source frame into target frame with a rigid rotation R and translation t; apply to positions, rotate normals, preserve vertices' UVs and material assignments. A glTF node transform can preserve local geometry. Do not apply a transform to both vertices and nodes. Metadata in node extras or a companion JSON must label units, space, placement and coordinate convention. Visible O/F/U arrows/dots belong only in a separate diagnostic copy, not the clean/print export.

Example (Python with scripts/stable on sys.path):
```python
import orientation as ori
source = ori.frame([0,0,0], [0,0,1], [0,1,0], span=0.12)
target = ori.frame([.3,1.1,.04], [1,0,0], [0,1,0], span=0.12)
R, t = ori.rigid_transform(source, target)
# Option A: keep local vertices/UVs; assign result to the node.
node.update(ori.node_transform(R,t))
node.setdefault("extras", {})["cpu3d_orientation"] = ori.metadata(source, "gltf_local", "m")
# Option B: bake orientation with ori.transform_points(vertices,R,t)
# and rotate normals; never also assign the same node transform.
```

Store target anchors in world or parent space with explicit labeling if needed. When comparing parented modules, compose parent and node transforms to get world orientation. Camera angles should follow the resulting local front/up axes; choose near, opposite-profile, +45 and -45 views as appropriate. Inspect the actual export, and use an isolated diagnostic copy only when the assembled pose occludes the feature. Do not mistake an isolated view for correct attachment.

## Evidence and limitations

Iona controlled fit experiment (100 trials x 8 modules): triad, three mesh landmarks and full-mesh registration each recovered 800/800 supplied rigid perturbations, threshold 0.1 degree and 0.1 mm. Median eight-module fit 0.497, 0.569, 3.888 ms respectively; 7.82x faster than full mesh, 12.6% shorter than sparse landmarks for this run. One-axis-only diagnostic 0/800 because twist was unknowable; not a comparison with the existing full-transform workflow. Ordinary full pose and triad rendered identically. Under synthetic independent 0.5 mm point noise, triad median 1.012 degrees, p95 1.879 degrees; longer mesh landmarks median 0.364 degrees, p95 1.043 degrees. No measured end-to-end speed/likeness improvement from orientation alone. Not automatic registration, deformable recovery, rigging, or metric reconstruction. Use matching rigid frames; anchors do not compensate for incorrect geometry or inconsistent references.
