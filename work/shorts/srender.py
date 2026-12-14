"""Build render jobs for Shorts: slides (transparent), titles, subtitles. usage: python3 srender.py [ids...]"""
import json, os, re, sys
from sdata import SHORTS
from vslides import frame_html, max_step, title_html, subtitle_html, SUB_W, SUB_H, TITLE_H
from stts import split_sentences, split_pages

for d in ("png/slides_raw", "png/slides", "png/title", "png/subs", "html"):
    os.makedirs(d, exist_ok=True)


def sub_markup(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"「([^」<]*)」", r'<span class="q">「\1」</span>', t)
    return t


only = set(sys.argv[1:])
jobs = []
for sh in SHORTS:
    if only and sh["id"] not in only:
        continue
    jobs.append({"html": title_html(sh["band"], sh["t1"], sh["t2"], sh.get("badge", "")),
                 "out": f"png/title/{sh['id']}.png", "w": 1080, "h": TITLE_H, "transparent": True})
    for si, sc in enumerate(sh["scenes"]):
        ms = max_step(sc["html"])
        for st in range(ms + 1):
            jobs.append({"html": frame_html(sc["html"], st), "out": f"png/slides_raw/{sh['id']}_{si}_{st}.png",
                         "w": 1080, "h": 1920, "transparent": True})
        for li, ln in enumerate(sc["lines"]):
            who, text = ln[0], ln[1]
            if who == "T":
                continue
            for sj, sent in enumerate(split_sentences(text)):
                for pj, page in enumerate(split_pages(sent)):
                    jobs.append({"html": subtitle_html(sub_markup(page), who),
                                 "out": f"png/subs/{sh['id']}_{si:02d}_{li:02d}_{sj}_{pj}.png",
                                 "w": SUB_W, "h": SUB_H, "transparent": True})
json.dump(jobs, open("html/jobs.json", "w"), ensure_ascii=False)
print(len(jobs), "jobs")
