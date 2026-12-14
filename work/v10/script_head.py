"""Video #12 script: 証券外務員とは？一種と二種のちがい・試験のしくみ・勉強の進め方
line: (speaker, text, step[, opts]) ; M=ミカタ(解説・証券マン), S=ずんだもん(受験生)
No mention of the GM offer; ミカタ's title is 証券マン; no investment advice; no made-up personal stories. Facts as of 2026-12
(exam format etc. checked on the 日本証券業協会 pages).
"""
import re
from slides import head

TITLE = "証券外務員とは？一種と二種のちがい・試験のしくみ・勉強の進め方"

CHAPTER_NAMES = {
    0: "オープニング",
    1: "第1章 外務員ってなに？",
    2: "第2章 一種と二種のちがい",
    3: "第3章 試験のしくみ（問題数・配点・合格ライン）",
    4: "第4章 出題範囲",
    5: "第5章 勉強の進め方",
    6: "まとめ",
}

BLUE, RED, GREEN, GOLD = "#1E6FD9", "#D64545", "#2E9E5B", "#E0A11B"
C_O, C_X = "#FF7A7A", "#6CB8FF"   # ○ = red, × = blue


def mk(ans, size="big"):
    c = C_O if ans else C_X
    return f'<div class="mk {size} {"o" if ans else "x"}" style="--mc:{c};border-color:{c}"></div>'


def ul_n(items, start=1, color="#0B2545", steps=None, size=None):
    lis = ""
    for i, t in enumerate(items):
        ds = f' data-s="{steps[i]}"' if steps else ""
        st = f' style="font-size:{size}px"' if size else ""
        lis += f'<li{ds}{st}><span class="dot">{start + i}</span><span>{t}</span></li>'
    return f'<ul class="list" style="--c:{color}">{lis}</ul>'


def kv(rows, color, ksize=34, vsize=42, kw_=240, gap=34, kpad=12):
    """rows: (step, key, value)"""
    return "".join(f'<div class="kv" data-s="{s}" style="--c:{color};margin-bottom:{gap}px;align-items:center">'
                   f'<div class="k" style="width:{kw_}px;font-size:{ksize}px;padding:{kpad}px 0">{k}</div>'
                   f'<div class="v" style="font-size:{vsize}px;padding-top:0">{v}</div></div>' for s, k, v in rows)


def part(no, rng, title):
    return dict(kind="section", cls="sec",
                html=f'<div class="sec-inner"><div class="n">第{no}部</div><div class="t">{rng}</div>'
                     f'<div class="s">{title}</div><div class="bar"></div></div>',
                lines=[], hold=2.6)


def chap(no, title, sub):
    return dict(kind="section", cls="sec",
                html=f'<div class="sec-inner"><div class="n">第{no}章</div><div class="t">{title}</div>'
                     f'<div class="s">{sub}</div><div class="bar"></div></div>',
                lines=[], hold=2.4)


def spoken(text):
    s = re.sub(r"<[^>]+>", "", text)
    s = s.replace("（", "、").replace("）", "、").replace("、、", "、").replace("、。", "。")
    return s


QS = []  # (n, ans, zunda_correct)


def question(ch, n, cat, text, ans, point, basis, guess, z, rest, say=None, wait=5):
    """guess: ずんだもん's line (speaker S) ; z: whether ずんだもん got it right ; rest: lines after the reveal"""
    QS.append((n, ans, z))
    html = (f'<div class="qh"><span class="qn">第{n}問</span><span class="qc">{cat}</span><span class="qp">{n} / 30</span></div>'
            f'<div class="qt"><div class="in fit" data-maxh="250" data-minfs="44">{text}</div></div>'
            f'<div class="qa"><div class="choice s0only">{mk(True, "sm")}{mk(False, "sm")}</div>'
            f'<div class="ans" data-s="1"><div class="st"><div class="sl">正解</div>{mk(ans)}</div>'
            f'<div class="exp"><div class="lab">根拠：{basis}</div>'
            f'<div class="pt fit" data-maxh="186" data-minfs="31">{point}</div></div></div></div>')
    g = guess if isinstance(guess, tuple) else ("S", guess, 0)
    lines = [("M", f"第{n}問。{say or spoken(text)}", 0, f"wait:{wait}"), g]
    lines += [(w, t, 1, *o) for (w, t, *o) in rest]
    return dict(ch=ch, html=html, lines=lines)


def answers(ch, a, b, label, zscore, lines, extra=""):
    cells = "".join(f'<div class="ag"><span class="n">第{n}問</span>{mk(ans, "xs")}</div>'
                    for (n, ans, z) in QS[a - 1:b])
    html = (head("", label) + f'<div class="ag-wrap">{cells}</div>'
            f'<div class="zs" data-s="1">ずんだもん：<b>{zscore}</b>{extra}</div>')
    return dict(ch=ch, html=html, lines=lines)


R = "正解は、マル。"
W = "正解は、バツ。"

