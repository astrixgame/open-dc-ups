#!/bin/bash
cd "$(dirname "$0")/../.."
P=$(cat /tmp/u1pins.txt)
R=$(echo $P | tr ',' '\n' | tac | paste -sd,)
F="RT,SLOPE,BOOT1,LDRV1,PGOOD,$P"
run() { name=$1; order=$2
  mkdir -p hr_try; cp handroute/dc-ups.kicad_pcb hr_try/$name.kicad_pcb; cp handroute/dc-ups.kicad_pro hr_try/$name.kicad_pro
  timeout 1500 python3 tools/maze_route.py hr_try/$name.kicad_pcb --ripup=U1 --order=$order > ds/mr_$name.log 2>&1
  python3 tools/fill.py hr_try/$name.kicad_pcb >/dev/null 2>&1
  kicad-cli pcb drc hr_try/$name.kicad_pcb -o ds/drc_$name.rpt --severity-error >/dev/null 2>&1
  echo "$name: unconnected=$(grep -c '^\[unconnected' ds/drc_$name.rpt) copper_errors=$(grep '^\[' ds/drc_$name.rpt | grep -v -c -E 'unconnected|silk|courtyard') failed=$(grep -c FAILED ds/mr_$name.log)"
}
run failfirst "$F" &
run pinorder "$P" &
run reverse "$R" &
wait
