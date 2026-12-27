# Finishing: materials, rounded edges, loose parts (v1.9.4)

Three small tools. All are optional and none replaces a construction method. They need no extra software.

## Materials

Replace `parts.export(path)` with `finish.export`. Colors and shapes stay as they are.

    import finish
    finish.export('out/jeep.glb',{'Seat':'cloth','Bumper':'metal','Headlight lens':'glass'})
    finish.export('out/sign.glb',{'Post':'wood'},textured=tex)      # with a textured.Textured() object
    finish.apply('old_model.glb',{'Windshield':'glass'})            # a GLB made earlier

- Names: `paint matte metal chrome rubber wood cloth leather plastic stone glass`.
- A key is a part name, a piece of one (`'Seat'` covers `Seat left`), or a wildcard. Later lines win. A key that matches nothing is refused, with the list of parts.
- Done for you: parts with the word *glass* in their name become see-through, and tires from `hard_surface_kit` wheels become rubber.
- `metal` and `chrome` are for bare metal. A painted car body is `paint`.
- Metal looks dark in Blender or a game until the scene has something to reflect, so add an environment there.
- Make glass a thin closed panel in its own part, and build what is behind it.

The usual previews draw glass solid. For see-through pictures: `finish.py model.glb --out look`. These are simple pictures, not realistic renders.

## Rounded edges

Real objects rarely have razor edges. `bevel` is in metres:

    kit.add_box((0,0,.35),(.07,.07,.7),WOOD,bevel=.006)
    kit.add_prism(kit.rounded_rect(0,0,1.4,.8,.06),.70,.745,WOOD,'xy',bevel=.01)

- Guide: about .003 to .01 for furniture, .02 for a crate or machine housing. Skip it on tiny or hidden parts.
- A box goes from 12 to 44 triangles. `add_prism` also rounds the rim of through-holes. For stepped recesses leave it at 0.
- A bevel that is too large for the part is refused.

## Loose parts

    python "$SKILL/scripts/stable/finish.py" model.glb

It lists every piece that touches nothing, how far away its neighbor is, and which way to move it. Left means the subject's own left.

- By default, standing on the inferred ground (lowest Y in the GLB) counts as attached; the largest component is not exempt. For a standalone flying/space asset, choose `--anchor largest` and inspect or explicitly ignore intended detached components. This is a coarse diagnostic, not proof of attachment or contact. Gaps under roughly 0.6% of the model's size, and pieces under 1%, are not reported.
- For things meant to float: `--ignore Balloon "Hanging lamp"`.
- It cannot tell whether a part touches the *right* thing, and does not see something loose inside a sealed shell. Still look at the pictures.
