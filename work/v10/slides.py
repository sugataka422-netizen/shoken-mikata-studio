import re
"""Slide (frame) HTML builders for 証券マンのミカタ videos. 1920x1080."""

GM, IB, OP = "#1E6FD9", "#D64545", "#2E9E5B"
NAVY, GOLD = "#0B2545", "#F2B134"
CH_COLORS = {0: NAVY, 1: "#0B2545", 2: GM, 3: IB, 4: OP, 5: "#6C4BD0", 6: "#E08A00", 7: "#0E8C8C", 8: "#0B2545"}
CHIPS = ["全体像", "GM", "IB", "オープン", "比較", "診断", "選考", "まとめ"]

CSS = r"""
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1920px;height:1080px;overflow:hidden;background:transparent}
body{font-family:"Noto Sans JP",sans-serif;color:#F4F4EE;-webkit-font-smoothing:antialiased}
.frame{position:relative;width:1920px;height:1080px}
.label{position:absolute;left:0;top:44px;background:#E60012;color:#fff;font-weight:900;font-size:36px;line-height:1;
  padding:12px 34px 12px 56px;border:4px solid #fff;border-left:none}
.card{word-break:auto-phrase;position:absolute;left:60px;top:96px;transform:scale(.95);transform-origin:50% 0;width:1800px;height:690px;
  padding:46px 76px 40px;overflow:hidden}
.head{margin-bottom:34px}
.head .no{display:none}
.head .ttl{display:inline-block;font-weight:900;font-size:62px;color:#fff;line-height:1.3;padding-bottom:6px;border-bottom:7px solid #FFE45C}
.ttl em,.em{font-style:normal;color:#FFE45C}
.gm{color:#8CC8FF}.ib{color:#FF9090}.op{color:#A2E88F}.gold{color:#FFE45C}
b{color:#FFE45C;font-weight:900}
.note{position:absolute;left:0;right:0;bottom:30px;text-align:center;font-size:26px;color:#D3DCD6;font-weight:500}
.row{display:flex;gap:34px;align-items:stretch}
.col{flex:1}
.box{border-radius:6px;padding:30px 34px;background:transparent;border:5px solid rgba(255,255,255,.85)}
.box h3{font-weight:900;font-size:44px;margin-bottom:14px;display:flex;align-items:center;gap:14px}
.box p{font-size:34px;line-height:1.6;font-weight:700;color:#F4F4EE}
.box .tagline{display:inline-block;font-size:28px;font-weight:900;color:#FFE45C;margin-bottom:14px}
.box .tagline::before{content:"（"}.box .tagline::after{content:"）"}
.ic,.big-ic{display:none}
ul.list{list-style:none;display:flex;flex-direction:column;gap:22px}
ul.list li{font-size:40px;font-weight:900;display:flex;align-items:center;gap:20px;line-height:1.35}
ul.list li .dot{flex:none;width:50px;height:50px;border-radius:50%;background:var(--c);color:#fff;font-size:28px;display:flex;align-items:center;justify-content:center;font-weight:900}
ul.list li small{font-size:31px;font-weight:500;color:#D3DCD6;margin-left:6px}
.callout{margin-top:26px;border-radius:6px;border:5px solid #FFE45C;padding:18px 30px;font-size:36px;font-weight:900;color:#FFE45C;display:flex;align-items:center;gap:16px}
.pill{display:inline-block;padding:6px 22px;border-radius:6px;border:4px solid rgba(255,255,255,.8);font-size:32px;font-weight:900;margin:0 12px 14px 0;color:#fff}
.kv{display:flex;align-items:flex-start;gap:26px;margin-bottom:34px}
.kv .k{flex:none;width:200px;font-size:32px;font-weight:900;color:#fff;background:var(--c);border-radius:6px;padding:10px 0;text-align:center}
.kv .v{font-size:38px;font-weight:700;line-height:1.5;padding-top:4px}
.arrow{font-size:60px;color:#fff;font-weight:900;display:flex;align-items:center;justify-content:center}
/* hero */
.hero{height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:6px}
.hero .tag{font-size:40px;font-weight:900;color:#fff;background:#E60012;border:4px solid #fff;padding:8px 34px;margin-bottom:22px}
.hero .big{font-weight:900;font-size:156px;line-height:1.15}
.hero .big2{font-weight:900;font-size:100px;color:#fff;line-height:1.2}
.hero .sub{margin-top:26px;font-size:38px;font-weight:700;color:#E8EEE9}
.hero .badge{margin-top:24px;font-size:34px;font-weight:900;color:#FFE45C;border:5px solid #FFE45C;padding:6px 30px}
/* section card */
.card.sec{display:flex;align-items:center;justify-content:center}
.sec-inner{color:#fff;text-align:center}
.sec-inner .n{display:inline-block;font-weight:900;font-size:54px;color:#fff;background:#E60012;border:4px solid #fff;padding:4px 30px}
.sec-inner .t{font-weight:900;font-size:112px;line-height:1.2;margin-top:24px;word-break:auto-phrase}
.sec-inner .s{font-size:44px;font-weight:700;margin-top:24px;color:#FFE45C}
.sec-inner .bar{display:none}
/* keyword card */
.kw{height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.kw .lab{font-size:38px;font-weight:900;color:#fff;background:#E60012;border:4px solid #fff;padding:6px 28px;margin-bottom:34px}
.kw .main{font-weight:900;font-size:78px;line-height:1.45;color:#fff}
.kw .main b{color:#FFE45C}
.kw .tagb{margin-top:40px;font-size:46px;font-weight:900;color:#FFE45C;border:5px solid #FFE45C;padding:8px 44px}
/* table */
table.cmp{width:100%;border-collapse:collapse;font-size:31px}
table.cmp th{font-weight:900;font-size:38px;color:#fff;padding:4px 0;border:4px solid rgba(255,255,255,.75)}
table.cmp th:first-child{border:none}
table.cmp td{padding:9px 14px;font-weight:700;text-align:center;line-height:1.35;border:4px solid rgba(255,255,255,.75)}
table.cmp td.k{color:#FFE45C;font-weight:900;width:270px;white-space:nowrap;font-size:30px}
/* quiz */
.q{font-weight:900;font-size:64px;color:#fff;margin:6px 0 40px}
.q .qn{display:inline-block;background:#E60012;border:4px solid #fff;color:#fff;padding:0 22px;margin-right:18px}
.opt{display:flex;align-items:center;gap:28px;border:5px solid rgba(255,255,255,.8);border-radius:6px;padding:18px 30px;margin-bottom:20px;font-size:42px;font-weight:900}
.opt .l{flex:none;width:72px;height:72px;border-radius:50%;color:#fff;font-weight:900;font-size:44px;display:flex;align-items:center;justify-content:center}
.agenda ul.list{gap:40px}.agenda ul.list li{font-size:43px}.agenda .col:first-child{flex:1.35}.agenda ul.list li .dot{width:60px;height:60px;font-size:34px}
ul.list.big{gap:40px}ul.list.big li{font-size:50px}
/* mock exam question */
.qh{display:flex;align-items:center;gap:24px;height:76px;margin-bottom:18px}
.qh .qn{background:#E60012;border:4px solid #fff;color:#fff;font-weight:900;font-size:46px;padding:0 26px;line-height:1.4}
.qh .qc{font-size:36px;font-weight:900;color:#FFE45C}
.qh .qp{margin-left:auto;font-size:34px;font-weight:900;color:#D3DCD6}
.qt{height:262px;display:flex;align-items:center;border-top:4px dashed rgba(255,255,255,.45);border-bottom:4px dashed rgba(255,255,255,.45);padding:0 12px}
.qt .in{width:100%;font-size:56px;font-weight:900;line-height:1.5;color:#fff}
.qa{position:relative;height:246px;margin-top:22px}
.qa .choice,.qa .ans{position:absolute;left:50%;top:0;transform:translateX(-50%);width:1170px;height:100%;display:flex;align-items:center}
.qa .choice{justify-content:space-between;padding:0 40px}
.mk{position:relative;flex:none}
.mk.o{border-radius:50%;border-style:solid}
.mk.x::before,.mk.x::after{content:"";position:absolute;left:50%;top:50%;border-radius:6px;background:var(--mc)}
.mk.x::before{transform:translate(-50%,-50%) rotate(45deg)}
.mk.x::after{transform:translate(-50%,-50%) rotate(-45deg)}
.mk.big.o{width:176px;height:176px;border-width:28px}
.mk.big.x{width:176px;height:176px}
.mk.big.x::before,.mk.big.x::after{width:214px;height:30px}
.mk.sm.o{width:130px;height:130px;border-width:20px}
.mk.sm.x{width:130px;height:130px}
.mk.sm.x::before,.mk.sm.x::after{width:160px;height:22px}
.ans{gap:44px}
.ans .st{flex:none;width:230px;display:flex;flex-direction:column;align-items:center;gap:10px}
.ans .st .sl{font-size:34px;font-weight:900;color:#fff;letter-spacing:.1em}
.ans .exp{flex:1;min-width:0}
.ans .exp .lab{font-size:30px;font-weight:700;color:#D3DCD6;margin-bottom:12px}
.ans .exp .pt{font-size:40px;font-weight:900;line-height:1.45;color:#fff;border:5px solid #FFE45C;border-radius:6px;padding:14px 26px}
/* score / result */
.ag-wrap{display:grid;grid-template-columns:repeat(5,1fr);gap:18px 22px;margin-top:-4px}
.ag{display:flex;align-items:center;justify-content:center;gap:24px;border:4px solid rgba(255,255,255,.7);border-radius:6px;height:104px}
.ag .n{font-size:38px;font-weight:900;color:#fff}
.mk.xs.o{width:58px;height:58px;border-width:11px}
.mk.xs.x{width:58px;height:58px}
.mk.xs.x::before,.mk.xs.x::after{width:72px;height:12px}
.zs{margin-top:36px;text-align:center;font-size:46px;font-weight:900;color:#fff}
.zs b{font-size:60px;color:#FFE45C;margin:0 8px}
.score{font-weight:900;font-size:120px;color:#FFE45C;line-height:1.1}
.score small{font-size:56px;color:#fff;margin-left:10px}
"""

# labels shown top-left (plain red band) per chapter
LABELS = {1: "第1章　外務員ってなに？", 2: "第2章　一種と二種のちがい", 3: "第3章　試験のしくみ", 4: "第4章　出題範囲", 5: "第5章　勉強の進め方", 6: "まとめ"}
CH_COLORS = {0: "#2A6FD6", 1: "#2A6FD6", 2: "#D9403E", 3: "#2E9E5B", 4: "#E08A00", 5: "#6C4BD0", 6: "#E08A00"}

# text / border colours -> chalk tones (readable on a dark green board)
CHALK = {"#1E6FD9": "#8CC8FF", "#D64545": "#FF9090", "#2E9E5B": "#A2E88F", "#0B2545": "#FFFFFF", "#5B6578": "#D3DCD6",
         "#8A94A8": "#C3CDC7", "#7A2E8E": "#E6AEF7", "#0E8C8C": "#8FE8E0", "#F2B134": "#FFE45C", "#C9D2E0": "#C3CDC7",
         "#C3CBD8": "#B9C7C0", "#E0A11B": "#FFE45C", "#B0336B": "#FFA3CC", "#6C4BD0": "#C9B6FF", "#2B3446": "#F4F4EE",
         "#1F2A3D": "#F4F4EE"}
# backgrounds: pale card fills disappear, strong fills stay as coloured paper
BG = {"#fff": "transparent", "#FFF5DA": "transparent", "#F4F7FC": "transparent", "#E6F0FD": "transparent",
      "#EAF2FE": "rgba(140,200,255,.16)", "#EEF8F2": "transparent", "#0B2545": "rgba(255,255,255,.14)",
      "#1E6FD9": "#2A6FD6", "#D64545": "#D9403E", "#2E9E5B": "#2E9E5B"}
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-⛿️‍⭐⏰-⏺]")


def chalkify(html):
    html = html.replace("'Zen Kaku Gothic New'", "'Noto Sans JP'").replace('"Zen Kaku Gothic New"', '"Noto Sans JP"')
    keep = []

    def bg(m):
        keep.append("background:" + BG.get(m.group(1), m.group(1)))
        return f"@@BG{len(keep)-1}@@"
    html = re.sub(r"background:\s*(#[0-9A-Fa-f]{3,6})\b", bg, html)

    def cvar(m):
        c = {"#0B2545": "#2A6FD6", "#E0A11B": "#E08A00", "#1E6FD9": "#2A6FD6", "#D64545": "#D9403E"}.get(m.group(1), m.group(1))
        keep.append("--c:" + c)
        return f"@@BG{len(keep)-1}@@"
    html = re.sub(r"--c:\s*(#[0-9A-Fa-f]{3,6})\b", cvar, html)
    html = re.sub(r"#[0-9A-Fa-f]{6}\b", lambda m: CHALK.get(m.group(0).upper(), CHALK.get(m.group(0), m.group(0))), html)
    html = re.sub(r"@@BG(\d+)@@", lambda m: keep[int(m.group(1))], html)
    html = EMOJI.sub("", html)
    return html


def frame_html(ch, inner, card_cls="", step=None, max_step=0, extra_css=""):
    color = CH_COLORS.get(ch, "#2A6FD6")
    state = ""
    if step is not None:
        for n in range(step + 1, max_step + 1):
            state += f'[data-s="{n}"]{{visibility:hidden}}'
    if step is not None and step >= 1:
        state += ".s0only{visibility:hidden}"
    cur = ""
    if step is not None and step > 0:
        cur = f'.focus [data-s="{step}"]{{outline:6px solid #FFE45C;outline-offset:-3px}}'
        cur += f'.focus tr[data-s="{step}"] td{{background:rgba(255,228,92,.18)}}'
        cur += f'.focus tr[data-s="{step}"]{{outline:none}}'
    label = ""
    if ch in LABELS and "sec" not in card_cls:
        label = f'<div class="label">{LABELS[ch]}</div>'
    return f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>{CSS}{extra_css}{state}{cur}</style></head>
<body><div class="frame" style="--c:{color}">{label}
<div class="card {card_cls}">{chalkify(inner)}</div>
</div></body></html>"""


def head(no, title):
    no_html = f'<span class="no">{no}</span>' if no else ""
    return f'<div class="head">{no_html}<span class="ttl">{title}</span></div>'


SUB_W, SUB_H = 1400, 232
SUB_COL = {"M": "#1D4FB8", "S": "#3C8F1E"}


def subtitle_html(text_html, who):
    col = SUB_COL[who]
    layers = (f'<div class="l l1">{text_html}</div><div class="l l2">{text_html}</div>'
              f'<div class="l3">{text_html}</div>')
    return f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{SUB_W}px;height:{SUB_H}px;background:transparent;overflow:hidden}}
.box{{position:absolute;left:0;right:0;bottom:6px;display:flex;justify-content:center}}
.t{{position:relative;width:1340px;font-family:"Noto Sans JP",sans-serif;font-weight:900;font-size:62px;
  line-height:1.3;text-align:center;word-break:auto-phrase}}
.l{{position:absolute;inset:0}}
.l1{{-webkit-text-stroke:22px #111;color:#111}}
.l2{{-webkit-text-stroke:15px {col};color:{col}}}
.l3{{position:relative;color:#fff}}
.l3 .q{{color:#FFE600}}
</style></head><body><div class="box"><div class="t fit" data-maxh="160" data-minfs="40" lang="ja">{layers}</div></div></body></html>"""


def nameplate_html(who, active):
    if who == "M":
        name, role, color = "ミカタ", "証券マン", SUB_COL["M"]
    else:
        name, role, color = "ずんだもん", "就活生", SUB_COL["S"]
    bg = color if active else "#3A4660"
    return f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:320px;height:64px;background:transparent;overflow:hidden;font-family:"Noto Sans JP",sans-serif}}
.p{{position:absolute;left:0;right:0;top:6px;margin:auto;width:fit-content;background:{bg};color:#fff;border-radius:999px;padding:5px 22px;
  display:flex;align-items:baseline;gap:10px;border:3px solid #fff;box-shadow:0 4px 12px rgba(0,0,0,.35)}}
.n{{font-family:"Zen Kaku Gothic New";font-weight:900;font-size:27px;letter-spacing:1px}}
.r{{font-size:19px;font-weight:700;opacity:.95}}
</style></head><body><div class="p"><span class="n">{name}</span><span class="r">{role}</span></div></body></html>"""


def mark_html(emoji, size=120):
    """manga-style reaction marks (no emoji font)"""
    txt = {"❓": ("？", "#FFFFFF"), "❗": ("！", "#E60012"), "💡": ("！", "#FFE600")}
    if emoji in txt:
        ch, fill = txt[emoji]
        body = (f'<div class="t" style="-webkit-text-stroke:20px #111;color:#111">{ch}</div>'
                f'<div class="t" style="-webkit-text-stroke:10px #fff;color:#fff">{ch}</div>'
                f'<div class="t" style="color:{fill}">{ch}</div>')
        if fill == "#FFFFFF":
            body = (f'<div class="t" style="-webkit-text-stroke:20px #fff;color:#fff">{ch}</div>'
                    f'<div class="t" style="color:#111">{ch}</div>')
    elif emoji == "💦":
        drop = "M0,-46 C14,-18 26,-2 26,14 A26,26 0 0 1 -26,14 C-26,-2 -14,-18 0,-46Z"
        body = f"""<svg width="150" height="150" viewBox="-75 -75 150 150"><g stroke-linejoin="round">
<g transform="translate(-14,6) rotate(-18)"><path d="{drop}" fill="#111" stroke="#111" stroke-width="14"/><path d="{drop}" fill="#7CD0FF" stroke="#fff" stroke-width="6"/><ellipse cx="-9" cy="6" rx="5" ry="9" fill="#fff"/></g>
<g transform="translate(34,-26) rotate(14) scale(.62)"><path d="{drop}" fill="#111" stroke="#111" stroke-width="18"/><path d="{drop}" fill="#7CD0FF" stroke="#fff" stroke-width="8"/></g></g></svg>"""
    elif emoji == "💢":
        arcs = "".join(f'<path transform="rotate({r})" d="M-12,-50 Q-12,-12 -50,-12"/>' for r in (0, 90, 180, 270))
        body = f"""<svg width="150" height="150" viewBox="-75 -75 150 150" fill="none" stroke-linecap="round">
<g stroke="#111" stroke-width="26">{arcs}</g><g stroke="#fff" stroke-width="20">{arcs}</g><g stroke="#E8001C" stroke-width="12">{arcs}</g></svg>"""
    elif emoji == "✨":
        st = "M0,-50 Q7,-7 50,0 Q7,7 0,50 Q-7,7 -50,0 Q-7,-7 0,-50Z"
        body = f"""<svg width="150" height="150" viewBox="-75 -75 150 150" stroke-linejoin="round">
<g transform="translate(-8,8) scale(1.05)"><path d="{st}" fill="#111" stroke="#111" stroke-width="12"/><path d="{st}" fill="#FFE600" stroke="#fff" stroke-width="5"/></g>
<g transform="translate(42,-40) scale(.45)"><path d="{st}" fill="#111" stroke="#111" stroke-width="20"/><path d="{st}" fill="#FFE600" stroke="#fff" stroke-width="9"/></g>
<g transform="translate(-50,-42) scale(.3)"><path d="{st}" fill="#111" stroke="#111" stroke-width="26"/><path d="{st}" fill="#fff"/></g></svg>"""
    else:
        body = ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0;width:150px;height:150px;background:transparent;overflow:hidden}}
.w{{position:relative;width:150px;height:150px;transform:rotate(10deg)}}
.t{{position:absolute;inset:0;font-family:"Noto Sans JP";font-weight:900;font-size:118px;line-height:150px;text-align:center}}
svg{{position:absolute;inset:0}}
</style></head><body><div class="w">{body}</div></body></html>"""
