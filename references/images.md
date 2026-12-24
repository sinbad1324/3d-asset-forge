# Pictures made on the PC, without quota

Two picture AIs, one tool: `scripts/images/picture.py` (installation: `INSTALL.md`, step 9). Since 2026-12-24 they come before Gemini for making pictures: no quota. Asked for by the author. They were not compared side by side with Gemini. **Gemini and Codex are the critics** (checkpoint 2 and last lines of `ask-agy.md`), and the user still judges every picture before any 3D (RULE 2, line 8).

## Commands
```
nvidia-smi                                                     nothing heavy on the card? (the tool refuses by itself when there is no room)
python scripts/images/picture.py jobs.json --check             the list is right; its first lines show how to write it
~/Documents/image_ai/.venv/Scripts/python.exe scripts/images/picture.py jobs.json
```
Run it from the folder of the pictures. Bad result: change the request first, then the `seed`; the same request with the same seed gives the same picture.
Then, for each picture: next to the photo and enlarged, corrected if needed, the parts to the critics (`ask-agy.md`), a sheet to the user. A picture the user has not accepted never goes to 3D.

## Which one
Seen on one to three tries each, mostly on the dragon: a starting point, not a law.
| You need | Use | Why (all compared on the author's PC) |
|---|---|---|
| One part of a photo, alone | FLUX 3 | it keeps the design and completes what was hidden (shoulder of a leg closed, neck rounded) |
| Something removed (the horns of a head, blue light) | FLUX 3 | the rest did not move |
| **A side the photo does not show** | FLUX 3 | the dragon seen in 3/4 was redrawn in profile, same animal. It is a good guess, not the truth: say it to the user. From behind it was less good: the end of the tail, pointing at the viewer, became a sort of head |
| **More relief on that part** (scales, grooves, skin) | then **Z-Image at 0.30** on FLUX 3's picture | see "The recipe" |
| An object or a creature from a text | FLUX 3 | plain background without shadow, as asked; Z-Image added a shadow and a second lock to a chest |
| A person from a text | Z-Image, try both | both gave ten good fingers; FLUX 3 added sleeves nobody asked for |
| A short sentence, in French or with a known name | Z-Image | it understood "un dragon de glace avec le pouvoir de Luffy", FLUX 3 did not (but a white background asked in French came grey). Better: the chef writes the full English description, then FLUX 3 does it very well |
| A text of the user with a famous character | either, and warn | the result can be too close to a protected character to be put in a game |

## The recipe: FLUX 3, then Z-Image at 0.30
The author looked at both and said: FLUX 3 is better for the body, Z-Image for the parts. Both are right: **FLUX 3 is faithful but smooth, Z-Image is rich but invents.** Alone at 0.45 on the photo it turned the cream snout brown, put spikes on the brow and scales on a smooth forearm. In this order they add up:
1. FLUX 3 makes the part: right shape, right colours, white background.
2. Z-Image redraws that picture at `strength` 0.30: same outline, same colours, sculpted scales and grooves. **0.45 invents again**; no other value was tried.
3. **Big plain parts (body, neck, torso): stop at step 1.** Z-Image invented a small black eye and warts on the empty end of the neck. The author had said it before anyone saw the eye: "pour le corp flux3 fait mieux".
4. In the text for Z-Image, name the PALE and SMOOTH zones ("plain light cream beige snout", "smooth forearm"): it darkens and scales what is not named.
5. Enlarge the result three times next to FLUX 3's picture before showing it: eyes, warts, extra spikes, darker colour. The eye was found by Gemini, not by the chef.

**In 3D (2026-12-24, head of the dragon)**: the best part of this skill so far; eye, tongue and every tooth separate, where the whole dragon in one piece had lost its eye and melted its teeth. Not compared with a head made from step 1 alone: nobody knows how much of it comes from step 2.

## How to ask
FLUX 3 wants a full description in English, 50 to 150 words, not an order of three words:
- Start with what the picture is: "Create an image showing only [the part] of [the subject] from the reference image, completely isolated from [the neighbours]".
- Then the inventory: shape, materials, colours, and the exact NUMBER of toes, claws, horns, teeth rows.
- What replaces the cut: "the hidden top of the shoulder is completed as a smooth closed rounded shape".
- To remove: "Remove ... Where it was, ... Everything else stays unchanged: ...".
- The end, always: "Pure white seamless background, soft even neutral studio light from all sides, no blue light, no coloured reflections, no cast shadow. Sharp clean silhouette. Keep the same design, proportions, colours, scale pattern and stylised 3D render style as the reference."
- **Almost right? Correct the picture itself**, do not start again from the photo: "Edit the reference image. Change only two places. First, ... Second, ... Everything else stays unchanged: ...". It removed a cream tip that looked like a muzzle, then every spike of the body and of the tail, and nothing else moved.
- **Repeated parts (rule of the author): remove them from the big part** the same way, and make one alone to copy: body and tail without spikes, plus one spike. Claws stay on the legs: they are big enough, three or four per foot.
- Name the joints of a limb: "a clearly bent knee pointing forward to the right, a heel joint pointing backward to the left, a lean shin". Without them the hind leg came out as a soft S, without a knee.
- Whole photo or enlarged crop as `image`? **Whole photo when something hidden must be completed** (leg, body, tail), **enlarged crop when the part is entirely visible** (head, horn): closer, and the blue light goes away more easily.
- The part fills 80 to 90 % of the picture, slight three-quarter view, limbs as in the photo.
- FLUX 3 takes up to ten pictures at once (photo and details for example): not tried here.
- For a part, give `size` [1024, 1024] (Hunyuan3D wants a square); without it the result keeps the proportions of the photo.

### The same subject, one thing changed (whole animal, 2026-12-24)
How the picture of the accepted dragon was made, 32 s per try, always from the last good picture:
1. **Take the coloured light out**: "Edit the reference image. The same complete dragon, same pose, same camera angle, same proportions: [inventory]. Change only the light: soft even neutral white studio light from all sides, no blue light, no coloured reflections, no cast shadow. The back, the thighs and the tail are warm reddish brown and dark brown scales, not blue. Pure white background. The whole dragon is visible, nothing cropped." The blue was gone at the first try, nothing else moved.
2. **"I don't like the legs"**: ask WHICH part, foot or leg, then send two or three clearly different versions on one sheet with a letter: "Change only the legs above the feet. [thighs, knees, shins]. Keep exactly the same feet, toes and claws, and keep everything else unchanged: [inventory]". The user answers with one letter. The first sheet changed feet and legs together, and was not what they meant.
3. Look at the picture enlarged: a small checker pattern had appeared under the belly, erased with a polygon. Erasing "everything grey" in a rectangle ate the leg behind.

Z-Image wants a description too, ending with "isolated on a plain pure white background, soft even neutral white studio light, no blue light, no shadow, clean sharp edges, richly detailed sculpted relief, stylised high quality 3D game asset render".

## What went wrong
- **Count on the PHOTO, zoomed in, before calling a picture wrong.** The hind foot came back with four claws, twice; the chef had asked for three and called it a mistake. The photo shows four.
- **A critic is checked on the photo too.** Gemini on the eight parts of the dragon: right about the invented eye, a tail too thin, a round spike where the photo has a flat blade; wrong about "one jaw spike too many" and "the copper ring does not exist". Zoom, then decide.
- **Measure the thickness on the photo and on the picture** (share of the height, same place): the neck of the dragon came back at 0.13 instead of 0.26. Three AIs and the chef had looked at it; one saw it. Asked for "thick, at its middle as wide as one quarter of the height of the whole object", it came right.
- **A long thin part laid flat fills a tenth of the picture** (the tail): ask for it on the diagonal, in slight three-quarter view, thick at the base. That second request worked at the first try.
- A leg stump stayed on the body when the request was "remove the legs". It worked when the request described the result: "one closed egg-shaped object without any limb, its left end is a simple rounded rump".
- "One claw alone" failed three times (ball, collar, straight cut). A claw, a tooth, a simple spike = a cone: model it in Blender.
- The neck came back shorter than on the photo: compare lengths with the photo, correct them at the assembly.
- FLUX 3 in the light "fp8" form gave washed-out colours; the full one (bf16) takes 12.9 GB of the card and is not better to the eye. The installed Q8 form looks the same as the full one on the few pictures compared by eye (mean difference 0.4 to 1.1 out of 255).
- Having the small text model rewrite a short French sentence: it invented a landscape, a crowd and a man. The chef writes the description.

## Measured (RTX 5070 Ti, 1024 x 1024)
| | Loading | From a text | From a picture | Card |
|---|---|---|---|---|
| FLUX 3 Image Klein, Q8, 16 steps | 15 s | 13 s | 32 s | 8.7 GB |
| Z-Image Turbo, 9 steps | 15 s | 17 s | 8 to 13 s | 12.2 GB |
Put all the pictures of a job in ONE list: the loading is paid once. A tool that is on the card (Hunyuan3D, UniRig, Kimodo, P3-SAM) must have finished.

## Others looked at (December 2026), not installed
Ming-Image 0.2 (MIT, above FLUX 3 in the ranking of Artificial Analysis for pictures from a text, 1094 against 1037; its "Layer" version cuts a character into layers): made for 80 GB cards, FLUX 3 already isolates the parts. Qwen-Image 2.1 and Fibo 2.0: not for commercial use. H3-Image: too big, and restricted by country. Z-Image-Edit: not published.
Licences: Z-Image Turbo Apache-2.0. **FLUX 3 Image Klein: FLUX Kommunity License**, pictures may be used in a game that earns money while the yearly revenue is under 5 million dollars; someone must look at them before they are published; say they are AI-made where the law asks for it; never use them to improve an AI of the same kind.
