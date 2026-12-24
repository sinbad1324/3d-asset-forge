#!/usr/bin/env bash
# Installs the two picture makers of references/images.md. Windows, NVIDIA card of 16 GB, Git Bash, uv. ASK THE USER FIRST: the download, and the licence of FLUX 3.
# bash install.sh          both, about 50 GB          bash install.sh flux3 = 19 GB          bash install.sh zimage = 35 GB
# FLUX 3 Image Klein: FLUX Kommunity License. Pictures may be sold with a game under 5 million dollars of yearly revenue, after someone looked at them; say they are AI-made where the law asks; never to improve an AI of the same kind. Z-Image Turbo: Apache-2.0.
# Folder = $IMAGE_AI_DIR, default ~/Documents/image_ai. Interrupted? Run it again.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); dir=${IMAGE_AI_DIR:-$HOME/Documents/image_ai}; what=${1:-both}; fail() { echo "FAILED: $*" >&2; exit 1; }
case $what in both|flux3|zimage) ;; *) fail "choose flux3, zimage or nothing for both";; esac
command -v uv >/dev/null || fail "uv is missing, see https://docs.astral.sh/uv/"
mkdir -p "$dir"; cd "$dir"; py="$PWD/.venv/Scripts/python.exe"; [ -x "$py" ] || uv venv -q --python 3.12 .venv
uv pip install -q --python "$py" --no-deps --index-strategy unsafe-best-match -r "$here/requirements.lock" --extra-index-url https://download.pytorch.org/whl/cu128
"$py" - "$what" <<'PY'
import json, os, sys, torch
assert torch.cuda.is_available(), 'the packages do not see the NVIDIA card'      # before 50 GB, not after
from huggingface_hub import snapshot_download as get
if sys.argv[1] != 'zimage':
    print('FLUX 3: 15 GB', flush=True)
    get('unsloth/flux-3-image-klein-GGUF', revision='12ef13ce920d53f45fe805093910c899668b9e76', local_dir='flux3/transformer', allow_patterns=['flux-3-image-klein-Q8_0.gguf', 'LICENSE.md', 'NOTICE.md'])
    json.dump(dict(_class_name='Flux3Transformer2DModel', flow_map=True), open('flux3/transformer/config.json', 'w'))      # the 16-step version
    get('Qwen/Qwen3-VL-4B-Instruct', revision='ebb281ec70b05090aa6165b016eac8ec08e71b17', local_dir='flux3/text_encoder')
    get('black-forest-labs/FLUX.2-klein-4B', revision='e7b7dc27f91deacad38e78976d1f2b499d76a294', local_dir='flux3/vae_repo', allow_patterns=['vae/*', 'LICENSE*']); open('flux3/models.ok', 'w').close()
if sys.argv[1] != 'flux3':
    print('Z-Image Turbo: 31 GB', flush=True)
    get('Tongyi-MAI/Z-Image-Turbo', revision='f332072aa78be7aecdf3ee76d5c247082da564a6', local_dir='z-image', ignore_patterns=['assets/*']); open('z-image/models.ok', 'w').close()
PY
echo "INSTALLED $dir. Use: \"$(cygpath -m "$py")\" \"$(cygpath -m "$here")/picture.py\" jobs.json, after references/images.md"
