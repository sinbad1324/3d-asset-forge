#!/usr/bin/env bash
# Installs P3-SAM (Tencent, part of Hunyuan3D-Part): cuts an insect or a mechanical object into parts. Windows, NVIDIA card, Git Bash, uv.
# SAME LICENCE LIMITS AS HUNYUAN3D: NO RIGHTS IN THE EU, THE UK AND SOUTH KOREA. IT ALSO STARTS FROM THE WEIGHTS OF SONATA (META): CC-BY-NC 4.0, NOT FOR COMMERCIAL USE. About 6 GB of packages and 0.9 GB of models. ASK THE USER FIRST.
# bash install.sh      folder = $P3SAM_DIR, default ~/Documents/hunyuan3d_part. Interrupted? Run it again.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); dir=${P3SAM_DIR:-$HOME/Documents/hunyuan3d_part}; fail() { echo "FAILED: $*" >&2; exit 1; }
command -v uv >/dev/null || fail "uv is missing, see https://docs.astral.sh/uv/"
mkdir -p "$dir"; cd "$dir"; [ -d repo/.git ] || git clone -q -c core.autocrlf=false -c core.longpaths=true "${P3SAM_REPO:-https://github.com/Tencent-Hunyuan/Hunyuan3D-Part.git}" repo
[ "$(git -C repo rev-parse HEAD)" = e96be065375438962375b55326416291342958a7 ] || git -C repo checkout -q e96be065375438962375b55326416291342958a7 || fail "the copy of the program was cut short: delete $dir/repo and run this again"
py="$PWD/.venv/Scripts/python.exe"; [ -x "$py" ] || uv venv -q --python 3.10 .venv
uv pip install -q --python "$py" --no-deps --index-strategy unsafe-best-match -r "$here/requirements.lock" --extra-index-url https://download.pytorch.org/whl/cu128
"$py" - <<'PY'
# no flash attention on Windows; the models go beside the program (the original writes in /root and at the root of the disk)
p = 'repo/P3-SAM/model.py'; s = open(p, encoding='utf8', newline='').read()
for a, b in (("sonata.load(\"sonata\", repo_id=\"facebook/sonata\", download_root='/root/sonata')", "sonata.load(\"sonata\", repo_id=\"facebook/sonata\", download_root=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'weights', 'sonata'), custom_config=dict(enable_flash=False, enc_patch_size=[1024 for _ in range(5)]))"),
             ("os.path.join(os.path.expanduser('~'), '/.cache/p3sam/weights')", "os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'weights', 'p3sam')")):
    if b in s: continue
    assert a in s, 'model.py is not the expected version: '+a[:60]; s = s.replace(a, b)
open(p, 'w', encoding='utf8', newline='').write(s)
# the original reads --prompt_bs and forgets it: always 32 points at a time, more than a 16 GB card holds: 15 minutes instead of 1
p = 'repo/P3-SAM/demo/auto_mask.py'; s = open(p, encoding='utf8', newline='').read(); a = 'clean_mesh_flag=args.clean_mesh,)'
if 'prompt_bs=args.prompt_bs' not in s:
    assert s.count(a) == 2, 'auto_mask.py is not the expected version'; open(p, 'w', encoding='utf8', newline='').write(s.replace(a, 'clean_mesh_flag=args.clean_mesh, prompt_bs=args.prompt_bs,)'))
from huggingface_hub import hf_hub_download
hf_hub_download('facebook/sonata', 'sonata.pth', local_dir='weights/sonata'); hf_hub_download('tencent/Hunyuan3D-Part', 'p3sam/p3sam.safetensors', local_dir='weights/p3sam')
PY
echo "INSTALLED $dir. Use: bash \"$here/segment.sh\" <name>_shape.glb <species_dir>/p3sam"
