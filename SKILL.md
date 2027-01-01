---
name: 3d-asset-forge
description: General pipeline to turn any request (text, photo, sketch, existing mesh) into a game-ready 3D asset on the user's own PC: rigid objects, mechanical props, creatures, insects, humanoids. Claude orchestrates and does the mesh/rig/animation work; Gemini (agy Neon) designs, WRITES THE CUTTING PLAN AND JOINS THE LIMBS (Claude and Codex check both), critiques at EVERY checkpoint (mandatory), and TAKES OVER the rigging when Claude struggles; local Pixal3D (first choice) and Hunyuan3D 2.1 (simple weapons, compact animals) generate PART BY PART; local UniRig finds the skeleton of animals and the arms of humanoids; local Kimodo animates humanoids only. Use for any "génère-moi ça en 3D", "rig-le", "anime-le", "colorie/recolore le modèle", "parts glued together", stretched skin weights, or a rig/colour that must be verified before showing it. Roblox export is optional.
---

# 3d-asset-forge

Replaces `creature-3d-pipeline` and `insect-rigging-pipeline`. On the author's PC `scripts/smoke_test.py` runs the scripts of the routes (see "Pre-flight"), except the ones that need the GPU, `build_knight.py` and `swap_head.py`. **Humanoid job: read `references/case-knight.md` first. Animal: `references/animal.md`.**

## RULE 0, BEFORE ANYTHING ELSE: one picture or four?
**The user begged for this rule to be kept every time (2027-01-01).** For EACH part, before making its picture, decide the number, write it in the notebook (`job.py note`) and TELL the user which and why.
| The part | Pictures |
|---|---|
| Head, body, whole character or animal, statue, mask, bust | **4** |
| Anything seen from the side or from behind | **4** |
| Anything whose join stays visible (neck, torso, tail): draw it WITH a stretch of what it is joined to | **4** |
| Claw, hand, weapon, small part, leg whose root is sunk in the body | **1** |
| Drum, wheel, ring, tube: made by script in Blender. Feather, leaf: cut out of its picture | none to generate |
| You hesitate | **4** |

Four = front, left, back, right: same object, same scale, same height (`--views left.png back.png right.png`, Pixal3D only: Hunyuan3D takes one). One = `--one-picture "why one is enough"`: a true reason, never words to get past the check. The result of one picture shows an invented back, a hole or a broken join: do not patch it, make the part again with four. Details: `references/pixal3d.md`.

## START HERE, every session
0. First time on this PC: `python scripts/doctor.py`; something missing: `INSTALL.md`. Never worked on this project: `PROJECT.md` (state, decisions, what is next).
1. `python scripts/job.py list`. An unfinished job? `job.py next <folder>`: read its notes, go on at that step.
2. New request: `python scripts/job.py new <folder> "<request>"`, then one step at a time: do it, `job.py done <folder> <step> "<proof>"`. It refuses to jump ahead; a step that does not apply is skipped with its reason.
3. `job.py note` for every decision, seed, file and link. After a compaction or in another session, THIS FILE IS THE MEMORY, not the conversation.
**The 18 steps of `job.py` are THE order to follow.** The rest of the documents explains them: the 16 steps of `references/reconstruction.md` are the author's method (how to do steps 2 to 14 and 18), the phases below say which tool and which file.

## RULE 1: ask agy for its opinion, all the time
**"Very, very, very important" (the user, 2026-12-23). Why: the chef makes mistakes and does not see its own; another AI, with a fresh eye, finds them and can correct them.** The user asked for this more than once, because Claude keeps working alone. **At every checkpoint, send agy the pictures and numbers and ask what is wrong, BEFORE going on.** Asking agy for an image does not count as asking for an opinion.
- Create one todo per checkpoint at the start of the job, so that none is forgotten.
- Run the call in the background and work meanwhile on what does NOT depend on the answer; the step itself waits for it.
- Also ask whenever you hesitate, cannot explain a defect, or are about to try a second fix for the same defect.
- The advice is not an order either: check it with a measure or a picture, apply what is right, say why the rest is refused. They are wrong too (Gemini once claimed that a giraffe had no hoof joints; it has).
- They may correct, not only criticise: after two failed attempts, the other AI writes the fix ("Takeover rules").
- Gemini's quota is empty: ask ANOTHER AI at once (Codex to read files and find contradictions, a sub-agent with a fresh context for pictures: same family as the chef, so weaker, say so), and Gemini again when it is back. Never "nobody answered, so I go on alone" without telling the user.
- `job.py` refuses to tick steps 4, 5, 8, 9, 11, 12, 14 and 16 when the proof does not name the AI that was asked and what it said, and 4 and 9 when it does not name the CHECKER (Codex, or a sub-agent) (they hold the 8 checkpoints: step 12 holds two, steps 9 and 11 share one). A small prop: skip the steps that do not apply, with the reason.
- The final report lists each call: checkpoint, advice, what was done. An empty list = the job is not finished.
Table of checkpoints and ready-to-copy prompt: `references/ask-agy.md`.

## RULE 2: what the user taught, to tick BEFORE showing them anything
Each line was learned because the USER saw the problem first. Make one todo per line that applies; a line without its proof is not done.
| # | Rule | Proof |
|---|---|---|
| 1 | **The original picture is next to the model.** Say what is NOT faithful without being asked: eyes, teeth, number of horns or fingers, colours, scales, claws | `qa/views.py` sheet with the picture, looked at line by line |
| 2 | **The head is made apart for everything that has a face**, animals and dragons included. In one block the leopard lost its eyes, the dragon its eye, teeth and one horn | a close-up of the face, textured and clay |
| 3 | **Never show a white model**: it is coloured first, unless they asked for the shape only | the textured render |
| 4 | **Light painted in the picture becomes paint on the model** (blue reflections gave a blue dragon). The picture must have flat neutral light, no coloured reflection | the picture, checked before generating; colours compared after |
| 5 | **A part that repeats is made once, then copied**; other details = a new one | the parts list with the number of copies |
| 6 | **A flat part is cut out of its picture**, not generated (feather, leaf, petal) | `feather_atlas.py` |
| 7 | **An animal's legs fold forward and back only**; a bird that walks has its wings folded | pictures of the walk from the FRONT and from the side, `check_creature_walk.py` PASS |
| 8 | **They judge every picture made by an AI, local or Gemini, before any 3D.** No picture AI on this PC and no quota: give them prompts ready to copy, they make the pictures themselves; a picture they send for that is accepted | their yes, or their own picture |
| 9 | **They are on their phone**: one private page, updated at the SAME link, tested at phone size; say what changed and what is still bad | the link (no tool to publish: the path of the page) |
| 10 | **A defect they report becomes an automatic check** that refuses the old version, and a line in `references/` | the new test in `smoke_test.py` |
| 11 | **One animal, not a puzzle**: same palette, same scales, joints that flow. Assemble early, look at the whole before retouching a part | the whole at the angle of the picture, plus a view from behind (`references/animal.md`) |
| 12 | **RULE 0 was followed for every part** ("you never respect this rule", dragon of 2027-01-01) | the number of pictures and the reason of each part, in step 5 of `job.py`; `pixal.py` refuses without it |

## Roles
| Who | Does |
|---|---|
| **Claude Opus 5.6 (chef)** | Orchestrates, talks to the user. Mesh, rig, skinning, colouring, non-humanoid animation, ALL verification. Runs the scripts of agy and **checks its cutting plan and its joins, with Codex**; writes them only when agy cannot (Takeover rules). Chooses Pixal3D/Hunyuan3D/Kimodo settings, looks at every result, re-runs when bad. |
| **FLUX 3 and Z-Image** | The pictures, on this PC, without quota: FLUX 3 isolates or completes a part of the photo, then Z-Image at 0.30 adds relief. `references/images.md`, `scripts/images/picture.py`. |
| **agy Neon** | **Writes the CUTTING PLAN and the JOINS (limbs, head, hands put on the body)**: the author finds it better than Claude at both (2026-12-26). Designer (palette, textures; pictures when the local AIs are missing), **critic at EVERY checkpoint**, rigging/colouring rescuer. Never decides alone. How: `references/part-by-part.md`, "Who plans, who joins, who checks". |
| **agy-lead (Carbon medium)** | Plan and final review of big jobs (3+ phases or 5+ files touched); diagnosis when the rescue also fails. |
| **Pixal3D** | FIRST generator: characters, statues, hands, cloth, plants, furniture, thin parts (blind test with the author, 2026-12-25: 13 to 7, 4 equal). One picture or four views to a textured part, 1 to 4 min. `references/pixal3d.md`. |
| **Hunyuan3D 2.1** | Generator of simple weapons (axe, sword) and round compact animals (turtle, owl), of a chest with straight metal bands, and of any part that Pixal3D misses twice. Important object or doubt: make both, the user chooses blind. P3-SAM segmentation. `references/hunyuan3d.md`. |
| **UniRig** | Automatic skeleton: whole rig for animals, arm joints only for humanoids, never for insects or blocky characters. `references/unirig.md`. |
| **Kimodo** | Text to motion, HUMANOIDS ONLY. |
| **Codex** | **Checks, with Claude, the cutting plan and the joins made by agy.** Second critic of the pictures, next to Gemini (`ask-agy.md`, last lines: it sees well, it counts badly); mechanical chunks (renames, format conversions); one read-only pass on a new script. Missing or out of quota: a sub-agent with a fresh context checks instead, and the user is told. |

The chef is **Claude Opus 5.6** in the author's sessions (`/model`), not Opus 5.5 or Sonnet. On someone else's PC the AI that opened this folder is the chef: it does what is written "Claude" here, and asks an AI of ANOTHER family where "agy" is written: the command below, or `claude -p`, or `codex exec`. None is installed: give the user the question and the pictures to paste into another AI, and wait for the answer.

Blender works WITHOUT its window (`blender -b --python script.py`): never open the window on the user's PC unless they ask (the author said no, 2026-12-24). They never see it run, so say what it did: assembly, retouches, colours, renders, rig, walk.

GPU: Pixal3D, Hunyuan3D, UniRig, Kimodo, P3-SAM and `picture.py` NEVER run at the same time (16 GB). Check `nvidia-smi` before each: another session may be using the card.
**These AIs can also run on the user's Google Colab machine** (optional): if the skill `forge3d-colab` is installed, load it at the start of every job and before each AI call. It says when to use Colab instead of this PC and gives the command that replaces each script. Everything else in this file stays the same: steps, pictures judged by the user, checks.

## Calling agy (exact)
Models, ALWAYS medium (the user, 2026-12-23): `gemini-4-neon-medium` (critique, rig, QA, colour, rescue, images), `gemini-4-carbon-medium` (lead, diagnosis, final review).
Command (`agy-rescue` and `agy-lead` are personal agents of the author that only run it: missing, run it yourself in the background). Go INTO the staging folder first, `cd <staging>`: relative paths work and your own folder, which holds the user's name, is not sent. `agy -p "<prompt>" --model <model> --output-format text [--add-dir <staging>]`. Measured: images 1.5-3 min; long critiques up to 15 min, a whole version of this skill up to 30 min (Carbon). Scripts: two small files per call (six at once timed out). Run in the background; `--print-timeout` needs a unit and defaults to 0 (wait): omit it or give `900s`+. `--continue` only to resume the same conversation.
**agy only answers in text**: it returns code or patches, Claude saves them, runs them, and runs the QA gate. It can write files only with `--dangerously-skip-permissions`: never use it, with ONE exception, to save a picture, when the user has said yes to that (once per job is enough) and agy is started in an empty folder made for it. No yes: give the user the prompt, they make the picture.
**Privacy:** copy renders/files to a staging folder (`C:\Users\Public\3d_staging\<job>`), refer to them by relative path, never send paths containing the user's name, email or account. That folder can be read by every account of the PC: delete the job from it when it is over.
Give each agy call a fresh context: the critic must not be the same session that made the images.

## Checkpoints
The 8 checkpoints, what to send and what to ask: `references/ask-agy.md`. Read it at the start of every job.

## Takeover rules
An "attempt" = one fix followed by a re-run of the QA gate or re-render.
- **Rigging, P3-SAM segmentation, retargeting:** same defect after 2 attempts, or 2 attempts with no measurable improvement, or the user reports a defect Claude had not seen (then fix it, ask agy what else is wrong, and only then show the result). agy Neon medium gets the brief: goal, current script, QA numbers, renders, `references/rigging.md` mistakes. It returns the code; Claude saves it, runs the QA gate and judges.
- **Colouring:** same rule after 2 passes.
- agy fails twice: `agy-lead` diagnoses, Claude applies, and tell the user plainly.
- **Cutting plan and joins go the other way**: agy writes them from the first try. Refused twice by the check: `agy-lead`, then Claude. Quota empty: Claude. Tell the user each time.

## Phases
**Pictures given by the user, one or several: follow `references/reconstruction.md`, the user's own method in 16 steps** (analysis, cutting, pictures of the parts, generation, check of every part, assembly, rig, animation). It goes through the phases below.
Entry points: text only = 0; user photo = 0 then 1 (each part's picture is restored, not reinvented); existing mesh = 3; already rigged = 5 or 6.
0. **Brief**: object class, route (`references/routes.md`), target engine, triangle budget, clips needed, licence limits (Pixal3D: MIT, but its model page says "not allowed in the EU"; Hunyuan: no rights in EU/UK/South Korea, commercial under 1M monthly users; Kimodo: NVIDIA + Llama 3 terms).
1. **Design** (`references/images.md`: FLUX 3 then Z-Image on this PC; agy when they are missing, and as critic): the reference, its missing sides, one picture per part. Claude checks them, then **SHOWS EVERY IMAGE TO THE USER AND WAITS FOR THEIR VERDICT** (`SendUserFile` when this session has it, else the full path of the file; the author is often on a phone). No 3D generation from an image they have not accepted; a refused image is redone and shown again.
2. **Generate** (choose with the table of `references/pixal3d.md`. Organic: Pixal3D, `scripts/pixal3d/pixal.py` then `finish.py`. Straight hard edges: Hunyuan3D, `references/hunyuan3d.md`, `scripts/generate/generate.py`). Turned or geometric shapes (drum, wheel, ring): by script in Blender. **Default = part by part, then agy writes the join, Claude runs it in Blender and checks it with Codex**; one piece for simple compact props, and for the body of an animal whose skin is continuous: body, neck, legs and tail together (**`references/animal.md`**) (head ALWAYS separate, humanoid or animal; torso, armour, hands when they carry many details). BEFORE generating: detail inventory, then a route per detail (own part / Blender / texture / keep) and a cutting plan WRITTEN by agy, checked by Claude and Codex: `references/part-by-part.md`. Check each part from five sides (`qa/views.py`), then close-ups of small details, textured and clay, before going on. No assembly while an essential part has an important error.
3. **Analyse**: normalise the mesh (centre, ground at Z=0, correct axes and scale, apply transforms), `blender-asset-qa` check (skill missing: holes, loose pieces, flipped faces, UV, seen with `qa/views.py` in clay), P3-SAM split if parts must be separate (runs on the grey `*_shape.glb`; `p3sam_transfer.py` carries labels to the textured mesh: verify UVs and PBR maps survive).
4. **Rig + joints**: `references/rigging.md`; animals and arms of humanoids: `references/unirig.md`. Load `blender-character-rigging`, `blender-rigging`, `atlas-3d-rigging`. **Run the rig QA gate here (before the colour retouch and the animation).**
5. **Colour**: the generator already paints each part (step 10 of `job.py`, never show a white model); retouching with the scripts of `references/coloring.md` needs the skeleton, so it comes after step 12. Load `atlas-3d-texturing`.
6. **Animate**: non-humanoid = procedural (analytic IK, gait, springs; `blender-animation`); a neutral walk for any creature with legs: `anim/walk_any.py`. Humanoid = Kimodo then `rig_humanoid.py`, several clips in one file (`references/humanoid-kimodo.md`); joint limits are not applied there, so check the poses.
7. **Final QA gate** (mandatory): numbers + contact sheet Claude LOOKS at, both sides, back and close-up. Humanoid: `stretch_test.py` (with `chin=`), `check_walk.py`, `anim_shots.py` with animated face close-ups. Insects: `scripts/qa/qa_gate.py` and `scripts/viewer/test_limits.mjs`. Other creatures: `check_creature_walk.py`. Scored judge (`references/ask-agy.md`): once on a model assembled from parts, before and after on a model redone after a refusal. Smoke-test the viewer. Nothing shown to the user before it passes.
8. **Deliver**: the user often follows from their phone: `viewer/pack_viewer.py light.glb index.html` = one page with the model inside, sent as a PRIVATE artifact (no tool to publish: give the path of the page), tested ALONE in an empty folder with `phone_shot.mjs`, plus a GIF. Before updating a page, look at who can see it: if the user made it public, ask first. On the PC: offline viewer. List the files with full paths.
9. **Roblox export: OPTIONAL**, only when asked (`references/roblox-export.md`).
10. **Scenery around the model (cave, arena, island): not in this skill yet.** If the skill `roblox-map-builder` is installed, use it, for the user's own map only: its licence forbids sharing it or publishing a skill based on it, so nothing of it (text, script, example) may be copied here.

## Pre-flight (first use of this skill)
`python scripts/smoke_test.py <empty work dir> [test name ...]`: 28 checks in parallel, about 1 min on 32 threads (2 min on a small PC), CPU only, works on copies. Run it at the first use, after ANY script or profile change, and before a release. Six of them must REFUSE something bad (stretched ant, skirt through the legs, floor disc and flat board, giraffe taken for a humanoid, nine bad walks, a wrong animal profile): a test that never fails proves nothing. Tools: Blender `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`; Hunyuan3D `~/Documents/hunyuan3d` (venv `.venv\Scripts\python.exe`, use `-I` for scripts reading downloaded data); UniRig `~/Documents/unirig` (or `UNIRIG_DIR`; `scripts/unirig/install.sh`, 10 GB, ask first); Kimodo `~/Documents/kimodo` (PowerShell, `VULKAN_SDK=C:\VulkanSDK\1.4.370.0`); `.sh` scripts run in Git Bash. The skills named in the phases (`blender-*`, `atlas-3d-*`, `roblox-*`) are extra help that is not in this repository: missing, use `references/` alone and say so.

## Hard rules
- **No 3D before the user has judged the image.** Every picture made by an AI goes to them first, and only their yes starts the generation (their order, 2026-12-22).
- Complex objects are generated part by part and assembled by Claude. **Never cut the legs or the tail off an animal with continuous skin**: they come back as parts of different animals (`references/animal.md`). Never judge a model from a full view: close-ups, textured and clay, against the reference.
- **A part that repeats is generated ONCE, then copied** (feathers, legs, scales, spikes, teeth, wheels...). Only a part whose DETAILS differ gets a new generation (the user's order, 2026-12-23, "very important"): `references/part-by-part.md`, "Repeated parts".
- Never claim a rig or colour works without verifying it yourself; "looks good" from any model (Gemini included) is not verification. Report real numbers and what is unverified.
- Blender exits with code 0 even when a script crashes: always pass `--python-exit-code 1` BEFORE `--python`, and read the file back.
- Never widen a test limit to make a result pass: fix the model, or show the user the number and why the limit moved.
- Rigid pieces beat soft skinning for insects and mechanical objects. The generators cannot output separate parts: segment afterwards.
- Joint limits are enforced every frame in the insect viewer only (`viewer_main.js`). The page for the phone and the humanoids have none: look at the poses.
- Reply in the user's language, short (the author: French, often on a phone); end with what was skipped and the key risk.
- Ask before downloads, accounts, spending credits.

## Files
`references/`: reconstruction (the user's method, start here with pictures), animal (one body, head apart), images (which AI makes them, how to ask), ask-agy, case-knight, routes, pixal3d (which generator for what), hunyuan3d, part-by-part, rigging, coloring, gpu-settings, humanoid-kimodo, unirig, roblox-export. `scripts/`: images, generate, assemble, rig, unirig, anim, qa, color, export, viewer. `profiles/`: ant, mantis, dragonfly (`*_rig.json` = joints and bones, to copy for a new insect; `*_spec.json` = joint limits), dragon_animal (numbers of the accepted dragon), chevalier_humanoid (many parts, armour, skirt), combattant_humanoid (body in one piece + separate head).
Main scripts: `job.py` (steps and memory of a job), `doctor.py` (what is installed), `smoke_test.py` (checks everything), `images/picture.py` (pictures by FLUX 3 and Z-Image), `pixal3d/pixal.py` + `pixal3d/finish.py` (image to part, first choice), `generate/generate.py` (image to part, Hunyuan3D), `color/animal_skin.py` + `assemble/animal_build.py` (scales, palette, claws and head of a whole animal), `color/bake_normal.py` (relief lost by the 40k cut), `assemble/attach_head.py` (separate head on a one-piece body), `assemble/split_coat.py` (coat, trousers and bare arms cut apart: do it BEFORE touching any weight), `assemble/feather_atlas.py` (flat parts cut out of their pictures) + `assemble/refeather_toucan.py` and `anim/fly_toucan.py` (examples: rows of feathers, folded wings, flight), `assemble/build_knight.py` (example with reusable helpers), `export/lighten.py` (triangle and texture budget), `rig/find_joints.py` (first guess of the joints), `unirig/rig.sh` (automatic skeleton) + `rig/unirig_joints.py` (its arms into our profile), `anim/walk_any.py` (walk of any creature with legs) + `qa/check_creature_walk.py`, `qa/rig_check.py` (pictures of an unknown skeleton), `rig/rig_humanoid.py` (rig, skirt, armour, Kimodo clips), `export/roblox_character.py` (one mesh, one atlas, FBX per clip), `qa/views.py` (five sides next to the reference), `qa/closeup.py` (static close-ups), `qa/anim_shots.py` (animated, can follow a bone), `qa/stretch_test.py` (skin stretch, thighs through the skirt, hands inside the body, all clips + hard poses), `qa/check_walk.py` (feet, loop), `viewer/pack_viewer.py` (page + model in one file) + `viewer/phone_shot.mjs`. Each one has its usage in its first lines.
