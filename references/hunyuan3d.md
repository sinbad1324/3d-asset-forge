# Hunyuan3D 2.1: how to get good models (THE generator of this skill)

Chosen by the user on 2026-12-21 after tests against TRELLIS.2 on an ant, a chest and a knight. Do not propose or launch another generator unless the user asks. Installed at `~/Documents/hunyuan3d`, RTX 5070 Ti 16 GB.

## Golden rule: part by part, then assemble
Each generation has a fixed budget, whatever the settings:
- about one image worth of detail for the shape;
- texture painted at 512 px per view, 6 views;
- **the texture stage cuts the mesh to 40,000 faces** (`mesh_simplify_trimesh`, target_count=40000), even if the shape had 1.8 M.
So a complex object in one piece shares one budget, and N parts get N budgets. More steps or octree do not replace cutting. Plan the cuts with `part-by-part.md`, generate each part, then Claude assembles them in Blender.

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

## Good at / bad at
| Good in one piece | Bad: own part, Blender or texture |
|---|---|
| Compact props (chest, 18 min, clean) | Face inside a full body: eyes and mouth not sculpted |
| Big armour volumes, boots, pouches | Straps, belts, buckles, rivets: melted blobs |
| Head alone: eyes, lids, lips, ears, hair strands | Thin objects lying on others: the dagger vanished |
| Insect bodies and legs, crisp segments | Flat relief (quilting): painted, no geometry |

It never outputs separate pieces: overlapping things come out welded. Separate them by generating parts, or afterwards with P3-SAM (insects).

## Invented floor disc
On a whole body the generator sometimes adds a disc under the feet: it fills the volume, the body keeps only 43% of the height and everything is blurred. `shape_max.py` makes a cheap preview first (octree 192), detects the disc (`checks.py`) and starts again with the next seed, two times at most. Seen twice with the same image, seed 1234. Read the `PREVIEW` lines of `<name>_shape.glb.log`.

## After each generation
1. Close-ups, textured AND clay: `scripts/qa/closeup.py`. Never judge from a full view.
2. Tick the detail inventory line by line.
3. Usual fixes: plastic skin = roughness 0.7, metallic 0; wrong tone at a joint = `coloring.md`; relief lost by the 40k cut = normal map baked from the `_shape.glb` (`scripts/color/bake_normal.py`, see `coloring.md`).
4. Parts drawn in three-quarter view come out turned or tilted: straighten them (PCA) before placing. Models come out facing -Y in Blender, about 2 units high whatever the object: rescale each part on the whole-object reference.
5. Total faces = 40k per part: always decimate for a game. `scripts/export/lighten.py` (Blender Decimate) takes the knight from 379k to 60k triangles; it sews the UV seams first, otherwise cracks appear.

Memory of the PC: about 51 GB reserved during the whole shape at max settings (measured 2026-12-23, 22 GB really used). With Roblox Studio and a browser open, a 64 GB PC falls to 6.5 GB of reserve: Claude Code then stops background commands when the session is idle. `scripts/doctor.py` shows what is free; close the big programs first, or stay with the job until it ends.

Licence: no rights in the EU, UK or South Korea; commercial use under 1M monthly users. Remind the user before publishing or selling.
