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
    qq = re.search(r'<span class="qn">(第\d+問)</span><span class="qc">(.*?)</span>.*?<div class="in[^"]*"[^>]*>(.*?)</div>', h, re.S)
    if qq:
        ans = "○" if 'class="mk big o"' in h else "×"
        pt = re.search(r'<div class="pt[^"]*"[^>]*>(.*?)</div>', h, re.S)
        return f"{qq.group(1)}（{strip(qq.group(2))}）{strip(qq.group(3))}　→ 正解：{ans}（{strip(pt.group(1))}）"
    q = re.search(r'<div class="q"[^>]*><span class="qn">(.*?)</span>(.*?)</div>', h, re.S)
    if q:
        return f"3問診断 {strip(q.group(1))}：{strip(q.group(2))}"
    m = re.search(r'<span class="ttl">(.*?)</span></div>', h, re.S)
    if m:
        return strip(m.group(1))
    if 'class="hero"' in h:
        t = " ".join(strip(x) for x in re.findall(r'<div class="(?:big|big2)"[^>]*>(.*?)</div>', h, re.S))
        return f"タイトル「{t}」"
    m = re.search(r'<div class="lab">(.*?)</div>\s*<div class="main">(.*?)</div>', h, re.S)
    if m:
        return f"{strip(m.group(1))}「{strip(m.group(2))}」"
    if sc.get("end"):
        return "エンドカード（次回予告・チャンネル登録）"
    return "スライド"


def main(total_sec):
    out = [f"# 台本｜{TITLE}", "",
           "- 登場人物：**ミカタ**（解説役・証券マン）／**ずんだもん**（これから外務員の勉強を始める受験生）",
           "- 内容は2026年12月時点のものです（試験の数字は日本証券業協会の案内で確認）。受験料と申込みの方法は、動画では金額を言わずに案内だけしています。",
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
            out += [f"〔章タイトル〕{parts[0]}「{parts[1]}」― {parts[2]}（効果音）", ""]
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
