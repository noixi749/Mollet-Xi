SHIRATAKI 4スト 1 枚基板 r1T（足付き部品・自分ではんだ付けする版・100×80mm・2 層）

jlcpcb/SHIRATAKI4S-r1T_JLCPCB_gerber.zip   JLCPCB に上げる基板（基板だけ頼む。部品付けは頼まない）
jlcpcb/SHIRATAKI4S-r1T_parts_map.png       部品の値を書いた配置図
SHIRATAKI4S-r1T.kicad_pcb / .kicad_pro      KiCad 7 の基板

回路と ESP32 の足は r1（表面実装版、../shirataki4s-pcb）と同じ。点火・ピックアップ・負圧・電池・水温はサブ基板版と同じ部品。
作り直し：gcc -O3 -shared -fPIC -o astar.so astar.c && ./build.sh b
