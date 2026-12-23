#!/usr/bin/env bash
# bash segment.sh <name>_shape.glb <out_dir>      One number per face, one part = one number: <out_dir>/auto_mask_mesh_final_face_ids.npy, the "ids_path" of the profile. Look at auto_mask_mesh_final.glb (one colour per part).
# 2 points at a time: 7 GB of card memory, about 1 minute; from 8 on it overflows a 16 GB card and takes 15 to 20.
# GPU: never with Hunyuan3D, UniRig or Kimodo. Give it the UNTEXTURED shape of generate.py: the profile names the same file as "shape_path".
set -euo pipefail
shims=$(cygpath -w "$(cd "$(dirname "$0")/../rig/shims" && pwd)"); dir=${P3SAM_DIR:-$HOME/Documents/hunyuan3d_part}; mkdir -p "$2"
glb=$(cygpath -wa "$1"); out=$(cygpath -wa "$2"); cd "$dir/repo/P3-SAM/demo"
PYTHONPATH="$shims" PYTHONIOENCODING=utf-8 "$dir/.venv/Scripts/python.exe" auto_mask.py --mesh_path "$glb" --output_path "$out" --parallel 0 --prompt_bs 2 > "$out/p3sam.log" 2>&1 || { tail -5 "$out/p3sam.log"; exit 1; }
[ -s "$out/auto_mask_mesh_final_face_ids.npy" ] || { echo "FAILED: no labels, see $out/p3sam.log"; exit 1; }
echo "PARTS $out"
