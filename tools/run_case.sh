#!/usr/bin/env bash
# Usage: OC=/path/to/OpenCourant run_case.sh CASE   (inside the folder with CASE_0000.rad and CASE_0001.rad)
set -euo pipefail
: "${OC:?set OC to the OpenCourant folder}"
case_name=$1
tools=$(cd "$(dirname "$0")" && pwd)
export RAD_CFG_PATH=$OC/hm_cfg_files RAD_H3D_PATH=$OC/extlib/h3d/lib/linux64 OMP_STACKSIZE=400m
export LD_LIBRARY_PATH=$OC/extlib/hm_reader/linux64:${LD_LIBRARY_PATH:-} OMP_NUM_THREADS=${OMP_NUM_THREADS:-4}
"$OC/exec/starter_linux64_gf" -i "${case_name}_0000.rad" -np 1
grep -qE '^ +0 ERROR\(S\)' "${case_name}_0000.out" || { echo "The Starter reported errors" >&2; exit 1; }
grep -qE '^ +0 WARNING\(S\)' "${case_name}_0000.out" || echo "WARNING: the Starter gave warnings, see ${case_name}_0000.out" >&2
"$OC/exec/engine_linux64_gf" -i "${case_name}_0001.rad"
grep -q "NORMAL TERMINATION" "${case_name}_0001.out" || { echo "The Engine did not finish properly" >&2; exit 1; }
steps=()
shopt -s nullglob
for z in "${case_name}"A[0-9][0-9][0-9].gz; do gunzip -f "$z"; done
for a in "${case_name}"A[0-9][0-9][0-9]; do "$OC/exec/anim_to_vtk_linux64_gf" "$a" > "$a.vtk"; steps+=("$a.vtk"); done
python3 "$tools/../opencourant.gid/tools/vtk2gid.py" "$case_name" "${steps[@]}"
