"""Blackboard background + chalk texture compositing for slide PNGs.
usage: python3 board.py            -> (re)make png/ui/board.png and composite png/slides_raw/*.png -> png/slides/
"""
import os, sys, glob
import numpy as np
from PIL import Image, ImageFilter

W, H = 1080, 1920
rng = np.random.default_rng(7)


def up(a, w, h):
    im = Image.fromarray(((a - a.min()) / (np.ptp(a) + 1e-9) * 255).astype(np.uint8))
    return np.asarray(im.resize((w, h), Image.BICUBIC)).astype(np.float32) / 255.0


def make_board():
    base = np.array([46, 92, 76], np.float32)
    img = np.ones((H, W, 3), np.float32) * base
    # large soft smudges (old chalk wiped with an eraser)
    sm = up(rng.random((16, 9)), W, H) - 0.5
    sm2 = up(rng.random((54, 30)), W, H) - 0.5
    streak = up(rng.random((160, 7)), W, H) - 0.5          # horizontal eraser strokes
    lum = 14 * sm + 6 * sm2 + 5 * streak
    img += lum[..., None] * np.array([0.8, 1.0, 0.9])
    # chalk dust specks
    dust = rng.random((H, W)) ** 40 * 40
    img += dust[..., None]
    # vignette
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = ((xx - W / 2) / (W / 2)) ** 2 * 0.6 + ((yy - H / 2) / (H / 2)) ** 2 * 0.8
    img *= (1 - 0.16 * v)[..., None]
    # wooden frame (top/left/right) and chalk tray (bottom)
    fw, tray = 22, 40
    wood = np.array([118, 76, 40], np.float32)
    grain = up(rng.random((400, 8)), W, H) - 0.5
    woodimg = wood + (grain * 28)[..., None] * np.array([1, .75, .5])
    m = np.zeros((H, W), bool)
    m[:fw, :] = m[:, :fw] = m[:, -fw:] = True
    m[H - tray:, :] = True
    img[m] = woodimg[m]
    # inner shadow lines
    img[fw:fw + 4, fw:W - fw] *= 0.6
    img[fw:H - tray, fw:fw + 4] *= 0.65
    img[fw:H - tray, W - fw - 4:W - fw] *= 0.65
    img[H - tray:H - tray + 5, :] = np.array([150, 102, 58]) * np.array([1.0, 1.0, 1.0])
    # a few chalk sticks on the tray
    for x0, ln, col in ((300, 110, (245, 245, 240)), (450, 90, (255, 160, 185)), (640, 100, (255, 228, 92))):
        y0 = H - tray + 12
        img[y0:y0 + 14, x0:x0 + ln] = col
        img[y0 + 10:y0 + 14, x0:x0 + ln] *= 0.82
    return np.clip(img, 0, 255).astype(np.uint8)


def chalk_noise():
    n = rng.random((H, W)).astype(np.float32)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255
    n = (n - n.mean()) / (n.std() + 1e-6)
    coarse = up(rng.random((384, 216)), W, H) - 0.5
    return np.clip(0.9 + 0.09 * n + 0.18 * coarse, 0.55, 1.0)


def composite(raw, board, noise):
    a = np.asarray(Image.open(raw).convert("RGBA")).astype(np.float32) / 255
    rgb, al = a[..., :3], a[..., 3]
    mx, mn = rgb.max(-1), rgb.min(-1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    k = 1 - (1 - noise) * (1 - 0.85 * sat)
    al = al * k
    out = board.astype(np.float32) / 255 * (1 - al[..., None]) + rgb * al[..., None]
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


if __name__ == "__main__":
    os.makedirs("png/ui", exist_ok=True)
    board = make_board()
    Image.fromarray(board).save("png/ui/board.png")
    noise = chalk_noise()
    only = set(sys.argv[1:])
    files = sorted(glob.glob("png/slides_raw/*.png"))
    n = 0
    for f in files:
        sid = os.path.basename(f).split("_")[0]
        if only and sid not in only:
            continue
        im = Image.fromarray(composite(f, board, noise)).convert("RGBA")
        t = Image.open(f"png/title/{sid}.png").convert("RGBA")
        im.alpha_composite(t, (0, 0))
        im.convert("RGB").save(os.path.join("png/slides", os.path.basename(f)))
        n += 1
    print("composited", n)
