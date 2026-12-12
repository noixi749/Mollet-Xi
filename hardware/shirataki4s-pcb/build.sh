#!/bin/sh
# 使い方: ./build.sh 名前   （部品を置く → 自前の配線 → GND ベタ → DRC）
set -e
N=$1
python3 make_board.py $N.kicad_pcb > /dev/null
for s in "" r f; do python3 project.py $N$s.kicad_pro; done
python3 router.py $N.kicad_pcb ${N}r.kicad_pcb | grep -v " OK "
python3 finish.py ${N}r.kicad_pcb ${N}f.kicad_pcb
