#!/usr/bin/env bash
# Skeleton + weights for a model, with UniRig: bash rig.sh in.glb out_dir [seed, default 12345] [default|max] [all|skeleton|skin]
# Writes skeleton.fbx, skin.fbx and rigged.glb (the model with its textures). "skin" reuses the skeleton.fbx already in out_dir, edited by hand or not.
# "max" = 30 beams, 4 times more points, grid 384: slower, needs the whole card, and no better on average (references/unirig.md).
# Calls the Python programs directly, because UniRig's launch/*.sh hide failures, and works on a copy, because UniRig writes next to its input.
set -euo pipefail
fail() { echo "FAILED: $*" >&2; exit 1; }
[ $# -ge 2 ] || fail "usage: rig.sh in.glb out_dir [seed] [default|max] [all|skeleton|skin]"
in=$(realpath "$1"); [ -s "$in" ] || fail "$1 not found"; ext=$(echo "${in##*.}" | tr A-Z a-z); case $ext in glb|vrm) ;; *) fail ".$ext refused: give a .glb, the other formats keep their textures in separate files and would lose them";; esac
mkdir -p "$2"; out=$(realpath "$2"); seed=${3:-12345}; seed=${seed#seed=}; [[ $seed =~ ^[0-9]+$ ]] || fail "the seed must be a number, not $seed"; q=${4:-default}; step=${5:-all}
case $q in
  max) sk=configs/task/max_skeleton.yaml; sw=configs/task/max_skin.yaml; faces=200000; mib=13000;;
  default) sk=configs/task/quick_inference_skeleton_articulationxl_ar_256.yaml; sw=configs/task/quick_inference_unirig_skin.yaml; faces=50000; mib=8000;;
  *) fail "unknown quality $q";;
esac
case $step in all|skeleton|skin) ;; *) fail "unknown step $step";; esac
cd "${UNIRIG_DIR:-$HOME/Documents/unirig}" 2>/dev/null && [ -s weights/skin.ckpt ] || fail "UniRig is not installed: scripts/unirig/install.sh"
free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1); [ "$free" -ge $mib ] || fail "$free MiB free on the card, $mib needed: another generation is running, wait for it"
export PATH="$PWD/.venv/Scripts:$PATH" PYTHONUTF8=1 WANDB_MODE=disabled
w=tmp/job_$$; mkdir -p $w; trap 'rm -rf "$w"' EXIT; m=$w/model.$ext; cp "$in" "$m"
extract() { python -m src.data.extract --config=configs/data/quick_inference.yaml --require_suffix=obj,fbx,FBX,dae,glb,gltf,vrm --force_override=true --num_runs=1 --id=0 --time=$$ --faces_target_count=$faces --input="$1" --output_dir=$w/npz; }
need() { [ -s "$1" ] || fail "$1 was not written"; cp "$1" "$out/"; }
if [ $step != skin ]; then extract "$m"; python run.py --task=$sk --seed=$seed --input="$m" --output=$w/skeleton.fbx --npz_dir=$w/npz; need $w/skeleton.fbx; fi
if [ $step != skeleton ]; then
  [ -s "$out/skeleton.fbx" ] || fail "no skeleton.fbx in $out"; cp "$out/skeleton.fbx" $w/; extract $w/skeleton.fbx
  python run.py --task=$sw --seed=$seed --input=$w/skeleton.fbx --output=$w/skin.fbx --npz_dir=$w/npz --data_name=raw_data.npz; need $w/skin.fbx
  python -m src.inference.merge --require_suffix=obj,fbx,FBX,dae,glb,gltf,vrm --num_runs=1 --id=0 --source=$w/skin.fbx --target="$m" --output=$w/rigged.glb; need $w/rigged.glb
fi
echo "OK $out"
