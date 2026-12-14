import json, wave, subprocess, sys, os, math, random
import numpy as np
from PIL import Image
from script import SCENES, CHAPTER_NAMES
from tts import line_opts
import music

SR = 48000
FPS = 30
W, H = 1920, 1080
OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else "out"
PREVIEW = os.environ.get("PREVIEW")  # e.g. "0:40" seconds range for test renders

tl = json.load(open("timeline_tts.json"))

# ---------------------------------------------------------------- schedule
t = 0.6
visual = []      # (t, key, fade)
subs = []        # dict(start, end_nat, png, who, text, scene)
speech = []      # (t, wav, who)
speaking = []    # (t0, t1, who)
chimes = []
pops = []
fx_events = []   # dict(t0, t1, who, fx, mark)
cta_events = []  # popup start times (subscribe / like)
se_events = []   # (t, name)
countdowns = []  # (t0, seconds) thinking-time countdown overlays
scene_start = []
chapter_start = {}
for si, sc in enumerate(SCENES):
    scene_start.append(t)
    chapter_start.setdefault(sc["ch"], t)
    if sc.get("kind") == "section":
        visual.append((t, f"s{si:02d}_0", 0.45))
        chimes.append(t + 0.05)
        t += sc["hold"]
        continue
    visual.append((t, f"s{si:02d}_0", 0.4))
    cur = 0
    t += 0.55
    prev_who = None
    for li, line in enumerate(tl[si]["lines"]):
        who = line["who"]
        if line["step"] != cur:
            cur = line["step"]
            visual.append((t, f"s{si:02d}_{cur}", 0.28))
            pops.append(t + 0.02)
            t += 0.22
        if prev_who and prev_who != who:
            t += 0.1
        o = line_opts(sc["lines"][li])
        se = o["se"] or {"shake": "don", "jump": "pyon", "sink": "chiin"}.get(o["fx"]) or \
            {"❓": "hatena", "💡": "pin", "✨": "kira", "❗": "don"}.get(o["mark"])
        if se:
            se_events.append((t, se))
            t += 0.14
        l0 = t
        cta_t = None
        for sj, s in enumerate(line["sents"]):
            if cta_t is None and ("登録" in s["text"] or "高評価" in s["text"]):
                cta_t = t
            speech.append((t, s["wav"], who))
            acc = t
            for pj, p in enumerate(s["pages"]):
                d = p["frac"] * s["dur"]
                subs.append(dict(start=acc, end_nat=acc + d, png=f"png/subs/p{si:02d}_{li:02d}_{sj}_{pj}.png",
                                 who=who, text=p["text"], scene=si))
                acc += d
            t += s["dur"]
            if sj < len(line["sents"]) - 1:
                t += 0.1
        speaking.append((l0, t, who))
        if o.get("cta"):
            c0 = cta_t if cta_t is not None else l0
            cta_events.append(c0)
            pops.append(c0 + 0.02)
            se_events.append((c0 + 1.2, "click"))
            se_events.append((c0 + 2.3, "click"))
        if o["fx"] or o["mark"]:
            fx_events.append(dict(t0=l0 - (0.14 if se else 0), t1=t, who=who, fx=o["fx"], mark=o["mark"]))
        t += 0.24
        if o.get("wait"):
            n_ = o["wait"]
            t += 0.1
            countdowns.append((t, n_))
            for k_ in range(n_):
                se_events.append((t + k_, "tick"))
            t += n_ + 0.15
        prev_who = who
    t += 0.3 + sc.get("tail", 0.0)
TOTAL = t + 0.4
print("total duration", round(TOTAL, 2), "sec =", f"{int(TOTAL//60)}:{TOTAL%60:05.2f}")

# subtitle display ends
for i, s in enumerate(subs):
    nxt = subs[i + 1]["start"] if i + 1 < len(subs) else TOTAL
    end = nxt if nxt - s["end_nat"] < 1.0 else s["end_nat"] + 0.45
    # cut at scene change
    for ss in scene_start:
        if s["end_nat"] <= ss < end:
            end = ss
            break
    s["end"] = end

# ---------------------------------------------------------------- audio
N = int(math.ceil(TOTAL * SR))
voice = {"M": np.zeros(N, np.float32), "S": np.zeros(N, np.float32)}
for (st, wav, who) in speech:
    with wave.open(wav) as w:
        assert w.getframerate() == SR
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    i = int(st * SR)
    voice[who][i:i + len(x)] += x[:max(0, N - i)]
vmix = voice["M"] + voice["S"]

# voice activity envelope for ducking
act = np.zeros(N, np.float32)
for (a, b, who) in speaking:
    act[int(a * SR):int(b * SR)] = 1.0
k = int(0.35 * SR)
ker = np.ones(k, np.float32) / k
act_s = np.convolve(act, ker, mode="same")

bgm = music.make_bgm_pop(TOTAL).astype(np.float32)
bgm = bgm[:N] if len(bgm) >= N else np.pad(bgm, (0, N - len(bgm)))
v_rms = np.sqrt(np.mean(vmix[act > 0] ** 2))
b_rms = np.sqrt(np.mean(bgm ** 2))
g_low = v_rms / b_rms * 10 ** (-23 / 20)   # under speech: ~23 dB below voice
g_high = v_rms / b_rms * 10 ** (-15 / 20)  # pauses / chapter cards
gain = g_high + (g_low - g_high) * np.clip(act_s, 0, 1)
bgm_mix = bgm * gain

sfx = np.zeros(N, np.float32)
ch = music.chime().astype(np.float32) * (np.max(np.abs(vmix)) * 0.42)
for c in chimes:
    i = int(c * SR)
    sfx[i:i + len(ch)] += ch[:max(0, N - i)]
vpk = np.max(np.abs(vmix))
pp = music.pop().astype(np.float32) * (vpk * 0.16)
for c in pops:
    i = int(c * SR)
    sfx[i:i + len(pp)] += pp[:max(0, N - i)]
se_cache = {}
for (c, name) in se_events:
    if name not in se_cache:
        se_cache[name] = music.sfx(name).astype(np.float32) * (vpk * 0.5)
    x = se_cache[name]
    i = int(c * SR)
    sfx[i:i + len(x)] += x[:max(0, N - i)]
print("se events", len(se_events), "fx events", len(fx_events), "cta events", [round(x, 1) for x in cta_events])

mix = vmix + bgm_mix + sfx
peak = np.max(np.abs(mix))
mix = mix / peak * 0.89
stereo = np.stack([mix, mix], axis=1)
os.makedirs(OUT_DIR, exist_ok=True)
raw_wav = f"{OUT_DIR}/mix_raw.wav"
with wave.open(raw_wav, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((stereo * 32767).astype(np.int16).tobytes())

# loudness normalize (two-pass loudnorm to -14 LUFS)
final_wav = f"{OUT_DIR}/mix_final.wav"
r = subprocess.run(["ffmpeg", "-hide_banner", "-y", "-i", raw_wav, "-af",
                    "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                   capture_output=True, text=True)
js = r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1]
m = json.loads(js)
af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
      f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", raw_wav, "-af", af, "-ar", "48000",
                final_wav], check=True)
print("audio done; measured input LUFS", m["input_i"])

# ---------------------------------------------------------------- lip sync
NF = int(math.ceil(TOTAL * FPS))
spf = SR // FPS
mouth, energy = {}, {}
for who in ("M", "S"):
    v = voice[who][:NF * spf]
    v = np.pad(v, (0, NF * spf - len(v)))
    rms = np.sqrt(np.mean(v.reshape(NF, spf) ** 2, axis=1))
    ref = np.percentile(rms[rms > 0.005], 90) if np.any(rms > 0.005) else 1.0
    r_ = rms / ref
    st = np.zeros(NF, np.int8)
    st[r_ > 0.16] = 1
    st[r_ > 0.55] = 2
    # limit flapping speed: hold each state >= 2 frames
    out = st.copy()
    last_change = -10
    for i in range(1, NF):
        if out[i] != out[i - 1]:
            if i - last_change < 2:
                out[i] = out[i - 1]
            else:
                last_change = i
    mouth[who] = out
    e = np.clip(r_, 0, 1.2)
    sm = np.zeros(NF)
    for i in range(1, NF):
        sm[i] = sm[i - 1] * 0.6 + e[i] * 0.4
    energy[who] = sm

speaker_at = np.full(NF, "", dtype=object)
for (a, b, who) in speaking:
    speaker_at[int(a * FPS):int(b * FPS) + 1] = who
# last speaker persists for nameplate highlight
last = ""
for i in range(NF):
    if speaker_at[i]:
        last = speaker_at[i]
    else:
        speaker_at[i] = last

# ---------------------------------------------------------------- sprites
def load_rgba(path, scale=None):
    im = Image.open(path).convert("RGBA")
    if scale:
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    return load_rgba_im(im)


def load_rgba_im(im):
    a = np.asarray(im).astype(np.uint16)
    a256 = (a[..., 3:4] * 256 + 127) // 255
    pre = a[..., :3] * a256
    inv = 256 - a256
    return pre, inv


def blend(frame, sprite, x, y):
    pre, inv = sprite
    h, w = inv.shape[:2]
    y0, x0 = max(0, y), max(0, x)
    y1, x1 = min(H, y + h), min(W, x + w)
    if y1 <= y0 or x1 <= x0:
        return
    sp = pre[y0 - y:y1 - y, x0 - x:x1 - x]
    si = inv[y0 - y:y1 - y, x0 - x:x1 - x]
    reg = frame[y0:y1, x0:x1]
    reg[...] = ((reg.astype(np.uint16) * si + sp) >> 8).astype(np.uint8)


av = {}
for who in ("M", "S"):
    for m_ in range(3):
        av[(who, m_)] = load_rgba(f"png/chars/{who}_m{m_}.png")
AWH = {w: Image.open(f"png/chars/{w}_m0.png").size for w in ("M", "S")}
AX = {"M": -20, "S": W - AWH["S"][0] + 12}
AY = {"M": H - AWH["M"][1] + 70, "S": H - AWH["S"][1] + 80}
MARK_POS = {"M": (AX["M"] + 160, AY["M"] - 45), "S": (AX["S"] - 30, AY["S"] - 5)}
marks = {}
for e in {f["mark"] for f in fx_events if f["mark"]}:
    im = Image.open(f"png/marks/{ord(e[0]):x}.png").convert("RGBA")
    marks[e] = [load_rgba_im(im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)) for k in (0.55, 0.8, 1.08, 1.0)]
nps = {(w_, a_): load_rgba(f"png/ui/np_{w_}_{a_}.png") for w_ in ("M", "S") for a_ in (0, 1)}
sub_cache = {}


def sub_sprite(png):
    if png not in sub_cache:
        if len(sub_cache) > 40:
            sub_cache.clear()
        sub_cache[png] = load_rgba(png)
    return sub_cache[png]


slide_cache = {}


def slide(key):
    if key not in slide_cache:
        if len(slide_cache) > 12:
            slide_cache.pop(next(iter(slide_cache)))
        slide_cache[key] = np.asarray(Image.open(f"png/slides/{key}.png").convert("RGB"))
    return slide_cache[key]


CD_CX, CD_CY = W // 2, 616
cd_spr = {}
for d_ in range(1, 10):
    if os.path.exists(f"png/cd/{d_}.png"):
        _im = Image.open(f"png/cd/{d_}.png").convert("RGBA")
        for k in (1.0, 1.08, 1.16):
            cd_spr[(d_, k)] = load_rgba_im(_im.resize((round(_im.width * k), round(_im.height * k)), Image.LANCZOS))


def cd_overlay(tt):
    for t0, n_ in countdowns:
        u = tt - t0
        if 0 <= u < n_:
            d_ = n_ - int(u)
            fr = u - int(u)
            k = 1.16 if fr < 0.06 else (1.08 if fr < 0.12 else 1.0)
            spr = cd_spr[(d_, k)]
            h_, w_ = spr[1].shape[:2]
            # circle centre sits 116px below the sprite top (at scale 1)
            return [(spr, int(CD_CX - w_ / 2), int(CD_CY - 116 * k))]
    return []


fx_by_who = {"M": [f for f in fx_events if f["who"] == "M"], "S": [f for f in fx_events if f["who"] == "S"]}


CTA_PW, CTA_PH = 860, 160
CTA_CX, CTA_CY = W // 2, 680 + CTA_PH // 2
CTA_SC = (0.6, 0.8, 1.06, 1.0, 0.95)
cta_spr = {}
for st_ in range(3):
    im = Image.open(f"png/cta/panel_{st_}.png").convert("RGBA")
    for k in CTA_SC:
        cta_spr[(st_, k)] = load_rgba_im(im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS))
_cur = Image.open("png/cta/cursor.png").convert("RGBA")
cur_spr = {k: load_rgba_im(_cur.resize((round(_cur.width * k), round(_cur.height * k)), Image.LANCZOS)) for k in (1.0, 0.86)}


def _ease(a):
    a = min(1.0, max(0.0, a))
    return a * a * (3 - 2 * a)


def cta_overlay(tt):
    """returns list of (sprite, x, y) for the subscribe/like popup at time tt"""
    out = []
    for t0 in cta_events:
        u = tt - t0
        if u < 0 or u > 4.25:
            continue
        if u < 0.07: k = 0.6
        elif u < 0.14: k = 0.8
        elif u < 0.22: k = 1.06
        elif u < 3.95: k = 1.0
        elif u < 4.05: k = 0.95
        elif u < 4.15: k = 0.8
        else: k = 0.6
        st_ = 0 if u < 1.27 else (1 if u < 2.37 else 2)
        spr = cta_spr[(st_, k)]
        h_, w_ = spr[1].shape[:2]
        out.append((spr, int(CTA_CX - w_ / 2), int(CTA_CY - h_ / 2)))
        if 0.45 <= u < 3.6:
            px, py = CTA_CX - CTA_PW / 2, CTA_CY - CTA_PH / 2
            S0 = (px + CTA_PW + 140, py + CTA_PH + 150)
            L_ = (px + 170, py + 80)
            B_ = (px + 585, py + 80)
            E_ = (B_[0] + 200, B_[1] + 160)
            def lerp(a, b, f):
                return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
            if u < 1.15: pos = lerp(S0, L_, _ease((u - 0.45) / 0.7))
            elif u < 1.6: pos = L_
            elif u < 2.2: pos = lerp(L_, B_, _ease((u - 1.6) / 0.6))
            elif u < 3.0: pos = B_
            else: pos = lerp(B_, E_, _ease((u - 3.0) / 0.6))
            press = (1.2 <= u < 1.32) or (2.3 <= u < 2.42)
            cs = cur_spr[0.86 if press else 1.0]
            sc_ = 0.86 if press else 1.0
            out.append((cs, int(pos[0] - 8 * sc_), int(pos[1] - 6 * sc_)))
    return out


def fx_offset(who, tt):
    dx = dy = 0.0
    mk = None
    for f in fx_by_who[who]:
        if f["t0"] - 0.05 > tt or tt > f["t1"] + 0.8:
            continue
        u = tt - f["t0"]
        if f["fx"] == "shake" and 0 <= u < 0.6:
            dx += 13 * math.sin(2 * math.pi * 16 * u) * math.exp(-u * 5)
        elif f["fx"] == "jump" and 0 <= u < 0.34:
            v = u / 0.34
            dy -= 46 * 4 * v * (1 - v)
        elif f["fx"] == "sink" and u >= 0:
            if tt <= f["t1"]:
                dy += 34 * min(1.0, u / 0.25)
            else:
                dy += 34 * max(0.0, 1 - (tt - f["t1"]) / 0.35)
        if f["mark"] and 0 <= u and tt <= f["t1"] + 0.45:
            k = 0 if u < 0.05 else 1 if u < 0.1 else 2 if u < 0.16 else 3
            mk = (f["mark"], k, u)
    return dx, dy, mk


# ---------------------------------------------------------------- render
f0, f1 = 0, NF
if PREVIEW:
    a, b = PREVIEW.split(":")
    f0, f1 = int(float(a) * FPS), min(NF, int(float(b) * FPS))
video_out = f"{OUT_DIR}/video.mp4"
ss = f0 / FPS
cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
       "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
       "-ss", f"{ss:.3f}", "-i", final_wav,
       "-map", "0:v", "-map", "1:a",
       "-c:v", "libx264", "-preset", os.environ.get("X264_PRESET", "medium"), "-crf", "19", "-tune", "animation",
       "-pix_fmt", "yuv420p", "-g", "60",
       "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", video_out]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
vi = 0
si_ = 0
frame = np.empty((H, W, 3), np.uint8)
for fi in range(f0, f1):
    tt = fi / FPS
    while vi + 1 < len(visual) and visual[vi + 1][0] <= tt:
        vi += 1
    t_ev, key, fade = visual[vi]
    cur = slide(key)
    if vi > 0 and tt - t_ev < fade:
        a = (tt - t_ev) / fade
        a = a * a * (3 - 2 * a)
        a8 = int(a * 256)
        prev = slide(visual[vi - 1][1])
        frame[...] = ((prev.astype(np.uint16) * (256 - a8) + cur.astype(np.uint16) * a8) >> 8).astype(np.uint8)
    else:
        np.copyto(frame, cur)
    # avatars
    for who in ("M", "S"):
        m_ = int(mouth[who][fi])
        talking = m_ > 0
        dy = -6 * min(1.0, energy[who][fi]) if talking else 1.5 * math.sin(2 * math.pi * tt / 3.6 + (0 if who == "M" else 1.7))
        fdx, fdy, mk = fx_offset(who, tt)
        blend(frame, av[(who, m_)], AX[who] + int(round(fdx)), AY[who] + int(round(dy + fdy)))
        if mk:
            e, k, u = mk
            spr = marks[e][k]
            mx, my = MARK_POS[who]
            bob = 4 * math.sin(2 * math.pi * 1.6 * u)
            blend(frame, spr, int(mx + fdx + (150 - spr[1].shape[1]) / 2), int(my + fdy + bob + (150 - spr[1].shape[0]) / 2))
        active = 1 if speaker_at[fi] == who else 0
    for spr, x_, y_ in cta_overlay(tt):
        blend(frame, spr, x_, y_)
    for spr, x_, y_ in cd_overlay(tt):
        blend(frame, spr, x_, y_)
    # subtitle
    while si_ < len(subs) and subs[si_]["end"] <= tt:
        si_ += 1
    if si_ < len(subs) and subs[si_]["start"] <= tt < subs[si_]["end"]:
        blend(frame, sub_sprite(subs[si_]["png"]), (W - 1400) // 2, H - 232 - 8)
    proc.stdin.write(frame.tobytes())
    if fi % 900 == 0:
        print("frame", fi, "/", NF, flush=True)
proc.stdin.close()
proc.wait()
print("video written", video_out)

# ---------------------------------------------------------------- metadata
def ts(x, srt=True):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int((s % 1) * 1000):03d}" if srt else f"{m}:{int(s):02d}"


with open(f"{OUT_DIR}/subtitles.srt", "w") as f:
    for i, s in enumerate(subs, 1):
        name = "ミカタ" if s["who"] == "M" else "ずんだもん"
        f.write(f"{i}\n{ts(s['start'])} --> {ts(s['end'])}\n{s['text']}\n\n")
chap = [(chapter_start[c], CHAPTER_NAMES[c]) for c in sorted(chapter_start)]
with open(f"{OUT_DIR}/chapters.txt", "w") as f:
    for tt, name in chap:
        f.write(f"{ts(0 if name == 'オープニング' else tt, False)} {name}\n")
json.dump(dict(total=TOTAL, chapters=chap), open(f"{OUT_DIR}/meta.json", "w"), ensure_ascii=False, indent=1)
print(open(f"{OUT_DIR}/chapters.txt").read())
