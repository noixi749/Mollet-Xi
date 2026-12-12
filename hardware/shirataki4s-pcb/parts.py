# SHIRATAKI 4スト 1枚基板（JLCPCB 実装）の部品と回路
# 部品：ref -> (値, フットプリント, LCSC, JLCが付けるか, 説明)
# 回路：NETS[net] = [(ref, pad), ...]

FP = {
    'R0603': 'Resistor_SMD:R_0603_1608Metric',
    'R1206': 'Resistor_SMD:R_1206_3216Metric',
    'C0603': 'Capacitor_SMD:C_0603_1608Metric',
    'C0805': 'Capacitor_SMD:C_0805_2012Metric',
    'C1206': 'Capacitor_SMD:C_1206_3216Metric',
    'SOD123': 'Diode_SMD:D_SOD-123',
    'SMA': 'Diode_SMD:D_SMA',
    'SMB': 'Diode_SMD:D_SMB',
    'SOT23': 'Package_TO_SOT_SMD:SOT-23',
    'SOT236': 'Package_TO_SOT_SMD:SOT-23-6',
    'SOT89': 'Package_TO_SOT_SMD:SOT-89-3',
    'SOIC8': 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
    'L5040': 'Inductor_SMD:L_Changjiang_FNR5040S',
    'TO220V': 'Package_TO_SOT_THT:TO-220-3_Vertical',
    'SOCK15': 'Connector_PinSocket_2.54mm:PinSocket_1x15_P2.54mm_Vertical',
    'HDR2': 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',
    'HDR4': 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',
    'HDR8': 'Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical',
    'TB3': 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-3-3.5-H_1x03_P3.50mm_Horizontal',
    'TB2W': 'TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal',
    'HOLE': 'MountingHole:MountingHole_3.2mm_M3',
}

# LCSC（基本部品 Basic／優先 Preferred は追加料金なし、Extended は 1 種類 $3）
L = {
    '10k': 'C25804', '15k': 'C22809', '1k': 'C21190', '100k': 'C25803', '4.7k': 'C23162', '1M': 'C22935',
    '33k': 'C4216', '22k': 'C31850', '2.2k': 'C4190', '100R': 'C22775', '56k': 'C23206', '10R': 'C22859',
    '100R_1206': 'C17901',
    '100nF': 'C14663', '470pF': 'C1620', '1nF': 'C1588', '10nF': 'C57112', '1uF': 'C15849',
    '10uF50V': 'C13585', '22uF25V': 'C12891', '10uF25V0805': 'C15850',
    'LM393': 'C7955', '1N4148W': 'C81598', 'B5819W': 'C8598', 'SS34': 'C8678', 'SMBJ18A': 'C19077573',
    'MMBT3904': 'C20526', 'MMBT3906': 'C7420354', 'AO3400A': 'C20917',
    'LMR16006X': 'C87080', '22uH': 'C167971', '78L05': 'C71136',
}

P = {}  # ref -> dict


def part(ref, val, fp, lcsc=None, jlc=True, note=''):
    P[ref] = dict(val=val, fp=FP[fp], lcsc=lcsc if lcsc is not None else L.get(val), jlc=jlc, note=note)


def R(ref, v, fp='R0603'):
    part(ref, v, fp, L[v + ('_1206' if fp == 'R1206' else '')])


def C(ref, v, fp='C0603', key=None):
    part(ref, v, fp, L[key or v])


NETS = {}


def n(net, *pins):
    for p in pins:
        r, pad = p.split('.')
        NETS.setdefault(net, []).append((r, pad))


# ---------------- 電源 ----------------
part('J1', 'PWR +12V/GND', 'TB2W', '', jlc=False, note='電源（IG +12V・GND）')
part('D1', 'SS34', 'SMA')            # 逆接続よけ
part('D2', 'SMBJ18A', 'SMB')         # サージ吸収
C('C1', '10uF', 'C1206', '10uF50V'); C('C2', '100nF')
R('R1', '100k')                      # SHDN へ
part('U1', 'LMR16006X', 'SOT236')    # 12V → 5V（0.6A）
C('C3', '100nF')                     # ブースト
part('D3', 'B5819W', 'SOD123')       # 降圧のダイオード
part('L1', '22uH', 'L5040')
R('R2', '56k'); R('R3', '10k')       # 5.05V
C('C4', '22uF', 'C1206', '22uF25V'); C('C5', '22uF', 'C1206', '22uF25V')
R('R4', '10R')
part('U2', '78L05', 'SOT89')         # センサー用 5V（ショートしても本体は止まらない）
C('C7', '1uF'); C('C8', '1uF')
C('C9', '10uF', 'C0805', '10uF25V0805')  # ESP32 の VIN そば

n('VIN12', 'J1.1', 'D1.2', 'R42.1')
n('VBAT', 'D1.1', 'D2.1', 'C1.1', 'C2.1', 'R1.1', 'U1.5', 'R4.1', 'D60.1', 'D61.1', 'T7.3')
n('SHDN', 'R1.2', 'U1.4')
n('CB', 'C3.1', 'U1.1')
n('SW', 'U1.6', 'C3.2', 'D3.1', 'L1.1')
n('FB', 'U1.3', 'R2.2', 'R3.1')
n('V5', 'L1.2', 'R2.1', 'C4.1', 'C5.1', 'C9.1', 'J3.15', 'U3.8', 'C6.1', 'R11.1', 'R23.1', 'Q2.2', 'R33.2', 'J8.1')
n('U2IN', 'R4.2', 'U2.3', 'C7.1')
n('V5S', 'U2.1', 'C8.1', 'T1.1', 'T2.1', 'T3.1', 'T4.1', 'T6.1', 'JP1.1', 'JP2.1', 'JP3.1', 'JP4.1')

# ---------------- ESP32 DevKit（30 ピン） ----------------
part('J3', 'ESP32 下の列', 'SOCK15', '', jlc=False, note='メスヘッダ 1×15')
part('J4', 'ESP32 上の列（幅25.4）', 'SOCK15', '', jlc=False, note='メスヘッダ 1×15（ESP32 の幅で J4 か J5 の片方）')
part('J5', 'ESP32 上の列（幅22.9）', 'SOCK15', '', jlc=False, note='メスヘッダ 1×15（ESP32 の幅で J4 か J5 の片方）')
BOT = ['EN', 'VP', 'VN', 'D34', 'D35', 'D32', 'D33', 'D25', 'D26', 'D27', 'D14', 'D12', 'D13', 'GND', 'VIN']
TOP = ['D23', 'D22', 'TX0', 'RX0', 'D21', 'D19', 'D18', 'D5', 'TX2', 'RX2', 'D4', 'D2', 'D15', 'GND', '3V3']
ESPNET = {'VP': 'AIN1_ADC', 'VN': 'AIN2_ADC', 'D34': 'MAP_ADC', 'D35': 'BAT_ADC', 'D32': 'WT_ADC', 'D33': 'AIN3_ADC',
          'D25': 'IGN', 'D26': 'P2_OUT', 'D27': 'PU_OUT', 'D13': 'OUT1_G', 'GND': 'GND', 'VIN': 'V5',
          'D23': 'X23', 'D22': 'SCL', 'D21': 'SDA', 'D19': 'X19', 'D18': 'X18', 'TX2': 'X17', 'RX2': 'X16',
          'D4': 'OUT2_G', '3V3': 'V3'}
for i, name in enumerate(BOT):
    if name in ESPNET and name != 'VIN':
        n(ESPNET[name], f'J3.{i + 1}')
for j in ('J4', 'J5'):
    for i, name in enumerate(TOP):
        if name in ESPNET:
            n(ESPNET[name], f'{j}.{i + 1}')

# ---------------- ピックアップ（LM393 の A） ----------------
part('U3', 'LM393', 'SOIC8')
C('C6', '100nF')
R('R10', '10k'); C('C10', '470pF')
part('D10', '1N4148W', 'SOD123'); part('D11', 'B5819W', 'SOD123')
R('R11', '100k'); R('R12', '1k'); C('C11', '100nF')
R('R13', '1M'); R('R14', '4.7k')
n('PU_A', 'T5.2', 'R10.1')
n('PUIN', 'R10.2', 'C10.1', 'D10.2', 'D11.1', 'U3.3', 'R13.2')
n('REFA', 'R11.2', 'R12.1', 'C11.1', 'U3.2')
n('PU_OUT', 'U3.1', 'R13.1', 'R14.1')

# ---------------- パルス入力 2（LM393 の B） ----------------
R('R20', '4.7k'); R('R21', '10k'); R('R22', '10k'); C('C20', '1nF')
part('D20', 'B5819W', 'SOD123')
R('R23', '100k'); R('R24', '33k'); R('R25', '1M'); R('R26', '4.7k')
part('JP1', 'P2 プルアップ', 'HDR2', '', jlc=False, note='ピンヘッダ 1×2＋ジャンパー')
n('P2PU', 'JP1.2', 'R20.1')
n('P2_SIG', 'T6.2', 'R20.2', 'R21.1')
n('P2IN', 'R21.2', 'R22.1', 'C20.1', 'D20.1', 'U3.5', 'R25.2')
n('REFB', 'R23.2', 'R24.1', 'U3.6')
n('P2_OUT', 'U3.7', 'R25.1', 'R26.1')

# ---------------- 点火（コイルを切る） ----------------
R('R30', '1k'); R('R31', '10k'); part('Q1', 'MMBT3904', 'SOT23')
R('R32', '1k'); R('R33', '10k'); part('Q2', 'MMBT3906', 'SOT23')
R('R34', '100R'); R('R35', '1k')
part('Q3', 'ISL9V3040P3', 'TO220V', '', jlc=False, note='点火用 IGBT（TO-220・自分で付ける）')
part('J2', 'COIL / GND', 'TB2W', '', jlc=False, note='コイル − とエンジンアース')
n('IGN', 'R30.1')
n('Q1B', 'R30.2', 'R31.1', 'Q1.1')
n('Q1C', 'Q1.3', 'R32.1')
n('Q2B', 'R32.2', 'R33.1', 'Q2.1')
n('GATE_D', 'Q2.3', 'R34.1')
n('GATE', 'R34.2', 'R35.1', 'Q3.1')
n('COIL', 'Q3.2', 'J2.2')

# ---------------- 負圧・電池・水温 ----------------
R('R40', '2.2k'); R('R41', '4.7k'); C('C40', '10nF')
R('R42', '100k'); R('R43', '22k'); C('C41', '100nF')
R('R44', '100R', 'R1206'); R('R45', '10k'); C('C42', '100nF')
n('MAP_SIG', 'T3.2', 'R40.1')
n('MAP_ADC', 'R40.2', 'R41.1', 'C40.1')
n('BAT_ADC', 'R42.2', 'R43.1', 'C41.1')
n('WT_SIG', 'T5.1', 'R44.2', 'R45.1')
n('WT_ADC', 'R45.2', 'C42.1')

# ---------------- 汎用入力 AIN1〜3（0〜5V、ジャンパーで 1kΩ プルアップ） ----------------
for k, (t, jp, r0) in enumerate((('T1', 'JP2', 50), ('T2', 'JP3', 54), ('T4', 'JP4', 58))):
    a = f'AIN{k + 1}'
    R(f'R{r0}', '10k'); R(f'R{r0 + 1}', '15k'); C(f'C{r0}', '100nF'); R(f'R{r0 + 2}', '1k')
    part(jp, f'{a} プルアップ', 'HDR2', '', jlc=False, note='ピンヘッダ 1×2＋ジャンパー')
    n(f'{a}_SIG', f'{t}.2', f'R{r0}.1', f'R{r0 + 2}.2')
    n(f'{a}_ADC', f'R{r0}.2', f'R{r0 + 1}.1', f'C{r0}.1')
    n(f'{a}_PU', f'{jp}.2', f'R{r0 + 2}.1')

# ---------------- 出力 OUT1・OUT2（ローサイド、リレー用） ----------------
for k, (q, r0, d, g) in enumerate((('Q4', 64, 'D60', 'OUT1_G'), ('Q5', 66, 'D61', 'OUT2_G'))):
    R(f'R{r0}', '100R'); R(f'R{r0 + 1}', '100k'); part(q, 'AO3400A', 'SOT23'); part(d, 'B5819W', 'SOD123')
    n(g, f'R{r0}.1')
    n(f'{q}G', f'R{r0}.2', f'R{r0 + 1}.1', f'{q}.1')
    n(f'OUT{k + 1}', f'{q}.3', f'{d}.2', f'T7.{k + 1}')

# ---------------- I2C（タコの OLED）・拡張 ----------------
R('R70', '4.7k'); R('R71', '4.7k')
part('J6', 'OLED', 'HDR4', '', jlc=False, note='ピンヘッダ 1×4（VDD GND SCK SDA の順）')
part('J7', 'I2C', 'HDR4', '', jlc=False, note='ピンヘッダ 1×4（同じ並び）')
part('J8', '拡張', 'HDR8', '', jlc=False, note='ピンヘッダ 1×8')
n('SDA', 'R70.1', 'J6.4', 'J7.4')
n('SCL', 'R71.1', 'J6.3', 'J7.3')
n('V3', 'R70.2', 'R71.2', 'J6.1', 'J7.1', 'J8.2', 'R14.2', 'R26.2', 'R44.1')
n('X16', 'J8.4'); n('X17', 'J8.5'); n('X18', 'J8.6'); n('X19', 'J8.7'); n('X23', 'J8.8')

# ---------------- 端子台 ----------------
for t, nm in (('T1', 'AIN1'), ('T2', 'AIN2'), ('T3', 'MAP'), ('T4', 'AIN3'), ('T5', 'WT/PU'), ('T6', 'P2')):
    part(t, nm, 'TB3', '', jlc=False, note='端子台 3.5mm 3極')
part('T7', 'OUT', 'TB3', '', jlc=False, note='端子台 3.5mm 3極')

GND = ['J1.2', 'D2.2', 'C1.2', 'C2.2', 'U1.2', 'D3.2', 'R3.2', 'C4.2', 'C5.2', 'C9.2', 'U2.2', 'C7.2', 'C8.2',
       'U3.4', 'C6.2', 'C10.2', 'D10.1', 'D11.2', 'R12.2', 'C11.2',
       'R22.2', 'C20.2', 'D20.2', 'R24.2', 'R31.2', 'Q1.2', 'R35.2', 'Q3.3', 'J2.1',
       'R41.2', 'C40.2', 'R43.2', 'C41.2', 'C42.2', 'R51.2', 'C50.2', 'R55.2', 'C54.2', 'R59.2', 'C58.2',
       'R65.2', 'Q4.2', 'R67.2', 'Q5.2', 'J6.2', 'J7.2', 'J8.3',
       'T1.3', 'T2.3', 'T3.3', 'T4.3', 'T6.3', 'T5.3']
n('GND', *GND)

for h in ('H1', 'H2', 'H3', 'H4'):
    part(h, 'M3', 'HOLE', '', jlc=False)


def check():
    seen = {}
    for net, pins in NETS.items():
        for p in pins:
            assert p[0] in P, (net, p)
            assert p not in seen, (p, net, seen.get(p))
            seen[p] = net
    return seen


if __name__ == '__main__':
    s = check()
    print(len(P), 'parts', len(NETS), 'nets', len(s), 'pins')
    for net, pins in sorted(NETS.items()):
        if len(pins) < 2:
            print('single-pin net', net, pins)
