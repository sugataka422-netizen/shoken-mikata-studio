"""ショートの「関連動画」をいつ・どれに設定するかの一覧を作る。

使い方: python3 related.py [出力先.md] [--from 2026-12-18]
        python3 related.py --on 2026-12-27   その日に誘導先が公開になって、設定できるようになるショートだけ（通知用の短い文）
manifest.json（manifest.py が作る）と state.json・known.json（yt.py が作る）を読む。
関連動画に選べるのは公開ずみの動画だけなので、「いつから」は誘導先の公開日時（ショートが後ならショートの公開日時）。
"""
import json
import os
import re
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
WD = "月火水木金土日"


def jload(name, default):
    p = os.path.join(HERE, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def label(dt):
    return f"{dt.month}/{dt.day}({WD[dt.weekday()]}) {dt:%H:%M}"


def short(title):
    t = re.sub(r"【[^】]*】", "", title).strip()
    return re.split(r"[｜|]", t)[0]


def ep_key(text):
    m = re.search(r"第(\d+)(回|話)", text or "")
    return (m.group(2), int(m.group(1))) if m else None


def main():
    args = [a for a in sys.argv[1:]]
    since = None
    if "--from" in args:
        i = args.index("--from")
        since = datetime.fromisoformat(args[i + 1]).date()
        del args[i:i + 2]
    on = None
    if "--on" in args:
        i = args.index("--on")
        on = datetime.fromisoformat(args[i + 1]).date()
        del args[i:i + 2]
    out = args[0] if args else None

    man = jload("manifest.json", [])
    state = jload("state.json", {})
    known = {tuple(json.loads(k)): v for k, v in jload("known.json", {}).items()}

    # 誘導先（本編・ドラマ）の公開日時とタイトル
    target = {}
    for it in man:
        if it["kind"] == "ショート":
            continue
        k = ep_key(it["title"])
        if k:
            target[k] = it

    rows, missing = [], []
    for it in man:
        if it["kind"] != "ショート":
            continue
        rel = (it.get("related") or "").strip()
        k = ep_key(rel)
        if not k:
            continue  # 「なし」
        sw = datetime.fromisoformat(it["when"])
        if since and sw.date() < since:
            continue
        t = target.get(k)
        tid = (known.get(k) or {}).get("id")
        if not t:
            missing.append((it, rel))
            continue
        tw = datetime.fromisoformat(t["when"])
        sid = (state.get(it["name"]) or {}).get("video_id")
        rows.append((max(sw, tw), sw, it, sid, k, t, tid, rel))

    if on:  # 通知用：その日に誘導先が公開になるショートだけ
        today = [r for r in rows if datetime.fromisoformat(r[5]["when"]).date() == on]
        if not today:
            return
        T = max(datetime.fromisoformat(r[5]["when"]) for r in today)
        print(f"関連動画の設定（{label(T)} 以降にできる分・{len(today)}本）")
        for when, sw, it, sid, k, t, tid, rel in sorted(today, key=lambda r: r[1]):
            s_link = f"https://studio.youtube.com/video/{sid}/edit" if sid else "（自分で上げた分）"
            t_name = f"第{k[1]}{k[0]}"
            print(f"- {label(sw)}「{short(it['title'])[:30]}」{s_link} → {t_name}" + (f" https://youtu.be/{tid}" if tid else ""))
        return

    # 関連動画は「誘導先が公開されたら」設定できる（ショートは予約中でもOK）。
    # まとめて設定できるように回に分ける：いちばん早く公開になるショートに間に合う、いちばん遅い時刻で区切る
    import datetime as _dt
    now = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=9)))
    rest = sorted(rows, key=lambda r: (r[1], r[5]["when"]))  # ショートの公開順
    tw = lambda r: datetime.fromisoformat(r[5]["when"])
    batches = []
    first = [r for r in rest if tw(r) <= now]
    if first:
        batches.append((None, first))
        rest = [r for r in rest if r not in first]
    while rest:
        s0 = rest[0]
        lim = max(s0[1], tw(s0))
        T = max(tw(r) for r in rest if tw(r) <= lim)
        b = [r for r in rest if tw(r) <= T]
        batches.append((T, b))
        rest = [r for r in rest if r not in b]

    L = ["# ショートの関連動画の設定リスト", "",
         "関連動画に選べるのは**公開ずみの動画だけ**です。ショートのほうは予約中でも設定できます。",
         "なので、誘導先の動画が公開されたタイミングで、まとめて設定するのがいちばん楽です。下の回ごとに、どうぞ。", "",
         "**やり方**：YouTube Studio（パソコン）→ コンテンツ → ショート → タイトルをクリック → 「関連動画」で右の動画を選んで保存。",
         "スマホの YouTube Studio アプリでも、ショート → 鉛筆マーク → 関連動画 で設定できます。"
         "下のリンク（studio.youtube.com）を押すと、そのショートの編集画面が直接ひらきます。", ""]
    for n, (T, b) in enumerate(batches, 1):
        future = [r[1] for r in b if r[1] > (T or now)]
        dl = min(future) if future else None
        head = f"## {'①②③④⑤⑥⑦⑧⑨⑩⑪⑫'[n - 1] if n <= 12 else n} "
        head += ("今すぐ設定できる分" if T is None else f"{label(T)} 以降に設定できる分")
        head += f"（{len(b)}本"
        head += (f"。{label(dl)} に最初のショートが公開されるので、それまでにできると◎）" if dl else "）")
        L += ["", head, "", "| ショート（公開日時） | 関連動画に選ぶ動画 |", "|---|---|"]
        for when, sw, it, sid, k, t, tid, rel in sorted(b, key=lambda r: r[1]):
            s_name = it["title"]
            s_link = f"[{s_name}](https://studio.youtube.com/video/{sid}/edit)" if sid else f"{s_name}（自分で上げた分。設定ずみなら飛ばしてOK）"
            t_name = f"第{k[1]}{k[0]}" + ("（新人ずんだもん）" if k[0] == "話" else "")
            t_link = f"**{t_name}** {short(t['title'])}" + (f"<br>https://youtu.be/{tid}" if tid else "")
            L.append(f"| {label(sw)}<br>{s_link} | {t_link} |")
    if missing:
        L += ["", "## 誘導先がまだない（その回を作ってから設定）", ""]
        for it, rel in missing:
            L.append(f"- {it['title']} → {rel}")
    L += ["", f"（全{len(rows)}本。「なし」のショートは設定しなくてOK）", ""]
    text = "\n".join(L)
    if out:
        open(out, "w", encoding="utf-8").write(text)
        print("書きました:", out, f"{len(rows)}本")
    else:
        print(text)


if __name__ == "__main__":
    main()
