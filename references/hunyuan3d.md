# Hunyuan3D 2.1: how to get good models (simple weapons, compact animals)

**Pixal3D is the first choice: `pixal3d.md`, table "Which generator for what" (blind test of 2026-12-25).** Use this one for simple weapons (axe, sword), round compact animals (turtle, owl), an object with straight metal bands like a chest, for a part that Pixal3D misses twice, or when Pixal3D is not installed. The advice on cutting into parts holds for both. Installed at `~/Documents/hunyuan3d`, RTX 5070 Ti 16 GB.

## Golden rule: part by part, then assemble
Each generation has a fixed budget, whatever the settings:
- about one image worth of detail for the shape;
- texture painted at 512 px per view, 6 views;
- **the texture stage cuts the mesh to 40,000 faces** (`mesh_simplify_trimesh`, target_count=40000), even if the shape had 1.8 M.
So a complex object in one piece shares one budget, and N parts get N budgets. More steps or octree do not replace cutting. Plan the cuts with `part-by-part.md`, generate each part, then Claude assembles them in Blender.

**Exception: an animal with continuous skin.** Body, neck, legs and tail in ONE generation, only the head apart: `animal.md`.

## Command
`python scripts/generate/generate.py <image> <out_dir> <name> [--seed N] [--shape-only]`, in the background, ONE at a time.
Max settings that fit: shape 100 steps, octree 768, chunks 4000; texture 6 views @512. Per part: shape 470-650 s, texture 200-440 s, peak 15.3-15.9 GB (card full). It refuses to start if the GPU is busy and stops a run that hangs.
Cheaper loop: `--shape-only` first, look at the clay close-up, reroll with another seed (and another name) if the shape is wrong, and only then run the texture.

| Setting | Result on this PC |
|---|---|
| Shape 80 steps / octree 512 | 168 s, 8.7 GB torch |
| Shape 100 / 640 | 284 s, 10.3 GB torch |
| **Shape 100 / 768, chunks 4000** | 465-647 s, 12.8 GB torch, 15.5 GB in total = ceiling |
| **Texture 6 views @512** | 206-437 s, 15.9 GB = ceiling |
| Texture @640 | no progress after 20 min (VRAM spills into RAM) |
| Texture @768 | no progress after 38 min |
| Texture 9 views @768 | out of memory |
On the ant, octree 768 looked the same as 512 in a full view: when speed matters, 80/512 (`run_shape.py --max`) is enough for simple parts. Not tested: other guidance values compared visually, several seeds.

## The input image decides most of the quality
- One subject, whole, filling 80-90% of a square image; plain light background; flat even light, no hard shadow, NO highlights (they get baked into the colour).
- Slight 3/4 front view, about eye level. Humanoid body in A-pose, arms away from the body, fingers visible.
- Thick clear shapes: chunky hair strands, no wisps, no transparent or hair-thin elements.
- Finished openings (collar, cuff), nothing cropped.
- Images accepted by the user (RULE 2, line 8), from FLUX 3 and Z-Image (`images.md`) or agy (`gemini-4-neon-medium`), always redrawn from the same reference. Claude LOOKS at each one before spending GPU time.

## One picture per part: the hidden side is guessed
The generator gets ONE picture. What the picture does not show (back, far side, underside, thickness) is **invented** from the thousands of objects it was trained on; the colours of these sides too. The author asked exactly this ("comment il sait à quoi il ressemble en arrière ?"): tell the user before they ask, and name the invented sides of THEIR object. How to keep it under control:
1. **Cut into parts**: a horn alone hides far less than a whole dragon.
2. **Slight three-quarter picture**, two sides visible at once. **Never a pure profile**: without any sign of thickness, the spike of the dragon came back as a row of SEVEN identical spikes (2026-12-24). All seven were clean, so one was kept and copied; for a part that is not repeated, draw the picture again in three-quarter view. The same day the hind leg, almost in profile and cut at the thigh, came back as TWO mirrored legs joined by their thighs: each half was a good leg, so one was cut out, its hip closed and its thigh turned upright. **Look at the six sides before throwing a surprise away.**
   - A limb seen from the front comes back with a guessed depth: the forearm of the dragon leaned 41 degrees forward. Straighten it at the joint with a soft bend (weights that fade over 10 % of the length), the foot turned back by as much, instead of generating again.
3. **Look at six sides of every part, back and underside included**, then correct in Blender: the back of the dragon's head was dark blue, it was painted brown.
4. The user has a photo of the back: it decides, not the guess. None: say what was invented and let them judge.

## Good at / bad at
| Good in one piece | Bad: own part, Blender or texture |
|---|---|
| Compact props (chest, 18 min, clean) | Face inside a full body: eyes and mouth not sculpted |
| Big armour volumes, boots, pouches | Straps, belts, buckles, rivets: melted blobs |
| Head alone: eyes, lids, lips, ears, hair strands | Thin objects lying on others: the dagger vanished |
| Insect bodies and legs, crisp segments | Flat relief (quilting): painted, no geometry |

It never outputs separate pieces: overlapping things come out welded. Separate them by generating parts, or afterwards with P3-SAM (insects).

## Invented floor disc
**The object itself is a disc (pedestal, plate, coin)?** Add `--round-base`: the check only reports, and you look at the result yourself.
On a whole body the generator sometimes adds a disc under the feet: it fills the volume, the body keeps only 43% of the height and everything is blurred. `shape_max.py` makes a cheap preview first (octree 192), detects the disc (`checks.py`) and starts again with the next seed, two times at most. Seen twice with the same image, seed 1234. Read the `PREVIEW` lines of `<name>_shape.glb.log`.

## After each generation
1. Close-ups, textured AND clay: `scripts/qa/closeup.py`. Never judge from a full view.
2. Tick the detail inventory line by line.
3. Usual fixes: plastic skin = roughness 0.7, metallic 0; wrong tone at a joint = `coloring.md`; relief lost by the 40k cut = normal map baked from the `_shape.glb` (`scripts/color/bake_normal.py`, see `coloring.md`).
4. Parts drawn in three-quarter view come out turned or tilted: straighten them (PCA) before placing. Models come out facing -Y in Blender, about 2 units high whatever the object: rescale each part on the whole-object reference.
5. Total faces = 40k per part: always decimate for a game. `scripts/export/lighten.py` (Blender Decimate) takes the knight from 379k to 60k triangles; it sews the UV seams first, otherwise cracks appear.

Memory of the PC: about 51 GB reserved during the shape at max settings until 2026-12-24, when a run with Roblox Studio open fell to 0.1 GB of reserve and had to be stopped. The cause was the grid of points of the fine step: three grids and their stack, 11 GB at once. `shape_max.py` now builds the same points (compared, identical) in 2.7 GB and reads the weights from the disk: about 40 GB reserved, 8 GB left at the worst moment of three parts, with Studio and a few renders next to it. Run nothing else that is heavy next to it. When the reserve is low, Claude Code stops background commands when the session is idle. `scripts/doctor.py` shows what is free; close the big programs first, or stay with the job until it ends.

Licence: no rights in the EU, UK or South Korea; commercial use under 1M monthly users. Remind the user before publishing or selling.
