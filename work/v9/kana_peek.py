"""Show readings already synthesized for a deck (while TTS is still running).
usage: python3 kana_peek.py deck_words300 [chapter_no|all] [t|m|tm]"""
import sys, os, json, hashlib
deck, ch, what = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "all"), (sys.argv[3] if len(sys.argv) > 3 else "tm")
sys.argv = ["build.py", deck, "none"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B
old = set()
try:
    import deck_words as W
    old = {it["t"] for _, _, its in W.PARTS for it in its}
except Exception:
    pass
def look(text):
    tts = B.to_tts(text)
    key = hashlib.md5(f"{json.dumps(B.VOICE)}|{tts}".encode()).hexdigest()[:16]
    meta = os.path.join(B.WD, "audio", key + ".json")
    if not os.path.exists(meta):
        return tts, None
    return tts, json.load(open(meta))["kana"]
n = 0; pend = 0
for pi, (pn, pt, its) in enumerate(B.DECK.PARTS):
    for it in its:
        n += 1
        if ch != "all" and pi + 1 != int(ch):
            continue
        tag = "旧" if it["t"] in old else "新"
        if "t" in what:
            tts, k = look(it.get("t_say", it["t"]) + "。")
            if k is None: pend += 1; continue
            print(f"{n:3d}{tag} {it['t']}  [{tts}]  {k}")
        if "m" in what:
            tts, k = look(it.get("m_say", it["m"]))
            if k is None: pend += 1; continue
            print(f"      {k}")
print("pending:", pend)
