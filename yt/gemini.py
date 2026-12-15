"""Gemini に動画を見せて、研究（人気動画の型）と見直し（うちの動画の直す点）をしてもらう。

  python3 gemini.py research "検索ワード" [--n 5] [--short|--long] [--days 365]
      YouTube の公式 API で再生の多い動画を探し、Gemini に見せて型を JSON で出してもらう
  python3 gemini.py review <mp4のパス または YouTubeの動画ID> [--kind short|long] [--start 秒] [--end 秒]
      上げる前の mp4（Files API に上げる）か公開ずみの動画を見せて、何分何秒をどう直すかを出してもらう
  python3 gemini.py usage
      これまでに使ったトークンの合計（日ごと）

キーは作業環境の Network secrets（generativelanguage.googleapis.com に x-goog-api-key）から自動で付く。
結果は ../channel/gemini/ に JSON で残る。丸写しはせず、型だけを学ぶこと。
"""
import csv
import datetime
import json
import os
import re
import sys
import time

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import yt  # noqa: E402  (YouTube の公式 API：検索と動画の情報)

GM = "https://generativelanguage.googleapis.com"
MODELS = ["gemini-3.5-flash", "gemini-flash-latest", "gemini-3.5-flash-lite"]
OUT = os.path.join(HERE, "..", "channel", "gemini")
USAGE = os.path.join(HERE, "gemini_usage.csv")
JST = datetime.timezone(datetime.timedelta(hours=9))

RULES = """このチャンネル（証券マンのミカタ）の決まり：
- キャラは VOICEVOX の公式の立ち絵だけ（ミカタ＝証券マン、ずんだもん＝就活生）。AIっぽい絵・AIっぽいフォントは使わない
- 編集はシンプルに。掛け合いの回は笑いを入れるが、やりすぎない。一問一答・単語帳は掛け合いなし
- チャンネル登録・高評価のお願いを数か所に入れる。ショートはテンポを速く
- 外務員の問題は「想定問題」（過去問とは言わない）。投資の助言はしない"""


def now():
    return datetime.datetime.now(JST)


def log_usage(mode, target, model, um):
    new = not os.path.exists(USAGE)
    with open(USAGE, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["日時", "種類", "対象", "モデル", "入力", "うち動画", "出力", "考えた分", "合計"])
        vid = sum(d.get("tokenCount", 0) for d in um.get("promptTokensDetails", []) if d.get("modality") == "VIDEO")
        w.writerow([f"{now():%Y-%m-%d %H:%M}", mode, target, model, um.get("promptTokenCount", 0), vid,
                    um.get("candidatesTokenCount", 0), um.get("thoughtsTokenCount", 0), um.get("totalTokenCount", 0)])


def generate(parts, mode, target, want_json=True):
    body = {"contents": [{"parts": parts}],
            "generationConfig": {"mediaResolution": "MEDIA_RESOLUTION_LOW"}}
    if want_json:
        body["generationConfig"]["responseMimeType"] = "application/json"
    last = None
    for model in MODELS:
        for attempt in range(3):
            r = requests.post(f"{GM}/v1beta/models/{model}:generateContent", json=body, timeout=600)
            if r.status_code == 200:
                j = r.json()
                log_usage(mode, target, model, j.get("usageMetadata", {}))
                text = "".join(p.get("text", "") for p in j["candidates"][0]["content"].get("parts", []))
                return (json.loads(text) if want_json else text), model, j.get("usageMetadata", {})
            last = f"{r.status_code} {r.text[:300]}"
            if r.status_code in (429, 500, 503):
                time.sleep(20 * (attempt + 1))  # 混雑・1分あたりの上限：少し待ってやり直す
                continue
            break  # 404 などは次のモデルへ
    raise SystemExit(f"Gemini に失敗: {last}")


def save(name, obj):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name)
    json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return p


def iso_dur(s):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    if not m:
        return 0
    d, h, mi, se = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se


# ---------- 研究 ----------
RESEARCH_PROMPT = """この YouTube 動画を見て、伸びている理由を「型」として分析してください。台詞や絵をそのまま写すのではなく、まねできる構造だけを取り出します。
タイトル：{title}
再生数：{views}

次の JSON だけを返してください：
{{"hook_first_3s": "最初の3秒の画面と声（何で引きつけているか）",
 "structure": [{{"t": "0:00-0:05", "part": "何をしているか"}}],
 "pace": "場面やテロップが変わる間隔（だいたい何秒ごとか）とテンポの印象",
 "on_screen_text": "画面の文字の出し方（大きさ・位置・出るタイミング）",
 "voice_and_characters": "声・キャラ・話し方",
 "cta": "登録・高評価・ほかの動画への誘導の位置と言い方",
 "title_pattern": "タイトルの型（例：〜したらどうなる？）",
 "why_it_works": ["伸びている理由を3つ"],
 "ideas_for_us": ["証券就活・証券外務員のチャンネルで使える形にした応用案を3つ（丸写しにならないもの）"]}}"""


def cmd_research(args):
    q = args[0]
    n = int(args[args.index("--n") + 1]) if "--n" in args else 5
    days = int(args[args.index("--days") + 1]) if "--days" in args else 365
    dur = "short" if "--short" in args else ("long" if "--long" in args else "any")
    after = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    p = {"part": "snippet", "q": q, "type": "video", "order": "viewCount", "maxResults": 25,
         "regionCode": "JP", "relevanceLanguage": "ja", "publishedAfter": after}
    if dur != "any":
        p["videoDuration"] = "short" if dur == "short" else "medium"
    j = yt.ok(yt.api("GET", f"{yt.API}/search", params=p), "検索")
    mine = yt.channel()["id"]
    ad = re.compile(r"篇|ＣＭ|\bCM\b|TVCM|公式|広告|キャンペーン")  # 企業の広告は再生が多くても参考にならない
    ids = [it["id"]["videoId"] for it in j.get("items", []) if it["snippet"]["channelId"] != mine
           and not ad.search(it["snippet"]["title"] + " " + it["snippet"]["channelTitle"])]
    if not ids:
        print("見つかりませんでした")
        return
    v = yt.ok(yt.api("GET", f"{yt.API}/videos", params={"part": "snippet,statistics,contentDetails",
                                                          "id": ",".join(ids[:50])}), "動画の情報")
    vids = sorted(v.get("items", []), key=lambda x: -int(x["statistics"].get("viewCount", 0)))[:n]
    results = []
    for it in vids:
        vid, title = it["id"], it["snippet"]["title"]
        views = int(it["statistics"].get("viewCount", 0))
        secs = iso_dur(it["contentDetails"].get("duration"))
        part = {"file_data": {"file_uri": f"https://www.youtube.com/watch?v={vid}"}}
        if secs > 240:  # 長い動画は冒頭3分だけ（いちばん離れやすいところ）
            part["video_metadata"] = {"start_offset": "0s", "end_offset": "180s"}
        print(f"▶ {views:>9,}回 {secs // 60}:{secs % 60:02d} {title[:50]}", flush=True)
        try:
            res, model, um = generate([part, {"text": RESEARCH_PROMPT.format(title=title, views=views)}],
                                      "research", vid)
        except SystemExit as e:
            print("  !!", e)
            continue
        results.append({"video_id": vid, "title": title, "channel": it["snippet"]["channelTitle"],
                        "views": views, "seconds": secs, "model": model,
                        "tokens": um.get("totalTokenCount"), "analysis": res})
        time.sleep(4)
    path = save(f"research_{now():%Y%m%d_%H%M%S}.json", {"query": q, "duration": dur, "results": results})
    print("保存しました:", path)


# ---------- 見直し ----------
REVIEW_PROMPT = """これは YouTube チャンネル「証券マンのミカタ」の、これから公開する{kind}です。プロの編集者として見て、伸ばすために直すところを出してください。
{rules}
{extra}
次の JSON だけを返してください：
{{"overall": "全体の印象を2文で",
 "hook_first_3s": "最初の3秒は引きつけられているか（理由）",
 "fixes": [{{"t": "0:12", "problem": "何が問題か", "fix": "どう直すか（具体的に）", "priority": "高/中/低"}}],
 "drop_off_risk": [{{"t": "0:20-0:30", "why": "離れそうな理由"}}],
 "good_points": ["よいところを2つ"],
 "rule_violations": ["上の決まりに合わないところ（なければ空）"]}}
fixes は大事な順に最大8個。決まりに反する提案（AIっぽい絵を足す、など）はしないこと。"""


def upload_file(path):
    size = os.path.getsize(path)
    mime = "video/mp4"
    r = requests.post(f"{GM}/upload/v1beta/files", timeout=60, headers={
        "X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start",
        "X-Goog-Upload-Header-Content-Length": str(size), "X-Goog-Upload-Header-Content-Type": mime,
        "Content-Type": "application/json"}, json={"file": {"display_name": os.path.basename(path)[:100]}})
    if r.status_code != 200 or "x-goog-upload-url" not in r.headers:
        raise SystemExit(f"Files API の開始に失敗: {r.status_code} {r.text[:300]}")
    url = r.headers["x-goog-upload-url"]
    with open(path, "rb") as f:
        r = requests.post(url, data=f, timeout=1800, headers={
            "Content-Length": str(size), "X-Goog-Upload-Offset": "0", "X-Goog-Upload-Command": "upload, finalize"})
    if r.status_code != 200:
        raise SystemExit(f"Files API のアップロードに失敗: {r.status_code} {r.text[:300]}")
    f_ = r.json()["file"]
    for _ in range(120):  # 動画の下ごしらえが終わるまで待つ
        if f_.get("state") == "ACTIVE":
            return f_
        if f_.get("state") == "FAILED":
            raise SystemExit("Gemini 側で動画の読み込みに失敗しました")
        time.sleep(5)
        f_ = requests.get(f"{GM}/v1beta/{f_['name']}", timeout=60).json()
    raise SystemExit("動画の読み込みが終わりませんでした")


def delete_file(name):
    try:
        requests.delete(f"{GM}/v1beta/{name}", timeout=60)
    except requests.RequestException:
        pass


def cmd_review(args):
    target = args[0]
    kind = args[args.index("--kind") + 1] if "--kind" in args else None
    start = args[args.index("--start") + 1] if "--start" in args else None
    end = args[args.index("--end") + 1] if "--end" in args else None
    uploaded = None
    if os.path.exists(target):
        print("Gemini に動画を上げています…", flush=True)
        uploaded = upload_file(target)
        part = {"file_data": {"file_uri": uploaded["uri"], "mime_type": "video/mp4"}}
        label = os.path.basename(target)
    else:
        part = {"file_data": {"file_uri": f"https://www.youtube.com/watch?v={target}"}}
        label = target
    if kind is None:
        kind = "short" if re.search(r"ショート|short", label, re.I) else "long"
    if kind == "long" and start is None:
        start, end = "0", "180"  # 長編は冒頭3分（指定がなければ）
    if start is not None:
        part["video_metadata"] = {"start_offset": f"{start}s", "end_offset": f"{end}s"}
    extra = f"（{start}秒〜{end}秒の部分だけを見せています）" if start is not None else ""
    prompt = REVIEW_PROMPT.format(kind="ショート" if kind == "short" else "長い動画", rules=RULES, extra=extra)
    try:
        res, model, um = generate([part, {"text": prompt}], "review", label)
    finally:
        if uploaded:
            delete_file(uploaded["name"])
    path = save(f"review_{now():%Y%m%d_%H%M%S}_{re.sub(r'[^0-9A-Za-z_-]', '', label)[:30] or 'video'}.json",
                {"target": label, "kind": kind, "range": [start, end], "model": model,
                 "tokens": um.get("totalTokenCount"), "review": res})
    print(json.dumps(res, ensure_ascii=False, indent=1)[:4000])
    print("保存しました:", path, f"（{um.get('totalTokenCount')}トークン）")


def cmd_usage():
    if not os.path.exists(USAGE):
        print("まだ使っていません")
        return
    days = {}
    for row in csv.DictReader(open(USAGE, encoding="utf-8")):
        d = row["日時"][:10]
        a = days.setdefault(d, [0, 0])
        a[0] += 1
        a[1] += int(row["合計"] or 0)
    for d, (n, t) in sorted(days.items()):
        print(f"{d}  {n}回  {t:,}トークン")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "research" and len(a) > 1:
        cmd_research(a[1:])
    elif a[0] == "review" and len(a) > 1:
        cmd_review(a[1:])
    elif a[0] == "usage":
        cmd_usage()
    else:
        sys.exit(__doc__)
