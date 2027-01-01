# Pixal3D: the first choice, except simple weapons and compact animals

Pixal3D (Tencent ARC, built on TRELLIS.2) in a private ComfyUI, on the user's card. Chosen by the author on 2026-12-24: the same Buddha statue made with both tools, 8/10 with Hunyuan3D, **9/10 with Pixal3D**; then a warrior with a spear and drums, 9/10 animated.
**Licence**: MIT, but the author's page of the model also says "not allowed in the EU". Tell the user before installing; they decide. Hunyuan3D has the same kind of limit.

## Which generator for what
| Subject | Generator |
|---|---|
| Character, face, hand, statue, cloth | **Pixal3D** |
| Plant, tree, mushroom, foliage | **Pixal3D** (6 votes to 0) |
| Furniture | **Pixal3D** first (3 to 0, 3 equal). Not a chest: next line |
| Object with thin parts: leaves, strings, branches | **Pixal3D** |
| Fruit, or a chest with metal bands | **Hunyuan3D**: "better detailed" (the author, 2026-12-25; three power fruits and one chest, NOT blind, and those fruits had been retouched by hand) |
| Simple weapon: axe, sword | **Hunyuan3D** (`hunyuan3d.md`; 3 to 0, 1 equal). Not a crossbow: Pixal3D, 2 to 0 |
| Round, compact animal: turtle, owl | **Hunyuan3D** (4 to 0). Slender animal with a tail, fox: Pixal3D, 2 to 0 |
| Perfectly round or turned: drum, wheel, ring | script in Blender |
| Important object, or a doubt | make BOTH, blind choice by the user (below) |
**Where it comes from**: blind test with the author, 2026-12-25: 12 pictures, two draws, both generators, 24 choices without the names. Pixal3D 13, Hunyuan3D 7, equal 4. The two draws of an object never contradicted each other. It is a tendency, not a proof: one judge, three objects per category, and counted by object it is 8 to 4, which can come from chance (p = 0.39). The lines on animals, weapons and thin parts rest on one or two objects each (thin parts: the bonsai and the crossbow).
**What the author says**: "more natural", "more realistic", nearly always for Pixal3D. Complaints: 28 for Hunyuan3D, 25 for Pixal3D, so neither is clean. Worst failures, Hunyuan3D: the leaves of a bonsai became large flat sheets, in both draws (cause not looked for), and a crossbow.

**Blind choice, how**: same picture, same settings, no retouch. Hunyuan3D puts the object upright and Pixal3D keeps the angle of the photo, which gives them away: align the pair first (rotation and size; on the base only when the top of one is broken). Same light, same views, sides drawn at random, key kept out of the page. Ask which one and what bothers them; reveal after the last vote.
**Another AI cannot vote for the user**: Gemini, blind on the same pairs, agreed on the 6 plants but on only 4 of the other 14 clear choices. Use it to find defects and crooked pairs, not to choose the nicest.
A part missed twice by one: try the other.

## Commands
1. Install (ask first, 26 GB of models and 5 GB of packages): `bash scripts/pixal3d/install.sh`. Another folder: `PIXAL3D_DIR`. Check: `pixal.py --check` (30 s, the card is not used).
2. Generate, in the background, ONE at a time: `python scripts/pixal3d/pixal.py front.png raw.glb --views left.png back.png right.png [--seed N]`, or `--one-picture "why one is enough"` instead of `--views`. It refuses to start without one of the two: the choice is made with the table below, never by habit
3. Clean: `python scripts/pixal3d/finish.py raw.glb part.glb [--triangles 40000] [--lean DEG] [--pedestal]`, 1 min 30, no card. The raw file has millions of faces, scraps and facets: never assemble it.
4. Look at it from five sides (`qa/views.py`), then assemble.

Keep the official settings (1536 voxels). Everything at the maximum gave facets and scraps, not more detail.
Measured on an RTX 5070 Ti: body with four views 110 s, head 130 s, hand 175 s, spear 67 s, drum 224 s. Hunyuan3D takes 11 to 18 minutes for a part.

## One picture or four?
| Part | Pictures | Why |
|---|---|---|
| Body, statue, anything whose back matters | four | true back and sides, comes out straight |
| Face, seen from the front only | make both, keep the best | the warrior's was better with ONE: with four, double edge on the helmet, facets behind, softer face |
| Face that is the whole object, or seen from the side or behind (moon, mask, bust) | four | the author's crescent moon, 2026-12-25, same seed: with ONE the back was hollow like a mask and the mouth had holes; with four, full back, closed mouth, true profile, face as faithful. Left: folds on the forehead, a bumpy cheek |
| **Head of a creature, and any part whose JOIN STAYS VISIBLE** (neck, torso, tail; not a claw or a hand, whose root is hidden in a sleeve or sunk in the limb) | four, drawn **with a stretch of what it is joined to** | the author's ink dragon, 2027-01-01: head made with ONE, back invented, neck stump cut off, black hole and broken line at the neck; two rounds of hiding it with hair did not convince. Made again with FOUR and its own neck: full round neck, clean back, accepted ("the model is good") |
| Hand, claw, weapon, small part | one | enough |
| Drum, wheel, ring, pedestal, buckle | none | build it by script in Blender: rounder, lighter, sharper |
The three other views are drawn by **Gemini** from the front (choice of the author, 2026-12-25; the Buddha and the warrior were made with FLUX 3). Gemini out of quota: tell the user, who chooses to wait or to take FLUX 3. When the views disagree with each other, the edges come out double. Look at crest, horns and rims in the side view before launching. **A thin part that points sideways in the front view points away from the camera, or towards it, in a side view**: the moon's left view still showed its horn as in the front view, which risks a second horn. Repair: the outline of the opposite side view, mirrored, cuts the wrong one (nose and mouth must be at the same height in both), then show it to the user again. `--views` = camera on the LEFT of the object, behind, on its RIGHT.

## What it does badly
- **Fingers inside a whole body**: mittens. Hands apart, one picture each, grafted at the wrist. An AI often draws a right hand when asked for a left one: check the thumb, mirror if needed.
- **Hollow or turned shapes**: the drum came out open at the back and crumpled.
- **A picture seen from above** gives a leaning object: `--lean`.
- Shiny highlights in the picture end up painted on the model: ask for a matte picture, even light.

## Mistakes already made
- **White triangles after lightening**: the reduced faces still used the old UVs, over empty places of the texture. `light.py` makes new UVs and bakes the colours again from the heavy model. Do not lighten a raw file with another tool.
- **Parts of different generations do not match in colour**: one repaint of materials over the whole model at the end (one white, one gold, one cloth, shadows of the hollows baked once), shown in 3 versions with letters. The user judged the raw texture "ugly" and the repainted one 8.5.
- **In that repaint, never thicken the thin painted seams**: they drip. Darken or gild them where they are, at their own width.
- Hunyuan3D's paint on a shape of Pixal3D works (145 s), but it was worse: stained gold, blurred knees.
- Two generators at once: the PC runs out of memory. Pixal3D bears a CPU render next to it, Hunyuan3D does not.
