"""Write NN_YouTube投稿情報.md and NN_台本.md for a flashcard deck. usage: python3 make_info.py deck_kabu"""
import sys, json, importlib, os, re
D = importlib.import_module(sys.argv[1])
WD = os.path.dirname(os.path.abspath(__file__))
R = "/home/user/証券マンのミカタ"
meta = json.load(open(f"{WD}/out/{D.SLUG}/meta.json"))
chap = open(f"{WD}/out/{D.SLUG}/chapters.txt").read().strip()
tot = meta["total"]
mmss = f"{int(tot // 60)}分{int(round(tot % 60)):02d}秒"
NN = f"{D.EP:02d}"
QA = D.KIND == "qa"
I = D.INFO
n_items = sum(len(p[2]) for p in D.PARTS)

desc = f"""{I['lead']}

▼この動画の使い方
{I['howto']}

▼出題範囲
{I['range']}

▼目次
{chap}

{I['links']}

チャンネル登録・高評価もよろしくお願いします。

※{'問題も解説も' if QA else '用語の説明は'}すべてオリジナルです。実際の試験問題ではありません。
※2026年12月時点の法令・ルールをもとにしています。制度は変わることがあるので、受験の前に、日本証券業協会の案内や最新の外務員必携も確認してください。
※特定の企業や金融商品を推奨するものではありません。

音声：VOICEVOX:玄野武宏
サムネイルの立ち絵：玄野武宏（VirVox Project）
BGM・効果音・スライド：オリジナル

{I['hashtags']}"""

md = f"""# 第{D.EP}回 YouTube投稿情報（コピペ用）

> 動画：`{I['mp4']}`（{mmss}）。肩書きは「証券マン」で統一し、内定先のことは動画・説明文・サムネのどこにも出していません。
> {I['note']}
> 掛け合いはなしで、ナレーション（ミカタ＝VOICEVOX:玄野武宏）だけです。内容は2026年12月時点のものです。投資の推奨にあたる内容は入れていません。

## タイトル（これをコピペ）

**{I['title']}**

別案：
{chr(10).join('- ' + x for x in I['alt'])}

> サムネイル（`{NN}_サムネイル.png`）：{I['thumb_note']}

---

## 説明文

```
{desc}
```

---

## タグ

```
{I['tags']}
```

## 固定コメント（投稿直後に自分でコメント→固定）

```
{I['pin']}
```

---

## 投稿時の設定メモ

| 項目 | 設定 |
|---|---|
| サムネイル | `{NN}_サムネイル.png`（1280×720） |
| 字幕 | `{NN}_字幕.srt`（任意。問題と答えの字幕です） |
| 再生リスト | {I['playlist']} |
| 終了画面 | 最後の約20秒（「おつかれさまでした！」の画面）の点線の枠に重ねて、{I['endscreen']} |
| チャプター | 説明文の「▼目次」で自動的に入ります |
| 視聴者 | 子ども向けではない |
| カテゴリ | 教育 |
| 改変または合成されたコンテンツ | 合成音声のナレーションで、実在の人物の真似はしていないので、通常は「いいえ」 |
"""
open(f"{R}/{NN}_YouTube投稿情報.md", "w").write(md)

# 台本（問題・答えの一覧）
lines = [f"# 第{D.EP}回 台本（{I['title']}）", "", f"長さ：{mmss}。ナレーションのみ（VOICEVOX:玄野武宏）。", "",
         "## はじめに", ""] + [f"- {s}" for s in D.INTRO] + [""]
n = 0
for pn, pt, its in D.PARTS:
    lines += [f"## {pn}　{pt}", ""]
    for it in its:
        n += 1
        if QA:
            lines += [f"**Q{n}.** {it['q']}", f"- **答え**：{it['a']}", f"- 解説：{it['ex']}", ""]
        else:
            y = f"（{it['y']}）" if it.get("y") else ""
            lines += [f"**{n}. {it['t']}**{y}", f"- {re.sub(r'[*]', '', it['m'])}", ""]
        if n == n_items // 2:
            lines += [f"> 中間：{' '.join(D.MID)}", ""]
lines += ["## おわりに", ""] + [f"- {s}" for s in D.OUTRO] + [""]
open(f"{R}/{NN}_台本.md", "w").write("\n".join(lines))
print("wrote", NN, mmss, len(I["title"]), "chars title")
