"""Video #12 script: 証券外務員とは？一種と二種のちがい・試験のしくみ・勉強の進め方
line: (speaker, text, step[, opts]) ; M=ミカタ(解説・証券マン), S=ずんだもん(受験生)
No mention of the GM offer; ミカタ's title is 証券マン; no investment advice; no made-up personal stories. Facts as of 2026-12
(exam format etc. checked on the 日本証券業協会 pages).
"""
import re
from slides import head

TITLE = "証券外務員とは？一種と二種のちがい・試験のしくみ・勉強の進め方"

CHAPTER_NAMES = {
    0: "オープニング",
    1: "第1章 外務員ってなに？",
    2: "第2章 一種と二種のちがい",
    3: "第3章 試験のしくみ（問題数・配点・合格ライン）",
    4: "第4章 出題範囲",
    5: "第5章 勉強の進め方",
    6: "まとめ",
}

BLUE, RED, GREEN, GOLD = "#1E6FD9", "#D64545", "#2E9E5B", "#E0A11B"
C_O, C_X = "#FF7A7A", "#6CB8FF"   # ○ = red, × = blue


def mk(ans, size="big"):
    c = C_O if ans else C_X
    return f'<div class="mk {size} {"o" if ans else "x"}" style="--mc:{c};border-color:{c}"></div>'


def ul_n(items, start=1, color="#0B2545", steps=None, size=None):
    lis = ""
    for i, t in enumerate(items):
        ds = f' data-s="{steps[i]}"' if steps else ""
        st = f' style="font-size:{size}px"' if size else ""
        lis += f'<li{ds}{st}><span class="dot">{start + i}</span><span>{t}</span></li>'
    return f'<ul class="list" style="--c:{color}">{lis}</ul>'


def kv(rows, color, ksize=34, vsize=42, kw_=240, gap=34, kpad=12):
    """rows: (step, key, value)"""
    return "".join(f'<div class="kv" data-s="{s}" style="--c:{color};margin-bottom:{gap}px;align-items:center">'
                   f'<div class="k" style="width:{kw_}px;font-size:{ksize}px;padding:{kpad}px 0">{k}</div>'
                   f'<div class="v" style="font-size:{vsize}px;padding-top:0">{v}</div></div>' for s, k, v in rows)


def part(no, rng, title):
    return dict(kind="section", cls="sec",
                html=f'<div class="sec-inner"><div class="n">第{no}部</div><div class="t">{rng}</div>'
                     f'<div class="s">{title}</div><div class="bar"></div></div>',
                lines=[], hold=2.6)


def chap(no, title, sub):
    return dict(kind="section", cls="sec",
                html=f'<div class="sec-inner"><div class="n">第{no}章</div><div class="t">{title}</div>'
                     f'<div class="s">{sub}</div><div class="bar"></div></div>',
                lines=[], hold=2.4)


def spoken(text):
    s = re.sub(r"<[^>]+>", "", text)
    s = s.replace("（", "、").replace("）", "、").replace("、、", "、").replace("、。", "。")
    return s


QS = []  # (n, ans, zunda_correct)


def question(ch, n, cat, text, ans, point, basis, guess, z, rest, say=None, wait=5):
    """guess: ずんだもん's line (speaker S) ; z: whether ずんだもん got it right ; rest: lines after the reveal"""
    QS.append((n, ans, z))
    html = (f'<div class="qh"><span class="qn">第{n}問</span><span class="qc">{cat}</span><span class="qp">{n} / 30</span></div>'
            f'<div class="qt"><div class="in fit" data-maxh="250" data-minfs="44">{text}</div></div>'
            f'<div class="qa"><div class="choice s0only">{mk(True, "sm")}{mk(False, "sm")}</div>'
            f'<div class="ans" data-s="1"><div class="st"><div class="sl">正解</div>{mk(ans)}</div>'
            f'<div class="exp"><div class="lab">根拠：{basis}</div>'
            f'<div class="pt fit" data-maxh="186" data-minfs="31">{point}</div></div></div></div>')
    g = guess if isinstance(guess, tuple) else ("S", guess, 0)
    lines = [("M", f"第{n}問。{say or spoken(text)}", 0, f"wait:{wait}"), g]
    lines += [(w, t, 1, *o) for (w, t, *o) in rest]
    return dict(ch=ch, html=html, lines=lines)


def answers(ch, a, b, label, zscore, lines, extra=""):
    cells = "".join(f'<div class="ag"><span class="n">第{n}問</span>{mk(ans, "xs")}</div>'
                    for (n, ans, z) in QS[a - 1:b])
    html = (head("", label) + f'<div class="ag-wrap">{cells}</div>'
            f'<div class="zs" data-s="1">ずんだもん：<b>{zscore}</b>{extra}</div>')
    return dict(ch=ch, html=html, lines=lines)


R = "正解は、マル。"
W = "正解は、バツ。"

SCENES = [
    # ---------------- 0: OPENING ----------------
    dict(ch=0, html='''<div class="hero">
  <div class="tag">第12回　証券外務員</div>
  <div class="big2" style="font-size:96px">証券外務員って何？</div>
  <div class="big" style="color:#FFE45C;font-size:132px">一種と二種のちがい</div>
  <div class="sub">試験のしくみ ／ 出題範囲 ／ 勉強の進め方</div>
  <div class="badge">これから勉強する人は、ここから</div></div>''',
         lines=[
             ("S", "ミカタ…。模試を3回もやったのに、ボク、大変なことに気づいてしまったのだ…。", 0, "ヘロヘロ"),
             ("M", "どうしたの？", 0),
             ("S", "そもそも、外務員って何なのか、よくわかってないのだ！", 0, "💦"),
             ("M", "そこから！？", 0, "se:pashi"),
             ("M", "でも、大事なところだね。今日は、外務員とは何か、一種と二種のちがい、試験のしくみ、それから勉強の進め方まで、最初から話していくよ。", 0),
             ("M", "これから外務員の勉強を始める人は、まずこの動画から見てね。", 0),
             ("S", "入口の動画なのだ！チャンネル登録しておけば、このあとの一問一答や模試も、見逃さないのだ！", 0, "jump cta"),
             ("M", "入口から、もう宣伝してるね。", 0, "se:pashi"),
         ]),
    dict(ch=0, html=head("", "今日の内容") + '<div style="margin-top:6px">' +
         ul_n(["外務員ってなに？", "一種と二種のちがい", "試験のしくみ<small>（問題数・配点・合格ライン）</small>", "出題範囲",
               "勉強の進め方<small>（このチャンネルの使い方）</small>"],
              1, "#0B2545", steps=[1, 1, 2, 2, 3], size=46).replace('style="--c:', 'style="gap:30px;--c:', 1) + '</div>',
         lines=[
             ("M", "今日の内容は、この5つ。まず、外務員ってなに？という話と、一種と二種のちがい。", 1),
             ("M", "次に、試験のしくみと、出題範囲。", 2),
             ("M", "最後に、勉強の進め方と、このチャンネルの動画の使い方を話すよ。", 3),
             ("S", "全部聞いたら、ボクも外務員博士なのだ！", 3, "jump ✨"),
             ("M", "博士じゃなくて、まずは合格をめざそうね。", 3),
         ]),

    # ---------------- 1: 外務員ってなに？ ----------------
    dict(ch=1, **chap(1, "外務員ってなに？", "お客さまに、金融商品をすすめる人")),
    dict(ch=1, html='''<div class="kw"><div class="lab">外務員とは</div>
<div class="main">証券会社などで、お客さまに<br><b>金融商品の売買をすすめたり</b>、<br><b>注文を受けたり</b>する人</div>
<div class="tagb" data-s="1">お店の中でも、電話でも、外務員</div></div>''',
         lines=[
             ("S", "外務員って、名前からすると、外で働く人なのだ？外回りの営業、みたいな？", 0, "❓"),
             ("M", "名前だけ見ると、そう思うよね。でも外務員は、証券会社などで、お客さまに株や投資信託などの売買をすすめたり、注文を受けたりする人のことなんだ。", 0),
             ("M", "だから、お店の中でお客さまに商品をすすめる人も、電話で注文を受ける人も、みんな外務員。外にいるかどうかは、関係ないよ。", 1),
             ("S", "外にいなくても、外務員…。ずんだ餅なのに、ずんだが入ってないくらいの衝撃なのだ。", 1, "💦"),
             ("M", "それは、だいぶちがう気がするけど…。", 1, "se:pashi"),
         ]),
    dict(ch=1, html=head("", "外務員の仕事には「登録」が必要") + '<div style="margin-top:10px">' +
         kv([(1, "だれが", "証券会社などが、外務員の仕事をする社員を登録する"),
             (2, "どこに", "日本証券業協会の「外務員登録原簿」"),
             (3, "条件", "外務員資格試験に合格していること など")], BLUE, ksize=38, vsize=40, kw_=200, gap=34) +
         '<div class="callout" data-s="4" style="justify-content:center">登録されていないと、外務員の仕事はできない</div></div>',
         lines=[
             ("M", "外務員の仕事をするには、登録が必要なんだ。証券会社などは、外務員の仕事をする社員を、登録しないといけない。", 1),
             ("M", "登録先は、日本証券業協会の、外務員登録原簿というリストだよ。", 2),
             ("M", "そして、その登録の条件の一つが、外務員資格試験に合格していること。", 3),
             ("S", "つまり、試験に受からないと、お客さまに株をすすめられないのだ…！", 4, "💡"),
             ("M", "そういうこと。だから、証券会社に入る人は、入社の前や、入ってすぐのころに、外務員の試験を受けることが多いんだ。", 4),
             ("S", "だから、みんな入社前から、必死に勉強してるのだ！", 4),
         ]),

    # ---------------- 2: 一種と二種のちがい ----------------
    dict(ch=2, **chap(2, "一種と二種のちがい", "できる仕事の範囲")),
    dict(ch=2, card_cls="focus", html=head("", "一種と二種のちがい") + '''
<table class="cmp" style="font-size:36px;margin:0 auto;width:1500px">
<tr><th></th><th>二種外務員</th><th>一種外務員</th></tr>''' + "".join(
        f'<tr data-s="{s}"><td class="k">{k}</td><td>{a}</td><td>{b}</td></tr>' for s, k, a, b in [
            (1, "あつかえる", "株式の現物取引・債券・<br>投資信託 など", "外務員の仕事<br><b>すべて</b>"),
            (2, "あつかえない", "信用取引・デリバティブ取引・<br>レバレッジ型の投資信託 など", "なし"),
            (3, "位置づけ", "基本の資格", "<b>上級</b>の資格"),
        ]) + '</table>',
         lines=[
             ("S", "一種と二種なら、二種のほうが、数字が大きいから強いのだ！", 0, "jump"),
             ("M", "それが、逆なんだ。上の資格は、一種のほう。", 0, "se:pashi"),
             ("M", "二種外務員は、株式の現物取引や、債券、投資信託などを、あつかえる。", 1),
             ("M", "でも、株式の信用取引や、デリバティブ取引、レバレッジ型の投資信託などは、あつかえないんだ。", 2),
             ("M", "一種外務員は、それもふくめて、外務員の仕事を全部できる。一種は、二種の上級の資格だよ。", 3),
             ("S", "じゃあ、最初から一種を受ければいいのだ！", 3, "jump"),
             ("M", "一種は、範囲が広くて、問題数も多いんだ。だから、まず二種から受けることが多いよ。受ける順番は、会社から案内されることも多いから、その案内に合わせてね。", 3),
         ]),
    dict(ch=2, html='''<div class="kw"><div class="lab">ポイント</div>
<div class="main">信用取引やデリバティブの基本は、<br><b>二種の試験にも出る</b></div>
<div class="tagb" data-s="1">仕事でできるかどうか ≠ 試験に出るかどうか</div></div>''',
         lines=[
             ("M", "ひとつ、注意してほしいことがあるよ。二種は、信用取引やデリバティブ取引をあつかえないけど、その基本的なしくみは、二種の試験にも出るんだ。", 0),
             ("S", "あつかえないのに、出るのだ！？", 0, "💦"),
             ("M", "うん。仕事でできるかどうかと、試験に出るかどうかは、別なんだ。第10回の単語帳にも、信用取引の用語を入れてあるよ。", 1),
         ]),

    # ---------------- 3: 試験のしくみ ----------------
    dict(ch=3, **chap(3, "試験のしくみ", "問題数・配点・合格ライン")),
    dict(ch=3, html=head("", "二種外務員資格試験") + '<div style="margin-top:6px">' +
         kv([(1, "受け方", "会場のパソコンで受ける試験（CBT）"),
             (2, "問題数", "70問<small style='font-size:32px;color:#BFD3C9'>（○×方式 50問 ＋ 五肢選択方式 20問）</small>"),
             (3, "時間", "2時間"),
             (4, "合格", "300点満点中 <b style='color:#FFE45C'>210点以上</b>（7割）")], BLUE, ksize=38, vsize=42, kw_=200, gap=30) + '</div>',
         lines=[
             ("M", "ここからは、二種外務員の試験のしくみを見ていこう。試験は、会場のパソコンで受ける、CBTという形だよ。", 1),
             ("M", "問題は、全部で70問。マルかバツかを答える問題が50問と、5つの中から選ぶ、五肢選択の問題が20問。", 2),
             ("M", "試験時間は、2時間。", 3),
             ("S", "70問を2時間…。1問あたり、1分半以上あるのだ。", 3),
             ("M", "そうだね。見直しの時間も、残しておきたいね。", 3),
             ("M", "そして、合格ラインは、300点満点のうち、210点以上。7割だよ。", 4),
         ]),
    dict(ch=3, html=head("", "配点がカギ") + '''<div class="row" style="gap:40px;margin-top:6px">
<div class="col box" data-s="1"><h3>○×方式</h3><p style="font-size:46px;line-height:1.5">50問 × 2点<br>＝ <b style="color:#FFE45C;font-size:66px">100点</b></p></div>
<div class="col box" data-s="2" style="border-color:#FFE45C"><h3>五肢選択方式</h3><p style="font-size:46px;line-height:1.5">20問 × 10点<br>＝ <b style="color:#FFE45C;font-size:66px">200点</b></p><p style="font-size:28px;color:#D3DCD6">※2つ選ぶ問題は、1つ5点</p></div>
</div><div class="callout" data-s="3" style="justify-content:center">五肢選択だけで、点数の3分の2</div>''',
         lines=[
             ("M", "ここで大事なのが、配点。マルバツの問題は、1問2点。50問で、100点。", 1),
             ("M", "五肢選択の問題は、1問10点。20問で、200点。2つ選ぶ問題は、1つ5点になるよ。", 2),
             ("S", "えっ、五肢選択は、1問でマルバツの5問分なのだ！？", 2, "💦"),
             ("M", "そう。五肢選択だけで、点数の3分の2。だから、ここを落とさないのが大事なんだ。", 3),
             ("S", "マルバツを全部正解しても100点だから…、五肢選択も11問とらないと、合格できないのだ…！", 3, "💡"),
             ("M", "計算が速いね。その計算力、本番でも使ってね。", 3),
         ]),
    dict(ch=3, html=head("", "あわせて覚えておきたいこと") + '<div style="margin-top:6px">' +
         kv([(1, "一種", "100問（○×方式 70問 ＋ 五肢選択方式 30問）<br>2時間40分・440点満点中 308点以上（7割）"),
             (2, "不合格のとき", "受験日から30日間は、次の試験を受けられない")], RED, ksize=38, vsize=38, kw_=260, gap=40) +
         '<div class="callout" data-s="3" style="justify-content:center">申込みの方法や受験料は、日本証券業協会の案内で確認</div></div>',
         lines=[
             ("M", "ちなみに、一種の試験は、100問で、2時間40分。合格ラインは、440点満点のうち、308点以上。こちらも7割だね。", 1),
             ("M", "それから、不合格だった場合は、受験日から30日間は、次の試験を受けられないんだ。", 2),
             ("S", "30日も待つのだ…。そのあいだに、ずんだ餅が30個食べられるのだ。", 2, "ヘロヘロ"),
             ("M", "その30日は、勉強にあてようね。", 2, "se:pashi"),
             ("M", "申し込みの方法や受験料は、変わることもあるから、日本証券業協会の案内で確認してね。会社を通して受ける場合は、会社の案内に合わせよう。", 3),
         ]),
    dict(ch=3, html='''<div class="kw"><div class="lab">ここまでのおさらい</div>
<div class="main">二種は <b>70問・2時間</b><br><b>210点</b>（7割）で合格</div>
<div class="tagb" data-s="1">五肢選択（1問10点）を落とさない</div></div>''',
         lines=[
             ("S", "ここまでで、半分なのだ！ここで高評価を押して、ひと休みするのだ！", 0, "jump cta"),
             ("M", "休憩のついでに押してもらえると、うれしいな。", 0),
             ("M", "おさらいすると、二種は、70問を2時間で解いて、210点以上で合格。点数の3分の2は、五肢選択だよ。", 1),
         ]),

    # ---------------- 4: 出題範囲 ----------------
    dict(ch=4, **chap(4, "出題範囲", "大きく分けて3つ")),
    dict(ch=4, html=head("", "二種の出題範囲") + '''<div class="row" style="gap:30px;margin-top:4px">
<div class="col box" data-s="1"><h3 style="color:#8CC8FF">法令・諸規則</h3><p>金融商品取引法<br>勧誘・販売のルール<br>協会・取引所のルール</p></div>
<div class="col box" data-s="2"><h3 style="color:#FF9090">商品業務</h3><p>株式業務<br>債券業務<br>投資信託・投資法人<br>付随業務</p></div>
<div class="col box" data-s="3"><h3 style="color:#A2E88F">関連科目</h3><p>証券市場の基礎知識<br>株式会社法・財務諸表<br>証券税制・経済<br>セールス業務</p></div>
</div>''',
         lines=[
             ("M", "次は、出題範囲。二種の試験は、大きく分けて、3つの分野から出るよ。", 0),
             ("M", "1つ目は、法令・諸規則。金融商品取引法や、お客さまに商品をすすめるときのルール、協会や取引所のルールだね。", 1),
             ("M", "2つ目は、商品業務。株式、債券、投資信託や投資法人、それから付随業務。", 2),
             ("M", "3つ目は、関連科目。証券市場の基礎知識や、株式会社法、財務諸表、証券税制、経済のしくみ、セールス業務まで、はばひろく出るよ。", 3),
             ("S", "範囲が広すぎて、ずんだ餅の種類より多いのだ…。", 3, "ヘロヘロ"),
             ("M", "大丈夫。分野ごとに、順番にやっていけばいいよ。", 3),
         ]),
    dict(ch=4, html='''<div class="kw"><div class="lab">教科書</div>
<div class="main">日本証券業協会の<br><b>「外務員必携」</b></div>
<div class="tagb" data-s="1">試験は、この内容をもとに出る</div></div>''',
         lines=[
             ("M", "それから、日本証券業協会が出している、外務員必携という教科書があるんだ。", 0),
             ("M", "二種の試験は、この外務員必携の内容をもとに出題されるよ。会社で用意してもらえることもあるから、手元にある人は、勉強の土台にしてね。", 1),
             ("S", "辞書みたいに、分厚いのだ…。", 1, "💦"),
             ("M", "だから、いきなり最初から全部読むより、問題を解きながら、まちがえたところを読むのがおすすめだよ。", 1),
         ]),

    # ---------------- 5: 勉強の進め方 ----------------
    dict(ch=5, **chap(5, "勉強の進め方", "このチャンネルの使い方")),
    dict(ch=5, html=head("", "おすすめの進め方") + '<div style="margin-top:6px">' +
         ul_n(["単語帳で、用語の意味をつかむ", "一問一答で、範囲を1周する", "模試で、○×の引っかけに慣れる", "まちがえた所と計算問題を、くり返す"],
              1, "#0B2545", steps=[1, 2, 3, 4], size=48).replace('style="--c:', 'style="gap:40px;--c:', 1) + '</div>',
         lines=[
             ("M", "最後は、勉強の進め方。おすすめは、この4つのステップだよ。", 0),
             ("M", "1つ目は、単語帳で、用語の意味をつかむこと。問題文の言葉がわからないと、解説も頭に入らないからね。", 1),
             ("M", "2つ目は、一問一答で、範囲をひととおり1周すること。最初は、まちがえても気にしなくていいよ。", 2),
             ("M", "3つ目は、模試。マルバツの問題は、言葉を一つだけ入れかえた引っかけが多いから、本番の形で慣れておこう。", 3),
             ("M", "4つ目は、まちがえた所と、計算問題を、くり返すこと。ここで、点数がいちばん伸びるよ。", 4),
             ("S", "まちがえた所を、くり返す…。ボクの模試の点数が、20問、22問、21問で、ずっと横ばいなのは、そのせいなのだ！", 4, "💡"),
             ("M", "気づけて、えらい。次は伸ばそうね。", 4),
         ]),
    dict(ch=5, card_cls="focus", html=head("", "計算問題は、パターンで覚える") + '''
<table class="cmp" style="font-size:36px;margin:0 auto;width:1500px">''' + "".join(
        f'<tr data-s="{s}"><td class="k" style="width:280px">{k}</td><td style="text-align:left;padding-left:28px">{v}</td><td style="width:330px">{w}</td></tr>'
        for s, k, v, w in [
            (1, "株式", "PER・PBR・配当利回り", "第4回 模試②"),
            (2, "債券", "利回り・経過利子", "第11回 模試③"),
            (3, "投資信託", "基準価額・解約したときの代金", "第8回 一問一答"),
        ]) + '</table><div class="callout" data-s="4" style="justify-content:center">公式の形を覚えて、数字を入れかえて解く</div>',
         lines=[
             ("M", "計算問題は、出るパターンが、だいたい決まっているよ。", 0),
             ("M", "株式なら、PERやPBR、配当利回り。", 1),
             ("M", "債券なら、利回りと経過利子。", 2),
             ("M", "投資信託なら、基準価額や、解約したときの代金。", 3),
             ("M", "公式の形を覚えてしまえば、あとは数字を入れかえるだけ。このチャンネルの模試や一問一答にも、計算問題を入れてあるよ。", 4),
             ("S", "公式は、おでこじゃなくて、ノートに書くのだ！", 4, "jump"),
             ("M", "前回のこと、ちゃんと覚えてたね。", 4),
         ]),
    dict(ch=5, html=head("", "このチャンネルの外務員シリーズ") + '<div style="margin-top:4px">' +
         kv([(1, "① 単語帳", "第6回 頻出用語100語 → 第10回 必修用語300"),
             (2, "② 一問一答", "第5回 株式／第7回 債券／第8回 投資信託／第9回 法令"),
             (3, "③ 模試", "第3回 法令・諸規則／第4回 株式業務／第11回 債券業務")], GREEN, ksize=36, vsize=38, kw_=240, gap=34) +
         '<div class="callout" data-s="4" style="justify-content:center">問題はすべてオリジナルの想定問題。リンクは概要欄に</div></div>',
         lines=[
             ("M", "このチャンネルの外務員の動画は、この順番で使うのがおすすめ。まずは、単語帳。100語の版と、300語の版があるよ。", 1),
             ("M", "次に、一問一答。株式、債券、投資信託、法令の4本を、聞き流しでくり返せる。", 2),
             ("M", "そして、模試。マルバツ30問で、本番に近い形で、腕だめしができるよ。", 3),
             ("M", "問題は、全部オリジナルの想定問題。リンクは、概要欄にまとめておくね。", 4),
             ("S", "全部見たら、ボクも合格まちがいなしなのだ！", 4, "jump ✨"),
             ("M", "見るだけじゃなくて、ちゃんと解いてね。", 4, "se:pashi"),
         ]),

    # ---------------- 6: まとめ ----------------
    dict(ch=6, card_cls="focus", html=head("", "まとめ") + '''
<table class="cmp" style="font-size:34px;margin:-6px auto 0;width:1560px">''' + "".join(
        f'<tr data-s="{s}"><td class="k" style="width:250px">{k}</td><td style="text-align:left;padding-left:24px">{v}</td></tr>'
        for s, k, v in [
            (1, "外務員", "お客さまに金融商品をすすめたり、注文を受けたりする人。<b>登録</b>が必要"),
            (2, "一種と二種", "二種＝株式の現物・債券・投資信託など／一種＝<b>すべて</b>"),
            (3, "二種の試験", "<b>70問・2時間</b>・300点満点中 <b>210点以上</b>で合格"),
            (3, "配点", "○×は1問2点、五肢選択は<b>1問10点</b>"),
            (4, "勉強の順番", "単語帳 → 一問一答 → 模試 → まちがえた所と計算問題"),
        ]) + '</table>',
         lines=[
             ("M", "最後に、今日のまとめ。外務員は、お客さまに金融商品をすすめたり、注文を受けたりする人で、登録が必要。", 1),
             ("M", "二種は、株式の現物や、債券、投資信託など。一種は、外務員の仕事を全部できる。", 2),
             ("M", "二種の試験は、70問を2時間。210点以上で合格。五肢選択は1問10点だから、落とさないようにしよう。", 3),
             ("M", "勉強は、単語帳、一問一答、模試の順番で進めて、まちがえた所と計算問題をくり返す。", 4),
             ("S", "この画面は、スクショしておくのだ！", 4, "💡"),
         ]),
    dict(ch=6, end=True, html='''
<div style="position:absolute;top:0;right:76px;text-align:right;font-size:21px;line-height:1.55;color:#C3CDC7;font-weight:500;word-break:keep-all">音声：VOICEVOX:玄野武宏 ／ VOICEVOX:ずんだもん<br>立ち絵：東北ずん子・ずんだもんプロジェクト ／ VirVox Project<br>※2026年12月時点の内容です。受験の前に、日本証券業協会の最新の案内も確認してください。</div>
<div class="head"><span class="ttl">次に見てほしい動画</span></div>
<div class="row" style="gap:50px;align-items:flex-start;margin-top:-6px">
 <div style="width:860px;display:flex;flex-direction:column;gap:16px">
  <div class="box" style="padding:14px 26px"><span style="font-size:36px;font-weight:900"><span style="color:#FFE45C">第6回</span>　単語帳 頻出用語100語</span></div>
  <div class="box" style="padding:14px 26px"><span style="font-size:36px;font-weight:900"><span style="color:#FFE45C">第5回</span>　株式業務 一問一答50問</span></div>
  <div class="box" style="padding:14px 26px"><span style="font-size:36px;font-weight:900"><span style="color:#FFE45C">第3回</span>　模試① 法令・諸規則 ○×30問</span></div>
  <div class="callout" style="margin-top:8px;font-size:32px">コメントで教えてね：試験はいつ受ける予定？</div>
 </div>
 <div class="col" style="display:flex;flex-direction:column;gap:20px">
  <div style="height:190px;border:4px dashed rgba(255,255,255,.55);display:flex;align-items:center;justify-content:center;font-size:30px;color:#D3DCD6;font-weight:700">おすすめ動画</div>
  <div style="height:190px;border:4px dashed rgba(255,255,255,.55);display:flex;align-items:center;justify-content:center;font-size:30px;color:#D3DCD6;font-weight:700">チャンネル登録はこちら</div>
 </div>
</div>''',
         lines=[
             ("M", "これから勉強を始める人は、まずは第6回の単語帳から、見てみてね。", 0),
             ("M", "この動画が役に立ったと思ったら、高評価とチャンネル登録をよろしくね。試験をいつ受ける予定か、コメントで教えてね。", 0, "cta"),
             ("S", "ボクは、今日から毎晩、一問一答を聞きながら寝るのだ！", 0, "jump"),
             ("M", "また3問目で、寝ないようにね。それじゃあ、また次の動画で！", 0, "se:pashi"),
             ("S", "またねなのだ！", 0, "jump"),
         ], tail=6.0),
]
assert all(not sc["lines"] for sc in SCENES if sc.get("kind") == "section")

# TTS reading fixes (display text -> spoken text); every entry is checked with audio_query before use
YOMI = [
    ("○×", "マルバツ"), ("○", "マル"), ("×", "バツ"),
    ("日本証券業協会", "にほん証券業協会"),
]
