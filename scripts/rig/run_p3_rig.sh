#!/bin/bash
# usage: run_p3_rig.sh <species_dir> <in.glb> <profile_p3.json> <out_prefix>
# env: BLENDER (blender.exe path), PIPE (this scripts/blender folder), PYVENV (python of the hunyuan3d venv: has numpy+scipy)
BLENDER="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}"; PIPE="${PIPE:-$(cd "$(dirname "$0")" && pwd)}"
PYVENV="${PYVENV:?set PYVENV to the hunyuan3d venv python (needs numpy+scipy)}"
cd "$1" && python - "$3" <<'PY'
import json,sys; p=sys.argv[1]; d=json.load(open(p)); b=p.rsplit('.',1)[0]
d['p3sam'].update(dump=b+'_dump.npz', labels_npy=b+'_labels.npy'); json.dump(d,open(p,'w'))
PY
"$BLENDER" -b --factory-startup --python-exit-code 1 --python "$PIPE/rig_generic.py" -- "$2" "$3" "$4" >/dev/null 2>&1      # 1) Blender dumps V,F
"$PYVENV" -I "$PIPE/p3_prepare.py" "$3" || exit 1                                                        # 2) labels outside Blender (no scipy inside)
python - "$3" <<'PY'
import json,sys; p=sys.argv[1]; d=json.load(open(p)); d['p3sam'].pop('dump'); json.dump(d,open(p,'w'))
PY
"$BLENDER" -b --factory-startup --python-exit-code 1 --python "$PIPE/rig_generic.py" -- "$2" "$3" "$4" 2>&1 | grep -E "RIGID|Error|Traceback|line "   # 3) rigid rig
