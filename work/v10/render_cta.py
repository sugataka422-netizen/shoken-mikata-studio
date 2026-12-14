"""Subscribe / like popup sprites -> png/cta/panel_{0,1,2}.png, png/cta/cursor.png"""
import json, os
os.makedirs("png/cta", exist_ok=True)
PW, PH = 860, 160
THUMB = ("M1 21h4V9H1v12zm22-11c0-1.1-.9-2-2-2h-6.31l.95-4.57.03-.32c0-.41-.17-.79-.44-1.06L14.17 1 "
         "7.59 7.59C7.22 7.95 7 8.45 7 9v10c0 1.1.9 2 2 2h9c.83 0 1.54-.5 1.84-1.22l3.02-7.05c.09-.23.14-.47.14-.73v-2z")


def panel(liked, subbed):
    tcol = "#065FD4" if liked else "#0F0F0F"
    like = (f'<div class="btn like" style="color:{tcol}"><svg viewBox="0 0 24 24" width="58" height="58"><path d="{THUMB}" fill="{tcol}"/></svg>'
            f'<span>高評価</span></div>')
    if subbed:
        sub = '<div class="btn sub on"><span>登録済み</span></div>'
    else:
        sub = '<div class="btn sub"><span>チャンネル登録</span></div>'
    return f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{PW}px;height:{PH}px;background:transparent;overflow:hidden}}
.wrap{{position:absolute;left:20px;top:20px;display:flex;gap:30px}}
.btn{{height:116px;border-radius:58px;display:flex;align-items:center;justify-content:center;gap:16px;
  font-family:"Noto Sans JP";font-weight:900;font-size:46px;border:6px solid #111;box-shadow:0 8px 0 rgba(0,0,0,.35)}}
.like{{width:300px;background:#fff}}
.sub{{width:470px;background:#FF0000;color:#fff;border-radius:18px}}
.sub.on{{background:#E5E5E5;color:#3A3A3A}}
</style></head><body><div class="wrap">{like}{sub}</div></body></html>"""


CURSOR = """<!doctype html><html><head><style>html,body{margin:0;width:90px;height:110px;background:transparent;overflow:hidden}</style></head><body>
<svg width="90" height="110" viewBox="0 0 90 110"><path d="M8 6 L8 84 L27 66 L40 96 L54 90 L41 61 L67 61 Z" fill="#fff" stroke="#111" stroke-width="6" stroke-linejoin="round"/></svg>
</body></html>"""

jobs = [{"html": panel(l, s), "out": f"png/cta/panel_{i}.png", "w": PW, "h": PH, "transparent": True}
        for i, (l, s) in enumerate(((False, False), (True, False), (True, True)))]
jobs.append({"html": CURSOR, "out": "png/cta/cursor.png", "w": 90, "h": 110, "transparent": True})

# countdown digits (thinking time) -> png/cd/{1..9}.png
os.makedirs("png/cd", exist_ok=True)
CD = """<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:300px;height:300px;background:transparent;overflow:hidden}}
.r{{position:absolute;left:40px;top:6px;width:220px;height:220px;border-radius:50%;border:9px solid #F4F4EE;
  background:rgba(20,40,32,.55);display:flex;align-items:center;justify-content:center;
  font-family:"Noto Sans JP";font-weight:900;font-size:150px;color:#FFE45C;line-height:1}}
.t{{position:absolute;left:0;right:0;top:238px;text-align:center;font-family:"Noto Sans JP";font-weight:900;font-size:36px;color:#F4F4EE}}
</style></head><body><div class="r"><span style="margin-top:-12px">{d}</span></div><div class="t">考えてね</div></body></html>"""
for d in range(1, 10):
    jobs.append({"html": CD.format(d=d), "out": f"png/cd/{d}.png", "w": 300, "h": 300, "transparent": True})
json.dump(jobs, open("html/jobs_cta.json", "w"), ensure_ascii=False)
