#!/bin/bash
cd /tmp/claude-0/s/304374518104/scratchpad/shorts
for id in s36 s37 s38 s39 s40 s41; do
  python3 scompose.py $id 2>&1 | grep -E "total duration" | sed "s/^/$id /"
  [ -f out/$id/video.mp4 ] || echo "COMPOSE_FAIL $id"
done
echo ALLDONE
