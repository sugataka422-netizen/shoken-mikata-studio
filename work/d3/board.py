"""Blackboard background + chalk texture compositing for slide PNGs.
usage: python3 board.py            -> (re)make png/ui/board.png and composite png/slides_raw/*.png -> png/slides/
"""
import os, sys, glob
import numpy as np
from PIL import Image, ImageFilter

W, H = 1920, 1080
rng = np.random.default_rng(7)


def up(a, w, h):
    im = Image.fromarray(((a - a.min()) / (np.ptp(a) + 1e-9) * 255).astype(np.uint8))
    return np.asarray(im.resize((w, h), Image.BICUBIC)).astype(np.float32) / 255.0


def make_board():
    """drama background: an office at night (big window, city lights), no chalk"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    top, bot = np.array([16, 26, 48], np.float32), np.array([30, 44, 74], np.float32)
    img = top + (bot - top) * (yy / H)[..., None]
    # distant buildings (silhouettes) with lit windows, lower half
    b = np.zeros((H, W), np.float32)
    lights = np.zeros((H, W, 3), np.float32)
    x = 0
    while x < W:
        bw = int(rng.integers(90, 230)); bh = int(rng.integers(220, 560))
        y0 = H - 40 - bh
        b[y0:H - 40, x:x + bw] = rng.uniform(0.55, 1.0)
        for wy in range(y0 + 18, H - 60, 26):
            for wx in range(x + 12, x + bw - 14, 22):
                if rng.random() < 0.38:
                    col = np.array([255, 214, 140]) if rng.random() < 0.7 else np.array([190, 220, 255])
                    lights[wy:wy + 9, wx:wx + 11] = col * rng.uniform(0.25, 0.6)
        x += bw + int(rng.integers(6, 30))
    bld = np.array([10, 16, 30], np.float32)
    img = img * (1 - 0.75 * b[..., None]) + bld * 0.75 * b[..., None]
    img += np.asarray(Image.fromarray(np.clip(lights, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)
    # big soft bokeh lights (out-of-focus city), mostly near the bottom and the sides
    bok = np.zeros((H, W, 3), np.float32)
    for _ in range(70):
        cx = rng.uniform(0, W); cy = rng.uniform(H * 0.45, H)
        if 380 < cx < 1540 and cy < H * 0.72 and rng.random() < 0.75:
            continue
        r = rng.uniform(14, 46)
        col = [np.array([255, 200, 120]), np.array([255, 160, 90]), np.array([170, 210, 255]), np.array([255, 240, 210])][int(rng.integers(0, 4))]
        m = ((xx - cx) ** 2 + (yy - cy) ** 2) < r * r
        bok[m] += col * rng.uniform(0.10, 0.22)
    img += np.asarray(Image.fromarray(np.clip(bok, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9))).astype(np.float32)
    # whole city slightly out of focus
    img = np.asarray(Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.4))).astype(np.float32)
    # window frame: mullions and a transom (dark, slightly lit edges)
    frame = np.array([22, 28, 40], np.float32)
    for mx in (300, 960, 1620):
        img[:, mx - 9:mx + 9] = frame
        img[:, mx - 9:mx - 7] += 18
    img[150:166, :] = frame
    img[150:152, :] += 16
    # glass reflection: faint diagonal sheen
    sheen = np.clip(1 - np.abs((xx * 0.55 + yy) - 900) / 260, 0, 1) * 10
    img += sheen[..., None]
    # dim the middle so text stays readable, plus a vignette
    mid = np.exp(-(((xx - W / 2) / 760) ** 2 + ((yy - 430) / 420) ** 2))
    img *= (1 - 0.28 * mid)[..., None]
    v = ((xx - W / 2) / (W / 2)) ** 2 * 0.5 + ((yy - H / 2) / (H / 2)) ** 2 * 0.6
    img *= (1 - 0.22 * v)[..., None]
    # window sill / desk edge at the bottom
    sill = 40
    wood = np.array([58, 44, 34], np.float32)
    grain = up(rng.random((400, 8)), W, H) - 0.5
    woodimg = wood + (grain * 16)[..., None]
    img[H - sill:, :] = woodimg[H - sill:, :]
    img[H - sill:H - sill + 4, :] = np.array([96, 74, 56])
    return np.clip(img, 0, 255).astype(np.uint8)


def chalk_noise():
    n = rng.random((H, W)).astype(np.float32)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255
    n = (n - n.mean()) / (n.std() + 1e-6)
    coarse = up(rng.random((216, 384)), W, H) - 0.5
    return np.clip(0.9 + 0.09 * n + 0.18 * coarse, 0.55, 1.0)


def composite(raw, board, noise):
    a = np.asarray(Image.open(raw).convert("RGBA")).astype(np.float32) / 255
    rgb, al = a[..., :3], a[..., 3]
    mx, mn = rgb.max(-1), rgb.min(-1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    out = board.astype(np.float32) / 255 * (1 - al[..., None]) + rgb * al[..., None]
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


if __name__ == "__main__":
    os.makedirs("png/ui", exist_ok=True)
    board = make_board()
    Image.fromarray(board).save("png/ui/board.png")
    noise = chalk_noise()
    files = sorted(glob.glob("png/slides_raw/*.png")) if len(sys.argv) < 2 else sys.argv[1:]
    os.makedirs("png/slides", exist_ok=True)
    for f in files:
        Image.fromarray(composite(f, board, noise)).save(os.path.join("png/slides", os.path.basename(f)))
    print("composited", len(files))
