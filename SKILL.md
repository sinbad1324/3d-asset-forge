---
name: 3d-asset-forge
description: General pipeline to turn any request (text, photo, sketch, existing mesh) into a game-ready 3D asset on the user's own PC: rigid objects, mechanical props, creatures, insects, humanoids. Claude orchestrates and does the mesh/rig/animation work; Gemini (agy Neon) designs, critiques at EVERY checkpoint (mandatory), and TAKES OVER the rigging when Claude struggles; local Hunyuan3D 2.1 generates PART BY PART at max settings and Claude assembles the parts; local Kimodo animates humanoids only. Use for any "génère-moi ça en 3D", "rig-le", "anime-le", "colorie/recolore le modèle", "parts glued together", stretched skin weights, or a rig/colour that must be verified before showing it. Roblox export is optional.
---

# 3d-asset-forge

Replaces `creature-3d-pipeline` and `insect-rigging-pipeline`. Every script used by the routes is run by `scripts/smoke_test.py` (see "Pre-flight"). **Humanoid job: read `references/case-knight.md` first.**

## RULE 1: ask agy for its opinion, all the time
The user asked for this more than once, because Claude keeps working alone. **At every checkpoint, send agy the pictures and numbers and ask what is wrong, BEFORE going on.** Asking agy for an image does not count as asking for an opinion.
- Create one todo per checkpoint at the start of the job, so that none is forgotten.
- Run the call in the background and keep working: it costs no time.
- Also ask whenever you hesitate, cannot explain a defect, or are about to try a second fix for the same defect.
- The final report lists each call: checkpoint, advice, what was done. An empty list = the job is not finished.
Table of checkpoints and ready-to-copy prompt: `references/ask-agy.md`.

## Roles
| Who | Does |
|---|---|
| **Claude Opus 5.6 (chef)** | Orchestrates, talks to the user. Mesh, rig, joints, skinning, colouring, non-humanoid animation, ALL verification. Chooses Hunyuan3D/Kimodo settings, looks at every result, re-runs when bad. |
| **agy Neon** | Designer (reference images, textures, palette), **critic at EVERY checkpoint**, rigging/colouring rescuer. Never decides alone. |
| **agy-lead (Carbon high)** | Plan and final review of big jobs (3+ phases or 5+ files touched); diagnosis when the rescue also fails. |
| **Hunyuan3D 2.1** | THE generator (chosen by the user over TRELLIS.2). Image to textured mesh, one part at a time; P3-SAM segmentation. `references/hunyuan3d.md`. |
| **Kimodo** | Text to motion, HUMANOIDS ONLY. |
| **Codex** | Mechanical chunks only (renames, format conversions); one read-only pass on a new script. Optional. |

The chef is **Claude Opus 5.6**: run this skill from an Opus 5.6 session (`/model`), not Opus 5.5 or Sonnet.

GPU: Hunyuan3D and Kimodo NEVER run at the same time (16 GB). Check `nvidia-smi` before either.

## Calling agy (exact)
Models: `gemini-4-neon-medium` (default critique), `gemini-4-neon-high` (rig, QA, colour, rescue), `gemini-4-carbon-high` (lead/diagnosis), `gemini-4-neon-low` (images).
Command (via the `agy-rescue` / `agy-lead` agents): `agy -p "<prompt>" --model <model> --output-format text [--add-dir <staging>]`. Measured: images 1.5-3 min; allow up to 15 min for long critiques. Run in the background; `--print-timeout` needs a unit and defaults to 0 (wait): omit it or give `900s`+. `--continue` only to resume the same conversation.
**agy cannot write files without `--dangerously-skip-permissions`, which is forbidden here (except image saving).** So agy returns code/patches as text; Claude saves them, runs them, and runs the QA gate. Only if the user explicitly allows unattended writing may agy write, and only inside a dedicated work folder.
**Privacy:** copy renders/files to a staging folder (`C:\Users\Public\3d_staging\<job>`), refer to them by relative path, never send paths containing the user's name, email or account.
Give each agy call a fresh context: the critic must not be the same session that made the images.

## Checkpoints
The 8 checkpoints, what to send and what to ask: `references/ask-agy.md`. Read it at the start of every job.

## Takeover rules
An "attempt" = one fix followed by a re-run of the QA gate or re-render.
- **Rigging, P3-SAM segmentation, retargeting:** same defect after 2 attempts, or 2 attempts with no measurable improvement, or the user reports a defect Claude had not seen (then fix it, ask agy what else is wrong, and only then show the result). agy Neon high gets the brief: goal, current script, QA numbers, renders, `references/rigging.md` mistakes. It returns the code; Claude saves it, runs the QA gate and judges.
- **Colouring:** same rule after 2 passes.
- agy fails twice: `agy-lead` diagnoses, Claude applies, and tell the user plainly.

## Phases
Entry points: text only = 0; user photo = 0 then 2 (skip agy image creation but still check it); existing mesh = 3; already rigged = 5 or 6.
0. **Brief**: object class, route (`references/routes.md`), target engine, triangle budget, clips needed, licence limits (Hunyuan: no rights in EU/UK/South Korea, commercial under 1M monthly users; Kimodo: NVIDIA + Llama 3 terms).
1. **Design** (agy): multi-view references (face, profile, back, top), palette. Claude checks them.
2. **Generate** (Hunyuan3D, read `references/hunyuan3d.md` first; `scripts/generate/generate.py`). **Default = part by part, then Claude assembles in Blender**; one piece only for simple compact props (humanoid: head ALWAYS separate; torso, armour, hands when they carry many details). BEFORE generating: detail inventory, then a route per detail (own part / Blender / texture / keep) and a cutting plan reviewed by agy: `references/part-by-part.md`. Check close-ups of small details, textured and clay, before going on.
3. **Analyse**: normalise the mesh (centre, ground at Z=0, correct axes and scale, apply transforms), `blender-asset-qa` check, P3-SAM split if parts must be separate (runs on the grey `*_shape.glb`; `p3sam_transfer.py` carries labels to the textured mesh: verify UVs and PBR maps survive).
4. **Rig + joints**: `references/rigging.md`. Load `blender-character-rigging`, `blender-rigging`, `atlas-3d-rigging`. **Run the rig QA gate here (before colour and animation).**
5. **Colour**: `references/coloring.md`. Load `atlas-3d-texturing`.
6. **Animate**: non-humanoid = procedural (analytic IK, gait, springs; `blender-animation`). Humanoid = Kimodo then `rig_humanoid.py`, several clips in one file (`references/humanoid-kimodo.md`); joint limits are not applied there, so check the poses.
7. **Final QA gate** (mandatory): numbers + contact sheet Claude LOOKS at, both sides, back and close-up. Humanoid: `stretch_test.py` (with `chin=`), `check_walk.py`, `anim_shots.py` with animated face close-ups. Insects: `scripts/qa/qa_gate.py` and `scripts/viewer/test_limits.mjs`. Smoke-test the viewer. Nothing shown to the user before it passes.
8. **Deliver**: the user often follows from their phone: `viewer/pack_viewer.py light.glb index.html` = one page with the model inside, sent as a PRIVATE artifact, tested ALONE in an empty folder with `phone_shot.mjs`, plus a GIF. Before updating a page, look at who can see it: if the user made it public, ask first. On the PC: offline viewer. List the files with full paths.
9. **Roblox export: OPTIONAL**, only when asked (`references/roblox-export.md`).

## Pre-flight (first use of this skill)
`python scripts/smoke_test.py <empty work dir> [test name ...]`: 15 checks in parallel, about 1 min, CPU only, works on copies. Run it at the first use, after ANY script or profile change, and before a release. Three of them must REFUSE a bad model (stretched ant, skirt through the legs, floor disc): a test that never fails proves nothing. Tools: Blender `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`; Hunyuan3D `~/Documents/hunyuan3d` (venv `.venv\Scripts\python.exe`, use `-I` for scripts reading downloaded data); Kimodo `~/Documents/kimodo` (PowerShell, `VULKAN_SDK=C:\VulkanSDK\1.4.370.0`); `.sh` scripts run in Git Bash. If a listed Roblox/Blender skill is missing, say so and use `references/` alone.

## Hard rules
- Complex objects are generated part by part and assembled by Claude. Never judge a model from a full view: close-ups, textured and clay, against the reference.
- Never claim a rig or colour works without verifying it yourself; "looks good" from any model (Gemini included) is not verification. Report real numbers and what is unverified.
- Blender exits with code 0 even when a script crashes: always pass `--python-exit-code 1` BEFORE `--python`, and read the file back.
- Never widen a test limit to make a result pass: fix the model, or show the user the number and why the limit moved.
- Rigid pieces beat soft skinning for insects and mechanical objects. Hunyuan3D cannot output separate parts: segment afterwards.
- For rigged assets, joint limits are enforced every frame in the viewer, not only in the spec.
- Reply in French, short; end with what was skipped and the key risk.
- Ask before downloads, accounts, spending credits.

## Files
`references/`: ask-agy, case-knight, routes, hunyuan3d, part-by-part, rigging, coloring, gpu-settings, humanoid-kimodo, roblox-export. `scripts/`: generate, assemble, rig, anim, qa, color, export, viewer. `profiles/`: ant, mantis, dragonfly, chevalier_humanoid (many parts, armour, skirt), combattant_humanoid (body in one piece + separate head).
Main scripts: `smoke_test.py` (checks everything), `generate/generate.py` (image to part), `color/bake_normal.py` (relief lost by the 40k cut), `assemble/attach_head.py` (separate head on a one-piece body), `assemble/split_coat.py` (coat, trousers and bare arms cut apart: do it BEFORE touching any weight), `assemble/build_knight.py` (example with reusable helpers), `export/lighten.py` (triangle and texture budget), `rig/find_joints.py` (first guess of the joints), `rig/rig_humanoid.py` (rig, skirt, armour, Kimodo clips), `export/roblox_character.py` (one mesh, one atlas, FBX per clip), `qa/closeup.py` (static close-ups), `qa/anim_shots.py` (animated, can follow a bone), `qa/stretch_test.py` (skin stretch, thighs through the skirt, hands inside the body, all clips + hard poses), `qa/check_walk.py` (feet, loop), `viewer/pack_viewer.py` (page + model in one file) + `viewer/phone_shot.mjs`. Each one has its usage in its first lines.
