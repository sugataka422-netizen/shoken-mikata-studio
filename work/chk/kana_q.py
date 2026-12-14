"""usage: python3 kana_q.py SPEAKER 'text1' 'text2' ... -> VOICEVOX kana for each"""
import sys, json, urllib.request, urllib.parse
sp = sys.argv[1]
for t in sys.argv[2:]:
    u = "http://127.0.0.1:50021/audio_query?" + urllib.parse.urlencode({"text": t, "speaker": sp})
    q = json.load(urllib.request.urlopen(urllib.request.Request(u, method="POST")))
    print(t, "\n  ->", q["kana"])
