"""前の版と新しい版の投稿スケジュールで、予約ずみ（12/17まで）の行・本文が同じか確かめる"""
import re, sys
old, new = open(sys.argv[1]).read(), open(sys.argv[2]).read()
def rows(t):
    return [l for l in t.splitlines() if l.startswith("| ✅ ")]
ro, rn = rows(old), rows(new)
print("予約ずみの行:", len(ro), "→", len(rn), "同じ" if ro == rn else "ちがう")
if ro != rn:
    for a, b in zip(ro, rn):
        if a != b: print(" -", a, "\n +", b)
def blocks(t, level):
    parts = re.split(rf"\n(?={level} )", t)
    return {p.split("\n", 1)[0]: p for p in parts if p.startswith(level + " ")}
# ショートの本文（#### 番号. 日時 `ファイル`）
bo, bn = blocks(old, "####"), blocks(new, "####")
bad = 0
for k, v in bo.items():
    m = re.match(r"#### \d+\. (12/1[3-7])", k)
    if not m: continue
    if k not in bn or bn[k].strip() != v.strip():
        bad += 1; print(" ショートの本文がちがう:", k)
print("予約ずみショートの本文:", sum(1 for k in bo if re.match(r"#### \d+\. 12/1[3-7]", k)), "本中", bad, "本ちがう")
# 本編の本文（### 第N回　日時 公開）
lo, ln = blocks(old, "###"), blocks(new, "###")
badl = 0
for k, v in lo.items():
    if not re.match(r"### 第[0-5]回　12/1[3-7]", k): continue
    if k not in ln or ln[k].strip() != v.strip():
        badl += 1; print(" 本編の本文がちがう:", k)
print("予約ずみ本編の本文:", sum(1 for k in lo if re.match(r"### 第[0-5]回　12/1[3-7]", k)), "本中", badl, "本ちがう")
# 12/18以降の本編（第6回〜第12回）も本文は同じはず
badm = [k for k, v in lo.items() if re.match(r"### 第([6-9]|1[0-2])回", k) and (k not in ln or ln[k].strip() != v.strip())]
print("第6回〜第12回の本文:", "同じ" if not badm else f"ちがう {badm}")
