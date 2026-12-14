import json, re, urllib.request, urllib.parse, sys
sys.path.insert(0, ".")
import script as SC
lines = [ln[1] for sc in SC.SCENES for ln in sc.get("lines", [])]
def kana(t):
    u = "http://127.0.0.1:50021/audio_query?" + urllib.parse.urlencode({"text": t, "speaker": 11})
    return json.loads(urllib.request.urlopen(urllib.request.Request(u, data=b"", method="POST")).read())["kana"]
def clean(t):
    for a, b in [("○×","マルバツ"),("○","マル"),("×","バツ")]:
        t = t.replace(a, b)
    return t
skip = {"○×","○","×"}
for a, b in SC.YOMI:
    if a in skip: continue
    ex = next((l for l in lines if a in l), None)
    if ex is None:
        print(f"## {a}: not used"); continue
    # shorten around the term
    i = ex.index(a); s = max(0, ex.rfind("、", 0, i) + 1); e = ex.find("。", i); e = len(ex) if e < 0 else e + 1
    seg = clean(ex[s:e])
    k1 = kana(seg); k2 = kana(seg.replace(a, b))
    print(f"## {a} -> {b}\n  漢字: {k1}\n  かな: {k2}")
