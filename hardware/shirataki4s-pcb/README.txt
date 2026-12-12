SHIRATAKI 4スト 1 枚基板 r1（JLCPCB で部品まで付けてもらう版・85×66mm・2 層）

jlcpcb/                         JLCPCB にそのまま上げるファイル
  SHIRATAKI4S-r1_JLCPCB_gerber.zip   基板（解凍しない）
  SHIRATAKI4S-r1_BOM.csv             部品表（LCSC の番号つき）
  SHIRATAKI4S-r1_CPL.csv             部品の位置と向き
SHIRATAKI4S-r1.kicad_pcb / .kicad_pro   KiCad 7 の基板

作り直し（KiCad 7 と python3・numpy・scipy・scikit-image・gcc が要る）
  gcc -O3 -shared -fPIC -o astar.so astar.c
  ./build.sh b      … 部品を置く（parts.py・place.py・silk.py）→ 配線（router.py）→ GND ベタと DRC（finish.py）
  python3 jlc_out.py bf.kicad_pcb out   … ガーバー・BOM・CPL

ESP32 の足はサブ基板版と同じ（ファーム 1.3 以降がそのまま動く）
  D27 ピックアップ  D25 点火  D34 負圧  D35 電池  D32 水温  D21/D22 タコの OLED（I2C）
  まだファームで使っていない口：VP=AIN1  VN=AIN2  D33=AIN3（0〜5V）  D26=パルス入力 2  D13=OUT1  D4=OUT2
