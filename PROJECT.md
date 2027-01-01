# PROJECT: read this first to take over

For any AI or person who continues this project without having seen the conversations. Order: this file, then `SKILL.md`, then the reference named by the step you are at.

## In one minute
**Goal**: from a text, a photo or a mesh to a model for a game (shape, colours, skeleton, animation), on the user's own PC, faithful to the picture.
**How**: a chef (Claude, or the AI that opened this folder) directs the tools below and checks their results with scripts and pictures.

| Tool | Does | Never use it for |
|---|---|---|
| FLUX 3 + Z-Image (`references/images.md`) | the picture of each part, without quota | deciding: the user judges every picture |
| Pixal3D (organic), Hunyuan3D 2.1 (hard edges) | one picture or four views -> one part with its colours | turned shapes (script in Blender), flat parts, a whole detailed character in one block |
| Blender 5.2, without window | assembly, skeleton, animation, checks, export | |
| UniRig | skeleton of animals, arms of humanoids | insects, blocky characters |
| Kimodo | human movements | animals |
| Gemini (`agy`) | writes the cutting plan and the joins of the limbs; critic at every checkpoint; makes the side views, and pictures when the two above are missing | deciding alone |
| Codex | checks the plan and the joins with the chef; second critic of the pictures | designing, counting |

## How to work, every time
1. First time on this PC: `python scripts/doctor.py`. Something missing: `INSTALL.md`.
2. `python scripts/job.py list`: is a job unfinished? Then `job.py next <folder>` and read its notes.
3. New job: `python scripts/job.py new <folder> "<request>"`. It gives the 18 steps one by one, asks a proof for each and refuses to jump ahead. **Write every decision, seed, file and link with `job.py note`**: the next session only knows what is written.
4. Before showing anything: RULE 2 of `SKILL.md`.
5. **Ask another AI at every checkpoint** (Gemini first, else Codex or a sub-agent with a fresh context). The chef does not see its own mistakes; the other one finds them and can correct them. The author calls this very, very important: RULE 1 of `SKILL.md`.
6. The user decides on the pictures and on the look. Checks that pass do not mean that it is good: the user found most of the defects first.

## Where things are
| Look for | File |
|---|---|
| Rules, roles, phases | `SKILL.md` |
| The author's method, 16 steps from pictures to model (explains the 18 steps of `job.py`) | `references/reconstruction.md` |
| Which AI makes a picture, how to ask it | `references/images.md` |
| **An animal: one body, head apart, scales and claws by script** | `references/animal.md` |
| Cutting into parts, repeated parts, flat parts | `references/part-by-part.md` |
| Generator: settings, limits measured | `references/pixal3d.md` (which one for what), `references/hunyuan3d.md`, `references/gpu-settings.md` |
| Which route for which subject | `references/routes.md` |
| Skeleton, weights, mistakes made | `references/rigging.md`, `references/unirig.md`, `references/humanoid-kimodo.md` |
| Colours | `references/coloring.md` |
| When and how to ask Gemini | `references/ask-agy.md` |
| A complete example with its errors | `references/case-knight.md` |
| Export to Roblox | `references/roblox-export.md` |
| What changed, known limits | `CHANGELOG.md` |
Scripts: usage in the first lines of each one. `scripts/images`, `generate`, `assemble`, `rig`, `unirig`, `anim`, `color`, `qa` (checks), `viewer` (pages), `export`. `profiles/`: joints of the subjects already made.

## Decisions already taken: do not reopen without a new fact
| Decision | Why |
|---|---|
| **Pixal3D first; Hunyuan3D for simple weapons and round compact animals** | blind test with the author, 24 choices on 12 objects: 13 to 7, 4 equal (2026-12-25). It replaces "Hunyuan3D for hard edges", which rested on one chest. A tendency, not a proof: `references/pixal3d.md` |
| Hunyuan3D 2.1, not TRELLIS.2 alone | compared on an ant, a chest and a knight; chosen by the author |
| Pictures: FLUX 3 first, then Z-Image at 0.30 | compared on the head, the leg and the horn of the dragon; the author found FLUX 3 better for the body and Z-Image for the relief, together they keep both |
| Part by part, head always apart | in one block, faces, hands and teeth come out melted |
| **Animals: body, neck, legs and tail in one generation**, head apart | the dragon in seven parts was refused, the one in one body accepted 7/10 (2026-12-24) |
| A repeated part is made once and copied | generation is slow and two draws never match |
| Flat parts are cut out of the picture | Hunyuan3D gave a board of 2.2 million faces for a feather |
| Insects in rigid pieces, one bone each | soft weights stretch thin legs |
| UniRig only for the arms of humanoids | its weights stretch faces and melt armour |
| Its "max" setting is not used | no visible gain, twice the time |
| Legs solved flat, seen from the side | knees swung sideways by 13 % of the height |
| One GPU tool at a time | 16 GB are full with one |
| Limits of the checks are never widened to pass | otherwise they prove nothing |

## State (2027-01-01, v1.11.0)
- **One picture or four is enforced** (`pixal.py`, step 5 of `job.py`): the author saw on a dragon head that the written rule was not followed. The tools ask for a reason, they cannot judge it.
- Works: knight and fighter (5 animations each), ant, mantis, dragonfly, spider; walks of giraffe, leopard, dragon, toucan (feet right, body still stiff: To do 5); feathers, folded wings and flight of the toucan.
- Quick tests in one block, NOT good models: leopard (no eyes, melted whiskers), dragon of 2026-12-23 (no eye, melted teeth, two horns, blue back). The dragon of 2026-12-24 replaces it: `references/animal.md`.
- Pixal3D: a statue (9/10) and an animated warrior (9/10). Not tried yet on an accepted animal: only one promising test of the dragon.
- New roles of v1.10.0 (Gemini writes the cutting plan and the joins, Claude and Codex check): written and in `job.py`, not used yet on a real model.
- Not tried by anyone else yet: `scripts/hunyuan3d/install.sh` was run in a fresh folder on the author's PC, with the packages and models already there; a PC without anything was never tried.
- Licence: MIT, chosen by the author on 2026-12-23 (`LICENSE`). Code of others, and the tools that keep their own licence: `THIRD_PARTY.md`. Adding code of someone else: check its licence and add it there first.
- Giraffe and toucan are example models of UniRig; the first pictures of the leopard and the dragon are examples of Hunyuan3D.

## To do, in this order
The pictures, models and notebooks named here are on the author's PC only: points 1 to 3 are for them.
1. Dragon in one body, accepted 7/10 on 2026-12-24 without skeleton. Left: sharper spikes, more of them on the neck, underside of the tail tip, then skeleton and walk (first animal with a separate head and claws: they must follow their bone). Details in the notebook of the job.
2. Head of the leopard, from a picture without whiskers; whiskers added in Blender.
3. Hand of the fighter: the restored picture waits for the author's yes.
4. Import a character into Roblox Studio: files are written and read back, never imported.
5. Walks of animals, more alive. Gemini Neon (2026-12-23) gave 2 to 4 out of 10. Wrong about the feet (it saw them drift sideways; measured: 0.0 % of the height on the leopard and the dragon). Right about the rest: the body hardly moves (dragon 0.4 % of the height up and down, leopard 1.3 %), no weight on the standing leg, still head, low paws, tail always bent to the same side. Correct `scripts/anim/walk_any.py`, with a measure for each.
6. Never tried: a dragon with wings, a snake, a fish.
7. Tests without the author's models: on another PC only 6 of the 27 run. A small free model per route would let the others run.
8. Export: normal and occlusion maps are ignored by `roblox_export.py`.

- Scenery (asked by the author, 2026-12-24): our OWN method, from our own tools: picture of the place, list of the elements, each repeated element (rock, tree, pillar) generated once then copied, a simple ground, then `roblox_export.py`. First try: an arena for the dragon (chosen by the author). Do not start from the text or the scripts of `roblox-map-builder`: its licence forbids a published skill based on it.

## Changing this skill
1. Reproduce the defect and MEASURE it.
2. Correct the shared script, not one model.
3. Add a check to `scripts/smoke_test.py` that refuses the old version and accepts the new one.
4. Write the lesson in the right `references/` file, and in RULE 2 of `SKILL.md` if the user saw it first.
5. `python scripts/smoke_test.py <empty folder>`: everything PASS. SKIP = the author's models are not on this PC (they are not in this repository); say it.
6. Ask another AI that has not seen your work to read the change (RULE 1).
7. Update "State" and "To do" above and `CHANGELOG.md`. Version: vX.Y.0 for something new, vX.Y.Z for a correction. The author says yes to each release. Then: `git status`, `git add <each file you changed>` (never `-A`: models, pictures and notebooks of users must not leave the PC), `git commit`, `git tag -a vX.Y.0 -m vX.Y.0`, `git push origin main vX.Y.0`, `gh release create vX.Y.0 --notes-file <the part of CHANGELOG.md>`, and run the tests from a fresh `git clone`. Not the author? Work in your own fork and propose a pull request.
8. No personal data, no model, no key: this repository is PUBLIC.

## Mistakes of earlier sessions, not to repeat
- Showing a model without the original picture next to it: the gaps were obvious as soon as the user asked for it.
- Believing "PASS": knees swung sideways while every number was good. Look from the front, the side and close up.
- Giving percentages without dividing by the size of the model.
- Opening an animation at 24 images per second instead of 30 (use `scripts/qa/clips.py`).
- Retouching seven parts for hours before looking at them together: the whole was refused in one word.
- Working alone for hours without asking the second model.
- Announcing a correction after testing only half of it: "works with an accent" was true for the installation, not for the colours nor the export. Run the whole chain, then speak.
- pymeshlab and OpenCV refuse every path with an accent, even a relative one: give them a plain temporary folder (see `scripts/generate/run_paint.py`).
- Accepting "it takes 15 minutes": P3-SAM overflowed the card into the memory of the PC. A card that says 99 % busy at 80 W out of 300 is waiting for memory: look at "shared GPU memory", then give it less at a time.
- Saying that this repository was private: check with `gh repo view --json visibility`.
