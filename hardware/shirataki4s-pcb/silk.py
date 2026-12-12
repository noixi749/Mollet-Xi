# シルクの文字（make_board.py から exec）
S = 0.9
# 下の端子台：前（線を差す側）に足の名前、後ろに名前
blocks = [('T1', 'AIN1 VP', ('5V', 'S', 'G')), ('T2', 'AIN2 VN', ('5V', 'S', 'G')), ('T3', 'MAP D34', ('5V', 'S', 'G')),
          ('T4', 'AIN3 D33', ('5V', 'S', 'G')), ('T5', 'WT  PICKUP', ('WT', 'P+', 'P-')), ('T6', 'P2 D26', ('5V', 'S', 'G'))]
for ref, title, pins in blocks:
    x0, y0, _ = POS[ref]
    for i, p in enumerate(pins):
        text(p, x0 + 3.5 * i, 65.35, S, bold=True)
    text(title, x0 + 3.5, 55.7, 0.8)
x0 = POS['J2'][0]
text('GND', x0, 65.35, S, bold=True); text('COIL-', x0 + 5.08, 65.35, S, bold=True)
# 右上の電源
text('+12V', 73.7, 15.6, S, bold=True, just='r'); text('GND', 73.7, 11.7, S, bold=True, just='r')
# 上の出力
x0 = POS['T7'][0]
text('OUT1', x0, 10.4, 0.8); text('OUT2', x0 - 3.5, 10.4, 0.8); text('+12V', x0 - 7.0, 10.4, 0.8)
# ピンヘッダ
for ref, labels in (('J6', ('VDD', 'GND', 'SCK', 'SDA')), ('J7', ('3V3', 'GND', 'SCL', 'SDA')),
                    ('J8', ('5V', '3V3', 'GND', '16', '17', '18', '19', '23'))):
    x0, y0, _ = POS[ref]
    for i, l in enumerate(labels):
        text(l, x0 + 2.54 * i, y0 + 2.3, 0.7)
text('OLED', POS['J6'][0] + 3.81, 1.2, 0.8, bold=True)
text('I2C', POS['J7'][0] + 3.81, 1.2, 0.8, bold=True)
text('EXP', POS['J8'][0] + 8.89, 1.2, 0.8, bold=True)
# ジャンパー
for ref in ('JP2', 'JP3', 'JP4'):
    x0, y0, _ = POS[ref]
    text('PU', x0 + 1.27, y0 - 1.9, 0.7)
text('PU', POS['JP1'][0] + 2.0, POS['JP1'][1] + 1.27, 0.7, just='l')
# ESP32 の向き
xa, xb = 9.0 - 1.6, 9.0 + 35.56 + 1.6
silk_line((xa, 12.9), (xb, 12.9)); silk_line((xa, 41.7), (xb, 41.7))
text('ESP32 DevKit 30pin', 27.0, 21.2, 1.2, bold=True)
text('ANTENNA <', 6.0, 28.0, 0.8, rot=90)
text('USB >', 46.6, 28.0, 0.9, bold=True, rot=90)
text('EN', 9.0, 42.6, 0.6); text('VIN', 44.56, 42.6, 0.6)
text('D23', 9.0, 11.9, 0.6); text('3V3', 44.56, 11.9, 0.6)
text('J4: 25.4mm  J5: 22.9mm', 27.0, 23.4, 0.7)
# IGBT
text('IGBT', 78.2, 37.0, 0.8, bold=True)
text('G', 78.0, 43.0, 0.7); text('C', 78.0, 45.5, 0.7); text('E', 78.0, 48.1, 0.7)
text('HIGH VOLTAGE', 73.6, 52.0, 0.7, rot=90)
# 名前
for (s_, y_, sz) in (('SHIRATAKI 4S  r1', 26.0, 1.6), ('Mollet Xi / Naohisa Akiyama', 29.0, 1.0), ('JLCJLCJLCJLC', 32.0, 1.0)):
    t = pcbnew.PCB_TEXT(board); t.SetText(s_); t.SetPosition(V(42.5, y_)); t.SetLayer(pcbnew.B_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(sz), mm(sz))); t.SetTextThickness(mm(sz * 0.18)); t.SetMirrored(True); board.Add(t)
