# SHIRATAKI 4スト 1枚基板 r1T（足付き部品・自分ではんだ付け）の部品と回路
# 部品：ref -> (値, フットプリント, 説明)   回路：NETS[net] = [(ref, pad), ...]

FP = {
    'R': 'Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal',
    'C': 'Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm',
    'CP10': 'Capacitor_THT:CP_Radial_D10.0mm_P5.00mm',
    'DO35': 'Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal',
    'DO41': 'Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal',
    'DO15': 'Diode_THT:D_DO-15_P12.70mm_Horizontal',
    'TO92': 'Package_TO_SOT_THT:TO-92_Inline_Wide',
    'DIP8': 'Package_DIP:DIP-8_W7.62mm',
    'TO220V': 'Package_TO_SOT_THT:TO-220-3_Vertical',
    'SOCK15': 'Connector_PinSocket_2.54mm:PinSocket_1x15_P2.54mm_Vertical',
    'HDR2': 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',
    'HDR4': 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',
    'HDR8': 'Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical',
    'TB3': 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-3-3.5-H_1x03_P3.50mm_Horizontal',
    'TB2W': 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal',
    'HOLE': 'MountingHole:MountingHole_3.2mm_M3',
}

P = {}


def part(ref, val, fp, note=''):
    P[ref] = dict(val=val, fp=FP[fp], lcsc='', jlc=False, note=note)


def R(ref, v):
    part(ref, v, 'R')


def C(ref, v='100nF'):
    part(ref, v, 'C')


NETS = {}


def n(net, *pins):
    for p in pins:
        r, pad = p.split('.')
        NETS.setdefault(net, []).append((r, pad))


# ---------------- 電源 ----------------
part('J1', 'PWR', 'TB2W', '端子台 5.08mm 2極（+12V・GND）')
part('D1', '1N5819', 'DO41', '逆接続よけ')
part('D2', 'P6KE18A', 'DO15', 'サージ吸収')
part('C1', '470uF', 'CP10', '470µF 25V 電解')
part('J9', 'MP1584', 'HDR4', 'MP1584 への線（IN+・IN−・OUT+・OUT−）')
R('R4', '10R')
part('U2', '78L05', 'TO92', 'センサー用 5V')
C('C7'); C('C8')

n('VIN12', 'J1.1', 'D1.2', 'R42.1')
n('VBAT', 'D1.1', 'D2.1', 'C1.1', 'J9.1', 'R4.1', 'D60.1', 'D61.1', 'T7.3')
n('V5', 'J9.3', 'J3.15', 'U3.8', 'C6.1', 'R11.1', 'R23.1', 'Q2.1', 'R33.2', 'J8.1')
n('U2IN', 'R4.2', 'U2.3', 'C7.1')
n('V5S', 'U2.1', 'C8.1', 'T1.1', 'T2.1', 'T3.1', 'T4.1', 'T6.1', 'JP1.1', 'JP2.1', 'JP3.1', 'JP4.1')

# ---------------- ESP32 DevKit（30 ピン） ----------------
part('J3', 'ESP32 下の列', 'SOCK15', 'メスヘッダ 1×15')
part('J4', 'ESP32 上の列（幅25.4）', 'SOCK15', 'メスヘッダ 1×15（J4 か J5 の片方）')
part('J5', 'ESP32 上の列（幅22.9）', 'SOCK15', 'メスヘッダ 1×15（J4 か J5 の片方）')
BOT = ['EN', 'VP', 'VN', 'D34', 'D35', 'D32', 'D33', 'D25', 'D26', 'D27', 'D14', 'D12', 'D13', 'GND', 'VIN']
TOP = ['D23', 'D22', 'TX0', 'RX0', 'D21', 'D19', 'D18', 'D5', 'TX2', 'RX2', 'D4', 'D2', 'D15', 'GND', '3V3']
ESPNET = {'VP': 'AIN1_ADC', 'VN': 'AIN2_ADC', 'D34': 'MAP_ADC', 'D35': 'BAT_ADC', 'D32': 'WT_ADC', 'D33': 'AIN3_ADC',
          'D25': 'IGN', 'D26': 'P2_OUT', 'D27': 'PU_OUT', 'D13': 'OUT1_G', 'GND': 'GND',
          'D23': 'X23', 'D22': 'SCL', 'D21': 'SDA', 'D19': 'X19', 'D18': 'X18', 'TX2': 'X17', 'RX2': 'X16',
          'D4': 'OUT2_G', '3V3': 'V3'}
for i, name in enumerate(BOT):
    if name in ESPNET:
        n(ESPNET[name], f'J3.{i + 1}')
for j in ('J4', 'J5'):
    for i, name in enumerate(TOP):
        if name in ESPNET:
            n(ESPNET[name], f'{j}.{i + 1}')

# ---------------- ピックアップ（LM393 の A）サブ基板版と同じ ----------------
part('U3', 'LM393', 'DIP8', 'LM393（8 ピン DIP）')
C('C6')
R('R10', '10k')
part('D10', '1N4148', 'DO35'); part('D11', 'BAT85', 'DO35')
R('R11', '100k'); R('R12', '1k')
R('R13', '1M'); R('R14', '4.7k')
n('PU_A', 'T5.2', 'R10.1')
n('PUIN', 'R10.2', 'D10.2', 'D11.1', 'U3.3', 'R13.2')
n('REFA', 'R11.2', 'R12.1', 'U3.2')
n('PU_OUT', 'U3.1', 'R13.1', 'R14.1')

# ---------------- パルス入力 2（LM393 の B） ----------------
R('R20', '4.7k'); R('R21', '10k'); R('R22', '10k'); C('C20', '1nF')
part('D20', 'BAT85', 'DO35')
R('R23', '100k'); R('R24', '33k'); R('R25', '1M'); R('R26', '4.7k')
part('JP1', 'P2 PU', 'HDR2', 'ピンヘッダ 1×2＋ジャンパー')
n('P2PU', 'JP1.2', 'R20.1')
n('P2_SIG', 'T6.2', 'R20.2', 'R21.1')
n('P2IN', 'R21.2', 'R22.1', 'C20.1', 'D20.1', 'U3.5', 'R25.2')
n('REFB', 'R23.2', 'R24.1', 'U3.6')
n('P2_OUT', 'U3.7', 'R25.1', 'R26.1')

# ---------------- 点火（サブ基板版と同じ） 2SC1815/2SA1015 は 1=E 2=C 3=B ----------------
R('R30', '1k'); R('R31', '10k'); part('Q1', '2SC1815', 'TO92')
R('R32', '1k'); R('R33', '10k'); part('Q2', '2SA1015', 'TO92')
R('R34', '100R'); R('R35', '1k')
part('Q3', 'ISL9V3040P3', 'TO220V', '点火用 IGBT')
part('J2', 'COIL / GND', 'TB2W', '端子台 5.08mm 2極（GND・COIL−）')
n('IGN', 'R30.1')
n('Q1B', 'R30.2', 'R31.1', 'Q1.3')
n('Q1C', 'Q1.2', 'R32.1')
n('Q2B', 'R32.2', 'R33.1', 'Q2.3')
n('GATE_D', 'Q2.2', 'R34.1')
n('GATE', 'R34.2', 'R35.1', 'Q3.1')
n('COIL', 'Q3.2', 'J2.2')

# ---------------- 負圧・電池・水温（サブ基板版と同じ） ----------------
R('R40', '2.2k'); R('R41', '4.7k')
R('R42', '100k'); R('R43', '22k'); C('C41')
R('R44', '100R'); R('R45', '10k'); C('C42')
n('MAP_SIG', 'T3.2', 'R40.1')
n('MAP_ADC', 'R40.2', 'R41.1')
n('BAT_ADC', 'R42.2', 'R43.1', 'C41.1')
n('WT_SIG', 'T5.1', 'R44.2', 'R45.1')
n('WT_ADC', 'R45.2', 'C42.1')

# ---------------- 汎用入力 AIN1〜3（0〜5V、ジャンパーで 1kΩ プルアップ） ----------------
for k, (t, jp, r0) in enumerate((('T1', 'JP2', 50), ('T2', 'JP3', 54), ('T4', 'JP4', 58))):
    a = f'AIN{k + 1}'
    R(f'R{r0}', '10k'); R(f'R{r0 + 1}', '15k'); C(f'C{r0}'); R(f'R{r0 + 2}', '1k')
    part(jp, f'{a} PU', 'HDR2', 'ピンヘッダ 1×2＋ジャンパー')
    n(f'{a}_SIG', f'{t}.2', f'R{r0}.1', f'R{r0 + 2}.2')
    n(f'{a}_ADC', f'R{r0}.2', f'R{r0 + 1}.1', f'C{r0}.1')
    n(f'{a}_PU', f'{jp}.2', f'R{r0 + 2}.1')

# ---------------- 出力 OUT1・OUT2（2SC1815、リレー用 100mA まで） ----------------
for k, (q, r0, d, g) in enumerate((('Q4', 64, 'D60', 'OUT1_G'), ('Q5', 66, 'D61', 'OUT2_G'))):
    R(f'R{r0}', '1k'); R(f'R{r0 + 1}', '10k'); part(q, '2SC1815', 'TO92'); part(d, '1N4148', 'DO35')
    n(g, f'R{r0}.1')
    n(f'{q}B', f'R{r0}.2', f'R{r0 + 1}.1', f'{q}.3')
    n(f'OUT{k + 1}', f'{q}.2', f'{d}.2', f'T7.{k + 1}')

# ---------------- I2C（タコの OLED）・拡張 ----------------
R('R70', '4.7k'); R('R71', '4.7k')
part('J6', 'OLED', 'HDR4', 'ピンヘッダ 1×4（VDD GND SCK SDA）')
part('J7', 'I2C', 'HDR4', 'ピンヘッダ 1×4')
part('J8', 'EXP', 'HDR8', 'ピンヘッダ 1×8')
n('SDA', 'R70.1', 'J6.4', 'J7.4')
n('SCL', 'R71.1', 'J6.3', 'J7.3')
n('V3', 'R70.2', 'R71.2', 'J6.1', 'J7.1', 'J8.2', 'R14.2', 'R26.2', 'R44.1')
n('X16', 'J8.4'); n('X17', 'J8.5'); n('X18', 'J8.6'); n('X19', 'J8.7'); n('X23', 'J8.8')

# ---------------- 端子台 ----------------
for t, nm in (('T1', 'AIN1'), ('T2', 'AIN2'), ('T3', 'MAP'), ('T4', 'AIN3'), ('T5', 'WT/PU'), ('T6', 'P2'), ('T7', 'OUT')):
    part(t, nm, 'TB3', '端子台 3.5mm 3極')

GND = ['J1.2', 'D2.2', 'C1.2', 'J9.2', 'J9.4', 'U2.2', 'C7.2', 'C8.2',
       'U3.4', 'C6.2', 'D10.1', 'D11.2', 'R12.2',
       'R22.2', 'C20.2', 'D20.2', 'R24.2', 'R31.2', 'Q1.1', 'R35.2', 'Q3.3', 'J2.1',
       'R41.2', 'R43.2', 'C41.2', 'C42.2', 'R51.2', 'C50.2', 'R55.2', 'C54.2', 'R59.2', 'C58.2',
       'R65.2', 'Q4.1', 'R67.2', 'Q5.1', 'J6.2', 'J7.2', 'J8.3',
       'T1.3', 'T2.3', 'T3.3', 'T4.3', 'T6.3', 'T5.3']
n('GND', *GND)

for h in ('H1', 'H2', 'H3', 'H4'):
    part(h, 'M3', 'HOLE')


def check():
    seen = {}
    for net, pins in NETS.items():
        for p in pins:
            assert p[0] in P, (net, p)
            assert p not in seen, (p, net, seen.get(p))
            seen[p] = net
    used = {r for pins in NETS.values() for r, _ in pins}
    unused = [r for r in P if r not in used and not r.startswith('H')]
    assert not unused, unused
    return seen


if __name__ == '__main__':
    s = check()
    print(len(P), 'parts', len(NETS), 'nets', len(s), 'pins')
    from collections import Counter
    c = Counter((d['val'], d['fp'].split(':')[1][:14]) for r, d in P.items() if not r.startswith('H'))
    for k, v in sorted(c.items()):
        print(v, k)
