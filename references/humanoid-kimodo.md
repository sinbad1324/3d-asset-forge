# Humanoids: animation with Kimodo

Only for humanoids/bipeds. Everything else is animated procedurally by Claude (better, controllable, cheaper in tokens once the script exists).

1. Make sure Hunyuan3D is finished (never both on the GPU).
2. Generate with the launcher in `~/Documents/kimodo`, `VULKAN_SDK=C:\VulkanSDK\1.4.370.0` set: `Launch-Kimodo.ps1 -Prompt ... -Frames N -Steps 100 -TextQuant bf16 -TextLayerChunk 24 -OutDir <dir>` (without chunk 24 it is slower or overflows VRAM). It writes `animation.glb` (SOMA skeleton, 30 joints); `scripts/export_glb.py` inside the Kimodo repo converts raw motion. Default model `soma-rp-v1.1`; `soma-seed-v1.1` not compared yet.
3. Before retargeting: match FPS, choose in-place or root motion, and align rest poses (a T-pose onto an A-pose twists shoulders and wrists). Retarget with `blender-animation` (BVH retarget, bake). Then apply OUR joint limits, check feet (no sliding, no clipping) and that the first and last frames of a loop match. No humanoid profile or SOMA-compatible bone naming exists yet: create one first.
4. QA gate and agy critique as for any rig.
Licence: SOMA checkpoints under the NVIDIA Open Model License, text encoder under Meta Llama 3 terms. Retargeting quality on our skeletons is not yet verified.
