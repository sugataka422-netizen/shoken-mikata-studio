#!/usr/bin/env python3
"""投稿スケジュール.md と各回の投稿情報から、アップロード用の一覧（manifest.json）を作る。

使い方: python3 manifest.py  → yt/manifest.json を書き出して、内容の要約を表示
"""
import json, os, re, sys

ROOT = "/home/user/証券マンのミカタ"
HERE = os.path.dirname(os.path.abspath(__file__))
YEAR = 2026

PL_HONPEN = "証券就活シリーズ（本編）"
PL_MOSHI = "【証券外務員】模試・想定問題"
PL_KIKI = "【証券外務員】一問一答・単語帳（聞き流し）"
PL_QUIZ = "外務員○×クイズ"
PL_SHORT = "証券就活ショート"
PL_DRAMA = "新人ずんだもん"

LONG_PL = {0: PL_HONPEN, 1: PL_HONPEN, 2: PL_HONPEN, 12: PL_HONPEN,
           3: PL_MOSHI, 4: PL_MOSHI, 11: PL_MOSHI, 13: PL_MOSHI,
           5: PL_KIKI, 6: PL_KIKI, 7: PL_KIKI, 8: PL_KIKI, 9: PL_KIKI, 10: PL_KIKI, 14: PL_KIKI}


def code_block_after(text, heading_pat, start=0):
    m = re.search(heading_pat, text[start:], re.M)
    if not m:
        return None
    i = start + m.end()
    b = text.find("```", i)
    if b < 0:
        return None
    b = text.find("\n", b) + 1
    e = text.find("\n```", b)
    return text[b:e]


def parse_long(prefix):
    path = os.path.join(ROOT, f"{prefix}_YouTube投稿情報.md")
    t = open(path, encoding="utf-8").read()
    m = re.search(r"^## タイトル.*?\n+\*\*(.+?)\*\*\s*$", t, re.M | re.S)
    title = m.group(1).strip()
    desc = code_block_after(t, r"^## 説明文")
    tags = code_block_after(t, r"^## タグ")
    tags = [x.strip() for x in tags.replace("\n", ",").split(",") if x.strip()] if tags else []
    srt = os.path.join(ROOT, f"{prefix}_字幕.srt")
    return dict(title=title, description=desc.strip("\n"), tags=tags,
                srt=srt if os.path.exists(srt) else None, info=path)


def parse_shorts():
    path = os.path.join(ROOT, "ショート", "ショート投稿情報.md")
    t = open(path, encoding="utf-8").read()
    out = {}
    for m in re.finditer(r"^### .*?`(ショート\d+_[^`]+\.mp4)`.*$", t, re.M):
        fn = m.group(1)
        start = m.end()
        nxt = re.search(r"^### ", t[start:], re.M)
        block = t[start:start + nxt.start()] if nxt else t[start:]
        title = code_block_after(block, r"^\*\*タイトル\*\*").strip()
        desc = code_block_after(block, r"^\*\*説明文\*\*").strip("\n")
        out[fn] = dict(title=title, description=desc, tags=[], srt=None, info=path)
    return out


def parse_schedule():
    t = open(os.path.join(ROOT, "投稿スケジュール.md"), encoding="utf-8").read()
    rows = []
    for line in t.splitlines():
        if not line.startswith("|") or "`" not in line:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5:
            continue
        when, kind, fcell, thumb, title = cells[:5]
        related = cells[5] if len(cells) > 5 else ""
        m = re.search(r"(\d+)/(\d+)\(.\)\s*(\d+):(\d+)", when)
        f = re.search(r"`([^`]+\.mp4)`", fcell)
        if not (m and f):
            continue
        mo, d, hh, mm = map(int, m.groups())
        rows.append(dict(done="✅" in when, when=f"{YEAR}-{mo:02d}-{d:02d}T{hh:02d}:{mm:02d}:00+09:00",
                         when_label=re.sub(r"[✅\s]+", " ", when).strip(), kind=kind.strip("*"), file=f.group(1),
                         thumb=thumb, sched_title=title, related=related))
    return rows


def build():
    shorts = parse_shorts()
    items = []
    for r in parse_schedule():
        fn = os.path.basename(r["file"])
        full = os.path.join(ROOT, r["file"])
        if fn.startswith("ショート"):
            meta = shorts.get(fn)
            num = int(re.match(r"ショート(\d+)", fn).group(1))
            if "外務員クイズ" in fn:
                pls = [PL_QUIZ]
            elif num >= 36:
                pls = [PL_DRAMA]
            else:
                pls = [PL_SHORT]
            thumb = None
            home = None
        elif fn.startswith("ドラマ"):
            prefix = re.match(r"(ドラマ\d+)_", fn).group(1)
            meta = parse_long(prefix)
            pls = [PL_DRAMA]
            home = PL_DRAMA
            thumb = os.path.join(ROOT, r["thumb"]) if r["thumb"].endswith(".png") else os.path.join(ROOT, f"{prefix}_サムネイル.png")
        else:
            n = int(fn[:2])
            meta = parse_long(f"{n:02d}")
            pls = [LONG_PL[n]]
            home = LONG_PL[n]
            thumb = os.path.join(ROOT, f"{n:02d}_サムネイル.png")
        if meta is None:
            print("投稿情報が見つからない:", fn, file=sys.stderr)
            continue
        items.append(dict(file=full, name=fn, kind=r["kind"], done=r["done"], when=r["when"],
                          when_label=r["when_label"], title=meta["title"], sched_title=r["sched_title"],
                          description=meta["description"], tags=meta["tags"], thumbnail=thumb,
                          srt=meta["srt"], playlists=pls, home_playlist=home, related=r["related"]))
    return items


QUEUE = os.path.join(os.path.dirname(HERE), "channel", "queue")


def load_queue():
    """channel/queue/*.json（12/27以降に作った動画）を読む。
    1ファイル1本: {"file": "/home/user/証券マンのミカタ/xx.mp4", "when": "2026-12-27T19:00:00+09:00",
                   "kind": "本編|新人ずんだもん|ショート", "info_prefix": "15"（本編・ドラマの投稿情報 NN_YouTube投稿情報.md）
                   または "title"/"description"/"tags"（ショートなど直接書く）, "thumbnail": png or null,
                   "playlists": [...], "home_playlist": 名前 or null}"""
    out = []
    if not os.path.isdir(QUEUE):
        return out
    for fn in sorted(os.listdir(QUEUE)):
        if not fn.endswith(".json"):
            continue
        q = json.load(open(os.path.join(QUEUE, fn), encoding="utf-8"))
        meta = parse_long(q["info_prefix"]) if q.get("info_prefix") else \
            dict(title=q["title"], description=q["description"], tags=q.get("tags", []), srt=q.get("srt"))
        when = q["when"]
        mo, d, hh, mm = int(when[5:7]), int(when[8:10]), int(when[11:13]), int(when[14:16])
        out.append(dict(file=q["file"], name=os.path.basename(q["file"]), kind=q.get("kind", ""), done=False, when=when,
                        when_label=f"{mo}/{d} {hh:02d}:{mm:02d}", title=meta["title"], sched_title="",
                        description=meta["description"], tags=meta["tags"], thumbnail=q.get("thumbnail"),
                        srt=meta.get("srt"), playlists=q.get("playlists", []), home_playlist=q.get("home_playlist"),
                        related=q.get("related", "")))
    return out


def check(items):
    probs = []
    st = json.load(open(os.path.join(HERE, "state.json"), encoding="utf-8")) if os.path.exists(os.path.join(HERE, "state.json")) else {}
    for it in items:
        uploaded = it["done"] or (st.get(it["name"]) or {}).get("finished")
        if not uploaded and not os.path.exists(it["file"]):
            probs.append(f"ファイルがない: {it['name']}")
        if not uploaded and it["thumbnail"] and not os.path.exists(it["thumbnail"]):
            probs.append(f"サムネがない: {it['thumbnail']}")
        if len(it["title"]) > 100:
            probs.append(f"タイトルが100文字超: {it['name']}")
        if re.search(r"[<>]", it["title"] + it["description"]):
            probs.append(f"< > が入っている: {it['name']}")
        if len(it["description"].encode("utf-8")) > 5000:
            probs.append(f"説明文が5000バイト超: {it['name']}")
        if sum(len(t) + (2 if " " in t else 0) for t in it["tags"]) + max(0, len(it["tags"]) - 1) > 500:
            probs.append(f"タグが500文字超: {it['name']}")
        stt = it["sched_title"].replace("**", "")
        if stt and stt != it["title"] and not stt.endswith("…"):
            probs.append(f"スケジュールと投稿情報でタイトルがちがう: {it['name']}\n   予定表: {stt}\n   投稿情報: {it['title']}")
    return probs


if __name__ == "__main__":
    items = build()
    names = {i["name"] for i in items}
    items += [q for q in load_queue() if q["name"] not in names]
    json.dump(items, open(os.path.join(HERE, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    todo = [i for i in items if not i["done"]]
    print(f"全{len(items)}本（予約ずみ {len(items) - len(todo)}本・これから {len(todo)}本）")
    for i in todo:
        print(f"  {i['when_label']:<16} {i['kind']:<8} {i['name'][:40]}")
    for p in check(items):
        print("!!", p)
