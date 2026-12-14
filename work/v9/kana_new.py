import sys, os, json, hashlib
chs=[int(x) for x in sys.argv[2].split(",")]; what=sys.argv[3] if len(sys.argv)>3 else "tm"
deck=sys.argv[1]
sys.argv=["build.py",deck,"none"]; sys.path.insert(0,".")
import build as B
import deck_words as W
old={it["t"] for _,_,its in W.PARTS for it in its}
def look(text):
    tts=B.to_tts(text); key=hashlib.md5(f"{json.dumps(B.VOICE)}|{tts}".encode()).hexdigest()[:16]
    m=os.path.join(B.WD,"audio",key+".json")
    return tts,(json.load(open(m))["kana"] if os.path.exists(m) else None)
n=0; pend=0
for pi,(pn,pt,its) in enumerate(B.DECK.PARTS):
    for it in its:
        n+=1
        if pi+1 not in chs: continue
        new = it["t"] not in old
        if "t" in what:
            tts,k=look(it.get("t_say",it["t"])+"。")
            if k is None: pend+=1
            else: print(f"{n:3d}{'新' if new else '旧'} {it['t']} [{tts}] {k}")
        if "m" in what and new:
            tts,k=look(it.get("m_say",it["m"]))
            if k is None: pend+=1
            else: print(f"    {tts}\n      {k}")
print("pending",pend)
