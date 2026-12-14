"""Build character sprites from the official VOICEVOX portrait art (bust-up images),
with 3 mouth states for lip sync. Output: png/chars/{M|S}_m{0,1,2}.png at display size."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ASSET = "../zz/assets/"
HM, HS = 660, 640          # display heights (px) for ミカタ(玄野武宏) / ずんだもん


def zunda_variants():
    im = Image.open(ASSET + "zunda_bust.png").convert("RGBA")
    a = np.asarray(im).copy()
    x0, x1, y0, y1 = 818, 900, 1447, 1497
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    pad = 10
    box = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
    mouth = im.crop(box)
    # base with mouth erased (skin here is white)
    base = im.copy()
    er = Image.new("L", im.size, 0)
    ImageDraw.Draw(er).ellipse((x0 - 16, y0 - 16, x1 + 16, y1 + 16), fill=255)
    er = er.filter(ImageFilter.GaussianBlur(4))
    white = Image.new("RGBA", im.size, (255, 255, 255, 255))
    base = Image.composite(white, base, er)
    out = {}
    # state 2: original open mouth
    out[2] = im
    # state 1: vertically squashed mouth
    s1 = base.copy()
    mh = mouth.height
    sq = mouth.resize((mouth.width, int(mh * 0.55)), Image.LANCZOS)
    s1.alpha_composite(sq, (box[0], int(cy - sq.height / 2 + 4)))
    out[1] = s1
    # state 0: closed mouth -> small soft curved line in the outline colour
    s0 = base.copy()
    lay = Image.new("RGBA", (400, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # draw at 4x then downsample for smooth edges
    pts = []
    for i in range(41):
        t = i / 40
        x = 200 + (t - 0.5) * 2 * 100
        y = 100 + 16 * (1 - (2 * t - 1) ** 2)  # gentle smile
        pts.append((x, y))
    d.line(pts, fill=(214, 60, 46, 255), width=26, joint="curve")
    for p in (pts[0], pts[-1]):
        d.ellipse((p[0] - 13, p[1] - 13, p[0] + 13, p[1] + 13), fill=(214, 60, 46, 255))
    lay = lay.resize((100, 50), Image.LANCZOS)
    s0.alpha_composite(lay, (int(cx - 50), int(cy - 25 - 2)))
    out[0] = s0
    return out


def kurono_variants():
    im = Image.open(ASSET + "kurono_bust.png").convert("RGBA")
    a = np.asarray(im).astype(int)
    lum = a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11
    # line centre per column (dark pixels) between x 548..634
    cols = list(range(560, 628))
    ys = []
    for x in cols:
        col = lum[455:490, x]
        ys.append(455 + int(np.argmin(col)))
    ys = np.convolve(np.array(ys, float), np.ones(5) / 5, mode="same")
    ys[:2] = ys[2]; ys[-2:] = ys[-3]
    out = {0: im}
    for st, depth in ((1, 9), (2, 16)):
        S = 4
        lay = Image.new("RGBA", (im.width * 0 + 200 * S, 60 * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        ox, oy = 540, 455
        top = [((x - ox) * S, (y - oy + 1) * S) for x, y in zip(cols, ys)]
        n = len(cols)
        bot = []
        for i in range(n - 1, -1, -1):
            t = i / (n - 1)
            dep = depth * np.sin(np.pi * t) ** 0.8
            bot.append(((cols[i] - ox) * S, (ys[i] - oy + 1 + dep) * S))
        d.polygon(top + bot, fill=(110, 40, 44, 255))
        # tongue hint: soft ellipse near the bottom, clipped to the opening
        mask = Image.new("L", lay.size, 0)
        ImageDraw.Draw(mask).polygon(top + bot, fill=255)
        tl = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        mid = n // 2 + 3
        bx = (cols[mid] - ox) * S
        by = (ys[mid] - oy + 1 + depth) * S
        tw, th = (cols[-1] - cols[0]) * 0.26 * S, depth * 0.62 * S
        ImageDraw.Draw(tl).ellipse((bx - tw, by - th, bx + tw, by + th * 0.6), fill=(200, 100, 100, 255))
        tl.putalpha(Image.fromarray(np.minimum(np.asarray(tl)[..., 3], np.asarray(mask))))
        lay.alpha_composite(tl)
        lay = lay.resize((200, 60), Image.LANCZOS)
        v = im.copy()
        v.alpha_composite(lay, (ox, oy))
        # redraw the original line strokes on top (dark pixels only)
        line_mask = Image.fromarray(((lum < 170) & (np.arange(im.height)[:, None] < 480) &
                                     (np.arange(im.height)[:, None] > 460)).astype(np.uint8) * 255)
        line_mask = line_mask.crop((540, 455, 650, 490))
        v.paste(im.crop((540, 455, 650, 490)), (540, 455), line_mask)
        out[st] = v
    return out


def save_scaled(variants, who, H):
    for st, im in variants.items():
        w = round(im.width * H / im.height)
        sm = im.resize((w, H), Image.LANCZOS)
        sm.save(f"png/chars/{who}_m{st}.png")
    return w


if __name__ == "__main__":
    import os, sys
    os.makedirs("png/chars", exist_ok=True)
    wm = save_scaled(kurono_variants(), "M", HM)
    ws = save_scaled(zunda_variants(), "S", HS)
    print("sizes", wm, HM, ws, HS)
    if len(sys.argv) > 1:
        # debug zoom crops of mouths at full res
        z = zunda_variants(); k = kurono_variants()
        row = Image.new("RGBA", (1500, 700), (200, 200, 200, 255))
        for i in range(3):
            row.alpha_composite(z[i].crop((760, 1380, 960, 1560)).resize((400, 360)), (i * 500, 0))
            row.alpha_composite(k[i].crop((520, 420, 680, 520)).resize((480, 300)), (i * 500, 380))
        row.save("../chk/mouths.png")
