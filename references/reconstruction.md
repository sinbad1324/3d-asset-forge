# From reference pictures to a finished model

**This is the user's own method (2026-12-23). Follow it for every model made from pictures.** Lines marked **(fact)** adapt it to what the tools on this PC can really do; the rest is what the user asked for.
Goal: faithful to the pictures, right proportions, clean geometry, parts separated for a reason, ready for rig and game. Fidelity before speed. A file that was written is not a success, only a checked model is.

## The 16 steps
| # | Step | How | Go on when |
|---|---|---|---|
| 1 | Receive the pictures | open every one at full size | you can name the side each one shows |
| 2 | Analyse the subject | section A | the analysis is written down |
| 3 | List its parts | detail inventory, `part-by-part.md` step 1; group the parts that repeat | no visible detail is missing from the list; each group has its number of copies |
| 4 | One piece or several? | section B | agy wrote the plan, the chef and Codex checked it; more than 3 parts: the user has seen the list and the GPU time |
| 5 | Cut out the picture of each part | the view that shows it best | the whole part is inside |
| 6 | Each picture restored (`images.md`) | section C | Claude compared it with the original AND **the user accepted it** |
| 7 | Hunyuan3D, one part at a time | `hunyuan3d.md` | |
| 8 | Check each part from every side | section D | |
| 9 | Correct it or generate it again | section D | no important error left on an essential part |
| 10 | Assemble | `part-by-part.md` step 5 | |
| 11 | Compare the whole with the pictures | section E | |
| 12 | Rig, only if something must bend or turn | section F | |
| 13 | Test the rig in several poses | humanoid: `stretch_test.py`; creature: `rig_check.py` | limits of `stretch_test.py` respected; no forgotten point, and the pictures show a bone in every limb that moves |
| 14 | Animate, only if asked | section F | |
| 15 | Check the animation | `check_walk.py`, `check_creature_walk.py`, `anim_shots.py` | |
| 16 | Export | `scripts/export/` | the file has been read back |

A step that fails is corrected before the next one starts. The method follows the subject: a stone needs steps 1, 2, 5 to 9 and 16; a knight needs them all.

## A. Analysis
Write down: what it is; proportions MEASURED on the picture (head / height, width / height, length of the arms); structural parts; independent elements; what must move; zones with the most detail; what is hidden or barely visible; what differs from one picture to another; how complex it is; cut or not, and why.
**Several pictures = several sides of ONE object**, not several orders:
- Bring them to the same height (top of the head and soles on the same lines) and read the depth on the profile.
- Two pictures disagree: write it down, the clearest one wins, and ask the user if it changes the look.
- **(fact)** Hunyuan3D 2.1 takes ONE picture per generation. Give it the best view of the part; the other views serve to restore the picture, to measure the depth and to check the result.
- A side that no picture shows: tell the user, keep it plain, invent nothing.

## B. One piece or several?
Cut only for quality, control, assembly, rig or movement. Each part is one logical element that has a name. No useless cut, no dozens of parts.
| Subject | Examples | Do |
|---|---|---|
| Simple and rigid | stone, ball, bottle, cup, box, simple chair, static weapon, decoration | one piece, no rig, no animation |
| Simple, with independent elements | apple (body, stem, leaf), flower (petals, centre, stem, leaves), sword (blade, guard, grip, pommel), car (body, wheels, windows, mirrors, ornaments) | try one piece first; separate what comes out badly or must move (wheels only if they turn) |
| Complex | robot (head, torso, arms, forearms, hands, pelvis, thighs, legs, feet, armour, accessories), fantasy armour (helmet, breastplate, shoulders, forearms, gloves, belt, greaves, boots) | several parts |
| Animal, bird, dragon | head (eyes, teeth, jaw if it opens), body with legs and tail, repeated claws, spikes or feathers | **`animal.md`**: head always apart, legs and tail NEVER cut off (seven parts gave a puzzle, refused), one claw, one spike or one feather of each type, copied; the rest in one piece |
| Detailed humanoid | trunk, pelvis, neck, head; each arm: shoulder, upper arm, forearm, hand, fingers if needed; each leg: thigh, knee if needed, lower leg, foot; hair, beard, helmet, cape, clothes, armour, belt, weapons, accessories | never in one piece by default. Head always apart; hands, clothes and accessories apart when they need detail |

- **(fact)** These lists are candidates, not orders. Cut where the joint can hide: collar, cuff, belt, edge of armour, glove, wrapping, boot. Not across bare skin or one piece of cloth: that seam opens as soon as the limb bends.
- **Same part several times (left and right, feathers, legs, spikes, wheels): generate ONE, copy it. Details that differ: generate that one again.** Mark it in the list of parts of step 3: "feather, long, x12". `part-by-part.md`, "Repeated parts".
- **Compatible proportions**: before generating, write the size of each part as a fraction of the total height. **(fact)** Every part comes out about 2 units high, whatever it is: that table is what puts it back to scale.

## C. Restoring the picture of a part
**First choice since 2026-12-24: FLUX 3 then Z-Image at 0.30, on the PC, without quota: `images.md`.** The rules below stay true for every AI; the request in quotes is for Gemini, on a PC without them (the local ones: white background, and the whole photo when something is hidden).
The picture becomes better, never different: sharper, more detail, clear contours, less noise, same proportions, colours, materials and style, nothing invented. The raw crop never goes to Hunyuan3D.
Files in one staging folder: `reference.png` (whole picture) and `crop_big.png` (the part, enlarged to 1024 x 1024). `agy-rescue`, `gemini-4-neon-medium`. Prompt that worked:
> "Look at two images: reference.png is a whole character. crop_big.png is a blurry enlargement of one part of it: [the part]. Make a RESTORED version of crop_big.png: exactly the same picture, only sharp and detailed. Rules. Same framing: every contour stays at the same place in the image, same pose, same angle, same proportions, same thickness, same number of [fingers, strips, spikes]. Same colours and same painted style as the reference. Do not add, remove, restyle, beautify or invent anything. Sharpen the contours, make the limits between [the elements] clearly readable, remove blur and noise. Remove [the neighbouring part], so that the part ends with [the clean edge]. Plain light grey background, flat even neutral white light, no coloured reflection, no cast shadow, no highlight, no text. Square image, highest resolution you can make. Save it as [name].png in the current folder and print its absolute path. Do not create or change any other file and do not run anything else."

- Several views of the part: give them all, and say which side each one is.
- Claude checks before/after side by side: contours, number of elements, colours. Anything added, moved or restyled = refused. Then **the user judges** (SKILL.md, hard rules).
- Measured once, forearm and hand of the fighter, 200 px in the picture: 95 % of the contour within 0.5 % of the width, colours within 6 levels of 255, edges 6 times sharper, same strips and same fingers. One picture proves the method possible, not reliable: check every time.
- The part is hidden behind something: there is nothing to restore, have it redrawn (`part-by-part.md` step 4).
- **The image quota of Gemini is small**: it ran out during this very test, for 90 hours. One picture per part, the most important part first, no spare versions. Quota gone: tell the user at once and give them the prompts, ready to copy, with the reference to attach: they made the three feathers that way (2026-12-23) and it worked at the first try. Do not replace the picture by the raw crop.

## D. Checking a generated part
`qa/views.py -- part.glb sheet.png crop.png restored.png` (Blender, 4 s): front, three-quarter, profile, back and top, in colour and in clay, under the pictures. Look at it, add `closeup.py` for small details, then send it to agy (checkpoint 3) with this list: silhouette, proportions, general shape, relative size of its elements, characteristic details, colours, materials, nothing missing, nothing invented, sides that agree with each other. A useful answer names the gap: "head too big, shoulders too narrow, spikes missing".
Not faithful enough, in this order: better picture; other seed or settings; other cut, or Blender. Still the same gap after 2 tries = change the method (stall rule in `ask-agy.md`), not a third try. Do not assemble while an essential part has an important error.

## E. Checking the assembly
- Everything: position, orientation and relative size of each part, joints closed, no visible gap, nothing going through something else, same material = same look, overall silhouette.
- Character: head in line with the neck, height of the shoulders, length of the arms, place of the hands, pelvis level, length of the legs, feet flat on the ground.
- Mechanical: each part is really connected, each axis goes through its hinge, wheels touch the ground, moving parts have room to move.
`views.py` on the whole model with the original pictures, then the scored judge (`ask-agy.md`). A defect found here is corrected in the part that causes it.

## F. Which tool rigs and animates what
| Subject | Skeleton | Movement |
|---|---|---|
| Humanoid | our rules, arms from UniRig | Kimodo |
| Robot in human shape, full armour | rigid pieces, one bone each. **(fact)** UniRig places the joints well (one robot tried) but its weights crumple the plates | Kimodo |
| Animal, bird | UniRig | `walk_any.py`; flight: copy `fly_toucan.py`; run, attack, idle by hand |
| Dragon, fantasy creature | UniRig (one four-legged dragon tried: legs, toes, tail and neck right, no bone in the jaw: add it); wings only tried on a bird, check them one by one | same; `walk_any.py` keeps the tail off the ground |
| Insect | rigid pieces | procedural |
| Vehicle, mechanism | one bone per moving part | procedural |
| Nothing moves | none | none |

**(fact) Kimodo only knows human movements.** It cannot make a dragon fly or a dog run: say it to the user instead of trying.
- Before the rig: parts assembled, geometry clean, proportions right, moving elements listed, joints without defects.
- After the rig, in several poses: abnormal deformation, parts coming off, parts crossing, misplaced joints, bad weights. Correct the structure before animating.
- After the animation: fluid, coherent joints, no excessive deformation, nothing coming off, body and feet stable.
