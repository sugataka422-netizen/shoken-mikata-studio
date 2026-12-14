"""Review sheets: python3 review.py s01 s02 ... -> ../chk/rev_<first>.png (rows = shorts, cols = sampled frames)"""
import json, subprocess, sys
from PIL import Image

ids = sys.argv[1:]
fr = [0.05, 0.3, 0.55, 0.8, -1.2]
CW, CH = 270, 480
sheet = Image.new("RGB", (CW * len(fr), CH * len(ids)), (0, 0, 0))
for r, sid in enumerate(ids):
    tot = json.load(open(f"out/{sid}/meta.json"))["total"]
    for c, f in enumerate(fr):
        t = f if f < 0.1 and f > 0 else (tot + f if f < 0 else tot * f)
        p = f"../chk/sf/r_{sid}_{c}.png"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", f"out/{sid}/video.mp4",
                        "-frames:v", "1", "-vf", f"scale={CW}:{CH}", p], check=True)
        sheet.paste(Image.open(p), (c * CW, r * CH))
sheet.save(f"../chk/rev_{ids[0]}.png")
print("ok")
