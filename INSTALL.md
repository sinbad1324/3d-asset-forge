# Installation, for an AI that installs it for someone

Do the steps in order. From step 3 on, run `python scripts/doctor.py` after each one and go on only when the line of that step says OK. Steps 4 to 9 are optional: install the ones the user needs, the others stay "absent", which is normal. **Ask the user before each download**, with its size. Never type a password or accept a licence for them.
Tried on ONE PC: Windows 11, RTX 5070 Ti (16 GB), 64 GB of memory, 32 threads. Nothing is known about Linux, macOS, AMD cards or less memory. **Hunyuan3D reserves about 40 GB of memory** (card not included; 51 GB up to v1.6.0) while it makes a shape: with less than 64 GB, a large page file is needed, and big programs must be closed.

| Step | What | Size | Needed for |
|---|---|---|---|
| 1 | Git, Python 3.10 or newer, uv, Visual Studio 2022 with "Desktop development with C++", Blender 5.2 | about 10 GB | everything |
| 2 | This skill | small | everything |
| 3 | Hunyuan3D 2.1 with its models | about 25 GB | generating simple weapons and compact animals; its Python also runs several scripts of the skill |
| 3b | Pixal3D | 26 GB of models, 5 GB of packages | generating everything else (first choice) |
| 4 | UniRig | 10 GB, 13 on the disk | animals, arms of humanoids |
| 5 | Kimodo | about 25 GB | movements of humanoids |
| 6 | P3-SAM | about 7 GB | insects in rigid pieces |
| 7 | `agy` (Gemini) | small, Google account | critic; pictures without step 9 |
| 8 | Node 22 or newer, Chrome | small | testing the pages |
| 9 | FLUX 3 Image Klein and Z-Image Turbo | 15 + 31 GB, and 4.5 of packages | pictures without quota |
Only the skeleton and the walk of animals already modelled? Steps 1, 2 and 4 are enough; `doctor.py` will still call Hunyuan3D MISSING, that is normal.

## 1. Programs
On an empty Windows, `git` does not exist and `python` opens the Microsoft Store: install them first, by the user or with their yes. From their own sites, or in PowerShell (names checked, installation not tried by the author):
- `winget install -e --id Git.Git`, `winget install -e --id Python.Python.3.12`, `winget install -e --id astral-sh.uv`
- `winget install -e --id Microsoft.VisualStudio.2022.BuildTools`, then in the Visual Studio Installer tick **"Desktop development with C++"** (not ticked by default)
- Blender 5.2: blender.org. Elsewhere than `C:\Program Files\Blender Foundation\Blender 5.2`: set the variable `BLENDER` to `blender.exe`.
Open a new terminal afterwards. **The `.sh` files run in Git Bash.** In PowerShell the word `bash` can start Linux (WSL) and fail: write `& "C:\Program Files\Git\bin\bash.exe" <file.sh>` there.

## 2. The skill
`git clone https://github.com/sinbad1324/3d-asset-forge "$HOME/.claude/skills/3d-asset-forge"` (PowerShell does not understand `~` here) (Claude Code finds it there; for another AI, any folder: it starts with `AGENTS.md`).
First check, with nothing but Blender: `python scripts/smoke_test.py <empty folder> made_up white notebook`.

## 3. Hunyuan3D 2.1
**Licence of Tencent: no rights in the European Union, the United Kingdom and South Korea.** Tell the user before installing.
`bash scripts/hunyuan3d/install.sh`. It fixes the version and the packages, builds two small programs with Visual Studio, changes four files so that it runs without the CUDA toolkit (`windows.py` says which), and downloads the models. Interrupted: run it again. Another folder: `HUNYUAN_DIR`.
Then: `python scripts/generate/generate.py <picture> <out_dir> test`, 11 to 18 minutes, and LOOK at the result.

## 3b. Pixal3D
**MIT licence, but the page of the model also says "not allowed in the EU".** Tell the user before installing.
`bash scripts/pixal3d/install.sh` (`one` after it: single picture only, 15 GB of models). It fixes the versions of ComfyUI, the packages, the circuits and the models. Another folder: `PIXAL3D_DIR`. Never tried on an empty PC.
Then `python scripts/pixal3d/pixal.py --check`, and `references/pixal3d.md`.

## 4. UniRig
`bash scripts/unirig/install.sh`, then `references/unirig.md`. Another folder: `UNIRIG_DIR`.

## 5. Kimodo
No automatic installation. `https://github.com/TheLocalLab/kimodo.cpp-windows` in `~/Documents/kimodo`, version tried: commit `1c2a8614e6254285273a9226de6898dc0849cd5b`. Follow ITS readme (weights with `scripts/download_gguf_weights.py`, add `--text-quantization bf16`; Vulkan SDK 1.4.370.0; CMake build). Licences of NVIDIA and Llama 3. Use: `references/humanoid-kimodo.md`.

## 6. P3-SAM
Same licence limits as Hunyuan3D, **and it is built on the weights of Sonata (Meta), CC-BY-NC 4.0: not for commercial use**. Tell the user, above all if they sell a game. `bash scripts/p3sam/install.sh`; another folder: `P3SAM_DIR`. Use: `bash scripts/p3sam/segment.sh <name>_shape.glb <species_dir>/p3sam`, then `references/rigging.md`. The joints of a new insect are measured and written by hand in a copy of `profiles/*_rig.json`.

## 7. Gemini
Install Google Antigravity's `agy` and let the user sign in. Commands and models: `SKILL.md`, "Calling agy". No Gemini: the user makes the pictures from your prompts, and an AI of another family, or at least a sub-agent with a fresh context, is the critic; say in the report who looked.

## 8. Node and Chrome
`winget install -e --id OpenJS.NodeJS.LTS`, Chrome from google.com/chrome. The first page for the PC downloads Three.js and esbuild (about 60 MB).

## 9. Pictures without quota
`bash scripts/images/install.sh` (both), `... flux3` or `... zimage` (one). Another folder: `IMAGE_AI_DIR`. FLUX 3 alone does most of the work; Z-Image adds the relief. **The user must accept the licence of FLUX 3 first**: free for a game under 5 million dollars of yearly revenue, `references/images.md`, last lines. Use: `references/images.md`.

## 10. End
`python scripts/smoke_test.py <empty folder>`: no FAIL. On another PC 6 tests run and 20 print SKIP: they use the author's models, which are not published. So after changing a script there, try it on a model of your own as well.
