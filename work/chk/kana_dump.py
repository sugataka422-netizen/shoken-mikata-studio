import json, sys, urllib.request, urllib.parse, re
sys.path.insert(0, ".")
import script as SC
from tts import to_tts, strip_tags
out = []
for i, sc in enumerate(SC.SCENES):
    for ln in sc.get("lines", []):
        t = to_tts(strip_tags(ln[1]))
        sp = 11 if ln[0] == "M" else 3
        u = "http://127.0.0.1:50021/audio_query?" + urllib.parse.urlencode({"text": t, "speaker": sp})
        k = json.loads(urllib.request.urlopen(urllib.request.Request(u, data=b"", method="POST")).read())["kana"]
        out.append(f"[{i}] {ln[0]}: {ln[1]}\n    {k}")
open(sys.argv[1], "w", encoding="utf-8").write("\n".join(out))
print(len(out))
