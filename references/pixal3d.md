# Pixal3D: the first choice for organic shapes

Pixal3D (Tencent ARC, built on TRELLIS.2) in a private ComfyUI, on the user's card. Chosen by the author on 2026-12-24: the same Buddha statue made with both tools, 8/10 with Hunyuan3D, **9/10 with Pixal3D**; then a warrior with a spear and drums, 9/10 animated.
**Licence**: MIT, but the author's page of the model also says "not allowed in the EU". Tell the user before installing; they decide. Hunyuan3D has the same kind of limit.

## Which generator for what
| Subject | Generator |
|---|---|
| Character, face, hand, statue, cloth, organic shape | **Pixal3D** |
| Object with straight hard edges: chest, crate, furniture, door | **Hunyuan3D** (`hunyuan3d.md`) |
| Perfectly round or turned: drum, wheel, ring | script in Blender |
The chest (2026-12-24): same picture, one draw each, 40,000 triangles each. Hunyuan3D gave straight bands and clear rivets; Pixal3D wavy bands and dark rivets, but a cleaner lock and hinges at the back. The author had always liked the first one. **One object only for hard edges: when it matters, make both and let the user choose.**
A part missed twice by one: try the other.

## Commands
1. Install (ask first, 26 GB of models and 5 GB of packages): `bash scripts/pixal3d/install.sh`. Another folder: `PIXAL3D_DIR`. Check: `pixal.py --check` (30 s, the card is not used).
2. Generate, in the background, ONE at a time: `python scripts/pixal3d/pixal.py front.png raw.glb [--views left.png back.png right.png] [--seed N]`
3. Clean: `python scripts/pixal3d/finish.py raw.glb part.glb [--triangles 40000] [--lean DEG] [--pedestal]`, 1 min 30, no card. The raw file has millions of faces, scraps and facets: never assemble it.
4. Look at it from five sides (`qa/views.py`), then assemble.

Keep the official settings (1536 voxels). Everything at the maximum gave facets and scraps, not more detail.
Measured on an RTX 5070 Ti: body with four views 110 s, head 130 s, hand 175 s, spear 67 s, drum 224 s. Hunyuan3D takes 11 to 18 minutes for a part.

## One picture or four?
| Part | Pictures | Why |
|---|---|---|
| Body, statue, anything whose back matters | four | true back and sides, comes out straight |
| Face | make both, keep the best | the warrior's was better with ONE: with four, double edge on the helmet, facets behind, softer face |
| Hand, weapon, small part | one | enough |
| Drum, wheel, ring, pedestal, buckle | none | build it by script in Blender: rounder, lighter, sharper |
The three other views are drawn by FLUX 3 from the front: when they disagree with each other, the edges come out double. Look at crest, horns and rims in the side view before launching. `--views` = camera on the LEFT of the object, behind, on its RIGHT.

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
