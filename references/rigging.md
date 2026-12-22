# Rigging and joints

Load first: `blender-character-rigging`, `blender-rigging`, `atlas-3d-rigging`, `blender-asset-qa` (QA). If stuck after 2 attempts: agy-rescue takes over (see SKILL.md, takeover rules: agy returns code, Claude saves and runs it).

## Method
- **Rigid route** (insects, mechanical): P3-SAM labels on the untextured `*_shape.glb`, then one rigid piece per bone, 100% weight on one bone, no blending. `scripts/rig/run_p3_rig.sh <species_dir> <in.glb> <profile.json> <prefix>`.
- **Soft route** (organic): per-limb skin weights (`rig_spider.py` pattern). After EVERY re-rig count abdomen-dominant vertices with `|x| > 0.35`: about 100 is right, about 900 means weights leak onto the legs.
- **Joints**: described in a profile JSON per body plan: name, parent, pivot, axis, hinge or ball, min/max, rigid or soft. Pivot goes on the REAL hinge (wing root near the thorax), not on a cut plane. Leg chain: `Coxa / Femur / Tibia / Tarsus`.
- **Joint balls** hide cuts: size = 0.8 x median limb thickness near the joint, icosphere subdiv 2, smooth, UV copied from the nearest limb vertex.
- **Limits**: enforced every frame in the viewer (`joint_limits.js`, test `test_limits.mjs` must show 0 degree overshoot). Mantis head yaw +-35, prothorax +-10.
- **Motion**: analytic 2-link IK keyed as FK, tripod or diagonal gait, springs for antennae and abdomen. Never Blender's IK constraint with a pole (legs flip).
- Blender has no scipy: compute labels outside (hunyuan3d venv python with `-I`), pass them as `.npy`. System python has no numpy/matplotlib.

## Mistakes already made (do not repeat)
- Shipping an unverified rig: stretched sheets, torn cuts, bad weights, again and again.
- Soft skinning with geodesic weights on a fused AI mesh: stretched curtains wherever parts touch.
- Promising that Hunyuan3D makes separate parts.
- Wings cut with a hand-made plane (`|y| = root`): leaves a fixed slab on the thorax. Use the whole P3-SAM wing part, bone head at the real hinge.
- Capping thin wings with flat triangle fills (paints flat patches). Cap only planar cut loops of body and limbs.
- Wing "copy" threshold at 50%: one part holds both wings, each side is about 25%. Use 20%.
- Majority vote per P3-SAM part without a purity test: legs swallowed (19 pieces instead of 35). Vote only if at least 85% of faces agree, and always assert the piece count (ant 35, mantis 34, dragonfly 35).
- Humanoid face stretched while walking (the user saw it, not Claude): chin and jaw were weighted to the neck, the rest to the head. The WHOLE face is 100% on the head bone; blend only below the chin. Check face close-ups on ANIMATED frames, next to the reference, never only in the rest pose.
- Head size and head tilt not measured: compare head height / total height with the reference, and level the head on average after a retarget.
- Joint limits only in the spec, not enforced: head yaw +-120.

## QA gate
`blender -b --factory-startup --python scripts/qa/qa_gate.py -- rig.glb spec.json outdir` gives a report and a contact sheet (6 spec-bounded poses x 4 views). Check piece count, stray islands, gap at joints (< 0.015 x body length), BVH overlaps, then LOOK at the sheet. `scripts/qa/check_feet.py`, `dump_rig.py`, `plot_rig.py` help on legs. Skill `blender-asset-qa` adds multi-angle visual checks.

## Known pitfalls NOT yet hit here (general practice from a Gemini review, unverified): check them
- Unapplied or negative object scale/transforms; Blender Z-up vs glTF Y-up and bone roll (limits clamp the wrong axis).
- Vertices with zero weight (stay pinned at the origin); more than 4 influences per vertex.
- Weight leaks between limbs on non-spider rigs; non-manifold geometry or internal shells from Hunyuan3D/P3-SAM.
- Candy-wrapper pinching at soft joints; clamping limits in the viewer AFTER baking (breaks foot contact).
- Mesh must be normalised (centred, ground at Z=0) or heuristics like `|x| > 0.35` mean nothing.
Thresholds known so far: piece count (ant 35, mantis 34, dragonfly 35), joint gap < 0.015 x body length, 0 degree limit overshoot. BVH-overlap and stray-island thresholds are still to be defined; leg-leg overlaps were 1.5-2.9% on the current rigs.
