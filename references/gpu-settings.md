# GPU rules and Kimodo settings (RTX 5070 Ti, 16 GB)

Never run Hunyuan3D and Kimodo at the same time. Hunyuan3D settings and measurements: `hunyuan3d.md`.

## Kimodo (`~/Documents/kimodo`, humanoids only)
Installed, built with Vulkan, tested (2026-12-21, 120 frames, 100 steps, BF16 encoder, prompt "walking and waving", exports a 30-joint skinned GLB). Measured on this PC (peak VRAM sampled with nvidia-smi, includes about 2.5 GB used by other apps):
| `-TextLayerChunk` | Peak VRAM | Time |
|---|---|---|
| 16 | about 6.2 GB | 17.3 s |
| **24 (recommended)** | about 6.9 GB | **11.7 s** |
| 32 (all layers) | about 15.9 GB of 16.3 | 20.6 s |
32 fits but sits at the ceiling and is slower: use 24. Command: `powershell -ExecutionPolicy Bypass -File Launch-Kimodo.ps1 -Prompt "..." -Frames 120 -Steps 100 -TextQuant bf16 -TextLayerChunk 24 -OutDir <dir>` with `VULKAN_SDK=C:\VulkanSDK\1.4.370.0`. Models downloaded: soma-rp-v1.1 and soma-seed-v1.1 (not compared yet). A walk ("A person walks forward at a steady relaxed pace, arms swinging naturally.", 120 frames, 20 s) looked natural on the knight. Other motions not judged.
