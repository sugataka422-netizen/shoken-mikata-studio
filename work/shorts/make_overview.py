"""ショート一覧.png : 1.5s frame of every short in the user folder, labeled with its file name."""
import glob, os, subprocess
from PIL import Image, ImageDraw, ImageFont
D = "/home/user/証券マンのミカタ/ショート"
fs = sorted(glob.glob(os.path.join(D, "ショート[0-9][0-9]_*.mp4")))
CW, CH, LH, COLS = 270, 480, 44, 5
rows = (len(fs) + COLS - 1) // COLS
sheet = Image.new("RGB", (CW * COLS, (CH + LH) * rows), (20, 20, 20))
dr = ImageDraw.Draw(sheet)
font = ImageFont.truetype("/root/.fonts/NotoSansJP-700.ttf", 19)
os.makedirs("../chk/ov", exist_ok=True)
for i, f in enumerate(fs):
    p = f"../chk/ov/{i}.png"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "1.5", "-i", f, "-frames:v", "1", "-vf", f"scale={CW}:{CH}", p], check=True)
    x, y = (i % COLS) * CW, (i // COLS) * (CH + LH)
    sheet.paste(Image.open(p), (x, y + LH))
    name = os.path.basename(f)[4:-4]
    while dr.textlength(name, font=font) > CW - 12:
        name = name[:-2] + "…"
    dr.text((x + 6, y + 9), name, font=font, fill=(255, 255, 255))
sheet.save(os.path.join(D, "ショート一覧.png"), optimize=True)
print(len(fs), "shorts")
