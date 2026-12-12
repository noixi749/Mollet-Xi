# JLCPCB に出すファイル：ガーバー zip・BOM・CPL
import csv, os, re, subprocess, sys, zipfile, shutil
from parts import P

SRC = sys.argv[1]
OUT = sys.argv[2]
NAME = 'SHIRATAKI4S-r1'
os.makedirs(OUT, exist_ok=True)
g = os.path.join(OUT, 'gerber'); shutil.rmtree(g, ignore_errors=True); os.makedirs(g)
run = lambda *a: subprocess.run(a, check=True, capture_output=True, text=True)
run('kicad-cli', 'pcb', 'export', 'gerbers', '--layers', 'F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts',
    '--subtract-soldermask', '-o', g + '/', SRC)
run('kicad-cli', 'pcb', 'export', 'drill', '--format', 'excellon', '--drill-origin', 'absolute', '--excellon-units', 'mm',
    '--excellon-separate-th', '-o', g + '/', SRC)
for f in os.listdir(g):  # 名前をそろえる
    n = re.sub(r'^[^-]*?(?=-)', NAME, f) if not f.startswith(NAME) else f
    os.rename(os.path.join(g, f), os.path.join(g, n))
zp = os.path.join(OUT, f'{NAME}_JLCPCB_gerber.zip')
with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(g)):
        z.write(os.path.join(g, f), f)
print('gerber', sorted(os.listdir(g)))

# 位置（KiCad → JLC の回転の補正。JLC の実装プレビューで確かめた値：SOT-23 180、SOIC 270、SOT-23-6 270）
pos = os.path.join(OUT, 'pos_kicad.csv')
run('kicad-cli', 'pcb', 'export', 'pos', '--side', 'front', '--format', 'csv', '--units', 'mm', '-o', pos, SRC)
CORR = [(r'^SOT-23-6', 270), (r'^SOT-23$', 180), (r'^SOIC-', 270), (r'^SOT-89', 180)]
rows = []
for r in csv.DictReader(open(pos)):
    ref = r['Ref']
    if not P[ref]['jlc']:
        continue
    pk = r['Package']
    rot = float(r['Rot'])
    for pat, c in CORR:
        if re.search(pat, pk):
            rot = (rot + c) % 360
            break
    rows.append(dict(Designator=ref, **{'Mid X': f"{float(r['PosX']):.3f}mm", 'Mid Y': f"{float(r['PosY']):.3f}mm",
                                       'Layer': 'Top', 'Rotation': f'{rot:.0f}'}))
cpl = os.path.join(OUT, f'{NAME}_CPL.csv')
with open(cpl, 'w', newline='') as f:
    w = csv.DictWriter(f, ['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation']); w.writeheader(); w.writerows(rows)
print('cpl', len(rows))

# BOM（同じ部品をまとめる）
grp = {}
for ref, d in P.items():
    if not d['jlc']:
        continue
    key = (d['val'], d['fp'].split(':')[1], d['lcsc'])
    grp.setdefault(key, []).append(ref)
nat = lambda s: [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', s)]
bom = os.path.join(OUT, f'{NAME}_BOM.csv')
with open(bom, 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['Comment', 'Designator', 'Footprint', 'JLCPCB Part #'])
    for (val, fp, lcsc), refs in sorted(grp.items(), key=lambda kv: nat(sorted(kv[1], key=nat)[0])):
        w.writerow([val, ','.join(sorted(refs, key=nat)), fp, lcsc])
print('bom', len(grp), 'lines', sum(len(v) for v in grp.values()), 'parts')
missing = [r['Designator'] for r in rows if not P[r['Designator']]['lcsc']]
assert not missing, missing
assert set(r['Designator'] for r in rows) == set(sum(grp.values(), [])), 'BOM と CPL が合わない'
