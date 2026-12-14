#!/bin/bash
# 新しい作業環境で、動画を作る道具をそろえる（何度実行しても大丈夫）
#   bash setup/setup.sh
set -e
REPO="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$REPO/work"
# 1) スクリプトの中の古い場所（最初の作業環境のフォルダ）を、このリポジトリの work/ に向ける
LEGACY=/tmp/claude-0/s/304374518104/scratchpad
if [ ! -e "$LEGACY" ]; then mkdir -p "$(dirname "$LEGACY")"; ln -s "$WORK" "$LEGACY"; fi
# 2) フォント
mkdir -p ~/.fonts && cp -n "$REPO"/fonts/*.ttf ~/.fonts/ 2>/dev/null || true
fc-cache -f >/dev/null 2>&1 || true
# 3) Python のライブラリ
python3 -c "import numpy, PIL, requests" 2>/dev/null || pip install -q numpy pillow requests
# 4) 各パイプラインの作業フォルダ（html/ がないと台紙の書き出しが止まる）
for d in d3 v9 v10 v11 shorts; do mkdir -p "$WORK/$d/html" "$WORK/$d/png" "$WORK/$d/audio" "$WORK/$d/out"; done
# 5) チャンネルのフォルダ（投稿情報・台本・スケジュール）
CH=/home/user/証券マンのミカタ
mkdir -p "$CH/ショート"
cp -n "$REPO"/channel/*.md "$REPO"/channel/*.srt "$CH"/ 2>/dev/null || true
cp -n "$REPO"/channel/ショート/*.md "$CH/ショート/" 2>/dev/null || true
# 6) VOICEVOX
bash "$REPO/setup/voicevox.sh"
echo "SETUP_DONE"
