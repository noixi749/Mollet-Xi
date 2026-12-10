"""SHIRATAKI 4スト（ESP32）のファームをまとめて flash/shirataki4s/ に置く（GitHub Actions から呼ぶ）。

成功した時：
  MolletXi_Shirataki4S.merged.bin … 書き込む君（スマホ）用。0x0 から書く全部入り（後ろの FF は付けない）
  MolletXi_Shirataki4S.bin        … アプリだけ（0x10000）
  bootloader.bin / partitions.bin / boot_app0.bin … パソコンの書き込みページ（ESP Web Tools）用
  manifest.json / info.json
失敗した時は、前の .bin はそのまま残して build.txt にエラーを書く。
"""
import datetime
import glob
import hashlib
import json
import os
import re
import sys

OUT = 'out'
DST = 'flash/shirataki4s'
NAME = 'MolletXi_Shirataki4S'
SRC = 'firmware/MolletXi_Shirataki4S/MolletXi_Shirataki4S.ino'

outcome = sys.argv[1] if len(sys.argv) > 1 else 'unknown'
os.makedirs(DST, exist_ok=True)
jst = datetime.timezone(datetime.timedelta(hours=9))
now = datetime.datetime.now(jst).strftime('%Y-%m-%d %H:%M')
src = open(SRC, encoding='utf-8').read()
m = re.search(r'#define\s+FW_VER\s+"([^"]+)"', src)
ver = m.group(1) if m else '?'
commit = os.environ.get('GITHUB_SHA', '')[:7]
log = ''
if os.path.exists(os.path.join(OUT, 'compile.log')):
    log = open(os.path.join(OUT, 'compile.log'), encoding='utf-8', errors='replace').read()


def rd(p):
    with open(p, 'rb') as f:
        return f.read()


def md5(b):
    return hashlib.md5(b).hexdigest()


def write_status(ok, msg):
    lines = log.splitlines()
    tail = '\n'.join(lines[-120:])
    with open(os.path.join(DST, 'build.txt'), 'w', encoding='utf-8') as f:
        f.write(f'結果 {"OK" if ok else "失敗"}（{outcome}）\n')
        f.write(f'時刻 {now}\nファーム {ver}\nコミット {commit}\n{msg}\n\n--- コンパイルの記録（最後の方） ---\n{tail}\n')


if outcome != 'success':
    write_status(False, 'コンパイルできなかった。前の .bin はそのまま')
    sys.exit(0)

app = rd(os.path.join(OUT, f'{NAME}.ino.bin'))
boot = rd(os.path.join(OUT, f'{NAME}.ino.bootloader.bin'))
part = rd(os.path.join(OUT, f'{NAME}.ino.partitions.bin'))
ba0 = glob.glob(os.path.expanduser('~/.arduino15/packages/esp32/hardware/esp32/*/tools/partitions/boot_app0.bin'))
if not ba0:
    write_status(False, 'boot_app0.bin が見つからない')
    sys.exit(0)
boot_app0 = rd(ba0[0])

# 確かめ：ESP32（chip_id 0）の実行イメージか
for nm, b in (('アプリ', app), ('ブートローダー', boot)):
    if len(b) < 64 or b[0] != 0xE9 or (b[12] | (b[13] << 8)) != 0:
        write_status(False, f'{nm}が ESP32 のイメージに見えない')
        sys.exit(0)
if part[:2] != b'\xaa\x50':
    write_status(False, 'パーティション表がおかしい')
    sys.exit(0)

# 全部入り（Arduino IDE の書き込みと同じ場所）
merged = bytearray(b'\xff' * (0x10000 + len(app)))
for off, b in ((0x1000, boot), (0x8000, part), (0xE000, boot_app0), (0x10000, app)):
    merged[off:off + len(b)] = b
merged = bytes(merged)

files = {
    f'{NAME}.merged.bin': merged,
    f'{NAME}.bin': app,
    'bootloader.bin': boot,
    'partitions.bin': part,
    'boot_app0.bin': boot_app0,
}
for fn, b in files.items():
    with open(os.path.join(DST, fn), 'wb') as f:
        f.write(b)

manifest = {
    'name': 'Mollet Xi SHIRATAKI 4スト',
    'version': ver,
    'new_install_prompt_erase': False,
    'new_install_improv_wait_time': 0,
    'builds': [{
        'chipFamily': 'ESP32',
        'parts': [
            {'path': 'bootloader.bin', 'offset': 0x1000},
            {'path': 'partitions.bin', 'offset': 0x8000},
            {'path': 'boot_app0.bin', 'offset': 0xE000},
            {'path': f'{NAME}.bin', 'offset': 0x10000},
        ],
    }],
}
with open(os.path.join(DST, 'manifest.json'), 'w', encoding='utf-8') as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)

core = re.search(r'esp32:esp32@?([0-9.]+)', os.environ.get('CORE', ''))
info = {
    'version': ver,
    'time': now,
    'commit': commit,
    'core': core.group(1) if core else '',
    'files': {fn: {'size': len(b), 'md5': md5(b)} for fn, b in files.items()},
}
with open(os.path.join(DST, 'info.json'), 'w', encoding='utf-8') as f:
    json.dump(info, f, ensure_ascii=False, indent=2)

size_line = next((ln for ln in log.splitlines() if 'Sketch uses' in ln or 'スケッチが' in ln), '')
write_status(True, f'アプリ {len(app)} バイト・全部入り {len(merged)} バイト\n{size_line}')
print(json.dumps(info, ensure_ascii=False, indent=2))
