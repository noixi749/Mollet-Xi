#!/bin/sh
# 使い方: ./render.sh 名前.kicad_pcb 出力名
kicad-cli pcb export svg --layers F.Cu,F.SilkS,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet -o $2_F.svg $1 >/dev/null 2>&1
kicad-cli pcb export svg --layers B.Cu,Edge.Cuts --page-size-mode 2 --exclude-drawing-sheet -o $2_B.svg $1 >/dev/null 2>&1
rsvg-convert -w 1700 -b white $2_F.svg -o $2_F.png
rsvg-convert -w 1700 -b white $2_B.svg -o $2_B.png
