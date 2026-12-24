#!/usr/bin/env bash
# Installs Pixal3D (references/pixal3d.md) inside a private ComfyUI. Windows, NVIDIA card of 16 GB, Git Bash, uv. ASK THE USER FIRST: 26 GB of models (15 with "one"), 5 GB of packages.
# bash install.sh          one picture + four views          bash install.sh one          one picture only
# Licence MIT, but the author's page of the model also carries "not allowed in the EU": tell the user, they decide. Folder = $PIXAL3D_DIR, default ~/Documents/pixal3d. Interrupted? Run it again.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); dir=${PIXAL3D_DIR:-$HOME/Documents/pixal3d}; what=${1:-both}; fail() { echo "FAILED: $*" >&2; exit 1; }
case $what in both|one) ;; *) fail "choose one, or nothing for both";; esac
command -v uv >/dev/null || fail "uv is missing, see https://docs.astral.sh/uv/"
mkdir -p "$dir"; cd "$dir"; py="$PWD/.venv/Scripts/python.exe"; rev=934c2c68a64adcc0e4b7dce23a1fb3f203704556
[ -d ComfyUI/.git ] || git clone -q --filter=blob:none --no-checkout https://github.com/comfyanonymous/ComfyUI.git
[ "$(git -C ComfyUI rev-parse HEAD)" = $rev ] && [ -f ComfyUI/main.py ] || git -C ComfyUI checkout -q $rev || fail "ComfyUI: version $rev not found"
t=https://raw.githubusercontent.com/Comfy-Org/workflow_templates/eabca39e45ea28b45ebba760e0d39aad3433acfb/templates
curl -fsSL "$t/3d_pixal3d_trellis2_image_to_model.json" -o wf.json; curl -fsSL "$t/3d_pixal3d_multi_views.json" -o wf_mv.json
[ -x "$py" ] || uv venv -q --python 3.12 .venv
uv pip install -q --python "$py" --no-deps --index-strategy unsafe-best-match -r "$here/requirements.lock" --extra-index-url https://download.pytorch.org/whl/cu130
"$py" - "$what" <<'PY'
import sys, torch
assert torch.cuda.is_available(), 'the packages do not see the NVIDIA card'      # before 26 GB, not after
from huggingface_hub import hf_hub_download as get
for repo, rev, files in (
    ('Comfy-Org/Pixal3D', '18e1dedea2294d98e81a74897e6e760fb268ac07', ['vae/trellis_2_shape_vae_bf16.safetensors', 'vae/trellis_2_texture_vae_bf16.safetensors', 'clip_vision/dino_v3_L_naf_fp32.safetensors', 'diffusion_models/pixal3d_bf16.safetensors']+(['diffusion_models/pixal3d_multiview_bf16.safetensors'] if sys.argv[1] == 'both' else [])),
    ('Comfy-Org/MoGe', '1484985258ba7ef45c314144fcf0e90924ffbf44', ['geometry_estimation/moge_2_vitl_normal_fp16.safetensors']),
    ('Comfy-Org/BiRefNet', '884af709e9b795d89dafbf97f29c8d6a2386f5c6', ['background_removal/birefnet.safetensors'])):
    for f in files: print(f, flush=True); get(repo, f, revision=rev, local_dir='ComfyUI/models')
open('models.ok', 'w').close()
PY
echo "INSTALLED $dir. Use: python \"$(cygpath -m "$here")/pixal.py\" picture.png out.glb, after references/pixal3d.md"
