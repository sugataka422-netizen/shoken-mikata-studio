"""Vertical (1080x1920) slide builders for 証券マンのミカタ Shorts.
Layout: title block (y 0-560, rendered separately, crisp) / chalk content card (y 560-1130) /
subtitles (y ~1120-1350) / characters (bottom)."""
import re

W, H = 1080, 1920
CARD_TOP, CARD_H = 575, 545

CSS = r"""
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;overflow:hidden;background:transparent}
body{font-family:"Noto Sans JP",sans-serif;color:#F4F4EE;-webkit-font-smoothing:antialiased;font-weight:900}
.frame{position:relative;width:1080px;height:1920px}
.card{position:absolute;left:40px;top:%dpx;width:1000px;height:%dpx;padding:10px 20px;word-break:auto-phrase;
  display:flex;flex-direction:column;justify-content:center}
b,.y{color:#FFE45C}.r{color:#FF9090}.bl{color:#8CC8FF}.g{color:#A2E88F}.p{color:#E6AEF7}
.lab{align-self:center;font-size:46px;color:#fff;background:#E60012;border:4px solid #fff;padding:4px 26px;margin-bottom:26px;line-height:1.3}
/* big keyword */
.kw{display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.kw .main{font-size:88px;line-height:1.35;color:#fff}
.kw .sub{margin-top:22px;font-size:48px;line-height:1.45;color:#E8EEE9;font-weight:700}
.kw .tagb{margin-top:28px;font-size:46px;color:#FFE45C;border:5px solid #FFE45C;padding:6px 34px}
/* numbered list */
ul.l{list-style:none;display:flex;flex-direction:column;gap:24px}
ul.l li{display:flex;align-items:center;gap:22px;font-size:55px;line-height:1.3}
ul.l li .d{flex:none;width:76px;height:76px;border-radius:50%%;background:var(--c,#2A6FD6);color:#fff;font-size:42px;display:flex;align-items:center;justify-content:center}
ul.l li small{display:block;font-size:38px;font-weight:700;color:#D3DCD6;margin-top:2px;line-height:1.35}
ul.l li .x{flex:none;width:68px;height:68px;display:flex;align-items:center;justify-content:center;font-size:66px;color:#FF7A7A}
ul.l li .o{flex:none;width:68px;height:68px;display:flex;align-items:center;justify-content:center;font-size:62px;color:#A2E88F}
/* two boxes */
.two{display:flex;gap:26px}
.bx{flex:1;border:6px solid rgba(255,255,255,.85);border-radius:6px;padding:18px 12px;text-align:center}
.bx h3{font-size:86px;line-height:1.1}
.bx .en{font-size:29px;line-height:1.35;font-weight:700;color:#E8EEE9;margin:6px 0 16px}
.bx .kv{font-size:42px;line-height:1.5;text-align:left;white-space:nowrap}
.bx .kv span{display:inline-block;font-size:32px;color:#111;background:#FFE45C;padding:0 10px;margin-right:10px;border-radius:4px;vertical-align:4px}
.callout{margin-top:26px;border:5px solid #FFE45C;border-radius:6px;padding:14px 22px;font-size:50px;color:#FFE45C;text-align:center;line-height:1.35}
/* vertical chain */
.chain{display:flex;flex-direction:column;align-items:center;gap:6px}
.chain .n{font-size:57px;border:5px solid rgba(255,255,255,.85);border-radius:6px;padding:6px 30px;line-height:1.3;text-align:center}
.chain .a{font-size:38px;line-height:1;color:#FFE45C}
/* timeline */
.tl{display:flex;flex-direction:column;gap:18px}
.tl .row{display:flex;align-items:center;gap:22px}
.tl .k{flex:none;width:290px;text-align:center;font-size:44px;color:#fff;background:var(--c,#2A6FD6);border-radius:6px;padding:8px 0}
.tl .v{font-size:50px;line-height:1.3}
.small{font-size:31px;font-weight:700;color:#C3CDC7;text-align:center;margin-top:16px}
/* quiz */
.qbox{border:6px solid #fff;border-radius:6px;padding:26px 30px 22px;position:relative;margin-top:14px}
.qbox .qn{position:absolute;left:24px;top:-38px;font-size:46px;background:#E60012;border:4px solid #fff;color:#fff;padding:0 22px;line-height:1.45}
.qbox .qt{font-size:66px;line-height:1.4;text-align:center}
.qarea{position:relative;height:250px;margin-top:20px}
.qarea > *{position:absolute;inset:0;display:flex;align-items:center;justify-content:center}
.ox{gap:120px;font-size:150px;line-height:1}
.ox .maru{color:#FF9090}.ox .batsu{color:#8CC8FF}
.cd span{width:210px;height:210px;border-radius:50%%;border:9px solid #FFE45C;color:#FFE45C;font-size:150px;display:flex;align-items:center;justify-content:center;line-height:1}
.ans{justify-content:flex-start !important;gap:26px}
.ans .mk{flex:none;width:230px;height:230px;display:flex;align-items:center;justify-content:center;font-size:220px;line-height:1}
.ans .mk.o{color:#FF6B6B}.ans .mk.x{color:#6FB7FF}
.ans .ex{font-size:47px;line-height:1.45;font-weight:900}
.ans .ex .h{display:block;font-size:60px;color:#FFE45C;margin-bottom:6px}
/* formula */
.fm{font-size:60px;text-align:center;line-height:1.4;border:6px solid rgba(255,255,255,.85);border-radius:6px;padding:16px 10px}
.ov{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;text-align:center;line-height:1.3;color:#fff}
/* end card */
.end{display:flex;flex-direction:column;align-items:center;text-align:center}
.end .go{font-size:86px;color:#fff;line-height:1.2}
.end .ep{margin-top:26px;display:flex;align-items:center;gap:18px}
.end .ep .no{font-size:54px;color:#111;background:#FFE45C;border:5px solid #111;padding:0 18px;transform:rotate(-3deg);line-height:1.4}
.end .ep .t{font-size:54px;color:#FFE45C;line-height:1.35;text-align:left}
.end .arrow{margin-top:26px;font-size:50px;color:#fff;display:flex;flex-direction:column;align-items:center;gap:0}
.end .arrow .tri{font-size:140px;line-height:.9;color:#FFE45C}
""" % (CARD_TOP, CARD_H)


def state_css(step):
    css = ""
    for n in range(step + 1, 30):
        css += f'[data-s="{n}"]{{visibility:hidden}}'
    for n in range(0, 30):
        if n != step:
            css += f'[data-o="{n}"]{{visibility:hidden}}'
    for n in range(0, step + 1):
        css += f'[data-h="{n}"]{{visibility:hidden}}'
    return css


def frame_html(inner, step=0):
    return f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>{CSS}{state_css(step)}</style></head>
<body><div class="frame"><div class="card">{inner}</div></div></body></html>"""


def max_step(html):
    s = [int(x) for x in re.findall(r'data-[soh]="(\d+)"', html)]
    return max(s) if s else 0


# ---------------------------------------------------------------- title block (crisp, not chalk)
TITLE_H = 575


def title_html(band, l1, l2, badge=""):
    def mk(s):
        return re.sub(r"<y>(.*?)</y>", r'<span class="yy">\1</span>', s)
    bd = f'<div class="ep">{badge}</div>' if badge else ""
    return f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1080px;height:{TITLE_H}px;overflow:hidden;background:transparent}}
body{{font-family:"Noto Sans JP";font-weight:900;position:relative}}
.band{{position:absolute;left:0;right:0;top:132px;height:112px;background:#E60012;border-top:4px solid #fff;border-bottom:4px solid #fff;
  box-shadow:inset 0 -10px 0 #C4000F;display:flex;align-items:center;justify-content:center}}
.band span{{font-size:58px;color:#fff;-webkit-text-stroke:11px #111;paint-order:stroke fill;letter-spacing:2px;white-space:nowrap}}
.ep{{flex:none;margin-right:22px;background:#FFE600;border:6px solid #111;padding:0 16px;height:88px;display:flex;align-items:center;
  font-size:56px;color:#111;line-height:1;transform:rotate(-3deg);box-shadow:4px 4px 0 #111}}
.ln{{position:absolute;left:0;right:0;text-align:center;white-space:nowrap;line-height:1.1}}
.l1{{top:270px;font-size:104px;color:#fff;-webkit-text-stroke:16px #111;paint-order:stroke fill;
  filter:drop-shadow(4px 0 0 #E60012) drop-shadow(-4px 0 0 #E60012) drop-shadow(0 4px 0 #E60012) drop-shadow(0 -4px 0 #E60012)}}
.l2{{top:410px;font-size:112px;-webkit-text-stroke:16px #111;paint-order:stroke fill;color:#fff;
  filter:drop-shadow(4px 0 0 #E60012) drop-shadow(-4px 0 0 #E60012) drop-shadow(0 4px 0 #E60012) drop-shadow(0 -4px 0 #E60012)}}
.yy{{color:#FFE600}}
</style></head><body>
<div class="band">{bd}<span>{band}</span></div>
<div class="ln l1 fitw">{mk(l1)}</div>
<div class="ln l2 fitw">{mk(l2)}</div>
</body></html>"""


# ---------------------------------------------------------------- subtitles
SUB_W, SUB_H = 1040, 250
SUB_COL = {"M": "#1D4FB8", "S": "#3C8F1E"}


def subtitle_html(text_html, who):
    col = SUB_COL[who]
    layers = (f'<div class="l l1">{text_html}</div><div class="l l2">{text_html}</div>'
              f'<div class="l3">{text_html}</div>')
    return f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{SUB_W}px;height:{SUB_H}px;background:transparent;overflow:hidden}}
.box{{position:absolute;left:0;right:0;bottom:8px;display:flex;justify-content:center}}
.t{{position:relative;width:1000px;font-family:"Noto Sans JP",sans-serif;font-weight:900;font-size:66px;
  line-height:1.28;text-align:center;word-break:auto-phrase}}
.l{{position:absolute;inset:0}}
.l1{{-webkit-text-stroke:22px #111;color:#111}}
.l2{{-webkit-text-stroke:15px {col};color:{col}}}
.l3{{position:relative;color:#fff}}
.l3 .q{{color:#FFE600}}
</style></head><body><div class="box"><div class="t fit" data-maxh="176" data-minfs="44" lang="ja">{layers}</div></div></body></html>"""
