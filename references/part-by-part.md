# Complex objects: generate part by part

Status: VALIDATED on one knight, static model only: head swap (2026-12-21), then 5 more generated parts + modelled accessories (2026-12-22). Rigged and walking since 2026-12-22: full story in `case-knight.md`. Head alone at max settings (515 s shape + 404 s texture) gave sculpted eyes, lids, lips, ears and hair strands; in one piece both Hunyuan3D and TRELLIS.2 failed the face.

## Why
The image-to-3D model has a fixed detail budget per image,, texture is capped at 512 px per view on this PC, and the texture stage cuts EVERY generation to 40,000 faces. N parts = N budgets. A part that is small in the image gets almost nothing, and higher settings do not fix it. Knight at max settings: body good, but the head (about 1/8 of the image height) had no sculpted eyes or mouth, mismatched painted eyes, skin colour bleeding onto the hair. The texture stage also remeshed 800k vertices down to 26k (about 3.8k for the head).

The same knight's torso, first judged "very good" from a full-body render, was bad in close-up: no quilting in the geometry, belly straps turned into scribbles, buckles melted, dagger missing. A part can be LARGE and still fail because it carries too many details.

The multi-part plan below was run on 2026-12-22 (tunic, breastplate, pauldron, forearm + hand, pouch: 10-15 min of GPU each) and fixed the torso, armour and hands. Pixel thresholds come from agy, unverified.

## Step 1: detail inventory (before generating anything)
List every visible detail of the reference image in a table: detail | size in the image (px) | body part | route A/B/C | present in clay? | present in texture? The last two columns are filled after generation, one line at a time, on close-ups. A missing line = defect. This list is what would have caught the missing dagger.

## Step 2: choose a route for each detail
- **A. Generate as its own part**: organic or sculpted shapes that must be right (face, hand, helmet, breastplate, pauldron, creature head), dense zones, overlapping shells the AI would weld together, moving or removable parts.
- **B. Model in Blender** (the AI makes these blobby): straps, belts, buckles, rivets, rings, blades, dagger and scabbard, cables, pipes, railings, simple sleeve tubes. Model one, then instance it.
- **C. Texture / normal map**: flat repeated relief that does not change the silhouette: quilting, stitching, leather grain, scratches, wood grain, panel lines, bricks.
- **D. Keep from the whole-object generation**: whatever already passes the close-up check. Never regenerate what is good.

## Step 3: decide the cuts
Cut when at least one is true:
- the part is under about 150-200 px across in the image and matters;
- the part holds more than about 4-5 distinct small details, whatever its size (torso with straps, buckles, belt);
- two materials or shells overlap (armour over cloth) and get welded;
- the part moves, rotates or can be removed; a long thin part shrinks everything else in the frame.
Do NOT cut: a continuous smooth surface with nowhere to hide the joint (bare skin mid-limb, car hood), low-detail filler (plain trousers, flat walls), a simple prop that already works in one piece (the chest).
Stop cutting when each important part fills its own image with a compact shape (about 1:1 to 2:1), or when Blender or a texture would fix the rest faster than one more generation (about 11-18 min each on this PC).
Symmetry: generate one side, mirror the other (pauldrons, boots, hands), unless the reference is asymmetric.
Consult agy Neon high on the plan with the reference image, then show the user the part list and the GPU time before launching more than 3 parts.

| Object | Usual cuts | Joints hide in |
|---|---|---|
| Humanoid | head; torso clothing without accessories; rigid armour; pauldron x1 mirrored; hand + bracer x1 mirrored; keep legs if good | collar, under pauldrons, belt, cuffs, boot cuffs |
| Creature / insect | head; body; one leg or wing per type, mirrored or instanced | joints between segments, wing roots |
| Vehicle | hull; one wheel instanced; cockpit or interior; turret; lights | wheel arches, panel lines |
| Building | main volume; one window, door, pillar instanced; roof ornaments | frames, ledges, corners |
| Weapon | head or blade; handle; ornament | guard, collar, wrapping |

Worked example, the knight (about 1 h GPU): head (done), padded tunic without armour or belt, breastplate + gorget, pauldron x1 mirrored, bracer + hand x1 mirrored. Blender: straps, belt, buckles, rivets, dagger, upper sleeves. Normal map: quilting. Kept: trousers and boots; pouches to re-check in close-up.

## Step 4: make each part's image (agy)
Ask for a NEW image of the part alone, never a raw crop:
- same design, colours, style and angle as the reference; part fills 80-90% of a square image; plain background; flat light; no highlights;
- REMOVE whatever covers it (arms, pauldrons, belt, hair) and draw the hidden surface cleanly; also remove details going to route B, or the AI bakes strap ghosts into the cloth;
- no cast shadow left behind by removed parts; clean finished openings (collar, armhole, cuff), no torn or faded edge.
Claude checks every image against the reference before spending GPU time: compare SILHOUETTE, LENGTH and PROPORTIONS, not only quality. The first knight breastplate image was beautiful but wrong (long, waist flange, neck ring). To correct it, describe the exact shape and name what must NOT be there.
Parts can come out of the generator tilted or turned (three-quarter image): measure the main axis (PCA) and straighten before placing.

## Step 5: generate, assemble, check
1. The whole object is generated first: it is the reference for scale, position and colour.
2. Parts at max settings, one at a time on the GPU, core first, then outwards. Check each part (textured AND clay) before starting the next.
3. Assemble in Blender: align on the old part, cut the old part inside the hiding place, let the new part go slightly inside its neighbour. Keep separate named objects. Accessories sit slightly off the surface.
4. Match colours at every joint (`coloring.md`).
5. Go through the inventory line by line on close-ups: front, both 3/4, back, for EACH zone (head, torso, hands, belt, feet), next to the reference image. Never conclude "good" from a full-body render.
6. Rig: rigid parts 100% on one bone; blend only soft joints (neck, elbows, waist). Triangle budget = sum of all parts.

## Tools
- `scripts/generate/generate.py <image> <out_dir> <name>`: one part, shape + texture at max settings (`hunyuan3d.md`).
- `scripts/assemble/attach_head.py -- body_ok.glb head.glb out.glb chin=<z> headchin=<fraction>` (Blender): **use this one for a new character**. Body prepared by `find_joints.py`. It scales the head on the old one, keeps the neck of the BODY (the neck of a head image comes out torn), cuts both on a slope from chin to nape and tucks the edge under the new skin.
- `scripts/assemble/split_coat.py -- full.glb split.glb color=<r,g,b of the coat> top=<z just above the hem> [arms=<x of the armhole>]` (Blender), after `attach_head.py`: cuts a one-piece body into Coat, Legs, Arm_L, Arm_R by the COLOUR of the cloth, rebuilds what was hidden (top of the trousers, round shoulders, skin inside the armholes) and repaints stray skin spots. Look at every part alone before rigging.
- `scripts/assemble/swap_head.py -- body.glb head.glb out.glb` (Blender), older, knight only. SCALE, CHIN, nose heights and radii are MEASURED FOR THE KNIGHT: re-measure on close-ups for another character.
- `scripts/assemble/build_knight.py -- <compare_dir> out.glb` (Blender): full example with 5 generated parts. REUSE its helpers: `strap`, `ring` (belt that follows the body), `buckle`, `rivet`, `prism` (dagger), `mirror`, `tint`, `cut`. All positions are measured for the knight. It is a script, so a fix = edit one number and rerun in seconds.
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
