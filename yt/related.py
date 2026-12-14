"""ショートの「関連動画」をいつ・どれに設定するかの一覧を作る。

使い方: python3 related.py [出力先.md] [--from 2026-12-18]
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

    rows.sort(key=lambda r: (r[0], r[1]))
    L = ["# ショートの関連動画の設定リスト", "",
         "YouTube Studio で、ショートを開いて「関連動画」に右の動画を選び、保存します。",
         "関連動画に選べるのは**公開ずみの動画だけ**なので、左の日時になったら設定してください（ショート自体は予約中でも設定できます）。",
         "", "スマホなら YouTube Studio アプリ → コンテンツ → ショート → 鉛筆マーク → 関連動画、でも設定できます。",
         "時刻がもう過ぎている行は、今すぐ設定できます（設定ずみなら飛ばしてOK）。", ""]
    day = None
    for when, sw, it, sid, k, t, tid, rel in rows:
        d = when.date()
        if d != day:
            day = d
            L += ["", f"## {d.month}/{d.day}({WD[d.weekday()]})", "",
                  "| 設定できる時刻 | ショート | 関連動画に選ぶ動画 |", "|---|---|---|"]
        s_name = it["title"]
        s_link = f"[{s_name}](https://studio.youtube.com/video/{sid}/edit)" if sid else s_name
        t_name = f"第{k[1]}{k[0]}" + ("（新人ずんだもん）" if k[0] == "話" else "")
        t_link = f"**{t_name}** {short(t['title'])}" + (f"<br>https://youtu.be/{tid}" if tid else "")
        L.append(f"| {when:%H:%M} 以降 | {label(sw)} 公開<br>{s_link} | {t_link} |")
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
