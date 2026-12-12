マップ見る君（L500V・見るだけ）の 5×7cm 穴あき基板 1 枚版（ファーム 1.1.0）

layout.py       部品の穴・裏の裸線・ジャンパ・外への線と、あるべき回路のつながり。python3 layout.py で検査
                （ESP32 の上のヘッダが a 行・b 行のどちらでも、両方を検査する）
render.py       部品面と裏の図（SVG）
figs.py         MP1584・車への配線の図
stages.py       作り方 PDF の段階ごとの図（今付ける部品・今張る線を濃く）と、基本のわざの図
print_guide.py  作り方 PDF の中身（manual.html）。Chrome で A4 に印刷すると PDF になる
build_guide.py  作り方のページ（guide.html）
make_app.py     manual.html から、作り方アプリの画面（app.html → app/mapmiru-guide/assets/index.html）を作る

マップ見る君_作り方_1枚基板.pdf  できあがりの PDF

配置を変えたら：python3 layout.py →「問題なし」を確かめてから python3 print_guide.py && python3 make_app.py
