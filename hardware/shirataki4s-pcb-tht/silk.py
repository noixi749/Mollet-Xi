# シルクの文字（make_board.py から exec）
from place import MODULE
S = 0.9
blocks = [('T1', 'T1 AIN1', ('5V', 'S', 'G')), ('T2', 'T2 AIN2', ('5V', 'S', 'G')), ('T3', 'T3 MAP', ('5V', 'S', 'G')),
          ('T4', 'T4 AIN3', ('5V', 'S', 'G')), ('T5', 'T5 WT PICKUP', ('WT', 'P+', 'P-')), ('T6', 'T6 P2', ('5V', 'S', 'G'))]
for ref, title, pins in blocks:
    x0, y0, _ = POS[ref]
    for i, p in enumerate(pins):
        text(p, x0 + 3.5 * i, 79.2, 0.8, bold=True)
    text(title, x0 + 3.5, 69.6, 0.8)
x0 = POS['J2'][0]
text('GND', x0, 79.2, 0.8, bold=True); text('COIL-', x0 + 5.08, 79.2, 0.8, bold=True)
# 電源
text('+12V', 88.4, 16.0, S, bold=True, just='r'); text('GND', 88.4, 10.9, S, bold=True, just='r')
# 出力
x0 = POS['T7'][0]
text('OUT1', x0, 10.9, 0.8); text('OUT2', x0 - 3.5, 10.9, 0.8); text('+12V', x0 - 7.0, 10.9, 0.8); text('T7', x0 + 3.0, 8.0, 0.8, bold=True, just='l')
# ピンヘッダ
for ref, labels in (('J6', ('VDD', 'GND', 'SCK', 'SDA')), ('J7', ('3V3', 'GND', 'SCL', 'SDA')),
                    ('J8', ('5V', '3V3', 'GND', '16', '17', '18', '19', '23'))):
    x0, y0, _ = POS[ref]
    for i, l in enumerate(labels):
        text(l, x0 + 2.54 * i, y0 + 2.3, 0.7)
text('OLED', POS['J6'][0] + 3.81, 1.4, 0.8, bold=True)
text('I2C', POS['J7'][0] + 3.81, 1.4, 0.8, bold=True)
text('EXP', POS['J8'][0] + 8.89, 1.4, 0.8, bold=True)
x0, y0, _ = POS['J9']
for i, l in enumerate(('IN+', 'IN-', 'OUT+', 'OUT-')):
    text(l, x0 + 2.54 * i, y0 - 2.2, 0.7)
# MP1584 を貼る所
mx0, my0, mx1, my1 = MODULE
for a, b in (((mx0, my0), (mx1, my0)), ((mx1, my0), (mx1, my1)), ((mx1, my1), (mx0, my1)), ((mx0, my1), (mx0, my0))):
    silk_line(a, b)
text('MP1584', (mx0 + mx1) / 2, (my0 + my1) / 2 - 1.2, 1.4, bold=True)
text('(5.0V) TAPE HERE', (mx0 + mx1) / 2, (my0 + my1) / 2 + 1.2, 0.8)
# ジャンパー
for ref in ('JP1', 'JP2', 'JP3', 'JP4'):
    x0, y0, _ = POS[ref]
    text('PU', x0 + 1.9, y0 + 1.27, 0.7, just='l')
# ESP32 の向き
xa, xb = 10.0 - 1.6, 10.0 + 35.56 + 1.6
silk_line((xa, 18.9), (xb, 18.9)); silk_line((xa, 47.7), (xb, 47.7))
text('ANTENNA <', 6.0, 33.0, 0.8, rot=90)
text('USB >', 51.2, 33.0, 0.9, bold=True, rot=90)
text('EN', 10.0, 48.5, 0.6); text('VIN', 45.56, 48.5, 0.6)
text('D23', 10.0, 17.9, 0.6); text('3V3', 45.56, 17.9, 0.6)
# IGBT
text('IGBT', 94.0, 52.6, 0.8, bold=True)
text('G', 93.2, 58.0, 0.7); text('C', 93.2, 60.5, 0.7); text('E', 93.2, 63.1, 0.7)
text('HIGH VOLTAGE', 88.6, 66.0, 0.7, rot=90)
# 裏
for (s_, y_, sz) in (('SHIRATAKI 4S  r1T', 30.0, 1.8), ('Mollet Xi / Naohisa Akiyama', 33.5, 1.1), ('JLCJLCJLCJLC', 37.0, 1.0)):
    t = pcbnew.PCB_TEXT(board); t.SetText(s_); t.SetPosition(V(50.0, y_)); t.SetLayer(pcbnew.B_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(sz), mm(sz))); t.SetTextThickness(mm(sz * 0.18)); t.SetMirrored(True); board.Add(t)
