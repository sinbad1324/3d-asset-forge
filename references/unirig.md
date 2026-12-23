# UniRig: automatic skeleton and weights (tested 2026-12-23 on 12 models)

VAST-AI, MIT licence, local. Input = any GLB, output = skeleton + weights. It is a STARTING POINT, never the final rig: run the tests and look at the pictures.
Install (10 GB of downloads, ask the user first): `bash scripts/unirig/install.sh`. Run: `bash scripts/unirig/rig.sh in.glb out_dir [seed] [default|max] [all|skeleton|skin]`, about 1 min. GPU: never together with Hunyuan3D or Kimodo (`rig.sh` refuses when the card is not free).
**Give it the LIGHT model (about 40,000 faces, what the texture stage writes), never the raw shape**: on raw shapes of 260,000 to 300,000 faces the skin came out torn at every joint, smooth on the same models cut to 40,000.

## When to use it
| Model | What UniRig gave | Use |
|---|---|---|
| Humanoid (fighter, knight, anime character in T pose) | 52 bones with fingers, joints well placed, no bone for tail, coat or hair. Its weights melt armour and stretch the face (45 % of the edges; our rig: 0 %) | **Arm joints only**, with OUR rig and weights |
| Quadruped (giraffe, leopard) | 33 to 44 bones: spine, neck, tail, ears, 4 to 6 joints per leg, hooves or paws included | **Whole rig**, then `walk_any.py` |
| Dragon (four legs, no wings) | 43 bones: legs with separate toes, tail, neck, head. No bone in the jaw nor the horns | Whole rig, then `walk_any.py`; jaw bone to add by hand. Wings: never tried |
| Robot in human shape (one, with a shield) | 20 bones, 5 draws out of 5: hips, spine, head, arms with a claw, legs. Its weights crumple the plates | **Joints only** (`unirig_joints.py` reads them), then one rigid piece per bone |
| Bird (toucan) | 62 bones: wings, tail, separate toes | Whole rig, but count the bones on both sides: the left wing got a second chain of 6 bones that pulled its feathers. Copy the weights of the good side (`refeather_toucan.py`). Folded wings and flight: `fly_toucan.py`, to copy |
| Spider | 8 good legs; the abdomen has no bone of its own, it follows the body (96 % of its weight) and cannot sway | `rig_spider.py` stays the route; UniRig for another body plan |
| Insect (ant, mantis) | Ant: the two middle legs and the antennae have NO bones. Mantis: legs right, abdomen and claws messy, soft shell | Rigid pieces, as before. At most a hint for the joints |
| Blocky Roblox-style character | 12 bones, arms attached to the pelvis, no head | Never |

## Humanoid: arms placed by UniRig
UniRig gets the WHOLE character, head included, already in our frame (height 2, ground z=-1, facing -Y).
- Body in one piece: `find_joints.py model.glb b.glb guess.json check.png`, then model = `b.glb`, base = `guess.json`.
- Separate head, clothes or armour: `find_joints.py` ran on the body BEFORE `attach_head.py` and `split_coat.py`. Model = the assembled file, base = the character's own profile, with its parts, armour and skirt. Never run `find_joints.py` again on the assembled model: it would change its scale and lose those rules.
```
unirig/rig.sh        <model> out 12345 default skeleton
rig/unirig_joints.py out/skeleton.fbx <base> profile.json      # replaces Shoulder, Arm, ForeArm, Hand, HandEnd; refuses what is not a humanoid, and joints more than .2 away from the base
rig/rig_humanoid.py  <model> profile.json ...                  # then stretch_test.py as usual
```
Why the arms only (worst pose, % of stretched edges; skirt and hands = % of points inside the body, limit 2):
| Joints | Fighter: coat, legs, arms | skirt, hands | Knight: sleeves, forearms | skirt |
|---|---|---|---|---|
| Our automatic guess, not corrected | 15.5, 10.3, 7.3 | 1.7, **3.5 FAIL** | not run | |
| Guess corrected by hand | 15.6, 10.3, 7.9 | 1.7, 1.7 | 5.9, 3.7 | 0.7 |
| **Arms from UniRig, no hand work** | 15.2, 10.3, 9.2 | 1.7, 0.0 | 4.2, 5.9 | 0.7 |
| All joints from UniRig | 16.1, 9.6, 9.2 | 0.0, 0.4 | | **4.9 FAIL** |
So it saves the hand correction; it does not make a better rig than a careful one. Its weights on our skeleton were tried too and are worse (arms 23 %, face 60 %): do not try again.

## Creature: a walk without a profile
```
unirig/rig.sh             creature.glb out
qa/rig_check.py           out/rigged.glb out/chk                       # LOOK at _rest, _side, _bent: one bone in every leg, tail, neck?
anim/walk_any.py          out/rigged.glb walk.glb legs=4 front=-y      # legs= the REAL number of legs, required: it stops when UniRig missed one
qa/check_creature_walk.py walk.glb front=-y                            # ground, sliding, loop, stretch, knees sideways
```
- `front` = where the creature looks, straight along the axis (a model turned by 10 degrees is refused: turn it first). Sideways is refused (left and right must be alike, and two legs on the same bone must be left and right: 9 skeletons out of 9), but **exactly backwards is NOT seen**, neither by the walk nor by the check, which trusts the same `front`: look at the pictures. `stride` and `lift` are fractions of the leg height (default .5 and .12). Low bodies need more: dragon `stride=.9 lift=.2`, spider `stride=1.1 lift=.3`, mantis `lift=.2`.
- It works on any skeleton, not only UniRig's. Passed: giraffe, leopard, dragon, mantis (4 legs), spider (8), toucan (2, with toes), our own ant and mantis in rigid pieces (6 and 4, no stretch at all). A tail that lies on the ground is recognised (no twin on the other side), kept above the ground and named in the result: check that it IS a tail. Refused as it should: the ant rigged by UniRig (4 of 6 legs have bones), a `front` turned sideways, a walk checked with the opposite of the `front` it was made with, feet that never leave the ground, a leg that opens sideways, a leg stuck in the air, planted feet that change speed or drift sideways.
- It is a neutral walk: legs, slight sway of tail, neck and free bones. No run, no attack, no flight, no character: those are hand-made (`blender-animation`).

## Settings: default is enough
"max" (30 beams instead of 15, 4 times more points, grid 384 instead of 196) was tried because the user asked for the maximum. Result: **no regular or visible gain** (arm joints on 2 models, weights on 3).
- Arm joint of the fighter, mean distance to the hand-corrected one: default .029, max .034; knight .022 and .023. Two draws of the SAME setting already differ by .01 (model height = 2).
- Weights on the same skeleton, mean stretch: giraffe 1.76 default / 2.14 max, mantis 2.26 / 2.52, fighter 2.26 / 1.92: worse twice, better once; the pictures cannot be told apart.
- Cost: up to twice the time and 13 GB of free memory instead of 8. Another seed is a better second try than "max".

## Traps
- **Doubled leg**: on 1 draw out of 4 the dragon got two chains of bones in each front leg, and the skin of the foot tore. `walk_any.py` refuses it: run `rig.sh` again with another seed (1, 2, 3 were all good, and seed 1 walks).
- **Knees and elbows that swing sideways** (seen by the USER, 2026-12-23, after every check had passed): the solver folded each leg in the plane where it was modelled, which is always a little open. Joints moved sideways by 13 % of the height on leopard, dragon and toucan. Now legs under the body are solved flat, seen from the side (under 1 %); spiders and insects keep their spread legs. The check refuses more than 6 %. Always look from the FRONT too.
- **Legs that never cross**: a model sculpted in mid-stride keeps one hind leg behind the other for ever if each foot steps around its own place. Each pair now steps around the middle of the pair.
- **24 instead of 30 images per second**: a clip reopened without `clips.load` is resampled, the feet slide and sink. Every script that edits a clip uses `clips.load`.
- Look at the walk from the SIDE and in close-up, not only at PASS: the first version passed every number with ankles bent flat, then with a chest that swelled at each step.
- `rig_check.py` numbers do not tell a good rig from a bad one (a rejected ant scored 2.07, our accepted fighter 2.59): use it for forgotten points and for its pictures.
- Leopard: the skin creases on top of the shoulder for a moment when the front paw is in the air, because UniRig starts both front legs at one point in the middle of the body. Tried: keeping that first bone still. The shoulder is smooth but the elbow crumples (stretched edges 1.8 % -> 2.8 %): undone. Repair the shoulder weights by hand if it shows.
- A leg modelled perfectly straight does not say where it folds: `walk_any.py` folds it like a front leg, knee forward. A hind leg needs its hock in the model.
- UniRig stops at the last joint, so the end of the limb has no bone: `walk_any.py` reads the real end on the skin.
- `launch/*.sh` of UniRig hide failures, and it writes next to its input: always go through our `rig.sh`.
- Same seed = exactly the same skeleton (checked with a second, fresh install).
- Its author announces a successor, SkinTokens, with better weights. Not installed, not tested: ask the user before downloading it.
- agy's review of these rigs was half right: it saw the missing abdomen bone, but claimed that the legs would drag the abdomen (measured: 0 %) and that the giraffe has no hoof joints (it has). Count the bones before believing a picture.
