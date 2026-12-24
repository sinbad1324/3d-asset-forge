# Rigging and joints

Load first: `blender-character-rigging`, `blender-rigging`, `atlas-3d-rigging`, `blender-asset-qa` (QA). If stuck after 2 attempts: agy-rescue takes over (see SKILL.md, takeover rules: agy returns code, Claude saves and runs it).

## Method
- **Rigid route** (insects, mechanical): P3-SAM labels on the untextured `*_shape.glb`, then one rigid piece per bone, 100% weight on one bone, no blending. First `scripts/p3sam/segment.sh <name>_shape.glb <species_dir>/p3sam`, then `scripts/rig/run_p3_rig.sh <species_dir> <in.glb> <profile.json> <prefix>`. Paths of the profile are relative to `<species_dir>`; start from a copy of `profiles/*_rig.json` and replace every joint by the ones measured on the new model.
- **Soft route** (organic): per-limb skin weights (`rig_spider.py` pattern). After EVERY re-rig count abdomen-dominant vertices with `|x| > 0.35`: about 100 is right, about 900 means weights leak onto the legs.
- **Humanoid route**: `rig_humanoid.py` + a profile JSON, see `humanoid-kimodo.md`. First guess of the joints: `find_joints.py`, then the arms from UniRig (`unirig_joints.py`): saves the hand correction.
- **Automatic route** (quadruped, bird, unknown creature): UniRig then `walk_any.py`, see `unirig.md`.
- **Joints**: described in a profile JSON per body plan: name, parent, pivot, axis, hinge or ball, min/max, rigid or soft. Pivot goes on the REAL hinge (wing root near the thorax), not on a cut plane. Leg chain: `Coxa / Femur / Tibia / Tarsus`.
- **Joint balls** hide cuts: size = 0.8 x median limb thickness near the joint, icosphere subdiv 2, smooth, UV copied from the nearest limb vertex.
- **Limits**: enforced every frame in the viewer (`joint_limits.js`, test `test_limits.mjs` must show 0 degree overshoot). Mantis head yaw +-35, prothorax +-10.
- **Motion**: analytic 2-link IK keyed as FK, tripod or diagonal gait, springs for antennae and abdomen. Never Blender's IK constraint with a pole (legs flip).
- Blender has no scipy: compute labels outside (hunyuan3d venv python with `-I`), pass them as `.npy`. System python has no numpy/matplotlib.

## Armour, sleeves and skirts (measured on the knight)
- **Skirt = its own 8 bones** (`secondary.py`, profile key `skirt`). Following the thighs by a percentage never works: the thigh goes through, or the skirt becomes a pair of trousers. Each panel hangs with gravity and lifts just enough to clear thigh and shin capsules; solved when baking, so it costs nothing in the game. Too much margin near the belt = tent shape in the crouch: start the check at 30% of the length, thigh radius smaller at the hip (0.06) than at the knee (0.115).
- **Twist of the upper arm**: Kimodo turns it by up to 83 degrees around itself. On one bone the shoulder armour ends up on the wrong side of the arm and the sleeve goes through it. Split it: `ArmSwing` (all the swing, no twist) for the shoulder pad, `ArmTwist` (half the twist) for the sleeve, forearm for the rest. Pauldron = 0.7 of the swing, no twist, slides up by 0.02.
- Spread the twist over the WHOLE sleeve. Bunched near the elbow it stretched 17% of the edges, spread out 6%.
- `max` (degrees, default 100) in the profile key `skirt` caps the lift. In a deep squat an uncapped front panel stands out like a board; too low a cap lets the thighs through (fighter: 75 = 10.3 % of the points in the legs, 82 = 5.0 %, 88 to 93 = 2.0 %, just at the limit, 96 or no cap = 1.7 %). So the cap does NOT solve the board on this character: the lap is higher than the hinge of the cloth. The real fix is a second joint per panel: not done yet.
- Straps lying on the skirt take the skirt's weights (`on_skirt`); pouches follow the panel under them (0.8).
- A rolled sleeve needs its two edges overlapping, or the seam opens when the arm twists, and a CLOSED round top: an open tube shows a torn edge as soon as the arm goes up. No plain filler ball under the armour: it is seen from behind, where a third-person camera sits.
- **Sew before anything else**: glTF import cuts the mesh at every UV seam. Decimating or unwrapping it like that gives cracks and thousands of UV islands (`clips.sew`).

## Mistakes already made (do not repeat)
- **Expecting an automatic rig to replace the rules.** UniRig alone on the two humanoids: face stretched 45 %, breastplate and buckle melting, vest torn with the arms up. It knows bones, not materials: rigid armour, belt, face and skirt still need our own rules.
- **Mixing two rigs by copying weights**: UniRig's weights on our skeleton gave the worst arms of all (23 %). Take its joints, never its weights, on a humanoid.
- **Measuring in units of the model size**: the wings of a toucan made every threshold five times too large and its feet "slid" in the air. Compare a foot with the height of its own step.
- **Lowering the body for the step forward only**: the leg was too short for the step backward. Test both ends of the movement.
- **Tuning weights on cloth welded to skin.** On the fighter I spent a dozen variants on the shoulders; the user saw it at once ("weak weights") and agy named the cause: the vest had no real edge. If two materials move differently, CUT them into two parts first (`split_coat.py`), then rig. Weights cannot fix a missing cut.
- **No clavicles, two spine bones, one twist-free arm** on a sleeveless character: shoulders look pinched and caps stand up like wings. Default for a humanoid: Spine1, Spine2, Chest, clavicle, ArmSwing + ArmTwist, and the twist grows along the arm (none at the shoulder).
- **Shoulder pivot**: it belongs at the centre of the round shoulder. 3 cm too high made a bump come through the vest when running.
- **Different weights on coincident vertices** (UV seams): the cloth tears. One value per POSITION, not per vertex.
- **Recolouring a face with a different UV spot per corner**: the face shows everything that lies between the spots. One spot per face.
- **Trusting a number without looking at which points it counts**: "7.8 % of the skirt in the legs" was in fact the left hand inside the hip. Print where the bad points are before fixing.
- Automatic weights failed on 100% of a body whose old head had been removed: the sealed voxel copy of an OPEN mesh falls into 181 crumbs. `rig_humanoid.py` now closes every hole first and stops if the copy is not one volume. Found only because a SECOND character was tried: one good model does not validate a script.
- Shipping an unverified rig: stretched sheets, torn cuts, bad weights, again and again.
- Soft skinning with geodesic weights on a fused AI mesh: stretched curtains wherever parts touch.
- Promising that Hunyuan3D makes separate parts.
- Wings cut with a hand-made plane (`|y| = root`): leaves a fixed slab on the thorax. Use the whole P3-SAM wing part, bone head at the real hinge.
- Capping thin wings with flat triangle fills (paints flat patches). Cap only planar cut loops of body and limbs.
- Wing "copy" threshold at 50%: one part holds both wings, each side is about 25%. Use 20%.
- Majority vote per P3-SAM part without a purity test: legs swallowed (19 pieces instead of 34). Vote only if at least 85% of faces agree, and always assert the piece count (ant 34, mantis 35, dragonfly 35).
- Humanoid face stretched while walking (the user saw it, not Claude): chin and jaw were weighted to the neck, the rest to the head. The WHOLE face is 100% on the head bone; blend only below the chin. Check face close-ups on ANIMATED frames, next to the reference, never only in the rest pose.
- Head size and head tilt not measured: compare head height / total height with the reference, and level the head on average after a retarget.
- Joint limits only in the spec, not enforced: head yaw +-120.

- **Skirt and thighs in one skin** (whole body generated at once): stretched like a curtain when the knee rises. Name the thigh by its distance to the leg axis AND its colour, smooth that choice into whole zones, delete the faces between the two, then the crumbs. A choice by colour alone left ragged edges.
- **Spear and feet under the ground** in a landing (7 cm and 3 cm for a model of 1 m): after solving a pose, measure the lowest point of the foot and of the weapon and raise the target by what is missing.
- **Hole at the wrist** of a grafted hand when it turns: a ball of cloth inside the cuff, on the forearm bone.
- **Parts through each other**: count the faces that cross (`BVHTree.overlap`) between moving parts and body on every third frame. Drums that looked right from the front crossed the body on 700 faces.
- Blender writes a RELATIVE render path at the root of the disk (`C:/qa`): always `os.path.abspath`. Set `render.fps` BEFORE importing a GLB, or the times are wrong.

## QA gate
`blender -b --factory-startup --python scripts/qa/qa_gate.py -- rig.glb spec.json outdir` gives a report and a contact sheet (6 spec-bounded poses x 4 views). Check piece count, stray islands, gap at joints (< 0.015 x body length), BVH overlaps, then LOOK at the sheet. `scripts/qa/check_feet.py`, `dump_rig.py`, `plot_rig.py` help on legs. Any other skeleton: `rig_check.py` (pictures and forgotten points, NOT a pass mark) and `check_creature_walk.py` (pass or fail). Skill `blender-asset-qa` adds multi-angle visual checks.

## Known pitfalls NOT yet hit here (general practice from a Gemini review, unverified): check them
- Unapplied or negative object scale/transforms; Blender Z-up vs glTF Y-up and bone roll (limits clamp the wrong axis).
- Vertices with zero weight (stay pinned at the origin); more than 4 influences per vertex.
- Weight leaks between limbs on non-spider rigs; non-manifold geometry or internal shells from Hunyuan3D/P3-SAM.
- Candy-wrapper pinching at soft joints; clamping limits in the viewer AFTER baking (breaks foot contact).
- Mesh must be normalised (centred, ground at Z=0) or heuristics like `|x| > 0.35` mean nothing.
Thresholds known so far: piece count (ant 34, mantis 35, dragonfly 35), joint gap < 0.015 x body length, 0 degree limit overshoot. Overlaps between pieces: up to 3.5% (the accepted rigs have 1.5-2.9%). Open edges and tiny islands are warnings only: the rigs the user accepted have some.
