#!/bin/bash
# Grab the CC6 framebuffer (480x960x4, 3 pages) over adb and save a 960x480 PNG.
# Requires: adb, python3 + Pillow.
# Usage: DEV=192.168.1.50:5555 ./cc6shot.sh /tmp/cc6.png
set -e
ADB=${ADB:-adb}
D=${DEV:?set DEV=<device-ip>:5555}
OUT=${1:-/tmp/cc6_screen.png}
TMP=${TMPDIR:-/tmp}/cc6_fb3.raw

$ADB -s "$D" shell 'dd if=/dev/graphics/fb0 of=/data/local/tmp/fb.raw bs=1843200 count=3 2>/dev/null'
$ADB -s "$D" exec-out cat /data/local/tmp/fb.raw > "$TMP"
python3 - "$TMP" "$OUT" <<'PY'
import sys
from PIL import Image
raw = open(sys.argv[1], 'rb').read()
n = len(raw) // 1843200
best = None
bestscore = -1
for i in range(n):
    fr = raw[i * 1843200:(i + 1) * 1843200]
    im = Image.frombytes('RGBA', (480, 960), fr).convert('RGB')
    g = im.resize((48, 96)).convert('L')
    hist = g.histogram()
    score = sum(v for k, v in enumerate(hist) if 10 < k < 245)
    if score > bestscore:
        bestscore = score
        best = im
if best is None:
    raise SystemExit('no framebuffer data')
best.rotate(270, expand=True).save(sys.argv[2])
print('saved', sys.argv[2], 'score', bestscore)
PY
