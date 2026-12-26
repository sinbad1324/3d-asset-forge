# Ask agy: when, what to send, what to ask

The user insisted on this several times (Claude "asks for very little advice"). On the knight (2026-12-22) Claude asked agy for images only and for no opinion before the user complained, and the user then saw a stretched face that Claude had missed. Do not repeat that.

## The rule
- **An image request is not advice.** Both are needed.
- **Every checkpoint below = one agy call. Not optional, not "if there is time".** Do not start the next phase before the answer is read. Skip one only if the CLI is down or out of quota, and say so in the final report.
- **Launch it in the background and keep working** on something that does not depend on it: then it costs no waiting time.
- **Ask early, on a rough result.** Do not polish first and ask at the end.
- **Outside the checkpoints too:** ask as soon as you hesitate between two methods, see a defect you cannot explain, are about to try a second fix for the same defect, or are about to say "good" about something you only looked at once.
- **Send evidence, not a summary:** the reference image, close-ups at the same angle, the real numbers. Never write "I think it is good" in the prompt: it steers the answer.
- **agy advises, Claude verifies.** Check each point on the model before changing anything, and tell the user when you disagree with agy and why.
- **Keep a log** and put it in the final report, one line per call: checkpoint | main advice | what was done with it.

## The checkpoints
| # | When | Send | Ask |
|---|---|---|---|
| 1 | Cutting plan, before any generation: **agy WRITES it, Codex checks it** | reference, detail inventory, steps 2 and 3 of `part-by-part.md` | agy: write the plan. Codex: what is missing? What should be cut further, merged, or modelled in Blender? |
| 2 | Each part image, restored or redrawn, before using the GPU | reference, crop, new image | Differences in silhouette, length, proportions, hidden details? OK for a generator? |
| 3 | Each generated part | `qa/views.py` sheet (five sides, colour and clay, with the pictures) + close-ups | List of `reconstruction.md` section D: what is wrong, missing or invented? Regenerate or fix in Blender? |
| 4 | Assembly: **agy WRITES the joins, Codex checks them** (prompts below); then the whole | `views.py` of the whole; same angle as the reference, front, 3/4, back, close-ups of head, torso, hands, feet | List the 8 most visible differences, worst first, with a fix for each |
| 5 | Profile JSON, before rigging | measurements + JSON | Wrong pivots? Parts that will tear or poke through? |
| 6 | Rig | `stretch_test.py` numbers and pose pictures, FACE close-ups | Which joints fail, and which weights to change? |
| 7 | Animation | frames from 3 angles, animated face close-ups, `check_walk.py` numbers | What looks unnatural or deformed compared with the reference? |
| 8 | Before delivery | everything the user will see, at phone size | What will the user complain about first? |

Simple prop in one piece: 2, 4 and 8 are enough. Same defect after 2 fixes: agy takes over (SKILL.md, takeover rules).

## Scored judge: is the new version really closer to the reference?
Method taken from `dream-loop` (achimala, MIT; also installed as a skill, for games and web pages). Use it at checkpoint 4, and each time you redo a model that was refused: one score before, one after, same three pictures.
- Pictures in one folder: `target.png` (reference), `current_front.png` (same angle), `current_closeups.png` (`qa/closeup.py`: body, bust, face). Fresh context, `gemini-4-neon-medium` (the figures below were measured with `neon-high`), no word about which version it is.
> "Do not write files and do not run shell commands; look at the images and answer in text. You are judging how close a 3D model is to its target image. target.png is the target. current_front.png is the current 3D model from the front. current_closeups.png shows close-ups of the current 3D model. Ignore the background, the light and the image size. Score, fractional allowed: Shape (0-3): silhouette, proportions, place and size of every element. Colour (0-3): hue and brightness of every zone, patterns, limits between two colours. Surface (0-3): sharpness of the texture, folds, relief, small objects; nothing blurry, melted, plastic or smeared unless the target is. Details (0-1): everything else. Be nitpicky and precise. List every gap, worst first: where, what exactly gives the wrong impression, how to fix it on a 3D model (new generation of that part, mesh edit, texture edit). Do not sugarcoat. End with one line: TOTAL x/10 (shape a, colour b, surface c, details d)."
- **How far to trust it** (ONE character, two versions, three blind runs each): refused fighter 3.0, 3.2, 3.7; accepted fighter 4.7, 5.1, 5.3. Always the right order, but **a difference under 1 point is noise**, and it is severe: a model the user liked gets 5. Aim at progress, never at a fixed mark such as 8.
- The list of gaps matters more than the mark: the same ones came back in every run (fused fingers, stocky body, jagged colour at the armholes).
- **Stall rule: no gain of a full point in 2 rounds, or a gap you worked on is still named after 2 tries = stop retouching and change the method** (generate that part again, cut it out, model it by hand). Gaps you have not touched yet do not count.

## The two jobs of agy: plan and joins
Its role by the author's order (2026-12-26); what to give and what to check: `part-by-part.md`, "Who plans, who joins, who checks".
- **agy, plan**: "Do not write files and do not run commands; answer in text. reference.png is the object to rebuild in 3D, part by part. Inventory: <...>. Rules: <steps 2 and 3>. Write the cutting plan as a table: part | route A/B/C/D | copies or mirror | joint hidden in | sinks into its neighbour by | size as a fraction of the total height | why."
- **agy, joins**: "Do not write files and do not run commands; return ONE complete Blender 5.2 Python script. Inputs: <GLB files>, output as last argument. Axes and units: <...>. Measures of each part and of the place that receives it: <box, axis, centre and radius of the open edge>. Helpers you may call: <attach_head.py, split_coat.py, ...>. Keep every part a separate named object. Join <part> to <body>: trim only what is hidden inside the join, no gap, no step, no double skin, same colour across the seam <moving part: enough overlap to stay closed when the limb bends by <angle>>. Do not touch the rest of the mesh. Then say what you could not know."
- **Codex, check**: the `codex exec` line below, with "Look for: gap, step, double skin, part poking through, wrong side, wrong size, colour that changes at the seam" (plan: "missing detail, useless cut, joint in plain sight, part that must be copied, cut across bare skin, leg or tail of an animal cut off, head not apart"). "For each: where, how sure. Write NOTHING FOUND if so."

## Ready-to-copy call
Copy the pictures to `C:/Users/Public/3d_staging/review/` first (no personal data in names or text), then launch the `agy-rescue` agent in the background:
> Second opinion, read-only, `--model gemini-4-neon-medium`. Run agy from the staging folder with `--add-dir`. No permission bypass, no personal information. Return the answer in full. Prompt for agy: "Do not write files and do not run shell commands; look at the images and answer in text. reference.png is the target. <file> shows <what, which angle>. Numbers: <...>. Question: <from the table>. Order by how much a viewer would notice. For each point: where, what is wrong, the most practical fix. Say what you cannot judge from these images."

Always `gemini-4-neon-medium`; `agy-lead` (`gemini-4-carbon-medium`) when agy itself failed twice. Always a fresh context: never the session that made the images.
**Codex is the second critic of the pictures** (the author's order, 2026-12-24: local AIs make them, Gemini and Codex judge them). From the staging folder, one enlarged part next to the reference rather than a sheet of eight, 1 to 2 minutes:
`printf '%s' "<the same question>, only what you really see, do not run commands, do not write files" | codex exec -s read-only --skip-git-repo-check --color never -i picture.jpg -`
First try, with one sheet of seven parts: right about a thigh too thick and light painted from the upper left; wrong about the toes (it counted 4 and 5, there are 3 and 4) and the ring of the horn, which is on the photo. **It said REDO to all seven, and so did Gemini to its eight: a verdict is not a proof.** Count and compare on the photo, keep what is true.
Codex may read a new script once (read-only, "real bugs only, max 10"): on the rig scripts it found useful missing input checks in 70 s. Apart from pictures and the check of the plan and joins of agy, it never gets design or diagnosis work.
