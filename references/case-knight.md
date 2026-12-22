# Worked example: the knight, from one image to a walking character

Read this before any humanoid. Done on 2026-12-21 and 22. Result liked by the user ("magnifique") after two rounds of corrections that THEY had to ask for.

## Order that worked
1. Reference image of the whole character (agy), generated whole with Hunyuan3D: it gives scale, position and colour. Head and torso came out bad, trousers and boots good.
2. Detail inventory and cuts: 7 generated parts (whole body kept for the legs, head, tunic, breastplate, pauldron, forearm + hand, pouch); pauldron, forearm and pouch mirrored; belts, straps, buckles, dagger and shoulder padding modelled; sleeves = the tunic's back panel rolled into a tube.
3. One agy image per part, checked, then `generate.py` for each: shape 450-465 s, texture 180-440 s, one at a time.
4. `build_knight.py`: places everything from measurements. A script, not hand edits: about 10 corrections, each rerun in seconds.
5. `lighten.py`: 379,000 to 60,000 triangles, 44.7 MB to 3.4 MB, almost no visible change (a few dark ticks on UV seams of the face, small cracks on the boots).
6. Kimodo walk, run, sword, crouch and cheer, 20 s of GPU each. `rig_humanoid.py` + profile: rig, weights, skirt, retarget, clean loops, 5 clips in one file.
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

## Second round: arms, skirt, relief (same day)
The user refused the limits of the first rig ("fix all that"). agy said NO-GO twice. First: arms through the pauldrons, skirt open like a lampshade. Then: torn sleeve edge and plain filler visible under the raised arms, from behind. All four were real, all fixed; Claude had missed the last two because the numbers were good. How each one was solved: `rigging.md`, "Armour, sleeves and skirts".

`stretch_test.py`, share of edges stretched by more than 25%, worst frame:
| | First rig | Now |
|---|---|---|
| Sleeves, arms raised (test pose) | 13.2%, longest x4 | 2.9%, longest x1.3 |
| Sleeves, worst of the 5 clips | not measured | 5.9% (Cheer) |
| Skirt points inside the legs | clearly visible | 0.8% at most (limit 2%) |
| Face | 0% | 0% |
"Longest" = 99th percentile. Still visible if you look for it: in a very deep squat the skirt stays stiff and touches the left pouch; when an arm reaches across the chest the shoulder pad leaves a gap behind (agy points not fixed); the cloth stretches a little on the skirt in the crouch (10%), soles sink by up to 0.020 in the run (height = 2).

## Files
Output folder `~/Documents/3d_models/compare/`: `knight_parts/` (generated parts), `knight_head/`, `knight_anim/walk/` (raw motion), `humanoid/knight_v3.glb` (full, normal maps), `knight_v3_light.glb`, `knight_v3_anim.glb` (rigged, 5 clips), `knight_roblox/`, `phone_viewer/`. Raw motions: `knight_anim/{walk,run,sword,crouch,cheer}/`. Part images: `C:/Users/Public/3d_staging/compare/part_*.png`.
