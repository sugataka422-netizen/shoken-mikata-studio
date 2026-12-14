set -e
cd /tmp/claude-0/s/304374518104/scratchpad/v11
python3 tts.py > tts.log 2>&1 &
TP=$!
python3 render_slides.py slides && node render.js html/jobs_slides.json > render_slides.log 2>&1 && python3 board.py > board.log 2>&1
echo SLIDES_DONE
wait $TP
echo TTS_DONE
