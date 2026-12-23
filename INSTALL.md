# Installation, for an AI that installs it for someone

Do the steps in order; after each one run `python scripts/doctor.py` and go on only when its line says OK. **Ask the user before each download**, with its size. Never type a password or accept a licence for them.
Tried on ONE PC: Windows 11, RTX 5070 Ti (16 GB), 64 GB of memory, 32 threads. Nothing is known about Linux, macOS, AMD cards or less memory. **Hunyuan3D reserves about 51 GB of memory** (card not included) while it makes a shape: with less than 64 GB, a large page file is needed, and big programs must be closed.

| Step | What | Size | Needed for |
|---|---|---|---|
| 1 | This skill | small | everything |
| 2 | Blender 5.2, Git, Python 3.10 or newer, uv, Visual Studio 2022 with "Desktop development with C++" | about 10 GB | everything |
| 3 | Hunyuan3D 2.1 | about 25 GB | generating |
| 4 | UniRig | 10 GB, 13 on the disk | animals, arms of humanoids |
| 5 | Kimodo | about 25 GB | movements of humanoids |
| 6 | P3-SAM | about 5 GB | insects in rigid pieces |
| 7 | `agy` (Gemini) | small, Google account | pictures, critic |
| 8 | Node, Chrome | small | testing the page for the phone |
Only props and animals already modelled? Steps 1, 2 and 4 are enough.

## 1. The skill
`git clone https://github.com/sinbad1324/3d-asset-forge ~/.claude/skills/3d-asset-forge` (Claude Code finds it there; for another AI, any folder: it starts with `AGENTS.md`).

## 2. Programs
From their own sites, by the user or with their yes. Blender elsewhere than `C:\Program Files\Blender Foundation\Blender 5.2`: set the variable `BLENDER` to `blender.exe`.
Check without any model: `python scripts/smoke_test.py <empty folder> made_up white notebook limits`.

## 3. Hunyuan3D 2.1
**Licence of Tencent: no rights in the European Union, the United Kingdom and South Korea.** Tell the user before installing.
`bash scripts/hunyuan3d/install.sh` (Git Bash). It fixes the version and the packages, builds two small programs with Visual Studio and changes four files so that it runs without the CUDA toolkit (`windows.py` says which). The first generation downloads the models. Another folder: `HUNYUAN_DIR`.
Then: `python scripts/generate/generate.py <picture> <out_dir> test`, 11 to 18 minutes.

## 4. UniRig
`bash scripts/unirig/install.sh`, then `references/unirig.md`. Another folder: `UNIRIG_DIR`.

## 5. Kimodo
`https://github.com/TheLocalLab/kimodo.cpp-windows` in `~/Documents/kimodo`, version tried: commit `1c2a8614e6254285273a9226de6898dc0849cd5b`. Follow ITS readme (weights with `scripts/download_gguf_weights.py`, add `--text-quantization bf16`; Vulkan SDK 1.4.370.0; CMake build). Licences of NVIDIA and Llama 3. Use: `references/humanoid-kimodo.md`.

## 6. P3-SAM
`https://github.com/Tencent-Hunyuan/Hunyuan3D-Part` in `~/Documents/hunyuan3d_part/repo`, commit `e96be065375438962375b55326416291342958a7`, own Python 3.10 environment, same licence as Hunyuan3D. No automatic installation yet. Two changes for Windows: put `scripts/rig/shims` on `PYTHONPATH` (replaces `torch_scatter`), and in `P3-SAM/model.py` give `sonata.load` a folder that exists and `custom_config=dict(enable_flash=False, enc_patch_size=[1024 for _ in range(5)])`. The models already cut (`profiles/`) do not need it.

## 7. Gemini
Install Google Antigravity's `agy` and let the user sign in. Commands and models: `SKILL.md`, "Calling agy". The agents `agy-rescue` and `agy-lead` named there are only wrappers that run this command. No Gemini: the user makes the pictures from your prompts, and a sub-agent with a fresh context is the critic; say in the report that no second model looked.

## 8. End
`python scripts/smoke_test.py <empty folder>`: no FAIL. SKIP is normal on another PC: those tests use the author's models, which are not published.
