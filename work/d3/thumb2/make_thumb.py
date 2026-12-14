# 新人ずんだもん 第3話 サムネ（2コマ＋下の大文字）
import random, json, os, sys
VAR=sys.argv[1] if len(sys.argv)>1 else 'A'
random.seed(7)
HERE=os.path.dirname(os.path.abspath(__file__))
conf=[]
cols=['#FF3B6B','#2E8CFF','#22C55E','#FFB800','#A855F7','#FF7A00','#00C2D1']
for i in range(34):
    x=random.randint(8,480); y=random.randint(90,460)
    if 60<x<330 and 120<y<470: 
        if random.random()<0.75: continue
    w=random.choice([10,12,14,16]); h=random.choice([20,24,28])
    conf.append(f'<i class="cf" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;background:{random.choice(cols)};transform:rotate({random.randint(-70,70)}deg)"></i>')
stars=[(380,96,46),(30,200,34),(452,300,30),(330,62,24),(40,380,26)]
st=''.join(f'<i class="st" style="left:{x}px;top:{y}px;width:{s}px;height:{s}px"></i>' for x,y,s in stars)
# 右コマの汗
sw=[(736,170,38,54,-20),(522,206,32,46,18),(748,236,24,34,-12)]
sws=''.join(f'<i class="sw" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;transform:rotate({r}deg)"></i>' for x,y,w,h,r in sw)
def tail(x,y,d,big=34,small=22):
    # d: L=左向き, D=下向き ; (x,y)=吹き出しのふちの付け根
    if d=='L':
        b=f'<i class="tl" style="left:{x-big}px;top:{y-big//2}px;width:{big+6}px;height:{big}px;background:#111;clip-path:polygon(100% 0,0 50%,100% 100%);z-index:3"></i>'
        w=f'<i class="tl" style="left:{x-big+9}px;top:{y-small//2}px;width:{big}px;height:{small}px;background:#fff;clip-path:polygon(100% 0,0 50%,100% 100%);z-index:6"></i>'
    else:
        b=f'<i class="tl" style="left:{x-big//2}px;top:{y-6}px;width:{big}px;height:{big+6}px;background:#111;clip-path:polygon(0 0,100% 0,50% 100%);z-index:3"></i>'
        w=f'<i class="tl" style="left:{x-small//2}px;top:{y-9}px;width:{small}px;height:{big-2}px;background:#fff;clip-path:polygon(0 0,100% 0,50% 100%);z-index:6"></i>'
    return b+w
tails=tail(338,262,'L')+tail(774,290,'L')+tail(1062,210,'D')
MAIN=('<div class="main"><div class="a" style="font-size:108px">お客さまに</div><div class="b"><span style="font-size:108px">言ってはダメ</span></div></div>' if VAR=='A' else '<div class="main"><div class="a" style="font-size:104px">新人がやらかした</div><div class="b"><span style="font-size:104px">一言</span></div></div>')
html=f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1280px;height:720px;overflow:hidden}}
body{{position:relative;font-family:"Noto Sans JP";font-weight:900;background:#111}}
.p{{position:absolute;top:0;height:474px;overflow:hidden}}
.p1{{left:0;width:496px;background:
  radial-gradient(circle at 42% 52%,#FFFFFF 0,#FFF6C8 18%,rgba(255,240,170,0) 52%),
  repeating-conic-gradient(from 0deg at 42% 52%,#FFE45C 0deg 8deg,#FFC81E 8deg 16deg)}}
.p2{{left:502px;width:778px;background:
  radial-gradient(ellipse at 40% 60%,#5B5FA8 0,#34386E 40%,#16182F 100%)}}
.p2::before{{content:"";position:absolute;inset:0;background:repeating-linear-gradient(90deg,rgba(255,255,255,.06) 0 3px,transparent 3px 26px)}}
.cf{{position:absolute;border-radius:2px;box-shadow:0 0 0 2px rgba(0,0,0,.15)}}
.st{{position:absolute;background:#FFFFFF;clip-path:polygon(50% 0,61% 39%,100% 50%,61% 61%,50% 100%,39% 61%,0 50%,39% 39%);filter:drop-shadow(0 0 4px #FFB800)}}
.ch{{position:absolute}}
.out{{filter:drop-shadow(3px 0 0 #fff) drop-shadow(-3px 0 0 #fff) drop-shadow(0 3px 0 #fff) drop-shadow(0 -3px 0 #fff)}}
.gl{{position:absolute;-webkit-mask-image:url(zunda.png);-webkit-mask-size:100% 100%;mask-image:url(zunda.png);mask-size:100% 100%}}
.gl .sh{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(28,18,110,.80) 0%,rgba(28,18,110,.62) 20%,rgba(28,18,110,.25) 29%,rgba(28,18,110,0) 34%)}}
.gl .ln{{position:absolute;inset:0;background:repeating-linear-gradient(90deg,rgba(8,6,50,.85) 0 5px,transparent 5px 15px);
  -webkit-mask-image:linear-gradient(180deg,#000 0%,#000 19%,transparent 31%);mask-image:linear-gradient(180deg,#000 0%,#000 19%,transparent 31%)}}
.tab{{position:absolute;top:12px;background:#FFE600;color:#111;font-size:44px;line-height:1;padding:9px 18px 11px;border:5px solid #111;box-shadow:5px 5px 0 rgba(0,0,0,.35);z-index:5}}
.arw{{position:absolute;left:432px;top:186px;width:140px;height:120px;z-index:6;filter:drop-shadow(0 0 0 #111) drop-shadow(4px 0 0 #111) drop-shadow(-4px 0 0 #111) drop-shadow(0 4px 0 #111) drop-shadow(0 -4px 0 #111) drop-shadow(5px 6px 0 rgba(0,0,0,.4))}}
.arw i{{position:absolute;inset:0;background:#FFFFFF;clip-path:polygon(0 28%,52% 28%,52% 0,100% 50%,52% 100%,52% 72%,0 72%)}}
.arw b{{position:absolute;left:9px;top:12px;right:13px;bottom:12px;background:#E60012;clip-path:polygon(0 28%,52% 28%,52% 0,100% 50%,52% 100%,52% 72%,0 72%)}}
.bub{{position:absolute;background:#FFFFFF;color:#111;border:5px solid #111;border-radius:28px;z-index:4;box-shadow:4px 5px 0 rgba(0,0,0,.3)}}
.bub.v{{writing-mode:vertical-rl;text-orientation:upright;line-height:1.12;padding:20px 14px;letter-spacing:-1px}}
.bub .r{{color:#E60012}}
.tl{{position:absolute}}
.sfx{{position:absolute;writing-mode:vertical-rl;text-orientation:upright;font-size:40px;line-height:1;color:#C9B8FF;-webkit-text-stroke:8px #111;paint-order:stroke fill;letter-spacing:-4px;z-index:5;transform:rotate(-4deg)}}
.srch{{position:absolute;left:716px;top:16px;width:550px;height:78px;background:#FFFFFF;border:5px solid #111;border-radius:40px;display:flex;align-items:center;padding-left:68px;font-size:44px;color:#111;z-index:5;box-shadow:4px 5px 0 rgba(0,0,0,.4)}}
.srch .mg{{position:absolute;left:20px;top:17px;width:30px;height:30px;border:6px solid #555;border-radius:50%}}
.srch .mg::after{{content:"";position:absolute;left:22px;top:24px;width:7px;height:17px;background:#555;transform:rotate(-45deg);border-radius:3px}}
.srch .cur{{display:inline-block;width:4px;height:46px;background:#2E8CFF;margin-left:4px}}
.sw{{position:absolute;background:#8FD3FF;border:4px solid #111;border-radius:50% 50% 50% 50% / 62% 62% 38% 38%;z-index:4}}
.sw::after{{content:"";position:absolute;left:22%;top:20%;width:24%;height:28%;background:#fff;border-radius:50%}}
.paper{{position:absolute;left:520px;top:330px;width:236px;height:132px;background:#FFFDF6;border:5px solid #111;border-radius:8px;transform:rotate(-6deg);z-index:5;box-shadow:5px 6px 0 rgba(0,0,0,.4);padding:8px 14px}}
.paper .l1{{font-size:24px;color:#555;line-height:1.1;letter-spacing:-1px}}
.paper .l2{{font-size:82px;color:#E60012;line-height:1;margin-top:6px;-webkit-text-stroke:3px #111;paint-order:stroke fill}}
.paper .l2 small{{font-size:40px;color:#333;-webkit-text-stroke:0;margin-left:2px}}
.stamp{{position:absolute;left:600px;top:350px;width:120px;height:120px;border:10px solid #E60012;border-radius:50%;color:#E60012;font-size:54px;display:flex;align-items:center;justify-content:center;transform:rotate(-16deg);z-index:6;background:rgba(255,255,255,.88);letter-spacing:-1px}}
.band{{position:absolute;left:0;top:480px;width:1280px;height:240px;background:
  radial-gradient(ellipse at 50% 58%,rgba(230,0,18,.55) 0,rgba(120,0,10,.25) 45%,rgba(0,0,0,0) 75%),linear-gradient(180deg,#1A0003,#070707)}}
.badge{{position:absolute;left:18px;top:446px;display:flex;transform:rotate(-3deg);z-index:8;box-shadow:5px 6px 0 rgba(0,0,0,.45)}}
.badge .s{{background:#1E8C3A;color:#fff;font-size:40px;line-height:1;padding:10px 16px 12px;border:5px solid #111;border-right:none}}
.badge .e{{background:#E60012;color:#fff;font-size:44px;line-height:1;padding:8px 16px 10px;border:5px solid #111}}
.main{{position:absolute;left:0;width:1280px;top:536px;display:flex;justify-content:center;align-items:center;gap:6px;white-space:nowrap;z-index:7}}
.main .a{{font-size:118px;line-height:1;color:#FFFFFF;-webkit-text-stroke:18px #111;paint-order:stroke fill;filter:drop-shadow(0 0 14px rgba(255,40,40,.9))}}
.main .b{{background:#FFFFFF;border:7px solid #111;border-radius:14px;padding:6px 14px 10px;transform:rotate(2.5deg);box-shadow:0 0 22px rgba(255,40,40,.9)}}
.main .b span{{font-size:116px;line-height:1;color:#E60012;-webkit-text-stroke:10px #111;paint-order:stroke fill}}
</style></head><body>
<div class="p p1">{''.join(conf)}{st}
  <img class="ch" src="zunda.png" style="left:51px;top:68px;height:640px">
</div>
<div class="p p2">
  <img class="ch out" src="zunda.png" style="left:9px;top:122px;height:594px">
  <img class="ch" src="zunda_gloom.png" style="left:9px;top:122px;height:594px">
  <img class="ch out" src="kurono.png" style="left:491px;top:214px;height:468px">
</div>
{sws}
<div class="tab" style="left:14px">はじめての練習</div>
<div class="tab" style="left:516px">その結果</div>
<div class="arw"><i></i><b></b></div>
<div class="bub v" style="left:336px;top:96px;font-size:44px"><span class="r">絶対</span><br>上がるのだ！</div>
<div class="bub v" style="left:772px;top:114px;font-size:42px">ボク<br>アウトなのだ…？</div>
<div class="bub" style="left:984px;top:100px;font-size:38px;line-height:1.15;padding:10px 20px;text-align:center">それ<br><span class="r">言っちゃダメ</span></div>
{tails}
<div class="sfx" style="left:914px;top:262px;font-size:44px">ズーン…</div>
<div class="stamp">NG</div>
<div class="band"></div>
<div class="badge"><div class="s">新人ずんだもん</div><div class="e">第3話</div></div>
{MAIN}
</body></html>'''
open(os.path.join(HERE,f'thumb_{VAR}.html'),'w').write(html)
json.dump([{"file":os.path.join(HERE,f'thumb_{VAR}.html'),"out":os.path.join(HERE,f'thumbnail_{VAR}.png'),"w":1280,"h":720}],open(os.path.join(HERE,f'job_{VAR}.json'),'w'))
print('ok')
