set -e
cd /tmp/claude-0/s/304374518104/scratchpad/v10
rm -f png/subs/* && python3 render_slides.py subs && node render.js html/jobs_subs.json > render_subs.log 2>&1
echo SUBS_DONE
python3 compose.py out/v > compose.log 2>&1
echo COMPOSE_DONE
cd out/v
ffmpeg -hide_banner -loglevel error -y -i video.mp4 -c:v libx264 -preset medium -b:v 1650k -tune animation -pix_fmt yuv420p -g 60 -pass 1 -passlogfile p2 -an -f null /dev/null
ffmpeg -hide_banner -loglevel error -y -i video.mp4 -c:v libx264 -preset medium -b:v 1650k -maxrate 4000k -bufsize 8000k -tune animation -pix_fmt yuv420p -g 60 -pass 2 -passlogfile p2 -c:a copy -movflags +faststart video_small.mp4
ls -la video_small.mp4
echo BUILD2_DONE
