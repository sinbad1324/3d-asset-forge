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
| 1 | Cutting plan, before any generation | reference, detail inventory, list of parts | What is missing? Which parts should be cut further, merged, or modelled in Blender? |
| 2 | Each part image, before using the GPU | reference + part image | Differences in silhouette, length, proportions, hidden details? OK for a generator? |
| 3 | Each generated part | textured + clay close-ups, part image | What is wrong? Regenerate or fix in Blender? |
| 4 | Assembly | same angle as the reference, front, 3/4, back, close-ups of head, torso, hands, feet | List the 8 most visible differences, worst first, with a fix for each |
| 5 | Profile JSON, before rigging | measurements + JSON | Wrong pivots? Parts that will tear or poke through? |
| 6 | Rig | `stretch_test.py` numbers and pose pictures, FACE close-ups | Which joints fail, and which weights to change? |
| 7 | Animation | frames from 3 angles, animated face close-ups, `check_walk.py` numbers | What looks unnatural or deformed compared with the reference? |
| 8 | Before delivery | everything the user will see, at phone size | What will the user complain about first? |

Simple prop in one piece: 2, 4 and 8 are enough. Same defect after 2 fixes: agy takes over (SKILL.md, takeover rules).

## Ready-to-copy call
Copy the pictures to `C:/Users/Public/3d_staging/review/` first (no personal data in names or text), then launch the `agy-rescue` agent in the background:
> Second opinion, read-only, `--model gemini-4-neon-high`. Run agy from the staging folder with `--add-dir`. No permission bypass, no personal information. Return the answer in full. Prompt for agy: "Do not write files and do not run shell commands; look at the images and answer in text. reference.png is the target. <file> shows <what, which angle>. Numbers: <...>. Question: <from the table>. Order by how much a viewer would notice. For each point: where, what is wrong, the most practical fix. Say what you cannot judge from these images."

Use `gemini-4-neon-medium` for checkpoint 2, `neon-high` for the others, `agy-lead` (Carbon) when agy itself failed twice. Always a fresh context: never the session that made the images.
Codex may read a new script once (read-only, "real bugs only, max 10"): on the rig scripts it found useful missing input checks in 70 s. It never gets design or diagnosis work.
