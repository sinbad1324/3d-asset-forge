#!/usr/bin/env bash
# Installs Hunyuan3D 2.1 (Tencent) on Windows without the CUDA toolkit: NVIDIA card with 16 GB, Git Bash, uv, Visual Studio with the C++ tools.
# ITS LICENCE GIVES NO RIGHTS IN THE EU, THE UK AND SOUTH KOREA. Downloads and disk: about 25 GB. ASK THE USER FIRST.
# bash install.sh      folder = $HUNYUAN_DIR, default ~/Documents/hunyuan3d. Interrupted? Run it again: it goes on where it stopped.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); dir=${HUNYUAN_DIR:-$HOME/Documents/hunyuan3d}; repo=${HUNYUAN_REPO:-https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1.git}; fail() { echo "FAILED: $*" >&2; exit 1; }
command -v uv >/dev/null || fail "uv is missing, see https://docs.astral.sh/uv/"
vs=$("/c/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe" -products '*' -version '[17,18)' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath 2>/dev/null | head -1 | tr -d '\r') || true
[ -n "$vs" ] || fail "Visual Studio 2022 (or its Build Tools) with 'Desktop development with C++' is missing"
[ -d "$dir/.git" ] || git clone -q -c core.autocrlf=false -c core.longpaths=true "$repo" "$dir"
cd "$dir"; [ "$(git rev-parse HEAD)" = 82920d643c0dc2f7bfd7255f45f62d386edfe60c ] || git checkout -q 82920d643c0dc2f7bfd7255f45f62d386edfe60c
py="$PWD/.venv/Scripts/python.exe"; [ -x "$py" ] || uv venv -q --python 3.10 .venv
uv pip install -q --python "$py" --no-deps --index-strategy unsafe-best-match -r "$here/requirements.lock" --extra-index-url https://download.pytorch.org/whl/cu128
"$py" "$here/windows.py"      # the rasteriser on the processor, no bpy inside: changes made here, no code of Tencent is copied in this repository
build() {      # folder, setup file, name of the result (relative path to python: a user name with an accent would break the .bat): compiled with Visual Studio, kept when it exists
  compgen -G "$1/$3*.pyd" >/dev/null && return 0
  printf '@echo off\r\ncall "%s\\VC\\Auxiliary\\Build\\vcvars64.bat" >nul\r\nset DISTUTILS_USE_SDK=1\r\n..\\..\\.venv\\Scripts\\python.exe %s build_ext --inplace\r\n' "$vs" "$2" > "$1/build_here.bat"
  (cd "$1" && cmd //c '.\build_here.bat' > build_here.log 2>&1) || true; compgen -G "$1/$3*.pyd" >/dev/null || fail "$1 does not compile, see $dir/$1/build_here.log"
}
build hy3dpaint/custom_rasterizer setup_cpu.py custom_rasterizer_kernel; build hy3dpaint/DifferentiableRenderer setup_inpaint.py mesh_inpaint_processor
f=hy3dpaint/ckpt/RealESRGAN_x4plus.pth; sum=4fa0d38905f75ac06eb49a7951b426670021be3018265fd191d2125df9d682f1; ok() { [ -f "$1" ] && [ "$(sha256sum "$1" | cut -c1-64)" = $sum ]; }; mkdir -p hy3dpaint/ckpt
ok $f || { curl -L --fail --retry 5 -C - -o $f.part https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth || true; ok $f.part || fail "$f is incomplete, run this again. Same message twice: delete $f.part first"; mv $f.part $f; }
cp "$here"/../generate/{run_paint,run_shape,obj2glb,render_glb}.py .
(cd hy3dpaint && "$py" -c "import sys, torch; sys.path[:0] = ['custom_rasterizer', '.']; import custom_rasterizer_kernel, xatlas, diffusers, pymeshlab, rembg; from DifferentiableRenderer import mesh_inpaint_processor; assert torch.cuda.is_available(), 'no NVIDIA card seen by PyTorch'")
echo "INSTALLED $dir. The first generation downloads the models (about 18 GB, once). Try: \"$py\" \"$here/../generate/generate.py\" <picture> <out_dir> test"
