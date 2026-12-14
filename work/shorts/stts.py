import json, re, hashlib, os, sys, urllib.request, urllib.parse, wave
from sdata import SHORTS, YOMI

ENGINE = "http://127.0.0.1:50021"
VOICE = {
    "M": dict(speaker=11, speedScale=1.3, intonationScale=1.15, pitchScale=0.0),   # 玄野武宏 ノーマル
    "S": dict(speaker=3, speedScale=1.25, intonationScale=1.15, pitchScale=0.0),     # ずんだもん ノーマル
}
# 速い版（12/14〜）：予約ずみ（12/17まで）のショートは前の設定のまま
# 12/13〜12/17 に予約ずみのショート（make_sinfo.py の SCHED と同じ）。この14本は前の設定のまま
RESERVED_OLD = {"s21", "s22", "s24", "s23", "s25", "s01", "s11", "s02", "s16", "s03", "s12", "s17", "s04", "s13"}
VOICE_FAST = {
    "M": dict(speaker=11, speedScale=1.38, intonationScale=1.15, pitchScale=0.0, pre=0.02, post=0.03, pause=0.55),
    "S": dict(speaker=3, speedScale=1.33, intonationScale=1.15, pitchScale=0.0, pre=0.02, post=0.03, pause=0.55),
}


def is_fast(sid):
    return sid not in RESERVED_OLD


MAXPAGE = 28
STYLES = {"S": {"なみだめ": 76, "あまあま": 1, "ヘロヘロ": 75, "ツンツン": 7, "ヒソヒソ": 38, "ささやき": 22},
          "M": {"喜び": 39, "ツンギレ": 40, "悲しみ": 41}}


def line_opts(ln):
    """parse optional 4th element into dict(style, fx, mark, se)"""
    o = dict(style=None, fx=None, mark=None, se=None, cta=False)
    if len(ln) > 3 and ln[3]:
        for tok in ln[3].split():
            if tok in STYLES[ln[0]]:
                o["style"] = tok
            elif tok in ("shake", "jump", "sink"):
                o["fx"] = tok
            elif tok == "cta":
                o["cta"] = True
            elif tok.startswith("se:"):
                o["se"] = tok[3:]
            else:
                o["mark"] = tok
    return o
os.makedirs("audio", exist_ok=True)


def strip_tags(s):
    return re.sub(r"<[^>]+>", "", s)


def to_tts(s):
    for a, b in YOMI:
        s = s.replace(a, b)
    s = s.replace("」「", "、")
    s = re.sub(r"(?<=[ァ-ヶー])・(?=[ァ-ヶー])", "", s)
    s = re.sub(r"[「」『』]", "", s)
    s = re.sub(r"…+(?=[。！？、]|$)", "", s)
    s = s.replace("…", "、").replace("・", "、")
    return s


def split_sentences(text):
    """split after 。！？ but never inside 「」『』 brackets"""
    parts, cur, depth, i = [], "", 0, 0
    while i < len(text):
        ch = text[i]
        cur += ch
        if ch in "「『":
            depth += 1
        elif ch in "」』":
            depth = max(0, depth - 1)
        if ch in "。！？" and depth == 0:
            while i + 1 < len(text) and text[i + 1] in "。！？":
                i += 1
                cur += text[i]
            parts.append(cur)
            cur = ""
        i += 1
    if cur:
        parts.append(cur)
    return [p for p in (x.strip() for x in parts) if p]


def split_pages(sent):
    if len(sent) <= MAXPAGE:
        return [sent]
    chunks = re.findall(r"[^、]+、?", sent)
    pages, cur = [], ""
    for c in chunks:
        if cur and len(cur) + len(c) > MAXPAGE:
            pages.append(cur)
            cur = c
        else:
            cur += c
    if cur:
        pages.append(cur)
    # merge a tiny trailing page into previous if it fits loosely
    if len(pages) >= 2 and len(pages[-1]) <= 8 and len(pages[-2]) + len(pages[-1]) <= MAXPAGE + 6:
        last = pages.pop()
        pages[-1] += last
    return pages


def post(path, params, body=None):
    url = f"{ENGINE}{path}?{urllib.parse.urlencode(params)}"
    data = json.dumps(body).encode() if body is not None else b""
    req = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()


def query(text, who, v=None):
    v = v or VOICE[who]
    q = json.loads(post("/audio_query", {"text": text, "speaker": v["speaker"]}))
    q["speedScale"] = v["speedScale"]
    q["intonationScale"] = v["intonationScale"]
    q["pitchScale"] = v["pitchScale"]
    q["prePhonemeLength"] = v.get("pre", 0.06)
    q["postPhonemeLength"] = v.get("post", 0.08)
    if "pause" in v:
        q["pauseLengthScale"] = v["pause"]
    q["outputSamplingRate"] = 48000
    q["outputStereo"] = False
    return q


def qlen(q):
    t = 0.0
    for ap in q["accent_phrases"]:
        for m in ap["moras"]:
            t += (m.get("consonant_length") or 0) + m["vowel_length"]
        if ap.get("pause_mora"):
            t += ap["pause_mora"]["vowel_length"]
    return t


def main(only=None):
    os.makedirs("tl", exist_ok=True)
    kana_log = []
    for sh in SHORTS:
        if only and sh["id"] not in only:
            continue
        timeline = []
        for si, sc in enumerate(sh["scenes"]):
            sdata = dict(index=si, lines=[])
            for li, ln in enumerate(sc["lines"]):
                who, text, step = ln[:3]
                if who == "T":
                    sdata["lines"].append(dict(who="T", text="", step=step, dur=float(text), sents=[]))
                    continue
                style = line_opts(ln)["style"]
                ldata = dict(who=who, text=text, step=step, sents=[])
                for sent in split_sentences(text):
                    tts = to_tts(strip_tags(sent))
                    v = dict((VOICE_FAST if is_fast(sh["id"]) else VOICE)[who]); v["speaker"] = STYLES[who].get(style, v["speaker"])
                    key = hashlib.md5(f"{who}|{json.dumps(v)}|{tts}".encode()).hexdigest()[:16]
                    wav = f"audio/{key}.wav"
                    q = query(tts, who, v)
                    if not os.path.exists(wav):
                        audio = post("/synthesis", {"speaker": v["speaker"]}, q)
                        open(wav, "wb").write(audio)
                    with wave.open(wav) as w:
                        dur = w.getnframes() / w.getframerate()
                    kana_log.append(f"[{sh['id']}:{si}:{li}] {who} {tts}\n    {q.get('kana','')}")
                    pages = split_pages(sent)
                    if len(pages) > 1:
                        lens = [qlen(query(to_tts(strip_tags(p)), who, v)) for p in pages]
                    else:
                        lens = [1.0]
                    tot = sum(lens)
                    ldata["sents"].append(dict(text=sent, tts=tts, wav=wav, dur=dur,
                                               pages=[dict(text=p, frac=l / tot) for p, l in zip(pages, lens)]))
                sdata["lines"].append(ldata)
            timeline.append(sdata)
        json.dump(timeline, open(f"tl/{sh['id']}.json", "w"), ensure_ascii=False, indent=1)
        sp = sum(s["dur"] for sc in timeline for l in sc["lines"] for s in l["sents"])
        print(sh["id"], "speech", round(sp, 1), flush=True)
    open("kana_log.txt", "w").write("\n".join(kana_log))


if __name__ == "__main__":
    main(sys.argv[1:] or None)
