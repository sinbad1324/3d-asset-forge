#!/bin/bash
# usage: run_p3_rig.sh <species_dir> <in.glb> <profile.json> <out_prefix>      the last three are relative to <species_dir>, like the paths inside the profile
# env, all optional: BLENDER (blender.exe), PYVENV (python with numpy and scipy, default the one of Hunyuan3D), PIPE (this folder)
set -euo pipefail
BLENDER="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"; PIPE="${PIPE:-$(cd "$(dirname "$0")" && pwd)}"
PYVENV="${PYVENV:-${HUNYUAN_DIR:-$HOME/Documents/hunyuan3d}/.venv/Scripts/python.exe}"
cd "$1"; glb=$2 profile=$3 out=$4 work=$4_profile.json      # your profile is only read; the copy says where the labels are
copy() { "$PYVENV" -I -c "import json,sys; p,w,o,dump=sys.argv[1:]; d=json.load(open(p,encoding='utf8')); q=d['p3sam']; q.pop('dump',None); q['labels_npy']=o+'_labels.npy'; q.update({'dump':o+'_dump.npz'} if dump=='1' else {}); json.dump(d,open(w,'w'))" "$profile" "$work" "$out" "$1"; }
rig() { log=$("$BLENDER" -b --factory-startup --python-exit-code 1 --python "$PIPE/rig_generic.py" -- "$glb" "$work" "$out" 2>&1) || { echo "$log" | tail -20; echo "FAILED: $1"; exit 1; }; }
copy 1; rig "Blender could not read the model or the profile"      # 1) Blender writes the points and faces, then stops
"$PYVENV" -I "$PIPE/p3_prepare.py" "$work"                          # 2) labels outside Blender (no scipy inside)
copy 0; rig "the rig"; echo "$log" | grep -E "RIGID|Error|line " || { echo "$log" | tail -20; echo "FAILED: no rigid piece was made"; exit 1; }      # 3) rigid rig
