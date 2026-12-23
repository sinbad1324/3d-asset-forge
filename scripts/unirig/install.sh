#!/usr/bin/env bash
# Installs UniRig (VAST-AI, MIT licence): automatic skeleton and skin weights. Windows, NVIDIA card, Git Bash, uv.
# Downloads about 10 GB and takes 13 GB on the disk: ASK THE USER FIRST.
# bash install.sh      folder = $UNIRIG_DIR, default ~/Documents/unirig. Interrupted? Run it again: it goes on where it stopped.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); dir=${UNIRIG_DIR:-$HOME/Documents/unirig}; py=.venv/Scripts/python.exe
command -v uv >/dev/null || { echo "FAILED: uv is missing, see https://docs.astral.sh/uv/" >&2; exit 1; }
[ -d "$dir/.git" ] || git clone -q -c core.autocrlf=false https://github.com/VAST-AI-Research/UniRig "$dir"
cd "$dir"; git checkout -q 6793c6640ff01c8fb389f3993434124bb43d2933
[ -f test_flash_shim.py ] || git apply --whitespace=nowarn "$here/windows.patch"      # no Windows build of flash_attn exists: same functions on PyTorch, see the test
[ -x $py ] || uv venv -q --python 3.11 .venv
# every version is fixed; the four packages built for this card carry a +tag, which PyPI refuses: nobody can publish a namesake there
uv pip install -q --python $py --no-deps --index-strategy unsafe-best-match -r "$here/requirements.lock" --extra-index-url https://download.pytorch.org/whl/cu128 --extra-index-url https://download.blender.org/pypi/ -f https://data.pyg.org/whl/torch-2.7.1+cu128.html
mkdir -p weights; ok() { [ -f "$1" ] && [ "$(sha256sum "$1" | cut -c1-64)" = "$2" ]; }
get() {      # name, file on Hugging Face at a fixed revision, sha256 published there
  local f=weights/$1.ckpt; ! ok $f $3 || return 0
  curl -L --fail --retry 5 -C - -o $f.part "https://huggingface.co/VAST-AI/UniRig/resolve/36842e2b5947e9e60f89275b83208c8e74071c63/$2" || true
  ok $f.part $3 || { echo "FAILED: $f is incomplete, run this again. Same message twice: delete $f.part first" >&2; exit 1; }; mv $f.part $f
}
get skeleton skeleton/articulation-xl_quantization_256/model.ckpt d8cf9b42d56e7bc316d293597ecf8c4c39a8631cdd44a261ecf388242fabd0f4
get skin skin/articulation-xl/model.ckpt 9d40cf42fb9d4c10d8b373d9f4f557c6fbbc5ebacae7ae6b3dce5a0d8a18bc33
$py test_flash_shim.py; $py -c "import torch, bpy, open3d, torch_scatter, torch_cluster, spconv.pytorch; assert torch.cuda.is_available(), 'no NVIDIA card seen by PyTorch'"
echo "INSTALLED $dir. Try: bash \"$here/rig.sh\" \"$dir/examples/giraffe.glb\" <out_dir>"
