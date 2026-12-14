"""No-banter flashcard video builder (一問一答 / 単語帳).
usage: python3 build.py deck_kabu [tts|slides|compose|all|preview N]
"""
import sys, os, re, json, math, wave, hashlib, subprocess, importlib, html as H
import urllib.request, urllib.parse
import numpy as np

DECK = importlib.import_module(sys.argv[1])
STAGE = sys.argv[2] if len(sys.argv) > 2 else "all"
WD = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(WD, "out", DECK.SLUG)
os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(WD, "audio"), exist_ok=True)
FPS, SR = 30, 48000
ENGINE = "http://127.0.0.1:50021"
VOICE = dict(speaker=11, speedScale=1.12, intonationScale=1.1, pitchScale=0.0)   # 玄野武宏 ノーマル
QA = DECK.KIND == "qa"
CD = 3   # countdown seconds

YOMI = [
    ("ドル・コスト平均法", "ドルコスト平均法"), ("プライマリー・マーケット", "プライマリーマーケット"),
    ("セカンダリー・マーケット", "セカンダリーマーケット"), ("イニシャル・パブリック・オファリング", "イニシャルパブリックオファリング"),
    ("キャッシュ・フロー", "キャッシュフロー"), ("マネー・リザーブ・ファンド", "マネーリザーブファンド"),
    ("1株", "一株"), ("成行", "なりゆき"), ("日本証券業協会", "にほん証券業協会"), ("相対で", "あいたいで"),
    ("繰上償還", "くりあげ償還"), ("元利払い", "がんりばらい"), ("権利付最終日", "けんりつきさいしゅうび"), ("買増請求", "かいましせいきゅう"),
] + list(getattr(DECK, "YOMI", []))


def to_tts(s):
    for a, b in YOMI:
        s = s.replace(a, b)
    s = re.sub(r"(?<=\d),(?=\d{3})", "", s)
    s = s.replace("÷", "わる").replace("×", "かける").replace("〜", "から").replace("−", "ひく").replace("＋", "たす")
    s = re.sub(r"[｛｝]", "", s)
    s = re.sub(r"）(?=[のはをにがとで])", "", s)
    s = re.sub(r"(?<=[ァ-ヶー])・(?=[ァ-ヶー])", "", s)
    s = s.replace("（", "、").replace("）", "、").replace("・", "、")
    s = re.sub(r"[「」『』*]", "", s)
    s = re.sub(r"、+", "、", s).replace("、。", "。").replace("、？", "？")
    s = re.sub(r"、$", "", s.strip())
    return s


def post(path, params, body=None):
    url = f"{ENGINE}{path}?{urllib.parse.urlencode(params)}"
    data = json.dumps(body).encode() if body is not None else b""
    req = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


KANA = []


def synth(text):
    tts = to_tts(text)
    key = hashlib.md5(f"{json.dumps(VOICE)}|{tts}".encode()).hexdigest()[:16]
    wav = os.path.join(WD, "audio", key + ".wav")
    meta = wav[:-4] + ".json"
    if not os.path.exists(wav) or not os.path.exists(meta):
        q = json.loads(post("/audio_query", {"text": tts, "speaker": VOICE["speaker"]}))
        for k in ("speedScale", "intonationScale", "pitchScale"):
            q[k] = VOICE[k]
        q.update(prePhonemeLength=0.05, postPhonemeLength=0.08, outputSamplingRate=SR, outputStereo=False)
        open(wav, "wb").write(post("/synthesis", {"speaker": VOICE["speaker"]}, q))
        json.dump(dict(kana=q.get("kana", ""), tts=tts), open(meta, "w"), ensure_ascii=False)
    with wave.open(wav) as w:
        dur = w.getnframes() / w.getframerate()
    KANA.append(f"{text}\n  -> {tts}\n  {json.load(open(meta))['kana']}")
    return dict(wav=wav, dur=dur)


def items():
    n = 0
    for pi, (pn, pt, its) in enumerate(DECK.PARTS):
        for it in its:
            n += 1
            yield pi, n, it


N_ITEMS = sum(len(p[2]) for p in DECK.PARTS)
MID_AFTER = N_ITEMS // 2


# ------------------------------------------------------------------ TTS
def stage_tts():
    T = dict(intro=[synth(s) for s in DECK.INTRO], mid=[synth(s) for s in DECK.MID],
             outro=[synth(s) for s in DECK.OUTRO], parts=[], items=[])
    for pn, pt, its in DECK.PARTS:
        T["parts"].append(synth(f"{pn}、{pt}。"))
    for pi, n, it in items():
        if QA:
            T["items"].append(dict(q=synth(it.get("q_say", it["q"])), a=synth(it.get("a_say", it["a"]) + "。"),
                                   ex=synth(it.get("ex_say", it["ex"]))))
        else:
            T["items"].append(dict(q=synth(it.get("t_say", it["t"]) + "。"), ex=synth(it.get("m_say", it["m"]))))
    json.dump(T, open(os.path.join(OUT, "tts.json"), "w"), ensure_ascii=False, indent=1)
    open(os.path.join(OUT, "kana_log.txt"), "w").write("\n".join(KANA))
    tot = sum(x["dur"] for v in T.values() for x in (v if isinstance(v, list) else []) if "dur" in x)
    print("tts done; items", len(T["items"]))


# ------------------------------------------------------------------ slides
CSS = r"""
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1920px;height:1080px;overflow:hidden;background:transparent}
body{font-family:"Noto Sans JP",sans-serif;color:#F4F4EE;-webkit-font-smoothing:antialiased}
.frame{position:relative;width:1920px;height:1080px}
.label{position:absolute;left:0;top:44px;background:#E60012;color:#fff;font-weight:900;font-size:38px;line-height:1;
  padding:12px 34px 12px 56px;border:4px solid #fff;border-left:none}
.cnt{position:absolute;right:70px;top:38px;font-weight:900;font-size:54px;color:#FFE45C;line-height:1.2}
.cnt small{font-size:34px;color:#D3DCD6;margin-left:10px}
.part{position:absolute;left:70px;bottom:60px;font-size:30px;font-weight:700;color:#C9D6CF;width:620px;white-space:nowrap}
.prog{position:absolute;left:720px;right:70px;bottom:72px;height:12px;border-radius:6px;background:rgba(255,255,255,.2)}
.prog i{position:absolute;left:0;top:0;bottom:0;border-radius:6px;background:#FFE45C}
.main{position:absolute;left:150px;right:150px;top:150px;bottom:330px;display:flex;flex-direction:column;justify-content:center}
.A .main{bottom:130px}
.qrow{display:flex;gap:36px;align-items:flex-start}
.qm{flex:none;width:112px;height:112px;border-radius:50%;background:#E60012;border:5px solid #fff;color:#fff;font-weight:900;
  font-size:64px;display:flex;align-items:center;justify-content:center;line-height:1;margin-top:-2px}
.qt{font-weight:900;font-size:70px;line-height:1.5;color:#fff;word-break:auto-phrase;flex:1;min-width:0}
.A .qt{font-size:44px;color:#CFDDD5;line-height:1.5;font-weight:700}
.A .qm{width:74px;height:74px;font-size:42px;border-width:4px;margin-left:38px;margin-right:0}
.arow{display:flex;gap:36px;align-items:center;margin-top:50px}
.am{flex:none;width:112px;height:112px;border-radius:50%;background:#FFE45C;color:#1E4536;font-weight:900;font-size:64px;
  display:flex;align-items:center;justify-content:center;line-height:1}
.at .sm{font-size:.6em;color:#F2DE7A;white-space:nowrap}
.wt .sm{font-size:.55em;color:#E3EDE7;white-space:nowrap}
.at{font-weight:900;font-size:88px;line-height:1.3;color:#FFE45C;word-break:auto-phrase;flex:1;min-width:0}
.ex{margin-top:42px;margin-left:148px;font-size:46px;font-weight:700;line-height:1.6;color:#F4F4EE;
  border-left:8px solid rgba(255,228,92,.85);padding-left:30px;word-break:auto-phrase}
.cd{position:absolute;left:50%;bottom:150px;transform:translateX(-50%);width:176px;height:176px;border-radius:50%;
  border:8px solid #FFE45C;display:flex;align-items:center;justify-content:center;font-size:112px;font-weight:900;color:#FFE45C;line-height:1}
.cdl{position:absolute;left:50%;bottom:104px;transform:translateX(-50%);font-size:30px;font-weight:700;color:#D3DCD6;white-space:nowrap}
/* word cards */
.wmain{position:absolute;left:150px;right:150px;top:150px;bottom:330px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.wy{font-size:40px;font-weight:700;color:#CFDDD5;margin-bottom:10px;letter-spacing:.06em}
.wt{font-weight:900;font-size:124px;line-height:1.25;color:#fff;word-break:auto-phrase}
.A .wmain{bottom:auto;height:300px;top:140px}
.A .wt{font-size:92px}
.A .wy{font-size:34px}
.wm{position:absolute;left:220px;right:220px;top:470px;bottom:140px;display:flex;align-items:center;justify-content:center}
.wm div{font-size:58px;font-weight:700;line-height:1.65;color:#F4F4EE;border-top:5px dashed rgba(255,255,255,.45);padding-top:44px;
  word-break:auto-phrase;text-align:left}
.wm b{color:#FFE45C;font-weight:900}
/* cards */
.hero{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.hero .ep{font-size:44px;font-weight:900;color:#fff;background:#E60012;border:4px solid #fff;padding:8px 36px;margin-bottom:30px}
.hero .big{font-weight:900;font-size:170px;line-height:1.1;color:#fff}
.hero .big2{font-weight:900;font-size:96px;line-height:1.25;color:#FFE45C;margin-top:10px}
.hero .flow{margin-top:44px;display:flex;gap:22px;align-items:center;font-size:44px;font-weight:900;color:#fff}
.hero .flow span{border:5px solid rgba(255,255,255,.85);border-radius:6px;padding:6px 26px}
.hero .flow em{font-style:normal;color:#FFE45C;font-size:40px}
.hero .note{margin-top:44px;font-size:30px;font-weight:700;color:#C9D6CF}
.sec .n{display:inline-block;font-weight:900;font-size:56px;color:#fff;background:#E60012;border:4px solid #fff;padding:4px 32px}
.sec .t{font-weight:900;font-size:120px;line-height:1.2;margin-top:28px;color:#fff}
.sec .s{font-size:48px;font-weight:900;margin-top:26px;color:#FFE45C}
.mid .t{font-weight:900;font-size:130px;color:#FFE45C;line-height:1.2}
.mid .s{font-size:50px;font-weight:900;color:#fff;margin-top:30px;line-height:1.5}
.btns{display:flex;gap:30px;margin-top:46px}
.btn{font-size:46px;font-weight:900;color:#fff;border-radius:10px;padding:14px 40px;border:5px solid #fff}
.btn.r{background:#E60012}
.btn.g{background:transparent}
/* end screen */
.end-l{position:absolute;left:110px;top:150px;width:820px}
.end-l .t{font-weight:900;font-size:92px;line-height:1.25;color:#fff}
.end-l .s{font-weight:900;font-size:50px;color:#FFE45C;margin-top:34px;line-height:1.5}
.end-l .c{font-size:34px;font-weight:700;color:#D3DCD6;margin-top:30px;line-height:1.6}
.slot{position:absolute;border:5px dashed rgba(255,255,255,.55);border-radius:8px;display:flex;align-items:flex-end;justify-content:flex-start}
.slot span{font-size:30px;font-weight:900;color:#FFE45C;background:rgba(0,0,0,.18);padding:6px 16px;margin:12px}
.subc{position:absolute;left:330px;top:700px;width:230px;height:230px;border-radius:50%;border:5px dashed rgba(255,255,255,.55);
  display:flex;align-items:center;justify-content:center;font-size:34px;font-weight:900;color:#fff}
"""


def page(body, cls=""):
    return f'<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="frame {cls}">{body}</div></body></html>'


def esc(s):
    return H.escape(s)


def esc_alias(s):
    """'発行市場（プライマリー・マーケット）' -> main + smaller alias"""
    m = re.match(r"^(.+?)（(.+)）$", s)
    if not m:
        return esc(s)
    return f'{esc(m.group(1))}<span class="sm">（{esc(m.group(2))}）</span>'



def chrome(n, part_label):
    unit = "問" if QA else "語"
    lab = f'<div class="label">{esc(DECK.LABEL)}</div>'
    cnt = f'<div class="cnt">{"Q" if QA else "No."} {n}<small>/ {N_ITEMS}</small></div>'
    pr = f'<div class="part">{esc(part_label)}</div><div class="prog"><i style="width:{n / N_ITEMS * 100:.2f}%"></i></div>'
    return lab + cnt + pr


def html_q(n, it, part_label, cd=None, ans=False):
    c = chrome(n, part_label)
    cdh = f'<div class="cd">{cd}</div>' if cd else ""
    if QA:
        q = f'<div class="qrow"><div class="qm">Q</div><div class="qt fit" data-maxh="{250 if ans else 560}" data-minfs="{34 if ans else 52}">{esc(it["q"])}</div></div>'
        if not ans:
            return page(c + f'<div class="main">{q}</div>' + cdh, "Q")
        a = (f'<div class="arow"><div class="am">A</div><div class="at fit" data-maxh="240" data-minfs="56">{esc_alias(it["a"])}</div></div>'
             f'<div class="ex fit" data-maxh="230" data-minfs="36">{esc(it["ex"])}</div>')
        return page(c + f'<div class="main">{q}{a}</div>', "A")
    y = f'<div class="wy">{esc(it["y"])}</div>' if it.get("y") else ""
    w = f'<div class="wmain">{y}<div class="wt fit" data-maxh="{220 if ans else 330}" data-minfs="60">{esc_alias(it["t"])}</div></div>'
    if not ans:
        return page(c + w + cdh, "Q")
    m = it["m"]
    mh = re.sub(r"\*(.+?)\*", r"<b>\1</b>", esc(m))
    return page(c + w + f'<div class="wm"><div class="fit" data-maxh="440" data-minfs="40">{mh}</div></div>', "A")


def html_intro():
    unit = "問" if QA else "語"
    flow = ('<span>問題</span><em>▶ 3秒 ▶</em><span>答え＋解説</span>' if QA else '<span>用語</span><em>▶ 3秒 ▶</em><span>意味</span>')
    return page(f'<div class="hero"><div class="ep">第{DECK.EP}回　{esc(DECK.INTRO_TAG)}</div><div class="big">{esc(DECK.UNIT)}</div>'
                f'<div class="big2">{esc(DECK.BIG2)}</div><div class="flow">{flow}</div>'
                f'<div class="note">{esc(DECK.NOTE)}</div></div>')


def html_part(pn, pt, rng):
    return page(f'<div class="hero sec"><div class="n">{esc(pn)}</div><div class="t">{esc(pt)}</div><div class="s">{esc(rng)}</div></div>')


def html_mid():
    return page('<div class="hero mid"><div class="t">ここで半分！</div><div class="s">役に立ったら</div>'
                '<div class="btns"><div class="btn g">高評価</div><div class="btn r">チャンネル登録</div></div></div>')


def html_end():
    return page(f'<div class="end-l"><div class="t">おつかれさま<br>でした！</div><div class="s">{esc(DECK.END_NEXT)}</div>'
                f'<div class="c">チャンネル登録で、<br>次の一問一答・模試を見逃さない</div></div>'
                '<div class="subc">登録</div>'
                '<div class="slot" style="left:1060px;top:150px;width:740px;height:416px"><span>次の動画</span></div>'
                '<div class="slot" style="left:1060px;top:610px;width:740px;height:416px"><span>おすすめ</span></div>')


def plan_slides():
    """returns dict key -> html"""
    S = {"intro": html_intro(), "mid": html_mid(), "end": html_end()}
    k = 0
    for pi, (pn, pt, its) in enumerate(DECK.PARTS):
        a, b = k + 1, k + len(its)
        S[f"part{pi}"] = html_part(pn, pt, f"{'Q' if QA else 'No.'}{a}〜{b}")
        k = b
    for pi, n, it in items():
        pl = f"{DECK.PARTS[pi][0]}　{DECK.PARTS[pi][1]}"
        S[f"i{n:03d}q"] = html_q(n, it, pl)
        for c in range(1, CD + 1):
            S[f"i{n:03d}c{c}"] = html_q(n, it, pl, cd=c)
        S[f"i{n:03d}a"] = html_q(n, it, pl, ans=True)
    return S


def composite_one(args):
    raw, out = args
    import board
    global _BOARD, _NOISE
    if "_BOARD" not in globals():
        _BOARD = board.make_board(); _NOISE = board.chalk_noise()
    from PIL import Image
    Image.fromarray(board.composite(raw, _BOARD, _NOISE)).save(out, compress_level=3)


def stage_slides(only=None):
    S = plan_slides()
    keys = only or list(S)
    raw_dir, fin_dir = os.path.join(OUT, "raw"), os.path.join(OUT, "fin")
    os.makedirs(raw_dir, exist_ok=True); os.makedirs(fin_dir, exist_ok=True)
    jobs = [dict(html=S[k], out=os.path.join(raw_dir, k + ".png"), w=1920, h=1080, transparent=True) for k in keys]
    jf = os.path.join(OUT, "jobs.json")
    json.dump(jobs, open(jf, "w"), ensure_ascii=False)
    subprocess.run(["node", os.path.join(WD, "render.js"), jf], check=True, cwd=WD)
    from multiprocessing import Pool
    sys.path.insert(0, WD)
    with Pool(4) as p:
        p.map(composite_one, [(os.path.join(raw_dir, k + ".png"), os.path.join(fin_dir, k + ".png")) for k in keys])
    print("slides", len(keys))


# ------------------------------------------------------------------ compose
def fr(x):
    return round(x * FPS) / FPS


def write_meta(TOTAL, subs, chapters, segs):
    def ts(x, srt=True):
        h, r_ = divmod(x, 3600); mi, s = divmod(r_, 60)
        if srt:
            return f"{int(h):02d}:{int(mi):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)) % 1000:03d}"
        return f"{int(h)}:{int(mi):02d}:{int(s):02d}" if h else f"{int(mi)}:{int(s):02d}"
    with open(os.path.join(OUT, "subtitles.srt"), "w") as f:
        for i, (a, b, tx) in enumerate(subs, 1):
            f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{tx}\n\n")
    with open(os.path.join(OUT, "chapters.txt"), "w") as f:
        for a, tx in chapters:
            f.write(f"{ts(a, False)} {tx}\n")
    json.dump(dict(total=TOTAL, chapters=chapters, segs=len(segs)), open(os.path.join(OUT, "meta.json"), "w"), ensure_ascii=False)
    print(open(os.path.join(OUT, "chapters.txt")).read())


def stage_compose():
    T = json.load(open(os.path.join(OUT, "tts.json")))
    segs, speech, se, subs, chapters = [], [], [], [], []
    t = 0.0

    def seg(key, dur):
        nonlocal t
        d = fr(dur)
        segs.append((key, d))
        t = fr(t + d)

    def say(lst, st, gap=0.25):
        x = st
        for s in lst:
            speech.append((x, s["wav"]))
            x += s["dur"] + gap
        return x - gap

    # intro
    chapters.append((0.0, "はじめに"))
    end = say(T["intro"], 0.6, 0.3)
    subs.append((0.6, end, " ".join(DECK.INTRO)))
    seg("intro", end + 0.8)
    n = 0
    for pi, (pn, pt, its) in enumerate(DECK.PARTS):
        chapters.append((t, f"{pn} {pt}"))
        t0 = t
        se.append((t0 + 0.05, "chime"))
        e = say([T["parts"][pi]], t0 + 0.45)
        seg(f"part{pi}", e - t0 + 0.7)
        for it in its:
            n += 1
            tt = T["items"][n - 1]
            t0 = t
            e = say([tt["q"]], t0 + 0.3)
            qtext = it["q"] if QA else it["t"]
            seg(f"i{n:03d}q", e - t0 + 0.35)
            for c in range(CD, 0, -1):
                se.append((t, "tick"))
                seg(f"i{n:03d}c{c}", 1.0)
            subs.append((t0, t, (f"Q{n}. " if QA else f"No.{n} ") + qtext))
            t1 = t
            se.append((t1, "reveal"))
            if QA:
                e = say([tt["a"], tt["ex"]], t1 + 0.35, 0.3)
                subs.append((t1, e + 0.9, f"A. {it['a']}　{it['ex']}"))
            else:
                e = say([tt["ex"]], t1 + 0.35)
                subs.append((t1, e + 0.9, re.sub(r"\*", "", it["m"])))
            seg(f"i{n:03d}a", e - t1 + 1.0)
            if n == MID_AFTER:
                t0 = t
                e = say(T["mid"], t0 + 0.4)
                subs.append((t0 + 0.4, e, " ".join(DECK.MID)))
                se.append((t0 + 0.05, "chime"))
                seg("mid", e - t0 + 0.8)
    # outro + end screen (>= 20s)
    chapters.append((t, "おわりに"))
    t0 = t
    e = say(T["outro"], t0 + 0.6, 0.35)
    subs.append((t0 + 0.6, e, " ".join(DECK.OUTRO)))
    seg("end", max(e - t0 + 3.0, 21.0))
    TOTAL = t
    print("total", round(TOTAL, 2), "sec", f"{int(TOTAL // 60)}:{TOTAL % 60:04.1f}")
    if STAGE == "plan":
        write_meta(TOTAL, subs, chapters, segs)
        return

    # ---- video (concat of stills)
    fin = os.path.join(OUT, "fin")
    lst = os.path.join(OUT, "concat.txt")
    with open(lst, "w") as f:
        for k, d in segs:
            f.write(f"file '{fin}/{k}.png'\nduration {d:.5f}\n")
        f.write(f"file '{fin}/{segs[-1][0]}.png'\n")

    # ---- audio
    sys.path.insert(0, WD)
    import music
    Nn = int(math.ceil(TOTAL * SR)) + SR
    voice = np.zeros(Nn, np.float32)
    act = np.zeros(Nn, np.float32)
    for st, w in speech:
        with wave.open(w) as wf:
            x = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
        i = int(st * SR)
        voice[i:i + len(x)] += x[:max(0, Nn - i)]
        act[i:i + len(x)] = 1
    k = int(0.4 * SR)
    act_s = np.convolve(act, np.ones(k, np.float32) / k, mode="same")
    bgm = music.make_bgm(TOTAL + 1).astype(np.float32)
    bgm = bgm[:Nn] if len(bgm) >= Nn else np.pad(bgm, (0, Nn - len(bgm)))
    v_rms = np.sqrt(np.mean(voice[act > 0] ** 2)); b_rms = np.sqrt(np.mean(bgm ** 2))
    g_low = v_rms / b_rms * 10 ** (-25 / 20)
    g_high = v_rms / b_rms * 10 ** (-19 / 20)
    bgm *= g_high + (g_low - g_high) * np.clip(act_s, 0, 1)
    vpk = np.max(np.abs(voice))
    sfx = np.zeros(Nn, np.float32)
    bank = {"tick": music.sfx("tick") * vpk * 0.30, "reveal": music.sfx("seikai") * vpk * 0.30,
            "chime": music.chime() * vpk * 0.38}
    for st, name in se:
        x = bank[name].astype(np.float32); i = int(st * SR)
        sfx[i:i + len(x)] += x[:max(0, Nn - i)]
    mix = voice + bgm + sfx
    mix = mix[:int(TOTAL * SR)]
    mix = mix / np.max(np.abs(mix)) * 0.89
    raw = os.path.join(OUT, "mix_raw.wav")
    with wave.open(raw, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.stack([mix, mix], 1) * 32767).astype(np.int16).tobytes())
    r = subprocess.run(["ffmpeg", "-hide_banner", "-y", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = json.loads(r.stderr[r.stderr.rfind("{"):])
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    finw = os.path.join(OUT, "mix_final.wav")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", raw, "-af", af, "-ar", "48000", finw], check=True)

    vid = os.path.join(OUT, "video.mp4")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", finw,
                    "-vf", f"fps={FPS},format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-tune", "stillimage",
                    "-g", "240", "-keyint_min", "30", "-c:a", "aac", "-b:a", "192k", "-t", f"{TOTAL:.3f}", "-movflags", "+faststart", vid], check=True)

    write_meta(TOTAL, subs, chapters, segs)


if __name__ == "__main__":
    if STAGE in ("tts", "all"):
        stage_tts()
    if STAGE in ("slides", "all"):
        stage_slides()
    if STAGE == "preview":
        S = plan_slides()
        stage_slides([k for k in sys.argv[3].split(",")])
    if STAGE in ("compose", "all", "plan"):
        stage_compose()
