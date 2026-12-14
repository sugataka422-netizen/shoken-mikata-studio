#!/bin/bash
# VOICEVOX エンジン 0.26.2（CPU版）を Docker Hub のイメージから取り出して起動する。
# 何度実行しても大丈夫（取り出し済みなら起動だけ）。
set -e
WORK="$(cd "$(dirname "$0")/.." && pwd)/work"
VV="$WORK/vv"; mkdir -p "$VV/rootfs"; cd "$VV"
LAYER=920e8e05e3d53f63043f43011d65b15aa2b6b58b3126184638ae3e0a1d21198b   # opt/voicevox_engine（約2GB）
if [ ! -x "$VV/rootfs/opt/voicevox_engine/run" ]; then
  for i in 1 2 3 4 5; do
    TOKEN=$(curl -sS "https://auth.docker.io/token?service=registry.docker.io&scope=repository:voicevox/voicevox_engine:pull" | python3 -c "import sys,json;print(json.load(sys.stdin)['token'])")
    if curl -sSL -C - -H "Authorization: Bearer $TOKEN" "https://registry-1.docker.io/v2/voicevox/voicevox_engine/blobs/sha256:$LAYER" -o "$LAYER.tgz"; then break; fi
    sleep $((i*10))
  done
  tar -xzf "$LAYER.tgz" -C "$VV/rootfs" opt/voicevox_engine
  rm -f "$LAYER.tgz"
fi
if ! curl -s 127.0.0.1:50021/version >/dev/null 2>&1; then
  cd "$VV/rootfs/opt/voicevox_engine"
  (nohup ./run --host 127.0.0.1 --port 50021 --cpu_num_threads 4 > "$WORK/vv_log.txt" 2>&1 &)
  for i in $(seq 1 120); do curl -s 127.0.0.1:50021/version >/dev/null 2>&1 && break; sleep 2; done
fi
echo "VOICEVOX: $(curl -s 127.0.0.1:50021/version)"
