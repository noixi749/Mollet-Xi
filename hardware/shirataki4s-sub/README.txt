SHIRATAKI 4スト のサブ基板（5×7cm・24×18 穴）

layout.py       部品の穴・裏の裸線・ジャンパ・外への線と、あるべき回路のつながり。python3 layout.py で検査
render.py       部品面と裏の図（SVG）
figs.py         SHIRATAKI 基板・MP1584・ESP32 の足・車への配線の図
build_guide.py  作り方のページ（guide.html）を作る

配置を変えたら python3 layout.py で「問題なし」を確かめてから、python3 build_guide.py
