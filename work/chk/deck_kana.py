"""usage: python3 deck_kana.py DECK OUT.txt  (run inside v9) -> text / tts / VOICEVOX kana for every line of a QA deck"""
import sys, os, json, urllib.request, urllib.parse
deck, outp = sys.argv[1], sys.argv[2]
sys.argv = ["build.py", deck, "none"]
sys.path.insert(0, os.getcwd())
import build as B
def kana(t):
    u = B.ENGINE + "/audio_query?" + urllib.parse.urlencode({"text": t, "speaker": 11})
    return json.load(urllib.request.urlopen(urllib.request.Request(u, method="POST")))["kana"]
L = []
def add(tag, s):
    t = B.to_tts(s)
    L.append(f"[{tag}] {s}\n    tts: {t}\n    kana: {kana(t)}")
for s in B.DECK.INTRO + B.DECK.MID + B.DECK.OUTRO:
    add("talk", s)
n = 0
for pn, pt, its in B.DECK.PARTS:
    add("part", f"{pn}、{pt}")
    for it in its:
        n += 1
        add(f"Q{n}", it.get("q_say", it["q"]))
        add(f"A{n}", it.get("a_say", it["a"]) + "。")
        add(f"E{n}", it.get("ex_say", it["ex"]))
open(outp, "w").write("\n".join(L) + "\n")
print(n, "questions;", len(L), "lines ->", outp)
