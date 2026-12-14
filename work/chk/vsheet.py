"""usage: python3 vsheet.py video.mp4 out.png t1 t2 ... (vertical video contact sheet, 1 row)"""
import sys, subprocess, tempfile, os
from PIL import Image, ImageDraw
v, out, ts = sys.argv[1], sys.argv[2], sys.argv[3:]
W, H = 300, 534
sheet = Image.new("RGB", (W * len(ts), H + 30), (20, 20, 20))
d = ImageDraw.Draw(sheet)
with tempfile.TemporaryDirectory() as td:
    for i, t in enumerate(ts):
        p = os.path.join(td, f"{i}.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", t, "-i", v, "-frames:v", "1", "-vf", f"scale={W}:{H}", p], check=True)
        sheet.paste(Image.open(p), (i * W, 30))
        d.text((i * W + 6, 8), f"{t}s", fill=(255, 255, 0))
sheet.save(out)
print(out)
