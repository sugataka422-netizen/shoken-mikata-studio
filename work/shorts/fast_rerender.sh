#!/bin/bash
# 速い版の作り直し（12/18以降の21本）。音声→組み立て。スライド・字幕の画像はそのまま使う
cd /tmp/claude-0/s/304374518104/scratchpad/shorts
for id in s18 s06 s20 s07 s14 s19 s08 s15 s05 s09 s10 s26 s27 s28 s29 s30 s31 s32 s33 s34 s35; do
  python3 stts.py $id > /dev/null 2>&1 || { echo "TTS_FAIL $id"; continue; }
  python3 scompose.py $id 2>&1 | grep -E "total duration" | sed "s/^/$id /"
  [ -f out/$id/video.mp4 ] || echo "COMPOSE_FAIL $id"
done
echo ALLDONE
