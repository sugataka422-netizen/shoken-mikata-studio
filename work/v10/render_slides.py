import json, re, os, sys
from script import SCENES
from slides import frame_html, subtitle_html, nameplate_html, mark_html, SUB_W, SUB_H
from tts import split_sentences, split_pages

os.makedirs("png/slides", exist_ok=True)
os.makedirs("png/slides_raw", exist_ok=True)
os.makedirs("png/subs", exist_ok=True)
os.makedirs("png/ui", exist_ok=True)
os.makedirs("png/marks", exist_ok=True)


def max_step(html):
    s = [int(x) for x in re.findall(r'data-s="(\d+)"', html)]
    return max(s) if s else 0


def sub_markup(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    if "「" in t or "」" in t:
        o, c = t.count("「"), t.count("」")
        if o > c:
            t = t + "」"  # visual close not needed; handled below
            t = t[:-1]
            t = re.sub(r"「([^」]*)$", r'<span class="q">「\1</span>', t)
        if c > o:
            t = re.sub(r"^([^「]*)」", r'<span class="q">\1」</span>', t, count=1)
        t = re.sub(r"「([^」<]*)」", r'<span class="q">「\1」</span>', t)
    t = re.sub(r"(?<![A-Za-z])GM(?![A-Za-z])", '<span class="gm">GM</span>', t)
    t = re.sub(r"(?<![A-Za-z])IB(?![A-Za-z])", '<span class="ib">IB</span>', t)
    t = re.sub(r"オープン", '<span class="op">オープン</span>', t)
    return t


def jobs_slides(only=None):
    jobs = []
    for si, sc in enumerate(SCENES):
        if only is not None and si not in only:
            continue
        ms = max_step(sc["html"])
        for st in range(ms + 1):
            html = frame_html(sc["ch"], sc["html"], sc.get("cls", sc.get("card_cls", "")), step=st, max_step=ms)
            jobs.append({"html": html, "out": f"png/slides_raw/s{si:02d}_{st}.png", "w": 1920, "h": 1080, "transparent": True})
    return jobs


def jobs_subs():
    jobs, index = [], {}
    n = 0
    for si, sc in enumerate(SCENES):
        for li, ln in enumerate(sc["lines"]):
            who, text, step = ln[:3]
            for sj, sent in enumerate(split_sentences(text)):
                for pj, page in enumerate(split_pages(sent)):
                    out = f"png/subs/p{si:02d}_{li:02d}_{sj}_{pj}.png"
                    jobs.append({"html": subtitle_html(sub_markup(page), who), "out": out, "w": SUB_W, "h": SUB_H,
                                 "transparent": True})
                    n += 1
    for who in ("M", "S"):
        for act in (1, 0):
            jobs.append({"html": nameplate_html(who, act), "out": f"png/ui/np_{who}_{act}.png", "w": 320, "h": 64,
                         "transparent": True})
    os.makedirs("png/marks", exist_ok=True)
    for e in "❓❗💦💢✨💡":
        jobs.append({"html": mark_html(e, 110), "out": f"png/marks/{ord(e):x}.png", "w": 150, "h": 150, "transparent": True})
    return jobs


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "preview":
        only = [int(x) for x in sys.argv[2].split(",")]
        jobs = jobs_slides(only)
    elif what == "slides":
        jobs = jobs_slides()
    else:
        jobs = jobs_subs()
    json.dump(jobs, open(f"html/jobs_{what}.json", "w"), ensure_ascii=False)
    print(len(jobs), "jobs")
