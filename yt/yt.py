#!/usr/bin/env python3
"""YouTube への非公開アップロード（このチャンネル専用）

  python3 yt.py setid <クライアントID>   クライアントIDを保存（シークレットは環境の Network secrets にある前提）
  python3 yt.py auth                     スマホでコードを入れてログイン（Googleのデバイス認証）
  python3 yt.py me                       チャンネル名・再生リスト・アップロード済みの本数を表示
  python3 yt.py plan                     これからアップする分を表示（チャンネルにあるものは除く）
  python3 yt.py upload [--only 名前の一部] [--limit N] [--schedule]
                                          非公開でアップ → サムネ・字幕・再生リスト。--schedule なら予約公開も設定
  python3 yt.py last                     予約・公開ずみの最後の日（本編・ドラマ・ショート）を YouTube に聞いて表示
  python3 yt.py stats [--top]            公開ずみの動画の再生数・高評価・コメント数
  python3 yt.py links [--apply] [--all]  説明文の「URLを貼ってください」を埋める（--apply で実行。--all は手動アップ分も対象）

クライアントシークレットはこのプログラムでは扱わない（プロキシが oauth2.googleapis.com への通信に付ける）。
ログインのトークンは token.json（このフォルダ、本人だけ読める権限）に置く。
"""
import json, os, re, sys, time
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, "config.json")
TOKEN = os.path.join(HERE, "token.json")          # ログインの合鍵（ログインし直したときだけ変わる）
ACCESS = os.path.join(HERE, ".access.json")       # 1時間だけ使える通行証（git には入れない）
STATE = os.path.join(HERE, "state.json")
MANIFEST = os.path.join(HERE, "manifest.json")
LOG = os.path.join(HERE, "upload_log.txt")

SCOPES = "https://www.googleapis.com/auth/youtube"  # デバイス認証で使えるのはこれだけ（force-ssl は不可）
API = "https://www.googleapis.com/youtube/v3"
UPLOAD = "https://www.googleapis.com/upload/youtube/v3"
CHUNK = 32 * 1024 * 1024


def log(*a):
    s = time.strftime("%m/%d %H:%M:%S ") + " ".join(str(x) for x in a)
    print(s, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(s + "\n")


def jload(p, default):
    try:
        return json.load(open(p, encoding="utf-8"))
    except FileNotFoundError:
        return default


def jsave(p, obj, private=False):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    if private:
        os.chmod(tmp, 0o600)
    os.replace(tmp, p)


def client_id():
    c = jload(CFG, {}).get("client_id")
    if not c:
        sys.exit("先に python3 yt.py setid <クライアントID> を実行してください")
    return c


# ---------- ログイン ----------
def cmd_auth(scopes=SCOPES):
    cid = client_id()
    r = requests.post("https://oauth2.googleapis.com/device/code", data={"client_id": cid, "scope": scopes}, timeout=30)
    if r.status_code != 200:
        err = r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text
        if scopes != "https://www.googleapis.com/auth/youtube" and "invalid_scope" in str(err):
            log("字幕用の権限が使えないので、YouTubeの権限だけでやり直します")
            return cmd_auth("https://www.googleapis.com/auth/youtube")
        sys.exit(f"コードの発行に失敗: {r.status_code} {err}")
    d = r.json()
    print("\n=== スマホかパソコンで、次のページを開いてコードを入れてください ===")
    print("ページ:", d.get("verification_url") or d.get("verification_uri"))
    print("コード:", d["user_code"])
    print(f"（{d['expires_in'] // 60}分以内）\n", flush=True)
    jsave(os.path.join(HERE, "pending_code.json"), {"url": d.get("verification_url"), "code": d["user_code"],
                                                    "expires": time.time() + d["expires_in"]})
    interval = d.get("interval", 5)
    deadline = time.time() + d["expires_in"]
    while time.time() < deadline:
        time.sleep(interval)
        t = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
            "client_id": cid, "device_code": d["device_code"],
            "grant_type": "urn:ietf:params:oauth:grant-type:device_code"})
        j = t.json()
        if t.status_code == 200:
            j["obtained"] = time.time()
            jsave(ACCESS, {"access_token": j["access_token"], "expires_in": j.get("expires_in", 3600),
                           "obtained": j["obtained"]}, private=True)
            jsave(TOKEN, {k: j[k] for k in ("refresh_token", "scope", "token_type", "obtained") if k in j}, private=True)
            log("ログインできました。権限:", j.get("scope"))
            return
        e = j.get("error")
        if e == "authorization_pending":
            continue
        if e == "slow_down":
            interval += 5
            continue
        sys.exit(f"ログインに失敗: {t.status_code} {j}")
    sys.exit("時間切れです。もう一度 auth を実行してください")


def access_token():
    tok = jload(TOKEN, None)
    if not tok:
        sys.exit("ログインしていません。python3 yt.py auth を実行してください")
    acc = jload(ACCESS, None) or {}
    if acc.get("access_token") and time.time() < acc["obtained"] + acc.get("expires_in", 3600) - 120:
        return acc["access_token"]
    if not tok.get("refresh_token"):
        sys.exit("ログインの期限が切れました。python3 yt.py auth をやり直してください")
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "client_id": client_id(), "grant_type": "refresh_token", "refresh_token": tok["refresh_token"]})
    if r.status_code != 200:
        sys.exit(f"ログインの更新に失敗（{r.status_code} {r.text[:200]}）。python3 yt.py auth をやり直してください")
    j = r.json()
    jsave(ACCESS, {"access_token": j["access_token"], "expires_in": j.get("expires_in", 3600),
                   "obtained": time.time()}, private=True)
    if j.get("refresh_token") and j["refresh_token"] != tok["refresh_token"]:
        tok["refresh_token"] = j["refresh_token"]
        jsave(TOKEN, tok, private=True)
    return j["access_token"]


def H(extra=None):
    h = {"Authorization": "Bearer " + access_token()}
    if extra:
        h.update(extra)
    return h


def api(method, url, retry=5, **kw):
    for k in range(retry):
        try:
            r = requests.request(method, url, headers=H(kw.pop("headers", None)), timeout=kw.pop("timeout", 60), **kw)
        except requests.RequestException as e:
            log("通信エラー、やり直し:", e)
            time.sleep(2 ** k)
            continue
        if r.status_code in (500, 502, 503, 504):
            log("サーバーエラー、やり直し:", r.status_code)
            time.sleep(2 ** k)
            continue
        return r
    raise RuntimeError(f"{method} {url} が失敗しつづけました")


def ok(r, what):
    if r.status_code >= 300:
        try:
            j = r.json()
            reason = j["error"].get("errors", [{}])[0].get("reason", "") + " " + j["error"].get("message", "")
        except Exception:
            reason = r.text[:300]
        raise RuntimeError(f"{what} に失敗: {r.status_code} {reason}")
    return r.json() if r.text else {}


# ---------- チャンネルの情報 ----------
def channel():
    j = ok(api("GET", f"{API}/channels", params={"part": "snippet,contentDetails,status,statistics", "mine": "true"}), "チャンネル取得")
    if not j.get("items"):
        sys.exit("このアカウントにはチャンネルがありません（ブランドアカウントの場合は、ログインのときにチャンネルを選んでください）")
    return j["items"][0]


def uploads(ch=None):
    ch = ch or channel()
    pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    vids, tok = [], None
    while True:
        p = {"part": "snippet,status", "playlistId": pl, "maxResults": 50}
        if tok:
            p["pageToken"] = tok
        j = ok(api("GET", f"{API}/playlistItems", params=p), "アップロード一覧")
        for it in j.get("items", []):
            vids.append({"id": it["snippet"]["resourceId"]["videoId"], "title": it["snippet"]["title"],
                         "privacy": it.get("status", {}).get("privacyStatus")})
        tok = j.get("nextPageToken")
        if not tok:
            return vids


def playlists():
    out, tok = {}, None
    while True:
        p = {"part": "snippet", "mine": "true", "maxResults": 50}
        if tok:
            p["pageToken"] = tok
        j = ok(api("GET", f"{API}/playlists", params=p), "再生リスト一覧")
        for it in j.get("items", []):
            out[it["snippet"]["title"]] = it["id"]
        tok = j.get("nextPageToken")
        if not tok:
            return out


def cmd_me():
    ch = channel()
    print("チャンネル:", ch["snippet"]["title"], "/", ch["snippet"].get("customUrl", ""))
    print("長い動画（15分超）のアップロード:", ch.get("status", {}).get("longUploadsStatus"))
    v = uploads(ch)
    print(f"アップロード済み: {len(v)}本")
    for x in v[:80]:
        print(f"  [{x['privacy']}] {x['title']}")
    print("再生リスト:")
    for k, i in playlists().items():
        print("  ", k)


# ---------- アップロード ----------
def load_manifest():
    return json.load(open(MANIFEST, encoding="utf-8"))


def norm(s):
    return re.sub(r"\s+", "", s)


def todo_items(args, existing_titles):
    st = jload(STATE, {})
    items = [i for i in load_manifest() if not i["done"]]
    if "--only" in args:
        key = args[args.index("--only") + 1]
        items = [i for i in items if key in i["name"]]
    out = []
    for i in items:
        s = st.get(i["name"], {})
        if s.get("video_id") and s.get("finished"):
            continue
        if not s.get("video_id") and norm(i["title"]) in existing_titles:
            log("チャンネルに同じタイトルがあるので飛ばします:", i["name"])
            continue
        out.append(i)
    if "--limit" in args:
        out = out[:int(args[args.index("--limit") + 1])]
    return out


def cmd_plan(args):
    titles = {norm(v["title"]) for v in uploads()}
    for i in todo_items(args, titles):
        print(f"{i['when_label']:<16} {i['name']}  → 再生リスト: {', '.join(i['playlists'])}")


def resumable_upload(path, meta):
    size = os.path.getsize(path)
    r = api("POST", f"{UPLOAD}/videos", params={"uploadType": "resumable", "part": "snippet,status"},
            headers={"Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Length": str(size),
                     "X-Upload-Content-Type": "video/mp4"}, data=json.dumps(meta).encode("utf-8"))
    if r.status_code != 200:
        ok(r, "アップロードの開始")
    url = r.headers["Location"]
    pos, fails = 0, 0
    with open(path, "rb") as f:
        while pos < size:
            f.seek(pos)
            chunk = f.read(CHUNK)
            end = pos + len(chunk) - 1
            try:
                r = requests.put(url, data=chunk, timeout=600, headers=H({
                    "Content-Length": str(len(chunk)), "Content-Range": f"bytes {pos}-{end}/{size}"}))
            except requests.RequestException as e:
                fails += 1
                if fails > 8:
                    raise
                log("  通信エラー、続きから再開:", e)
                time.sleep(min(60, 2 ** fails))
                r = requests.put(url, timeout=60, headers=H({"Content-Length": "0", "Content-Range": f"bytes */{size}"}))
            if r.status_code in (200, 201):
                return r.json()
            if r.status_code == 308:
                rg = r.headers.get("Range")
                pos = int(rg.split("-")[1]) + 1 if rg else 0
                print(f"  {pos * 100 // size}%", end="\r", flush=True)
                continue
            if r.status_code in (500, 502, 503, 504):
                fails += 1
                time.sleep(min(60, 2 ** fails))
                r = requests.put(url, timeout=60, headers=H({"Content-Length": "0", "Content-Range": f"bytes */{size}"}))
                if r.status_code == 308:
                    rg = r.headers.get("Range")
                    pos = int(rg.split("-")[1]) + 1 if rg else 0
                    continue
            ok(r, "アップロード")
    raise RuntimeError("アップロードが最後まで終わりませんでした")


def set_thumbnail(vid, png):
    data = open(png, "rb").read()
    ok(api("POST", f"{UPLOAD}/thumbnails/set", params={"videoId": vid, "uploadType": "media"},
           headers={"Content-Type": "image/png"}, data=data), "サムネイル")


def set_captions(vid, srt):
    boundary = "yt_caption_boundary_7c1f"
    meta = json.dumps({"snippet": {"videoId": vid, "language": "ja", "name": "日本語", "isDraft": False}})
    body = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{meta}\r\n"
            f"--{boundary}\r\nContent-Type: application/octet-stream\r\n\r\n").encode("utf-8") + \
        open(srt, "rb").read() + f"\r\n--{boundary}--\r\n".encode("utf-8")
    ok(api("POST", f"{UPLOAD}/captions", params={"part": "snippet", "uploadType": "multipart"},
           headers={"Content-Type": f"multipart/related; boundary={boundary}"}, data=body), "字幕")


def add_to_playlist(vid, plid):
    ok(api("POST", f"{API}/playlistItems", params={"part": "snippet"},
           headers={"Content-Type": "application/json"},
           data=json.dumps({"snippet": {"playlistId": plid, "resourceId": {"kind": "youtube#video", "videoId": vid}}})),
       "再生リスト")


def cmd_upload(args):
    schedule = "--schedule" in args
    vids = uploads()
    titles = {norm(v["title"]) for v in vids}
    pls = playlists()
    keys = all_keys(vids)
    items = todo_items(args, titles)
    if not items:
        log("アップロードするものはありません")
        return
    st = jload(STATE, {})
    if schedule:
        import datetime
        soon = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=24)
        late = [i for i in items if datetime.datetime.fromisoformat(i["when"]) < soon]
        for i in late:
            log(f"!! 予約が24時間以内なので上げません: {i['when_label']} {i['name']}")
        items = [i for i in items if i not in late]
    for i in items:
        s = st.setdefault(i["name"], {})
        log(f"▶ {i['when_label']} {i['name']}")
        if not s.get("video_id"):
            status = {"privacyStatus": "private", "selfDeclaredMadeForKids": False, "embeddable": True,
                      "license": "youtube", "containsSyntheticMedia": False}
            if schedule:
                status["publishAt"] = i["when"]
            desc = fill(src_desc(i), keys, pls, i.get("home_playlist"))
            meta = {"snippet": {"title": i["title"], "description": desc, "tags": i["tags"],
                                "categoryId": "27", "defaultLanguage": "ja", "defaultAudioLanguage": "ja"},
                    "status": status}
            v = resumable_upload(i["file"], meta)
            s.update(video_id=v["id"], uploaded=time.strftime("%Y-%m-%d %H:%M"), privacy=v["status"]["privacyStatus"])
            keys.update(video_keys([{"id": v["id"], "title": i["title"]}]))
            jsave(STATE, st)
            log(f"  アップロード完了: https://youtu.be/{v['id']}（{v['status']['privacyStatus']}"
                + (f"・予約 {i['when']}" if schedule else "") + "）")
        vid = s["video_id"]
        if i.get("thumbnail") and not s.get("thumbnail"):
            try:
                set_thumbnail(vid, i["thumbnail"])
                s["thumbnail"] = True
                log("  サムネイル設定")
            except RuntimeError as e:
                s["thumbnail_error"] = str(e)
                log("  !!", e)
        if i.get("srt") and not s.get("captions"):
            try:
                set_captions(vid, i["srt"])
                s["captions"] = True
                log("  字幕を追加")
            except RuntimeError as e:
                s["captions_error"] = str(e)
                log("  !!", e)
        for name in i["playlists"]:
            if s.get("pl_" + name):
                continue
            if name not in pls:
                s["pl_missing"] = name
                log(f"  !! 再生リスト「{name}」がチャンネルにないので、入れていません")
                continue
            try:
                add_to_playlist(vid, pls[name])
                s["pl_" + name] = True
                log(f"  再生リスト「{name}」に追加")
            except RuntimeError as e:
                log("  !!", e)
        s["finished"] = True
        jsave(STATE, st)


# ---------- 説明文のURLを埋める ----------
# 投稿情報の「公開前チェックリスト」で、あとから足すことになっている行（このプログラムで上げた動画に足す）
EXTRAS = {
    "11_": [("before", "チャンネル登録・高評価",
             "▼次の模試（第13回）\n【二種外務員 模試④】投資信託・投資法人 ○×30問 → （第13回のURLを貼ってください）\n\n")],
    "12_": [("after", "・模試③ 債券業務（第11回） → （第11回のURLを貼ってください）",
             "\n・模試④ 投資信託・投資法人（第13回） → （第13回のURLを貼ってください）")],
}


def src_desc(item):
    d = item["description"]
    for pre, rules in EXTRAS.items():
        if not item["name"].startswith(pre):
            continue
        for how, mark, text in rules:
            if text.strip() in d or mark not in d:
                continue
            k = d.index(mark)
            d = d[:k] + text + d[k:] if how == "before" else d[:k + len(mark)] + text + d[k + len(mark):]
    return d


PH = re.compile(r"（第(\d+)(回|話)(?:の|を公開したら、|をアップロードしたら)URLを貼ってください）")


KNOWN = os.path.join(HERE, "known.json")
HOME_BY_EP = {0: "証券就活シリーズ（本編）", 1: "証券就活シリーズ（本編）", 2: "証券就活シリーズ（本編）",
              12: "証券就活シリーズ（本編）", 3: "【証券外務員】模試・想定問題", 4: "【証券外務員】模試・想定問題",
              11: "【証券外務員】模試・想定問題", 13: "【証券外務員】模試・想定問題"}


def all_keys(vids):
    """チャンネルの一覧（ときどき抜けや重複がある）＋このプログラムで上げた分＋前に見たことのある分から、第N回・第N話 → 動画 を作る"""
    known = {tuple(json.loads(k)): v for k, v in jload(KNOWN, {}).items()}
    known.update(video_keys(vids))
    st = jload(STATE, {})
    man = {i["name"]: i for i in load_manifest()}
    for n, s in st.items():
        if s.get("video_id") and n in man:
            known.update(video_keys([{"id": s["video_id"], "title": man[n]["title"]}]))
    jsave(KNOWN, {json.dumps(list(k), ensure_ascii=False): v for k, v in known.items()})
    return known


def video_keys(vids):
    keys = {}
    for v in vids:
        m = re.search(r"新人ずんだもん 第(\d+)話】", v["title"])
        if m:
            keys[("話", int(m.group(1)))] = v
        m = re.search(r"第(\d+)回】", v["title"])
        if m:
            keys[("回", int(m.group(1)))] = v
    return keys


def fill(desc, keys, pls, home_pl):
    def rep(m):
        v = keys.get((m.group(2), int(m.group(1))))
        return f"https://youtu.be/{v['id']}" if v else "（近日公開）"
    out = PH.sub(rep, desc)
    if "「外務員○×クイズ」の再生リストのURLを貼ってください" in out and PL_ID(pls, "外務員○×クイズ"):
        out = out.replace("（「外務員○×クイズ」の再生リストのURLを貼ってください）",
                          "https://www.youtube.com/playlist?list=" + PL_ID(pls, "外務員○×クイズ"))
    if "（再生リストのURLを貼ってください）" in out and home_pl and PL_ID(pls, home_pl):
        out = out.replace("（再生リストのURLを貼ってください）", "https://www.youtube.com/playlist?list=" + PL_ID(pls, home_pl))
    return out


def PL_ID(pls, name):
    return pls.get(name)


def cmd_links(args):
    """自分（このプログラム）で上げた動画は、投稿情報の元の説明文から作り直す。
    --all のときは、手動で上げた動画の説明文に残っている「URLを貼ってください」も埋める。"""
    apply = "--apply" in args
    everything = "--all" in args
    vids = uploads()
    keys = all_keys(vids)
    pls = playlists()
    st = jload(STATE, {})
    by_id = {s["video_id"]: n for n, s in st.items() if s.get("video_id")}
    man = {i["name"]: i for i in load_manifest()}
    extra = ([v["id"] for v in vids] + [v["id"] for v in keys.values()]) if everything else []
    ids = list(dict.fromkeys(list(by_id) + extra))
    targets = [{"id": i} for i in ids]
    changed = 0
    for k in range(0, len(targets), 50):
        batch = targets[k:k + 50]
        j = ok(api("GET", f"{API}/videos", params={"part": "snippet", "id": ",".join(v["id"] for v in batch)}), "動画の情報")
        for it in j.get("items", []):
            sn = it["snippet"]
            name = by_id.get(it["id"])
            if name and name in man:
                new = fill(src_desc(man[name]), keys, pls, man[name].get("home_playlist"))
            elif "URLを貼" in sn.get("description", ""):
                home = next((i.get("home_playlist") for i in man.values() if norm(i["title"]) == norm(sn["title"])), None)
                if not home:
                    m = re.search(r"第(\d+)回】", sn["title"])
                    home = "新人ずんだもん" if "新人ずんだもん" in sn["title"] else (HOME_BY_EP.get(int(m.group(1))) if m else None)
                new = fill(sn["description"], keys, pls, home)
            else:
                continue
            if new == sn["description"]:
                continue
            changed += 1
            soon = new.count("（近日公開）")
            print(f"- {sn['title'][:60]}" + (f"（まだ無い動画 {soon}か所は「近日公開」）" if soon else ""))
            if apply:
                body = {"id": it["id"], "snippet": {k2: sn[k2] for k2 in ("title", "categoryId", "tags", "defaultLanguage",
                                                                         "defaultAudioLanguage") if k2 in sn}}
                body["snippet"]["description"] = new
                ok(api("PUT", f"{API}/videos", params={"part": "snippet"}, headers={"Content-Type": "application/json"},
                       data=json.dumps(body)), "説明文の更新")
    print(f"書き換え{'た' if apply else 'る'}動画: {changed}本" + ("" if apply else "（確認だけです。書き換えるときは --apply）"))


def cmd_schedule(args):
    """このプログラムで上げた非公開の動画のうち、予約が入っていないものに、スケジュールの日時で予約を入れる"""
    apply = "--apply" in args
    st = jload(STATE, {})
    man = {i["name"]: i for i in load_manifest()}
    ids = {s["video_id"]: n for n, s in st.items() if s.get("video_id")}
    items = list(ids.items())
    for k in range(0, len(items), 50):
        batch = items[k:k + 50]
        j = ok(api("GET", f"{API}/videos", params={"part": "status", "id": ",".join(v for v, _ in batch)}), "動画の情報")
        for it in j.get("items", []):
            stt = it["status"]
            name = ids[it["id"]]
            if stt.get("privacyStatus") != "private" or stt.get("publishAt") or name not in man:
                continue
            when = man[name]["when"]
            print(f"- {name}: 予約 {when}")
            if apply:
                body = {"id": it["id"], "status": {"privacyStatus": "private", "publishAt": when,
                                                   "selfDeclaredMadeForKids": False, "embeddable": stt.get("embeddable", True),
                                                   "license": stt.get("license", "youtube"),
                                                   "publicStatsViewable": stt.get("publicStatsViewable", True)}}
                ok(api("PUT", f"{API}/videos", params={"part": "status"}, headers={"Content-Type": "application/json"},
                       data=json.dumps(body)), "予約の設定")
    if not apply:
        print("（確認だけです。設定するときは --apply）")


def cmd_last():
    """予約・公開ずみの最後の日を、YouTube に聞いて調べる（新しい作業環境でも動く。動画ファイルはいらない）"""
    import datetime
    jst = datetime.timezone(datetime.timedelta(hours=9))
    ids = {s["video_id"] for s in jload(STATE, {}).values() if s.get("video_id")}
    ids |= {v["id"] for v in jload(KNOWN, {}).values() if v.get("id")}
    ids = sorted(ids)
    last = {}
    for k in range(0, len(ids), 50):
        j = ok(api("GET", f"{API}/videos", params={"part": "status,snippet,contentDetails",
                                                     "id": ",".join(ids[k:k + 50])}), "動画の情報")
        for it in j.get("items", []):
            stt, sn = it["status"], it["snippet"]
            t = stt.get("publishAt") if stt.get("privacyStatus") != "public" else sn.get("publishedAt")
            if not t:
                continue
            when = datetime.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(jst)
            title = sn.get("title", "")
            kind = "本編" if re.search(r"第\d+回", title) else "ドラマ" if re.search(r"第\d+話", title) else "ショート"
            if kind not in last or when > last[kind][0]:
                last[kind] = (when, title)
    today = datetime.datetime.now(jst).date()
    for kind in ("本編", "ドラマ", "ショート"):
        if kind in last:
            w, title = last[kind]
            print(f"{kind}: {w:%m/%d %H:%M} まで（あと{(w.date() - today).days}日） {title[:50]}")
    if "本編" not in last:
        return
    # どの日まで「全部の枠」がうまっているか：本編は毎日19:00、ショートは12・18・21時、ドラマは3日おき20:00
    day = datetime.timedelta(days=1)
    full = {"本編": last["本編"][0].date()}
    if "ショート" in last:
        w = last["ショート"][0]
        full["ショート"] = w.date() if w.hour >= 21 else w.date() - day
    if "ドラマ" in last:
        full["ドラマ"] = last["ドラマ"][0].date() + 2 * day  # 次のドラマの日の前の日まではうまっている
    stock = min(full.values())
    make = stock + day
    miss = []
    if full["本編"] < make:
        miss.append("本編")
    if "ショート" in last:
        w = last["ショート"][0]
        n = 3 if w.date() < make else sum(1 for h in (12, 18, 21) if h > w.hour)
        if n:
            miss.append(f"ショート{n}")
    if "ドラマ" in last and last["ドラマ"][0].date() + 3 * day <= make:
        miss.append("ドラマ")
    print(f"LAST_LONG={last['本編'][0]:%Y-%m-%d} DAYS_AHEAD={(stock - today).days} "
          f"MAKE_DATE={make:%Y-%m-%d} MISSING={','.join(miss) or 'なし'}")


def public_videos(ch=None):
    """公開ずみの動画の一覧：(公開日時JST, 種類, 再生, 高評価, コメント, タイトル, ID) を公開順に"""
    import datetime
    jst = datetime.timezone(datetime.timedelta(hours=9))
    ch = ch or channel()
    ids = {v["id"] for v in uploads(ch)}
    ids |= {s["video_id"] for s in jload(STATE, {}).values() if s.get("video_id")}
    ids |= {v["id"] for v in jload(KNOWN, {}).values() if v.get("id")}
    ids = sorted(ids)
    rows = []
    for k in range(0, len(ids), 50):
        j = ok(api("GET", f"{API}/videos", params={"part": "snippet,statistics,status,contentDetails",
                                                     "id": ",".join(ids[k:k + 50])}), "動画の数字")
        for it in j.get("items", []):
            if it["status"].get("privacyStatus") != "public":
                continue
            st, sn = it.get("statistics", {}), it["snippet"]
            when = datetime.datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00")).astimezone(jst)
            dur = it["contentDetails"].get("duration", "")
            kind = "ショート" if re.fullmatch(r"PT(\d+S|[0-2]M(\d+S)?|3M|3M0S)", dur) else "本編"
            rows.append((when, kind, int(st.get("viewCount", 0)), int(st.get("likeCount", 0)),
                         int(st.get("commentCount", 0)), sn["title"], it["id"]))
    rows.sort(key=lambda r: r[0])
    return rows


def cmd_stats(args):
    """公開ずみの動画の再生数・高評価・コメント数（YouTube の数字は数時間おくれて増える）"""
    import datetime
    jst = datetime.timezone(datetime.timedelta(hours=9))
    ch = channel()
    cs = ch.get("statistics", {})
    rows = public_videos(ch)
    tv = sum(r[2] for r in rows)
    tl = sum(r[3] for r in rows)
    subs = "非公開" if cs.get("hiddenSubscriberCount") else cs.get("subscriberCount", "?")
    print(f"チャンネル登録者 {subs}人　公開ずみ {len(rows)}本　再生 合計{tv}回　高評価 合計{tl}")
    print(f"{'公開':<12} {'種類':<5} {'再生':>6} {'高評価':>5} {'コメ':>4}  タイトル")
    now = datetime.datetime.now(jst)
    for w, kind, v, l, c, t, vid in rows:
        print(f"{w:%m/%d %H:%M}  {kind:<5} {v:>6} {l:>5} {c:>4}  {t[:46]}")
    if "--top" in args:
        print("\n▼ 再生の多い順")
        for w, kind, v, l, c, t, vid in sorted(rows, key=lambda r: -r[2])[:10]:
            days = max((now - w).total_seconds() / 86400, 0.5)
            print(f"{v:>6}回（1日あたり{v / days:,.0f}回） {l:>4}高評価  {kind}  {t[:46]}")
    if "--csv" in args:
        import csv
        path = args[args.index("--csv") + 1]
        new = not os.path.exists(path)
        with open(path, "a", newline="", encoding="utf-8") as f:
            w_ = csv.writer(f)
            if new:
                w_.writerow(["記録日時", "動画ID", "種類", "公開日時", "再生", "高評価", "コメント", "タイトル"])
            for w, kind, v, l, c, t, vid in rows:
                w_.writerow([f"{now:%Y-%m-%d %H:%M}", vid, kind, f"{w:%Y-%m-%d %H:%M}", v, l, c, t])
            w_.writerow([f"{now:%Y-%m-%d %H:%M}", "(channel)", "登録者", "", subs, "", "", ""])
        print("記録しました:", path)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    c = a[0]
    if c == "setid":
        cfg = jload(CFG, {})
        cfg["client_id"] = a[1].strip()
        jsave(CFG, cfg)
        print("保存しました")
    elif c == "auth":
        cmd_auth()
    elif c == "me":
        cmd_me()
    elif c == "plan":
        cmd_plan(a[1:])
    elif c == "upload":
        cmd_upload(a[1:])
    elif c == "links":
        cmd_links(a[1:])
    elif c == "schedule":
        cmd_schedule(a[1:])
    elif c == "last":
        cmd_last()
    elif c == "stats":
        cmd_stats(a[1:])
    else:
        sys.exit(__doc__)
