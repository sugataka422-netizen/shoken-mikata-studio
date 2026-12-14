"""usage: python3 sheet.py video.mp4 out.png t1 t2 ...  (seconds; negative = from end) -> 3-column contact sheet"""
import sys, subprocess, json, os, tempfile
from PIL import Image, ImageDraw, ImageFont
v, out, ts = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3:]]
dur = float(json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", v]))["format"]["duration"])
W, H = 640, 360
tmp = tempfile.mkdtemp()
ims = []
for i, t in enumerate(ts):
    t = dur + t if t < 0 else t
    p = os.path.join(tmp, f"{i}.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", v, "-frames:v", "1", "-vf", f"scale={W}:{H}", p], check=True)
    im = Image.open(p).convert("RGB")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 120, 30], fill=(0, 0, 0))
    d.text((6, 6), f"{int(t // 60)}:{t % 60:05.2f}", fill=(255, 255, 0))
    ims.append(im)
cols = 3
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (cols * W + (cols - 1) * 6, rows * H + (rows - 1) * 6), (40, 40, 40))
for i, im in enumerate(ims):
    sheet.paste(im, ((i % cols) * (W + 6), (i // cols) * (H + 6)))
sheet.save(out)
print(out, f"dur={dur:.2f}")
