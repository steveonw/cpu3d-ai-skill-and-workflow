# Character route — retained v1.8 production patterns

Use after the shared skill plan, for human/anthropomorphic characters or relevant face/hand/hair/garment modules. Do not require these steps for unrelated vehicles or scenery.

## Neutral construction pose

Request a **construction pose** rather than the final assembled pose when it exposes shape: hands flat, all five fingers spread and separated, palm/back/side; face neutral with hair pulled back, unobstructed front and both profiles/obliques. Build and finish the part in its neutral local frame, then rigidly transform it to the master pose and check attachments. For hands, preserve palm/front and finger/up axes independently; wrist position alone does not determine roll.

## Geometry and attachment

For detailed human/character models, use the [character anatomy and drape guide](character-anatomy-and-drape.md): preserve B-derived continuous facial planes, add only subtle compact brow/cheek relief (no attached cheek bulges); for detailed faces use the [feature-level face hybrid guide](face-hybrid.md) when useful (A: keep our sculpt, graft donor eyelids/eyes/ears and optional textured brows; B: reshape the donor mesh toward our sculpt, retain its indices and UVs). Retain the original when neither improves it. Use independently tapered Hand E digits and shaped palm with quintic root-only blending, and construct loose capes/skirts as supported open drapes over the actual body. Fit reference proportions instead of reusing one character's numeric recipe. For styled hair, use the optional [hair and braids guide](hair-and-braids.md) and scripts/stable/hair_locks.py: trace broad flowing locks over a measured volume, grow a recessed filling from lock cores and add a three-strand braid where appropriate. Simple short hair may use a cap and texture. Place trim, collars, clasps, buckles and belts from sampled finished carrier surfaces and attachment anchors; inspect contact after the carrier changes.

## Face charts, hands and final fit

For donor eyes and brows, exclude duplicate source eyes/brows from the skin chart, seat the actual geometry before mapping, and retain reference pigment on the remaining sculpt. Reuse the original skin material or feather to a compatible side/back base when coverage is missing. Read [UV and material finishing](uv-material-finishing.md). Intentional overlaps and open sheets can be suitable artistic geometry. Preserve successful face geometry; recenter/scale the local face chart and blend to surrounding skin with partial broad-shadow removal rather than resculpting a texture defect. Finish hands neutral; use O/F/U and reference-directed wrist roll to rotate the complete hand about its attachment, not a fixed angle. Inspect wrists, thumb direction and garment clearance in final pose.

Inspect actual profile, both front obliques, rear and targeted face/hands/hair/garment views; use clay for shape and matched color for chart fit. Temporarily isolate an exported module with unchanged geometry if occluded, then check contact in assembly. Preserve the original if alternate face/donor or chart does not improve the result. Follow the shared two-repair maximum.
