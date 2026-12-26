# Complex objects: generate part by part

**Animal with continuous skin: do not cut legs or tail.** See `animal.md`.

The whole method, from the pictures to the export, is in `reconstruction.md` (the user's own). This file = the details of cutting, generating and assembling.

Status: VALIDATED on one knight, static model only: head swap (2026-12-21), then 5 more generated parts + modelled accessories (2026-12-22). Rigged and walking since 2026-12-22: full story in `case-knight.md`. Head alone at max settings (515 s shape + 404 s texture) gave sculpted eyes, lids, lips, ears and hair strands; in one piece both Hunyuan3D and TRELLIS.2 failed the face.

## Who plans, who joins, who checks
The author's order (2026-12-26): **agy cuts and joins better than Claude; Claude checks with Codex.** Their judgement on their own models, not a measured test. agy cannot open Blender and does not know the rules of this folder: give it the facts.
| | agy Neon medium writes | Claude, then Codex, check |
|---|---|---|
| **Cutting plan** (step 4 of `job.py`) | from the pictures, the detail inventory and steps 2 and 3 below: parts, route A/B/C/D, copies and mirrors, where each joint hides, how far it goes in, size as a fraction of the height | nothing of the inventory missing; no cut across bare skin; **legs and tail of an animal never cut off, head always apart** (`animal.md`); repeated parts made once |
| **Joins** (step 9) | a Blender script: place, turn, scale, trim, sink each part into its neighbour, close or cover the seam | Claude reads it, runs it on COPIES, renders each join close: front, back, both sides (static model: straight only; model that moves: bent too, once the rig exists, step 12). Gap, step, double skin, part poking through, colour that changes at the seam |

1. Give agy numbers, not only pictures: for each part its box, its axis, the centre and radius of its open edge, and the same for the place that receives it; axes and units; which helpers exist (`attach_head.py`, `split_coat.py`, those of `build_knight.py`). Ask for a complete script that runs, inputs and output as arguments.
2. agy answers in text; Claude saves the script and runs it. No permission bypass.
3. Codex gets the same pictures and the plan, or the close-ups of the joins, and is not told what Claude thinks. Prompts: `ask-agy.md`.
4. A true defect goes back to agy with the picture and the number. Plan or join refused twice: `agy-lead`, then Claude, and the user is told.
5. Codex missing: a sub-agent with a fresh context, and the user is told. agy out of quota: Claude does it, Codex checks, and the user is told BEFORE.
A plan that Codex and Claude accept is still shown to the user when it has more than 3 parts.

## Why
The image-to-3D model has a fixed detail budget per image, texture is capped at 512 px per view on this PC, and the texture stage cuts EVERY generation to 40,000 faces. N parts = N budgets. A part that is small in the image gets almost nothing, and higher settings do not fix it. Knight at max settings: body good, but the head (about 1/8 of the image height) had no sculpted eyes or mouth, mismatched painted eyes, skin colour bleeding onto the hair. The texture stage also remeshed 800k vertices down to 26k (about 3.8k for the head).

The same knight's torso, first judged "very good" from a full-body render, was bad in close-up: no quilting in the geometry, belly straps turned into scribbles, buckles melted, dagger missing. A part can be LARGE and still fail because it carries too many details.

The multi-part plan below was run on 2026-12-22 (tunic, breastplate, pauldron, forearm + hand, pouch: 10-15 min of GPU each) and fixed the torso, armour and hands. Pixel thresholds come from agy, unverified.

## Step 1: detail inventory (before generating anything)
List every visible detail of the reference image in a table: detail | size in the image (px) | body part | route A/B/C/D | present in clay? | present in texture? The last two columns are filled after generation, one line at a time, on close-ups. A missing line = defect. This list is what would have caught the missing dagger.

## Step 2: choose a route for each detail
- **A. Generate as its own part**: organic or sculpted shapes that must be right (face, hand, helmet, breastplate, pauldron, creature head), dense zones, overlapping shells the AI would weld together, moving or removable parts.
- **B. Model in Blender** (the AI makes these blobby): straps, belts, buckles, rivets, rings, blades, dagger and scabbard, cables, pipes, railings, simple sleeve tubes. Model one, then instance it.
- **C. Texture / normal map**: flat repeated relief that does not change the silhouette: quilting, stitching, leather grain, scratches, wood grain, panel lines, bricks.
- **D. Keep from the whole-object generation**, when one was made (step 5.1): decided afterwards, only for zones that pass the close-up check. Never regenerate what is good.

## Step 3: decide the cuts
Cut when at least one is true:
- the part is under about 150-200 px across in the image and matters;
- the part holds more than about 4-5 distinct small details, whatever its size (torso with straps, buckles, belt);
- two materials or shells overlap (armour over cloth) and get welded;
- the part moves, rotates or can be removed; a long thin part shrinks everything else in the frame.
Do NOT cut: a continuous smooth surface with nowhere to hide the joint (bare skin mid-limb, car hood), low-detail filler (plain trousers, flat walls), a simple prop that already works in one piece (the chest).
Stop cutting when each important part fills its own image with a compact shape (about 1:1 to 2:1), or when Blender or a texture would fix the rest faster than one more generation (about 11-18 min each on this PC).

### Repeated parts: generate once, copy (the user's order, 2026-12-23)
Each generation costs one picture to be judged by the user and 11-18 min of GPU, and two generations of the same feather never match. So, before generating, group the parts of the list by MODEL, not by place.
| The parts differ by | Do |
|---|---|
| place, angle, size, slight bend | same model, copied: move, turn, scale, bend in Blender |
| side (left / right) | mirror (`mirror` in `build_knight.py`: it also flips the normals) |
| pose only (four legs, one lifted) | same model; the rig makes the pose |
| **details: other shape, pattern, colour zone, damage, ornament** | **new generation**, for that one only |
- Feathers: one model per TYPE seen in the picture (long wing feather, small cover feather, tail feather: about 3), then rows of copies, shorter towards the root, overlapping like tiles, each turned by a few degrees so that it does not look stamped. Tiny ones (down, small scales) stay in the texture.
- Animal legs: front and hind legs are usually two models, each one mirrored. An insect often needs one model per pair: compare them in the picture first.
- Never copy what the reference shows different: a scar, one broken horn, text or a logo (a mirror reverses it).
- Copies share ONE mesh and one material while you assemble (`o.copy()` without copying `o.data`): correct the model once, all follow. Join them at the export, and count the triangles of ALL copies in the budget.
- Rig: a copy that moves alone gets its own bone; a row of feathers follows the bone of its wing segment, rigidly.
- In the list shown to the user: "3 generations, 40 feathers", not "40 parts".
- **Flat part (feather, leaf, petal, scale, playing card): NO 3D generation. Cut it out of its picture.** Measured on a wing feather: Hunyuan3D gave a square board of 2.2 million faces in 9 min (now refused by `checks.py` at the preview); `feather_atlas.py` gives the exact feather, down and slits included, in 10 s and without the GPU. The mesh is a strip of 20 to 40 triangles, raised along the shaft, bent like the part it replaces, with the picture as texture (alpha clip, double sided).

Proven on a toucan (2026-12-23): 3 pictures of the user -> 169 feathers (94 long, 68 small, 7 tail), 7,101 triangles instead of 9,477. What made it work:
- The old model already had one loose piece per feather: each gives the place, length, width and bend of the copy. Check for that first (`refeather_toucan.py`); without it, lay the rows by hand.
- Every second copy is mirrored, so that the slits do not repeat. The grey down of the small feather stays hidden: start the strip above it.
- One rigid set of weights per feather, taken at its root. The feathers of the hand go on different fingers according to their angle: without that the wing cannot fold, the fan stays open and sticks up.
- Two pale traps when cutting out: the cream shaft looks like the grey background (separate them by hue, not by brightness), and filling every hole also fills the real slits.
(Mirroring of solid parts is proven on the knight.)
agy writes the plan, Claude and Codex check it (top of this file), then show the user the part list and the GPU time before launching more than 3 parts.

| Object | Usual cuts | Joints hide in |
|---|---|---|
| Humanoid | head; torso clothing without accessories; rigid armour; pauldron x1 mirrored; hand + bracer x1 mirrored; keep legs if good | collar, under pauldrons, belt, cuffs, boot cuffs |
| Creature / insect | head; body; one leg or wing per type, mirrored or instanced | joints between segments, wing roots |
| Vehicle | hull; one wheel instanced; cockpit or interior; turret; lights | wheel arches, panel lines |
| Building | main volume; one window, door, pillar instanced; roof ornaments | frames, ledges, corners |
| Weapon | head or blade; handle; ornament | guard, collar, wrapping |

Worked example, the knight (about 1 h GPU): head (done), padded tunic without armour or belt, breastplate + gorget, pauldron x1 mirrored, bracer + hand x1 mirrored. Blender: straps, belt, buckles, rivets, dagger, upper sleeves. Normal map: quilting. Kept: trousers and boots; pouches to re-check in close-up.

## Step 4: make each part's image (`images.md`: FLUX 3 then Z-Image; agy when they are missing)
Part fully visible in the reference: have it RESTORED (`reconstruction.md`, section C), it stays much closer to the original. Part partly covered by something: ask for a NEW image of the part alone, as below. Never a raw crop:
- same design, colours, style and angle as the reference; part fills 80-90% of a square image; plain background; flat light; no highlights;
- REMOVE whatever covers it (arms, pauldrons, belt, hair) and draw the hidden surface cleanly; also remove details going to route B, or the AI bakes strap ghosts into the cloth;
- no cast shadow left behind by removed parts; clean finished openings (collar, armhole, cuff), no torn or faded edge.
Claude checks every image against the reference before spending GPU time: compare SILHOUETTE, LENGTH and PROPORTIONS, not only quality. The first knight breastplate image was beautiful but wrong (long, waist flange, neck ring). To correct it, describe the exact shape and name what must NOT be there.
Parts can come out of the generator tilted or turned (three-quarter image): measure the main axis (PCA) and straighten before placing.

## Step 5: generate, assemble, check
1. Scale and position come from the proportions measured on the pictures (table of `reconstruction.md`, section B). A whole-object generation first is only a MANNEQUIN, never the result: make one when no profile picture shows the depth of each part, or when large plain zones (trousers, boots) can be kept from it.
2. Parts at max settings, one at a time on the GPU, core first, then outwards. Check each part (textured AND clay, five sides: `qa/views.py`) before starting the next.
3. Assemble in Blender with the script written by agy (top of this file): place each part from the table, or on the same part of the mannequin (then cut that one away inside the hiding place); let the new part go slightly inside its neighbour. Keep separate named objects. Accessories sit slightly off the surface.
4. Match colours at every joint (`coloring.md`).
5. Go through the inventory line by line on close-ups: front, both 3/4, back, for EACH zone (head, torso, hands, belt, feet), next to the reference image. Never conclude "good" from a full-body render.
6. Rig: rigid parts 100% on one bone; blend only soft joints (neck, elbows, waist). Triangle budget = sum of all parts.

## Tools
- `scripts/generate/generate.py <image> <out_dir> <name>`: one part, shape + texture at max settings (`hunyuan3d.md`).
- `scripts/assemble/attach_head.py -- body_ok.glb head.glb out.glb chin=<z> headchin=<fraction>` (Blender): **use this one for a new character**. Body prepared by `find_joints.py`. It scales the head on the old one, keeps the neck of the BODY (the neck of a head image comes out torn), cuts both on a slope from chin to nape and tucks the edge under the new skin.
- `scripts/assemble/split_coat.py -- full.glb split.glb color=<r,g,b of the coat> top=<z just above the hem> [arms=<x of the armhole>]` (Blender), after `attach_head.py`: cuts a one-piece body into Coat, Legs, Arm_L, Arm_R by the COLOUR of the cloth, rebuilds what was hidden (top of the trousers, round shoulders, skin inside the armholes) and repaints stray skin spots. Look at every part alone before rigging.
- `scripts/assemble/swap_head.py -- body.glb head.glb out.glb` (Blender), older, knight only. SCALE, CHIN, nose heights and radii are MEASURED FOR THE KNIGHT: re-measure on close-ups for another character.
- `scripts/assemble/build_knight.py -- <compare_dir> out.glb` (Blender): full example with 5 generated parts. REUSE its helpers: `strap`, `ring` (belt that follows the body), `buckle`, `rivet`, `prism` (dagger), `mirror`, `tint`, `cut`. All positions are measured for the knight. It is a script, so a fix = edit one number and rerun in seconds.
- `scripts/qa/views.py -- part.glb sheet.png ref1.png [ref2.png ...]` (Blender, 4 s): five sides in colour and clay under the reference pictures, in one image.
- `scripts/qa/closeup.py -- model.glb out_prefix tex|clay [angle offset] [full]` (Blender, CPU): 3 views; offset 180 = back; last argument `z,size` = any zone as fractions of the height (torso `0.7,0.38`).

## Mistakes made on the knight (do not repeat)
- Judged from a full-body render only: the user saw the bad head first, then the bad torso. Always do close-ups.
- Removing the old head by colour only: old cheek and lips poked through, holes in the collar. Remove by position relative to the new head.
- That position test is wrong far from the head (open mesh edges) and holed the shoulder armour: limit it to the neck radius.
- Loosening the skin-colour threshold ate the brown collar: keep it strict and only at the centre of the neck.
- Hair or colour fixes by colour threshold also hit the face: protect the face texels.
- Generated skin roughness looks like plastic: roughness 0.7, metallic 0 on the head.
- A cut by |x| over the whole height also cut the boot toes: limit every cut to its own height range.
- Reusing old legs: texture hidden under the old skirt is black. Cut just below the old hem, extrude the open edge upwards with a plain material.
- Cloth poking through armour: shrink the cloth a little under the rigid shell, do not inflate the shell.
- Shell parts leave see-through gaps from behind (pauldrons): add plain padding inside. Always render the BACK.
- Straps and dagger floated over a flared skirt: fit a line on the surface and lean them along it.
- Generated textures can hold stray patches (yellow on a steel plate) and parts drift in colour (rusty, bluish steel): fix the texels, then lower the saturation to match the reference.
- About 379,000 faces for the assembled knight: fine for a viewer, far too heavy for a game. `lighten.py` (60k) or `roblox_character.py` (19k, one atlas).
