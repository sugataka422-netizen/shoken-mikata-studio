"""Write the readable script (台本) markdown from SCENES."""
import re, json, sys
from script import SCENES, CHAPTER_NAMES, TITLE
from tts import line_opts

FX = {"shake": "ブルブル", "jump": "ジャンプ", "sink": "しょんぼり"}
SE = {"don": "ドン", "pyon": "ピョン", "chiin": "チーン", "hatena": "はてな音", "pin": "ピコン",
      "kira": "キラーン", "pashi": "ツッコミ音", "seikai": "正解音"}
DEF_SE = {"shake": "don", "jump": "pyon", "sink": "chiin"}
MARK_SE = {"❓": "hatena", "💡": "pin", "✨": "kira", "❗": "don"}


def strip(h):
    h = re.sub(r"<[^>]+>", "", h)
    return re.sub(r"\s+", " ", h).replace("&amp;", "&").strip()


def slide_title(sc):
    h = sc["html"]
    if sc.get("end"):
        return "エンドカード（次回 第4話「お客さまの株が下がったら」／ルールの復習は：第9回 法令・諸規則 一問一答／コメントで教えてね：言っちゃいそうな一言、ある？／右側に「おすすめ動画」「チャンネル登録」の枠）"
    qq = re.search(r'<span class="qn">(第\d+問)</span><span class="qc">(.*?)</span>.*?<div class="in[^"]*"[^>]*>(.*?)</div>', h, re.S)
    if qq:
        ans = "○" if 'class="mk big o"' in h else "×"
        pt = re.search(r'<div class="pt[^"]*"[^>]*>(.*?)</div>', h, re.S)
        return f"{qq.group(1)}（{strip(qq.group(2))}）{strip(qq.group(3))}　→ 正解：{ans}（{strip(pt.group(1))}）"
    if 'class="srch"' in h:
        cap = re.search(r'<div class="scap"><span>(.*?)</span>', h, re.S)
        sg = "／".join(strip(x) for x in re.findall(r'<div data-s="\d+">(.*?)</div>', h, re.S))
        return (f"〈{strip(cap.group(1))}〉" if cap else "") + f"検索画面「証券会社」→ 候補：{sg}"
    if 'class="res' in h:
        cap = re.search(r'<div class="scap"><span>(.*?)</span>', h, re.S)
        t1 = re.search(r'<span class="t1">(.*?)</span>', h, re.S)
        no = re.search(r'<span class="t2">(.*?)</span>', h, re.S)
        rows = [" ".join(y for y in (strip(x) for x in r) if y) for r in re.findall(
            r'<div class="rw"[^>]*><span class="a">(.*?)</span><span class="b">(.*?)</span><span class="c">(.*?)</span></div>', h, re.S)]
        tot = re.search(r'<span class="pts">(.*?)</span>', h, re.S)
        stamp = re.search(r'<div class="stamp[^"]*"[^>]*>(.*?)</div>', h, re.S)
        s = (f"〈{strip(cap.group(1))}〉" if cap else "") + f"{strip(t1.group(1))}{strip(no.group(1))}の結果"
        if rows:
            s += "：" + "／".join(rows)
        if tot:
            s += f"／合計 {strip(tot.group(1))}点（300点満点・合格ライン210点）"
        if stamp:
            s += f" → ハンコ「{strip(stamp.group(1))}」"
        return s
    if 'class="anote' in h:
        tape = re.search(r'<div class="tape">(.*?)</div>', h, re.S)
        sub = re.search(r'<div class="ttl2">(.*?)</div>', h, re.S)
        items = [strip(x) for x in re.findall(r'<span class="tx">(.*?)</span></li>', h, re.S)]
        return f"{strip(tape.group(1))}" + (f"〔{strip(sub.group(1))}〕" if sub else "") + "（" + "／".join(items) + "）"
    q = re.search(r'<div class="q"[^>]*><span class="qn">(.*?)</span>(.*?)</div>', h, re.S)
    if q:
        return f"3問診断 {strip(q.group(1))}：{strip(q.group(2))}"
    m = re.search(r'<span class="ttl">(.*?)</span></div>', h, re.S)
    if m:
        kvs = re.findall(r'<div class="k"[^>]*>(.*?)</div>\s*<div class="v"[^>]*>(.*?)</div>', h, re.S)
        t = strip(m.group(1))
        if kvs:
            t += "（" + "／".join(f"{strip(k)}：{strip(v)}" for k, v in kvs) + "）"
        return t
    if 'class="hero"' in h:
        t = " ".join(strip(x) for x in re.findall(r'<div class="(?:big|big2)"[^>]*>(.*?)</div>', h, re.S))
        return f"タイトル「{t}」"
    m = re.search(r'<div class="lab">(.*?)</div>\s*<div class="main"[^>]*>(.*?)</div>', h, re.S)
    if m:
        main = strip(m.group(2))
        main = main if main.startswith("「") else f"「{main}」"
        tag = re.search(r'<div class="tagb"[^>]*>(.*?)</div>', h, re.S)
        return f"〈{strip(m.group(1))}〉{main}" + (f"（{strip(tag.group(1))}）" if tag else "")
    if sc.get("end"):
        return "エンドカード（次回予告・チャンネル登録）"
    return "スライド"


def main(total_sec):
    out = ["# 台本｜証券マンがお客さまに言ってはいけない一言とは？新人がやらかした結果【新人ずんだもん 第3話】", "",
           "- 登場人物：**ミカタ**（先輩の証券マン）／**ずんだもん**（架空の「えだまめ証券」に内定した内定者。外務員試験の本番に合格したところ）",
           "- この動画はフィクションです。登場する会社・人物は架空のものです。",
           "- 言ってはいけない一言のルール（断定的判断の提供・損失補てん・特別の利益の提供・適合性の原則・高齢のお客さまの目安（75歳以上）・公表前の大事な情報を伝えてすすめること）は、第3回（模試①）・第9回（法令・諸規則 一問一答）と同じ内容で、2026年12月時点の金融商品取引法や日本証券業協会の規則・ガイドラインにもとづく一般的な話です。",
           "- 本番の結果は「合格」だけで、点数は出していません。",
           "- 音声：VOICEVOX:玄野武宏（ミカタ）／VOICEVOX:ずんだもん（ずんだもん）",
           "- 立ち絵：VOICEVOX公式サイト掲載の公式イラスト（玄野武宏：VirVox Project／ずんだもん：東北ずん子・ずんだもんプロジェクト）",
           f"- 尺：約{int(total_sec // 60)}分{int(total_sec % 60)}秒",
           "- 〔スライド〕は画面に表示する内容、▶ は話の途中でスライドの項目が出るタイミングです。",
           "- 《 》は演出のメモです（声のスタイル／キャラの動き／マーク／効果音）。", ""]
    last_ch = None
    for sc in SCENES:
        if sc["ch"] != last_ch:
            out += ["", f"## {CHAPTER_NAMES[sc['ch']]}", ""]
            last_ch = sc["ch"]
        if sc.get("kind") == "section":
            parts = [strip(x) for x in re.findall(r'<div class="(?:n|t|s)">(.*?)</div>', sc["html"], re.S)]
            t = parts[1] if parts[1].startswith("「") else f"「{parts[1]}」"
            out += [f"〔章タイトル〕{parts[0]}{t} ― {parts[2]}（効果音）", ""]
            continue
        out += [f"**〔スライド〕{slide_title(sc)}**", ""]
        cur = 0
        for ln in sc["lines"]:
            who, text, step = ln[:3]
            if step != cur:
                out.append(f"　▶ 項目{step}を表示")
                cur = step
            o = line_opts(ln)
            notes = []
            if o["style"]:
                notes.append(f"声：{o['style']}")
            if o["fx"]:
                notes.append(FX[o["fx"]])
            if o["mark"]:
                notes.append({"❓": "？マーク", "❗": "！マーク", "💦": "汗マーク", "💢": "怒りマーク", "✨": "キラキラ", "💡": "ひらめき（！）"}.get(o["mark"], o["mark"]))
            if o.get("cta"):
                notes.append("チャンネル登録・高評価ボタンの演出（効果音：クリック）")
            if o.get("wait"):
                notes.append(f"読み終わったら{o['wait']}秒カウントダウン（効果音：カチカチ）")
            se = o["se"] or DEF_SE.get(o["fx"]) or MARK_SE.get(o["mark"])
            if se:
                notes.append(f"効果音：{SE[se]}")
            note = f"《{'／'.join(notes)}》" if notes else ""
            name = "ミカタ" if who == "M" else "ずんだもん"
            out.append(f"- **{name}**{note}：{text}")
        out.append("")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    total = json.load(open(sys.argv[1]))["total"]
    open(sys.argv[2], "w").write(main(total))
