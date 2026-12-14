import json, urllib.request, urllib.parse, sys
sys.path.insert(0, ".")
import tts
from script import SCENES
def kana(t, spk):
    u = "http://127.0.0.1:50021/audio_query?" + urllib.parse.urlencode({"text": t, "speaker": spk})
    return json.loads(urllib.request.urlopen(urllib.request.Request(u, data=b"", method="POST")).read())["kana"]
i = 0
for si, sc in enumerate(SCENES):
    for ln in sc.get("lines", []):
        i += 1
        who, text = ln[0], ln[1]
        t = tts.to_tts(tts.strip_tags(text))
        print(f"[{si}:{i}] {who} {text}\n    {kana(t, 11 if who=='M' else 3)}")
