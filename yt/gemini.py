"""Gemini に動画を見せて、研究（人気動画の型）と見直し（うちの動画の直す点）をしてもらう。

  python3 gemini.py daily
      毎日の小さな研究（自動運転の 21:41 に1回）：公開ずみのうちの動画を2本見直し＋人気動画を2本研究して、
      ../channel/gemini/毎日のメモ.md に足す
  python3 gemini.py research "検索ワード" [--n 5] [--short|--long] [--days 365]
      YouTube の公式 API で再生の多い動画を探し、Gemini に見せて型を JSON で出してもらう
  python3 gemini.py review <mp4のパス または YouTubeの動画ID> [--kind short|long] [--start 秒] [--end 秒]
      上げる前の mp4（Files API に上げる）か公開ずみの動画を見せて、何分何秒をどう直すかを出してもらう
  python3 gemini.py usage
      これまでに使った回数とトークン、今日の残り（ミカタの取り分）

キーは作業環境の Network secrets（generativelanguage.googleapis.com に x-goog-api-key）から自動で付く。
結果は ../channel/gemini/ に JSON で残る。丸写しはせず、型だけを学ぶこと。

Gemini は「あると便利な道具」。上限・混雑・鍵がない・ネットのエラーのときは「GEMINI_SKIP: 理由」と出して
終了コード 0 で終わる（動画づくりとアップロードは止めない）。

同じキー（同じ Google のプロジェクト）を、もう1つのチャンネルも使っている。無料枠の上限はプロジェクトごと・
モデルごと・1日ごと（アメリカ西海岸の0時＝日本の17時（夏は16時）にリセット）なので、ミカタは各モデルの
1日の上限の SHARE（4割）までしか使わない。上限の数字は、一度でも上限に当たると gemini_limits.json に覚える。
"""
import csv
import datetime
import json
import os
import re
import sys
import time
import zoneinfo

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import yt  # noqa: E402  (YouTube の公式 API：検索と動画の情報)

GM = "https://generativelanguage.googleapis.com"
# 上げる前の動画の見直しはいちばん良いモデルから。研究・公開ずみの見直しは軽いモデルから（取り分を分ける）
MODELS = {"best": ["gemini-3.5-flash", "gemini-flash-latest", "gemini-3.5-flash-lite"],
          "light": ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-flash-latest"]}
SAME_QUOTA = {"gemini-flash-latest": "gemini-3.5-flash"}  # 別名は同じ上限として数える
SHARE = 0.4      # 1日の上限のうち、ミカタが使う割合（残りはもう1つのチャンネルの分）
GUESS_RPD = 20   # 上限がまだわからないモデルの、1日の回数の見積もり（無料枠の Flash の目安）
OUT = os.path.normpath(os.path.join(HERE, "..", "channel", "gemini"))
MEMO = os.path.join(OUT, "毎日のメモ.md")
USAGE = os.path.join(HERE, "gemini_usage.csv")
LIMITS = os.path.join(HERE, "gemini_limits.json")
JST = datetime.timezone(datetime.timedelta(hours=9))
PT = zoneinfo.ZoneInfo("America/Los_Angeles")

# 毎日の研究で順番に使う検索ワード（autopilot が伸びた型に合わせて足してよい）
QUERIES = ["証券会社 しくみ", "証券外務員 一問一答", "証券 就活", "証券マン あるある", "銀行 証券 違い",
           "金融 就活 面接", "証券外務員 勉強法", "投資信託 しくみ 解説", "株 初心者 ずんだもん", "社会人 1年目 あるある"]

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


class Skip(Exception):
    """Gemini が使えない（上限・混雑・鍵・ネット）。動画づくりは続ける"""


def gday(dt=None):
    """Gemini の「1日」（アメリカ西海岸の日付）"""
    return (dt or now()).astimezone(PT).date().isoformat()


def limits():
    return yt.jload(LIMITS, {"rpd": {}, "exhausted": {}})


def used_today(model):
    q = SAME_QUOTA.get(model, model)
    if not os.path.exists(USAGE):
        return 0
    n, today = 0, gday()
    for row in csv.DictReader(open(USAGE, encoding="utf-8")):
        if SAME_QUOTA.get(row["モデル"], row["モデル"]) != q:
            continue
        t = datetime.datetime.strptime(row["日時"], "%Y-%m-%d %H:%M").replace(tzinfo=JST)
        n += gday(t) == today
    return n


def cap(model):
    q = SAME_QUOTA.get(model, model)
    return max(1, int((limits()["rpd"].get(q) or GUESS_RPD) * SHARE))


def why_not(model):
    """このモデルを今使えない理由（使えるなら None）"""
    q = SAME_QUOTA.get(model, model)
    if limits()["exhausted"].get(q) == gday():
        return "今日の上限に達した"
    if used_today(model) >= cap(model):
        return f"ミカタの今日の取り分（{cap(model)}回）を使いきった"
    return None


def remember(model, rpd=None, exhausted=False):
    q = SAME_QUOTA.get(model, model)
    L = limits()
    if rpd:
        L["rpd"][q] = int(rpd)
    if exhausted:
        L["exhausted"][q] = gday()
    yt.jsave(LIMITS, L)


def quota_429(r):
    """429 の中身：(1日の上限か, 上限の数, 待つ秒数)"""
    try:
        err = r.json().get("error", {})
    except ValueError:
        return False, None, None
    per_day, value, wait = False, None, None
    for d in err.get("details", []):
        t = d.get("@type", "")
        if t.endswith("QuotaFailure"):
            for v in d.get("violations", []):
                if re.search(r"PerDay|per_day|requests_per_day", v.get("quotaId", "") + v.get("quotaMetric", ""), re.I):
                    per_day, value = True, v.get("quotaValue") or value
        elif t.endswith("RetryInfo"):
            m = re.match(r"([\d.]+)s", d.get("retryDelay", ""))
            wait = float(m.group(1)) if m else None
    return per_day, value, wait


def parse_json(text):
    try:
        return json.loads(text)
    except ValueError:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            return json.loads(m.group(0))
        raise


def generate(parts, mode, target, want_json=True, models="best"):
    body = {"contents": [{"parts": parts}],
            "generationConfig": {"mediaResolution": "MEDIA_RESOLUTION_LOW"}}
    if want_json:
        body["generationConfig"]["responseMimeType"] = "application/json"
    notes = []
    for model in MODELS[models]:
        reason = why_not(model)
        if reason:
            notes.append(f"{model}: {reason}")
            continue
        for attempt in range(3):
            try:
                r = requests.post(f"{GM}/v1beta/models/{model}:generateContent", json=body, timeout=600)
            except requests.RequestException as e:
                notes.append(f"{model}: つながらない（{type(e).__name__}）")
                time.sleep(10)
                continue
            if r.status_code == 200:
                j = r.json()
                um = j.get("usageMetadata", {})
                log_usage(mode, target, model, um)
                try:
                    text = "".join(p.get("text", "") for p in j["candidates"][0]["content"].get("parts", []))
                    return (parse_json(text) if want_json else text), model, um
                except (KeyError, IndexError, ValueError):
                    notes.append(f"{model}: 答えが読めなかった")
                    break
            if r.status_code in (401, 403):
                raise Skip(f"鍵が使えません（{r.status_code}）。Network secrets の Gemini の鍵を確認")
            if r.status_code == 429:
                per_day, value, wait = quota_429(r)
                if per_day:  # 1日の上限：このモデルは今日はもう使わない（何回待っても戻らない）
                    remember(model, rpd=value, exhausted=True)
                    notes.append(f"{model}: 1日の上限（{value or '?'}回）")
                    break
                notes.append(f"{model}: 1分あたりの上限")
                time.sleep(min(wait or 30, 60) + 2)  # 1分の上限：少しだけ待つ（もう1つのチャンネルの邪魔をしない）
                continue
            if r.status_code in (500, 503):
                notes.append(f"{model}: 混雑（{r.status_code}）")
                time.sleep(15 * (attempt + 1))
                continue
            notes.append(f"{model}: {r.status_code} {r.text[:160]}")
            break  # 404・400 などは次のモデルへ
    raise Skip("使えるモデルがありません：" + "／".join(notes[-4:]))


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


def research(q, n=5, dur="any", days=365, models="light"):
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
        return [], None
    v = yt.ok(yt.api("GET", f"{yt.API}/videos", params={"part": "snippet,statistics,contentDetails",
                                                          "id": ",".join(ids[:50])}), "動画の情報")
    done = studied()
    vids = sorted(v.get("items", []), key=lambda x: -int(x["statistics"].get("viewCount", 0)))
    vids = [it for it in vids if it["id"] not in done][:n]  # 前に研究した動画は飛ばす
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
                                      "research", vid, models=models)
        except Skip as e:
            print("  GEMINI_SKIP:", e)
            break
        results.append({"video_id": vid, "title": title, "channel": it["snippet"]["channelTitle"],
                        "views": views, "seconds": secs, "model": model,
                        "tokens": um.get("totalTokenCount"), "analysis": res})
        time.sleep(4)
    path = save(f"research_{now():%Y%m%d_%H%M%S}.json", {"query": q, "duration": dur, "results": results}) if results else None
    if path:
        print("保存しました:", path)
    return results, path


def studied():
    """これまでに研究・見直しした動画ID"""
    out = set()
    if os.path.isdir(OUT):
        for f in os.listdir(OUT):
            if not f.endswith(".json"):
                continue
            try:
                j = json.load(open(os.path.join(OUT, f), encoding="utf-8"))
            except ValueError:
                continue
            out |= {r.get("video_id") for r in j.get("results", [])}
            out.add(j.get("target"))
    return out


def cmd_research(args):
    n = int(args[args.index("--n") + 1]) if "--n" in args else 5
    days = int(args[args.index("--days") + 1]) if "--days" in args else 365
    dur = "short" if "--short" in args else ("long" if "--long" in args else "any")
    research(args[0], n, dur, days)


# ---------- 見直し ----------
REVIEW_PROMPT = """これは YouTube チャンネル「証券マンのミカタ」の、{status}{kind}です。プロの編集者として見て、伸ばすために直すところを出してください。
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


def review(target, kind=None, start=None, end=None, models="best", status="これから公開する", extra=""):
    uploaded = None
    if os.path.exists(target):
        print("Gemini に動画を上げています…", flush=True)
        try:
            uploaded = upload_file(target)
        except requests.RequestException as e:
            raise Skip(f"Files API につながらない（{type(e).__name__}）")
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
    if start is not None:
        extra = f"（{start}秒〜{end}秒の部分だけを見せています）" + extra
    prompt = REVIEW_PROMPT.format(status=status, kind="ショート" if kind == "short" else "長い動画",
                                  rules=RULES, extra=extra)
    try:
        res, model, um = generate([part, {"text": prompt}], "review", label, models=models)
    finally:
        if uploaded:
            delete_file(uploaded["name"])
    path = save(f"review_{now():%Y%m%d_%H%M%S}_{re.sub(r'[^0-9A-Za-z_-]', '', label)[:30] or 'video'}.json",
                {"target": label, "kind": kind, "range": [start, end], "model": model, "status": status,
                 "tokens": um.get("totalTokenCount"), "review": res})
    return res, path, um.get("totalTokenCount")


def cmd_review(args):
    target = args[0]
    kind = args[args.index("--kind") + 1] if "--kind" in args else None
    start = args[args.index("--start") + 1] if "--start" in args else None
    end = args[args.index("--end") + 1] if "--end" in args else None
    published = not os.path.exists(target)
    res, path, tok = review(target, kind, start, end, models="light" if published else "best",
                            status="公開ずみの" if published else "これから公開する")
    print(json.dumps(res, ensure_ascii=False, indent=1)[:4000])
    print("保存しました:", path, f"（{tok}トークン）")


# ---------- 毎日の小さな研究 ----------
def cut(t, n=70):
    t = re.sub(r"\s+", " ", str(t or "")).strip()
    return t if len(t) <= n else t[:n] + "…"


def cmd_daily(args):
    """公開ずみのうちの動画（伸びた1本・伸びなかった1本）の見直しと、人気動画2本の研究。メモに足す"""
    t0 = now()
    lines = [f"\n### {t0:%m/%d} {'月火水木金土日'[t0.weekday()]} {t0:%H:%M}"]
    calls = 0
    # 1) うちの動画：公開から20時間〜7日、まだ見直していないもの
    rows = yt.public_videos()
    done = studied()
    cand = []
    for when, kind, v, l, c, title, vid in rows:
        age = (t0 - when).total_seconds() / 86400
        if 20 / 24 <= age <= 7 and vid not in done:
            cand.append((v / max(age, 0.5), when, kind, v, title, vid))
    cand.sort(key=lambda x: -x[0])
    picks = cand[:1] + (cand[-1:] if len(cand) > 1 else [])
    if picks:
        lines.append("- うちの動画の見直し（公開ずみ）")
    for i, (vpd, when, kind, v, title, vid) in enumerate(picks):
        rank = "最近の中でいちばん伸びた" if i == 0 else "最近の中でいちばん伸びなかった"
        extra = (f"\n公開ずみ（{when:%m/%d}公開、再生{v}回、1日あたり約{vpd:,.0f}回で、{rank}動画）。"
                 "これから作る動画のために、overall に伸びた（伸びなかった）理由も書いてください。")
        try:
            res, path, tok = review(vid, "short" if kind == "ショート" else "long", models="light",
                                    status="公開ずみの", extra=extra)
        except Skip as e:
            lines.append(f"  - 「{cut(title, 40)}」：見直しできず（{e}）")
            print("GEMINI_SKIP:", e)
            break
        calls += 1
        fx = "；".join(f"{f.get('t', '')} {cut(f.get('problem'), 40)}→{cut(f.get('fix'), 50)}"
                      for f in res.get("fixes", [])[:2])
        lines.append(f"  - 「{cut(title, 40)}」（1日あたり約{vpd:,.0f}回・{'上位' if i == 0 else '下位'}）："
                     f"{cut(res.get('overall'), 110)}")
        if fx:
            lines.append(f"    - 直すなら：{fx}")
        if res.get("rule_violations"):
            lines.append(f"    - ルール：{cut('／'.join(map(str, res['rule_violations'])), 90)}")
        time.sleep(4)
    # 2) 人気動画の研究：検索ワードを日ごとに順番に（3日に1回は長尺）
    k = t0.date().toordinal()
    q = args[0] if args else QUERIES[k % len(QUERIES)]
    dur = "long" if k % 3 == 0 else "short"
    try:
        results, path = research(q, n=2, dur=dur, days=180)
    except SystemExit as e:  # YouTube の検索のエラー
        results, path = [], None
        print("検索できませんでした:", e)
    calls += len(results)
    if results:
        lines.append(f"- 人気動画の研究「{q}」（{'長尺' if dur == 'long' else 'ショート'}）")
        for r in results:
            a = r["analysis"]
            lines.append(f"  - 「{cut(r['title'], 40)}」{r['views']:,}回：型＝{cut(a.get('title_pattern'), 50)}"
                         f"／最初の3秒＝{cut(a.get('hook_first_3s'), 60)}")
            if a.get("why_it_works"):
                lines.append(f"    - 伸びた理由：{cut(a['why_it_works'][0], 80)}")
            if a.get("ideas_for_us"):
                lines.append(f"    - うちで使うなら：{cut(a['ideas_for_us'][0], 90)}（丸写しせず型だけ）")
    if calls == 0:
        lines.append("- 今日は Gemini を使えませんでした（上限・混雑など）。動画づくりには影響なし")
    new = not os.path.exists(MEMO)
    os.makedirs(OUT, exist_ok=True)
    with open(MEMO, "a", encoding="utf-8") as f:
        if new:
            f.write("# Gemini 毎日のメモ\n\n自動運転が毎日 21:41 に `python3 yt/gemini.py daily` で足していく。"
                    "動画を作るときは、最後の7日分を読んで、伸びた型・直すところを生かす（丸写しはしない）。\n")
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"GEMINI_DAILY_DONE {calls}回　メモ: {MEMO}")


def cmd_usage():
    if not os.path.exists(USAGE):
        print("まだ使っていません")
    else:
        days = {}
        for row in csv.DictReader(open(USAGE, encoding="utf-8")):
            d = row["日時"][:10]
            a = days.setdefault(d, [0, 0])
            a[0] += 1
            a[1] += int(row["合計"] or 0)
        for d, (n, t) in sorted(days.items()):
            print(f"{d}  {n}回  {t:,}トークン")
    print(f"\n今日（Gemini の1日＝{gday()}、日本の17時から）のミカタの取り分：")
    for m in dict.fromkeys(SAME_QUOTA.get(x, x) for x in MODELS["best"]):
        L = limits()["rpd"].get(m)
        print(f"  {m}: {used_today(m)}/{cap(m)}回（1日の上限 {L or f'不明・{GUESS_RPD}回と見積もり'} の{int(SHARE * 100)}%）"
              + ("　※今日は上限に達した" if limits()["exhausted"].get(m) == gday() else ""))


def main(a):
    if a and a[0] == "daily":
        cmd_daily(a[1:])
    elif a and a[0] == "research" and len(a) > 1:
        cmd_research(a[1:])
    elif a and a[0] == "review" and len(a) > 1:
        cmd_review(a[1:])
    elif a and a[0] == "usage":
        cmd_usage()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Skip as e:  # Gemini が使えなくても、動画づくりは止めない
        print("GEMINI_SKIP:", e)
    except (requests.RequestException, OSError, ValueError, KeyError) as e:
        import traceback
        traceback.print_exc()
        print(f"GEMINI_SKIP: 予想外のエラー（{type(e).__name__}）。動画づくりは続けてよい")
