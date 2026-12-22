# Worked example: the knight, from one image to a walking character

Read this before any humanoid. Done on 2026-12-21 and 22. Result liked by the user ("magnifique") after two rounds of corrections that THEY had to ask for.

## Order that worked
1. Reference image of the whole character (agy), generated whole with Hunyuan3D: it gives scale, position and colour. Head and torso came out bad, trousers and boots good.
2. Detail inventory and cuts: 7 generated parts (whole body kept for the legs, head, tunic, breastplate, pauldron, forearm + hand, pouch); pauldron, forearm and pouch mirrored; belts, straps, buckles, dagger and shoulder padding modelled; sleeves = the tunic's back panel rolled into a tube.
3. One agy image per part, checked, then `generate.py` for each: shape 450-465 s, texture 180-440 s, one at a time.
4. `build_knight.py`: places everything from measurements. A script, not hand edits: about 10 corrections, each rerun in seconds.
5. `lighten.py`: 379,000 to 60,000 triangles, 44.7 MB to 3.4 MB, almost no visible change (a few dark ticks on UV seams of the face, small cracks on the boots).
6. Kimodo walk, 120 frames, 20 s of GPU. `rig_humanoid.py` + profile: rig, weights, retarget, clean 30-frame loop.
7. QA: `stretch_test.py`, `check_walk.py`, `anim_shots.py`. Then `phone_viewer.html`, tested with `phone_shot.mjs`, sent as a private artifact.

## What went wrong, and the rule
| Mistake | Who saw it | Rule |
|---|---|---|
| Head, then torso, called good from a full view | user | Close-ups, textured and clay, next to the reference |
| Face stretched while walking: chin weighted to the neck | user | Whole face 100% on Head; run `stretch_test.py ... chin=<z>`; look at the face on ANIMATED frames |
| Head 15.6% of the height instead of 14.4% | user | Measure head / total height on the reference |
| Head tilted up 10 degrees after the retarget | Claude, late | Level the head on average (now automatic) |
| agy asked for images only, never for an opinion | user | `ask-agy.md`, all checkpoints |
| First breastplate image: nice but wrong shape | Claude | Compare silhouette and length before using the GPU; say what must NOT be there |
| A cut by width took off the boot toes | Claude | Limit every cut to its own height range |
| Black faces under the skirt | Claude | Cut old legs below the hem, extrude upwards with a plain material |
| Tunic through the breastplate | Claude | Shrink the cloth, do not inflate the armour |
| Holes behind the pauldrons | Claude | Always render the back; add padding |
| Dagger and strap floating in front of the skirt | Claude | Lean them along a line fitted on the surface |
| Darkening the hair also blackened lines on the jaw | Claude | Protect the face texels (`skin_texels`), not colour alone |
| Yellow patch on the hand plate, rusty bluish steel | Claude | Fix the texels, then `tint` |
| GIF too fast: the glTF importer resampled 30 fps to 24 | Claude | Set the scene to 30 fps BEFORE importing |
| GLB of 44.7 MB refused (30 MB limit) | tool | Send the light version |
| Kimodo's own GLB export fails with an absolute `-OutDir` | tool | Ignore it: the two `.f32` files are enough |

## Limits measured on this rig (do not promise more)
`stretch_test.py`: share of edges stretched by more than 25%.
- Walk: fine to look at; sleeves about 5%, legs 2%, face 0%.
- **Arms raised: sleeves 13%, some edges x4: not usable yet.** Sword swing: sleeves 7-9%.
- **Crouch and run: the thigh goes through the skirt.** The skirt follows the legs at 65% at most and has no bones of its own.
- Walk: the swinging foot grazes the floor on some frames, soles sink by up to 0.014 (height = 2).
Next fixes, not done: skirt bones, better sleeve weights at the shoulder, cracks on the boots, uneven quilting on the sleeves, irregular bottom of the neck.

## Files
Output folder `~/Documents/3d_models/compare/`: `knight_parts/` (generated parts), `knight_head/`, `knight_anim/walk/` (raw motion), `humanoid/knight_v2.glb` (full), `knight_v2_light.glb`, `knight_walk.glb` (rigged, walking), `knight_walk.gif`, `comparaison_v1_v2.png`, `phone_viewer/`. Part images: `C:/Users/Public/3d_staging/compare/part_*.png`.
