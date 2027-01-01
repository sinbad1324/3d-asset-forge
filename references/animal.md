# An animal with continuous skin (dragon, lizard, dinosaur, big cat...)

Read this first for every animal. Learnt on a dragon (2026-12-24), the first one the user accepted: "J'aime bien, je valide 7/10". Example profile: `profiles/dragon_animal.json`.

## The idea
**One body for the shape and the palette, details added over the whole of it at once, only the head apart.**
| Tried | What the user said | Why |
|---|---|---|
| Everything in one block, blue light in the picture | "homogeneous but not very detailed" | one budget for everything: melted face, blurred scales, blue painted in |
| Seven parts, each one good alone | "looks like nothing: each part is detailed but they have no relation with each other, even the colour" | each generation chooses its own light, colour, scale size and thickness; a skin joint (shoulder, hip, root of the tail) cannot hide |
| One body + scales and claws by script + detailed head | accepted | the parts share one shape and one palette, the face keeps its own budget |

Cut only where the eye expects an edge: head behind the jaw, horns, claws, wings, armour, clothes.

## The steps
Generation 10 min on the author's PC, scripts under 1 min, plus the looks and corrections.
1. **Picture of the whole animal** (`images.md`, "The same subject, one thing changed"): neutral light, three-quarter front, legs apart, nothing cropped. The user accepts it.
2. **Head apart**: its own picture, its own generation, accepted alone. By hand, no script yet: turn it to +X, about 2 units long; round the back of its skull and paint it like the neck; warm its grey skin to the palette of the body, only after step 4 when that palette is known.
3. **Whole animal in one generation**: `generate/generate.py picture.png parts whole`. When `whole_shape.glb` is written, look at it from seven sides while the colours are being made: legs, toes, tail, belly. Bad shape = other seed, before any other work.
4. **Skin**: copy `profiles/dragon_animal.json`, change its numbers, then
   `<python of Hunyuan3D> scripts/color/animal_skin.py parts/whole.glb parts/skin my_animal.json`
   It keeps the palette of the model, removes its half-painted scales, puts one pattern in colour and relief, and finds the claws. It refuses a model without colours, a missing foot, a wrong number of claws. It needs Blender (variable `BLENDER` when it is not in the usual folder) and calls `color/thickness.py`.
   **Striped, spotted or pale animal: not made for it yet.** The palette is smoothed over the skin, so stripes would blur, and every pale zone (brightness over 0.42, saturation under 0.5) gets no scales. Change `cream` and `base` in the script, or keep the colours of the generator.
5. **Assembly** (Blender, no window):
   `blender -b --factory-startup --python-exit-code 1 --python scripts/assemble/animal_build.py -- parts/whole.glb parts/skin animal.glb my_animal.json head.glb`
   Longer neck, old head cut off with its horns, new head, one curved claw per toe. Without `head.glb` the generated head stays.
6. **Look, correct the numbers, again**: same angle as the picture, profile, front, back, and close: jaw and throat, nape, foot. Then ask agy, then the user.
7. Rig and walk: `unirig.md`. NOT done yet on an animal made this way (the head and the claws are separate objects).

## The profile, number by number
Unit = height of the generated model, ground at 0, looks at +X. **To measure**: run steps 4 and 5 once without `head.glb`, load `animal.glb` in a Blender script and print the box of slices along x and z (feet, neck, jaw); the file is already in this frame, neck lengthened.
| Key | Meaning | How to find it |
|---|---|---|
| `front` | where the generated model looks, in degrees, Blender axes | -90 for the dragon; wrong = "no feet" |
| `scale_by_height`, `scale_by_length` | distance between two scales, by height then multiplied by a factor along the length | medium on back and thighs, small on neck, feet, tail. 0.021 = 6600 scales |
| `leg` | beyond these x and y it is a leg, not a spike | a toe is thin like a spike |
| `foot`, `claws` | zone of the feet, number of claws expected | the tail lies on the ground too: `x_min` leaves it out |
| `neck` | how much it is raised, between which heights | compare the silhouettes at the same angle |
| `cut` | plane that removes the old head, and a ceiling | `at`, `top`: AFTER the neck was raised. The side `normal` points to is removed. The edge must end INSIDE the new jaw: look at the throat |
| `head` | `size` multiplies `head.glb` (2 units long x 0.160 = 0.32 of the height, jaw spikes included); `pitch` = degrees nose down; `neck_in_head` = the point of `head.glb` where the neck enters, in its own units; `at` = where that point goes, after the neck was raised | length and pitch measured on the picture |
| `claw` | length, radius at the foot, colour (linear, 0 to 1) | compare one foot with the picture |

## Mistakes made, not to repeat
| Mistake | Seen as | Do |
|---|---|---|
| Hours of retouching on parts before seeing them together | the puzzle was refused in one word | assemble rough parts on the first day |
| Dark grooves between scales (50 % of the colour) | tortoise shell | 70 %, and the relief does the rest |
| Scales on spikes | rubber spikes | thickness test: a spike is much thinner than its surroundings |
| Claws painted on round toes | white blobs | a real curved cone, its foot inside the toe |
| Copying the spike of the back as a claw | flat blades | same cone for all claws |
| Steep cut of the neck | the first belly plates were gone | cut close to the jaw, add the ceiling `top` |
| Spikes of the old neck through the new jaw | red dot in the cream | lower `top` |
| Back of the separate head flat and grey | a mask from behind | round it, paint it with the colour of the neck |
| Head greyer than the body | two animals | warm ONLY the grey skin of the head; keep eye, teeth and horns the user accepted |
| Sharpening blunt spikes by pulling their points | crumpled leaves: 218 "tips" found for about 40 spikes | not solved; do not ship. To try: a cone on each spike, as for the claws |
| Stretching the neck through its spikes | first one lump, then two long threads | move a spike in one piece with its foot: tried once together with the sharpening above, not judged alone |

## A long body made by code (Chinese dragon, snake), head and legs apart
Learnt on the ink dragon of 2027-01-01, accepted after two refusals of the joins ("the join is not smooth", "bad join"). The body is a tube that follows a path; only the head and ONE leg are generated.
| Defect | Cause | What worked |
|---|---|---|
| Black hole, broken line at the neck | head from one picture, its neck cut off, then stuck on | head generated **with its neck, four pictures**. Delete the cap of the neck, make its end round at the radius of the body, then narrow it (x1.05 to x0.78) so that it slides UNDER the skin of the tube. The two overlap: the tube starts a little before the end of the neck, hidden inside it while the neck is wider, and comes out where the neck becomes thinner |
| Join hidden with rows of hair | hiding is not joining | remove them once the real join is made |
| Head grey, body black | two sources, two blacks | measure the median colour of the bare neck, give it to the body; halve the light greys of the hair |
| Smooth neck, scaled body | two skins | one skin drawn by script, repeating without a seam, then **the skin of the body painted on the neck and the shoulders too**: for each point of their picture, distance behind the head and angle around the axis give the same place in the skin of the body. Scales and veins cross the join, which can no longer be seen. Same number of repeats on both, checked by an assert |
| Veins that draw a mirror on the back | both flanks use the same half of the skin | no vein near the line of the back; the scales alone hide the mirror, the crest covers the line |
| Legs planted like sticks | as thick at the top as at the knee | widen the top third (x1.55 across, x2 along the body) and sink it in the flank |
| Angular bends, fake "cap" behind the head | the path turned tighter than the body is wide, with hidden corners (a `max` or a `clip` in its formula) | smooth formula, and a check: smallest radius of the path > 1.6 x radius of the body |
| "The colours are not vivid enough" | gold darkened by shadow, pink veins | saturate only what is already coloured (gold, eyes, mouth), teeth and black untouched, a little light of its own on the gold |
Show the page only after the 4 close views: front three-quarter, behind, and two from above. The defects of the joins are seen from above and behind, never from the front.

## Still not good on the accepted dragon
Spikes a little blunt; 2 or 3 spikes on the neck instead of about 6; blotches under the tip of the tail; scales are flat cells with relief, not overlapping ones; the sides not shown by the picture are guessed.
Gemini Neon, before the longer neck and bigger claws: coherence 7/10, detail 6.5/10. It asked to erase the ribs: refused, they are on the picture.
