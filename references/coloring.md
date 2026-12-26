# Colouring the rigged model

Load first: `atlas-3d-texturing`. Consult agy Neon (medium) on colour and roughness after each pass; if still wrong after 2 passes, agy returns a corrected colouring script as text, Claude saves and runs it.

## Method (scripts in `scripts/color/`)
1. `blender -b rigged.blend --python retouch_dump.py -- DIR`: UV triangles labelled by region (abdomen, cephalothorax, legs) plus the PBR maps. A vertex within the leg radius of a leg bone counts as leg; any leg vertex makes the whole triangle a leg.
2. Measure the REAL colours on the reference photo (median per region). Get agy's critique of colours and roughness. Edit targets in `retouch_recolor.py`, compare render brightness with the photo (`CAL`), then `python retouch_recolor.py DIR`.
3. `blender -b rigged.blend --python retouch_apply.py -- DIR out.glb` (metallic 0).
4. Judge the renders from BOTH sides and in close-up.

## Scales over a whole animal
`color/animal_skin.py`, before the rig, no skeleton needed: `animal.md`.

## Relief lost by the 40,000-face cut: normal map
`scripts/color/bake_normal.py -- part_shape.glb part.glb out.glb [size=2048] [strength=1.0] [smooth=12] [core=2]` (Blender, CPU, 10-20 s per part): brings back quilting, straps, stitches from the full `*_shape.glb`. `core` removes the ripples of the generator (faces: `core=3`). It refuses a pair that does not match. Bake each part BEFORE the assembly; `build_knight.py` picks `<part>_n.glb` when it exists. Look at the skin and the smooth steel in raking light: ripples show there first.

## Mistakes already made (do not repeat)
- Red on the back-leg bases missed TWICE because only the 3/4 view was checked. Always look from both sides and close-up.
- Joint balls sized from the cut loop: huge flat-colour "gems". Use the size rule in `rigging.md` and copy the UV of the nearest limb vertex.
- Flat belly colour under the mantis wing copy: reads as a skirt. Take the UV of the nearest abdomen flank vertex.
- Guessing colours instead of measuring them on the photo.
- Capping wings with flat fills: flat patches of colour.
- Decimating a mesh fresh from a glTF file tears the UV seams (cracks on the knight's boots): sew it first (`lighten.py` does it now). Insects: MeshLab texture-preserving decimation.

## Optional check
Weight visualisation in colour (red = 1, blue = 0) per bone to debug skinning before colouring. Confirm with the user if wanted as part of the QA gate.

## Known pitfalls NOT yet hit here (general practice from a Gemini review, unverified): check them
- `metallic 0` is right for insects only: props, mechanical parts and some humanoid items need real metalness.
- Colour space: albedo sRGB; roughness, metalness and normal maps Non-Color; normal-map +Y vs -Y differs between engines.
- Shadows baked into the Hunyuan albedo; missing UV island dilation (seams); shared or mirrored UVs painted twice; stair-stepped masks built per triangle.
- Thin single-sided parts (wings) need `doubleSided`.
- Brightness calibrated in Blender (AgX/Filmic) does not carry over to Three.js (ACES): recheck in the viewer.
