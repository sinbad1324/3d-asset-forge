# Humanoids: animation with Kimodo

Only for humanoids/bipeds. Everything else is animated procedurally by Claude (better, controllable, cheaper in tokens once the script exists).

1. Make sure Hunyuan3D is finished (never both on the GPU).
2. Generate with the launcher in `~/Documents/kimodo`, `VULKAN_SDK=C:\VulkanSDK\1.4.370.0` set: `Launch-Kimodo.ps1 -Prompt ... -Frames N -Steps 100 -TextQuant bf16 -TextLayerChunk 24 -OutDir <dir>` (without chunk 24 it is slower or overflows VRAM). It writes `animation.glb` (SOMA skeleton, 30 joints); `scripts/export_glb.py` inside the Kimodo repo converts raw motion. Default model `soma-rp-v1.1`; `soma-seed-v1.1` not compared yet.
3. Before retargeting: match FPS, choose in-place or root motion, and align rest poses (a T-pose onto an A-pose twists shoulders and wrists). Retarget with `blender-animation` (BVH retarget, bake). Then apply OUR joint limits, check feet (no sliding, no clipping) and that the first and last frames of a loop match. 
   Ready-made: `scripts/export/lighten.py -- in.glb light.glb 60000 1024`, then `scripts/rig/rig_humanoid.py -- light.glb <profile.json> out.glb Walk=<motion_dir>:loop Run=<motion_dir>:loop Sword=<motion_dir> ...` (one clip per name; `:loop` = one clean cycle, in place, head levelled), then `scripts/qa/check_walk.py -- out.glb [clip]` and `scripts/qa/stretch_test.py -- out.glb <prefix> render chin=<chin height>`.
   **Another character**: `scripts/rig/find_joints.py -- body.glb body_ok.glb profile.json check.png [cut=<z>]` puts the body at the right size and guesses the joints from cross-sections (within 0.063 of the hand-placed ones on the knight, height = 2). LOOK at check.png and correct the profile by hand before rigging.
   **Body in one piece**: rule `"Body": {"auto": true, "chin": z, "crotch": z}` = automatic heat weights on a sealed copy, whole face on Head, no weight on the opposite leg. Rigid armour bends like cloth there: separate parts stay better.
   **Assembled from parts**: one rule per part, `half_bones` and `skirt` as in `profiles/chevalier_humanoid.json`, explained in `rigging.md`.
   The launcher's own GLB export fails when `-OutDir` is an absolute path; the two raw `.f32` files are still written and are all we need.
4. Show it to the user on any device, phone included: `scripts/viewer/pack_viewer.py light.glb index.html` puts the model inside `phone_viewer.html`, sent as a PRIVATE artifact (claude-artifacts `publish_files`). Do not send the .glb as a second file: visitors of a public link do not receive it and see an empty page. Limit 16 MB: use the light version. Test it at phone size first.
5. QA gate and agy critique as for any rig.
Licence: SOMA checkpoints under the NVIDIA Open Model License, text encoder under Meta Llama 3 terms. Clips checked on the knight: walk, run, sword swing, crouch, cheer. Numbers in `case-knight.md`.
