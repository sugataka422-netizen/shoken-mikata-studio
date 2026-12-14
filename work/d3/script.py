"""新人ずんだもん 第3話 script: お客さまに言ってはいけない一言（ドラマ・フィクション）
line: (speaker, text, step[, opts]) ; M=ミカタ(先輩の証券マン), S=ずんだもん(えだまめ証券の内定者)
Fiction: えだまめ証券 is made up. No real company names; no made-up "real" experiences (ミカタ only says general things,
hedged: 会社・部署によってちがう); no investment advice; no "ブラック" labelling.
"""
import re
from slides import head

TITLE = "証券マンがお客さまに言ってはいけない一言とは？新人がやらかした結果"

CHAPTER_NAMES = {
    0: "オープニング（本番の結果と、はじめての練習）",
    1: "NG① 「絶対に上がる」",
    2: "NG② 「損したら払う」",
    3: "NG③ 「買えばプレゼント」",
    4: "NG④ 「だれにでもおすすめ」",
    5: "ラスト（番外編と、2回目の練習）",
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



# ---------- drama helpers ----------
def scap(text):
    return f'<div class="scap"><span>{text}</span></div>'


def anote(items, title="ずんだもんの 不安ノート", sub="", width=None):
    """items: list of dict(t=text, ck=step|None, tri=step|None, stk=step|None, hl=step|None, new=bool, s=step|None)"""
    lis = ""
    for i, it in enumerate(items):
        n = it.get("n", "①②③④⑤⑥⑦⑧"[i])
        ck = f'<span class="ck" data-s="{it["ck"]}"></span>' if it.get("ck") is not None else ""
        if it.get("ck") == 0:
            ck = '<span class="ck"></span>'
        tri = f'<span class="tri" data-s="{it["tri"]}">△</span>' if it.get("tri") is not None else ""
        stk = ""
        if it.get("stk") is not None:
            stk = '<span class="stk"></span>' if it["stk"] == 0 else f'<span class="stk" data-s="{it["stk"]}"></span>'
        tx = it["t"]
        if it.get("hl") is not None:
            tx = f'<span class="hl">{tx}</span>' if it["hl"] == 0 else tx
        ds = f' data-s="{it["s"]}"' if it.get("s") else ""
        cls = ' class="new"' if it.get("new") else ""
        lis += (f'<li{cls}{ds}><span class="num">{n}</span><span class="cb">{ck}{tri}</span>'
                f'<span class="tx">{tx}{stk}</span></li>')
    w = f' style="width:{width}px"' if width else ""
    subh = f'<div class="ttl2">{sub}</div>' if sub else ""
    return f'<div class="anote"{w}><div class="tape">{title}</div>{subh}<ol>{lis}</ol></div>'


def fchap(no, title, sub):
    return dict(kind="section", cls="sec",
                html=f'<div class="sec-inner"><div class="n">不安{no}</div><div class="t">{title}</div>'
                     f'<div class="s">{sub}</div><div class="bar"></div></div>',
                lines=[], hold=2.4)
# ---------- ep3 helpers ----------
NOTE4_EP2 = ["内定は取り消し？", "すぐ受け直せる？", "合格まで、仕事はどうなる？", "どうすれば受かる？"]
NG4 = ["「この株は、絶対に上がるのだ！」", "「損したら、ボクが払うのだ！」", "「買えば、ずんだ餅つきなのだ！」", "「だれにでも、おすすめなのだ！」"]
SUB = "お客さまに言おうと思ってた一言"
FIC = '<div class="fic">※この動画はフィクションです。登場する会社・人物は架空のものです。</div>'


def ng_note(done, hl=None, stk_s=None, new=None, compact=False):
    """ずんだもんの不安ノート（第3話）: the first `done` lines are crossed out (NG). hl: index highlighted now;
    stk_s: (index, step) to cross out at that step"""
    items = []
    for i, t in enumerate(NG4):
        it = dict(t=t)
        if i < done:
            it["stk"] = 0
        if stk_s and stk_s[0] == i:
            it["stk"] = stk_s[1]
        if hl == i:
            it["hl"] = 0
        items.append(it)
    if new:
        items.append(dict(t=new, new=True, s=1))
    h = anote(items, sub=SUB)
    return h.replace('class="anote"', 'class="anote compact"') if compact else h


def ngchap(no, title, sub):
    return dict(kind="section", cls="sec",
                html=f'<div class="sec-inner"><div class="n">言ってはいけない{no}</div><div class="t">{title}</div>'
                     f'<div class="s">{sub}</div><div class="bar"></div></div>',
                lines=[], hold=2.4)


def say_card(lab, main, tag, tag_s=1):
    return (f'<div class="kw"><div class="lab">{lab}</div><div class="main">{main}</div>'
            f'<div class="tagb" data-s="{tag_s}">{tag}</div></div>')


SCENES = [
    # ---------------- 0: OPENING ----------------
    dict(ch=0, html=scap("1月　本番の結果") + '<div style="margin-top:40px">' +
         '<div class="res big"><div class="rh"><span class="t1">外務員資格試験（二種）</span><span class="t2">本番</span></div>'
         '<div class="rw"><span class="a">受験した人</span><span class="b">ずんだもん</span><span class="c"></span></div>'
         '<div class="rw"><span class="a">合格ライン</span><span class="b">300点中 210点以上</span><span class="c"></span></div>'
         '<div class="tot"><span class="a">結果</span></div>'
         '<div class="stamp ok" data-s="1">合格</div></div></div>' + FIC,
         lines=[
             ("S", "ミカタ…。本番の結果が、出たのだ…。", 0, "ヒソヒソ"),
             ("M", "うん。…どうだった？", 0),
             ("S", "…合格なのだーっ！", 1, "jump ✨"),
             ("M", "おめでとう！五肢選択の作戦、効いたね。", 1),
             ("S", "五肢選択は、1問10点！もう、寝言でも言えるのだ！", 1, "jump"),
             ("M", "寝言で言ってたら、ちょっと心配だけどね。", 1, "se:pashi"),
         ]),
    dict(ch=0, html=say_card("お客さまと話す練習（ミカタ＝お客さま役）",
                             "「この株、買おうか<br>迷ってるんですけど…」",
                             "ずんだもん「絶対に上がるのだ！損したら、ボクが払うのだ！」"),
         lines=[
             ("M", "じゃあ、約束どおり、次はお客さまと話す練習をしよう。ボクが、お客さま役をやるね。", 0),
             ("S", "まかせるのだ！ボク、しゃべるのは得意なのだ！", 0, "jump"),
             ("M", "この株、買おうか迷ってるんですけど…。", 0),
             ("S", "大丈夫なのだ！この株は、絶対に上がるのだ！もし損したら、ボクが払うのだ！", 1, "jump ✨"),
             ("M", "はい、ストップ。今の一言、二つともアウト。", 1, "se:pashi"),
             ("S", "えっ！？お客さまを、安心させたかったのに…！", 1, "❓ shake"),
         ]),
    dict(ch=0, html='''<div class="hero">
  <div class="tag">新人ずんだもん　第3話</div>
  <div class="big2" style="font-size:104px">お客さまに</div>
  <div class="big" style="color:#FFE45C;font-size:150px">言ってはいけない一言</div>
  <div class="sub">練習で、いきなりやらかしたのだ…</div>''' + FIC + '</div>',
         lines=[
             ("M", "証券会社には、お客さまに言ってはいけない一言があるんだ。法律や、ルールで決まっているものもあるよ。", 0),
             ("S", "法律…！？ボク、つかまっちゃうのだ…！？", 0, "💦 shake"),
             ("M", "練習だから、大丈夫。今日のうちに、全部覚えちゃおう。", 0),
         ]),
    dict(ch=0, html=anote([dict(t=t, ck=0, stk=0) if i else dict(t=t, tri=0) for i, t in enumerate(NOTE4_EP2)] +
                          [dict(t="お客さまに言ってはいけない一言…？", new=True)], sub="前回のあらすじ").replace('class="anote"', 'class="anote compact"'),
         lines=[
             ("M", "前回は、模試で120点だったずんだもんが、配点を知って作戦を立てて、2回目の模試で218点。", 0),
             ("S", "そして、本番で合格したのだ！", 0, "✨"),
             ("M", "そのかわり、ノートに新しい不安が、ふえたんだったね。", 0),
         ]),
    dict(ch=0, html=anote([dict(t=t, s=1) for t in NG4], sub=SUB),
         lines=[
             ("S", "じつは、お客さまに言おうと思ってた一言を、ノートに書いてきたのだ。", 1, "✨"),
             ("M", "どれどれ…。", 1),
             ("M", "…うん。4つとも、言ってはいけない一言だね。", 1),
             ("S", "ぜ、全部なのだ…！？", 1, "❗ shake"),
             ("M", "一つずつ、なぜだめなのかを確かめよう。ルールは2026年12月時点の、一般的な話だよ。くわしくは、会社の研修でも、しっかり教わるからね。", 1),
             ("S", "ボクの成長を見届けたい人は、チャンネル登録をよろしくなのだ！", 1, "jump cta"),
             ("M", "うん、それは、言っていい一言だね。", 1),
         ]),

    # ---------------- 1: 絶対に上がる ----------------
    dict(ch=1, **ngchap("①", "「絶対に上がります」", "断定的判断の提供")),
    dict(ch=1, html=head("", "言ってはいけない①") + '<div style="margin-top:20px">' +
         kv([(1, "NG", "「この株は、<b>絶対に上がります</b>」"),
             (2, "なぜ？", "株の値段がどうなるかは、<b>だれにもわからない</b>"),
             (3, "ルール", "<b>断定的判断の提供</b>の禁止（金融商品取引法）")], RED, ksize=38, vsize=42, kw_=200, gap=40) + '</div>',
         lines=[
             ("M", "まずは一つ目。この株は、絶対に上がります。", 1),
             ("S", "でも、ボク、本当に上がると思ったのだ…。", 1),
             ("M", "思うのは自由。でも、株の値段がこれからどうなるかは、だれにもわからないよね。", 2),
             ("M", "わからないことを、確実みたいに言ってすすめるのは、断定的判断の提供といって、金融商品取引法で禁止されているんだ。", 3),
             ("S", "ボクの、ずんだ餅占いでも、だめなのだ？", 3, "❓"),
             ("M", "占いは、もっとだめ。", 3, "se:pashi"),
         ]),
    dict(ch=1, html=say_card("言いかえるなら",
                             "「値上がりも、値下がりも<br>あります。<b>リスク</b>もご説明しますね」",
                             "いいことだけじゃなく、リスクも伝える"),
         lines=[
             ("M", "言うなら、こう。値上がりすることも、値下がりすることもあります。リスクについても、ご説明しますね。", 0),
             ("S", "いいことだけじゃなくて、こわいことも、言うのだ…？", 0, "❓"),
             ("M", "そう。リスクをきちんと伝えるのも、証券マンの大事な仕事なんだ。契約の前には、リスクや手数料が書かれた書面も、お渡しするよ。", 1),
             ("S", "わかったのだ。絶対は、絶対に言わないのだ！", 1, "jump"),
             ("M", "…その絶対は、いい絶対だね。", 1),
         ]),
    dict(ch=1, html=ng_note(0, hl=0, stk_s=(0, 1)),
         lines=[
             ("S", "一つ目の一言は…。", 0),
             ("S", "ボツなのだ。線を引くのだ。", 1, "ヘロヘロ"),
         ]),

    # ---------------- 2: 損したら払う ----------------
    dict(ch=2, **ngchap("②", "「損したら払います」", "損失補てん")),
    dict(ch=2, html=head("", "言ってはいけない②") + '<div style="margin-top:20px">' +
         kv([(1, "NG", "「損したら、<b>穴うめします</b>」"),
             (2, "ルール", "<b>損失補てん</b>は禁止（金融商品取引法）"),
             (3, "注意", "お客さまに<b>頼まれても</b>だめ。お客さまが<b>求める</b>のもだめ")], RED, ksize=38, vsize=42, kw_=200, gap=40) + '</div>',
         lines=[
             ("M", "二つ目。損したら、ボクが払う。", 1),
             ("M", "お客さまの損を穴うめすることを、損失補てんというんだ。これも、法律で禁止されているよ。", 2),
             ("S", "ボクのおこづかいから払っても、だめなのだ？", 2, "❓"),
             ("M", "だめ。会社のお金でも、自分のお金でも、だめ。穴うめを約束するのも、実際に穴うめするのも、禁止なんだ。", 2),
             ("S", "じゃあ、お客さまのほうから、損したら払ってほしいって頼まれたら…？", 3),
             ("M", "それでも、だめ。お客さまのほうから求めることも、禁止されているんだ。", 3),
             ("S", "お客さまにも、ルールがあるのだ…！", 3, "❗"),
             ("M", "損を穴うめしてもらえる人と、そうでない人がいたら、市場が公平じゃなくなるからね。", 3),
         ]),
    dict(ch=2, html=say_card("頼まれたら",
                             "「申し訳ありません。<br>損失の<b>穴うめは、できない</b>んです」",
                             "ルールなので、あいまいにしないで、きっぱり伝える"),
         lines=[
             ("M", "頼まれたら、こう言おう。申し訳ありません。損失の穴うめは、法律で、できないんです。", 0),
             ("S", "きっぱり、なのだ。", 1, "💡"),
             ("M", "あいまいにすると、あとで、もっとこまるからね。", 1),
         ]),
    dict(ch=2, html=ng_note(1, hl=1, stk_s=(1, 1)),
         lines=[
             ("S", "二つ目の一言も…。", 0),
             ("S", "ボツなのだ…。ボクの決めゼリフが、どんどん消えていくのだ…。", 1, "なみだめ"),
         ]),

    # ---------------- 3: 買えばプレゼント ----------------
    dict(ch=3, **ngchap("③", "「買えばプレゼント」", "特別の利益の提供")),
    dict(ch=3, html=head("", "言ってはいけない③") + '<div style="margin-top:20px">' +
         kv([(1, "NG", "「買ってくれたら、<b>特別に〇〇</b>します」"),
             (2, "ルール", "<b>特別の利益の提供</b>を約束してすすめるのは禁止"),
             (3, "なぜ？", "商品の<b>中身</b>ではなく、<b>おまけ</b>で決めてしまう")], RED, ksize=38, vsize=42, kw_=200, gap=40) + '</div>',
         lines=[
             ("S", "三つ目は、自信があるのだ！買ってくれたら、ずんだ餅をつけるのだ！", 1, "jump"),
             ("M", "それも、アウト。", 1, "se:pashi"),
             ("M", "特別な利益をあげると約束して、すすめることは、禁止されているんだ。", 2),
             ("M", "お客さまが、商品の中身じゃなくて、おまけで決めちゃうからね。", 3),
             ("S", "ずんだ餅は、そんなに強い武器なのだ…？", 3, "❓"),
             ("M", "そこじゃないよ。", 3, "se:pashi"),
             ("M", "お客さまに選んでもらうのは、商品の中身。わかりやすい説明で、勝負しよう。", 3),
         ]),
    dict(ch=3, html=say_card("ちょっと休けい",
                             "「チャンネル登録したら、<br><b>絶対に</b>損はさせないのだ！」",
                             "登録は無料。ずんだ餅はないけど、よろしくね"),
         lines=[
             ("S", "じゃあ、これはいいのだ？チャンネル登録したら、絶対に、損はさせないのだ！", 0, "jump cta"),
             ("M", "…絶対、が入ってるね。", 0),
             ("S", "あっ…！", 0, "❗ shake"),
             ("M", "まあ、チャンネル登録は無料だから、損はしないけどね。", 1),
             ("S", "高評価も、ずんだ餅はつかないけど、よろしくなのだ！", 1, "jump cta"),
             ("M", "それは、正しい言い方だね。", 1),
         ]),
    dict(ch=3, html=ng_note(2, hl=2, stk_s=(2, 1)),
         lines=[
             ("S", "三つ目の一言も…。", 0),
             ("S", "ボツなのだ…。ずんだ餅作戦が…。", 1, "なみだめ"),
             ("M", "作戦にしないでね。", 1),
         ]),

    # ---------------- 4: だれにでもおすすめ ----------------
    dict(ch=4, **ngchap("④", "「だれにでもおすすめ」", "適合性の原則")),
    dict(ch=4, html=head("", "言ってはいけない④") + '<div style="margin-top:20px">' +
         kv([(1, "NG", "「<b>だれにでも</b>、おすすめです」"),
             (2, "ルール", "<b>適合性の原則</b>：知識・経験・財産・目的に合わないすすめ方はだめ"),
             (3, "とくに", "ご高齢のお客さまには<b>ていねいに</b>（協会のガイドラインでは75歳以上が目安）")], RED, ksize=38, vsize=40, kw_=200, gap=36) + '</div>',
         lines=[
             ("S", "四つ目は、大丈夫なのだ。いい商品なら、だれにでもおすすめなのだ！おじいちゃんにも、学生さんにも！", 1, "jump"),
             ("M", "そこが、落とし穴なんだ。", 1),
             ("M", "お客さまの知識や経験、財産の状況、投資の目的に合わないすすめ方は、してはいけない。これを、適合性の原則というよ。", 2),
             ("S", "いい商品でも、その人に合うとは、かぎらないのだ…？", 2, "💡"),
             ("M", "そう。たとえば、投資がはじめての人に、しくみのむずかしい商品をすすめるのは、合わないかもしれないよね。", 2),
             ("M", "ご高齢のお客さまには、とくにていねいに。協会のガイドラインでは、75歳以上が、慎重な対応の目安になっているよ。", 3),
             ("S", "おじいちゃんには、ゆっくり、ていねいに、なのだ。", 3),
         ]),
    dict(ch=4, html=say_card("だから、まずは",
                             "すすめる前に、<b>聞く</b>",
                             "投資の経験・目的・お金の状況を聞いてから、すすめる"),
         lines=[
             ("M", "だから、すすめる前に、まずは聞くんだ。投資の経験や、目的、お金の状況。", 0),
             ("M", "証券会社では、こうした情報を顧客カードに記録して、すすめ方に生かしているよ。", 1),
             ("S", "しゃべるのが得意なボクは、聞くのも得意になるのだ！", 1, "jump"),
             ("M", "いいね。いい証券マンは、聞き上手なんだ。", 1),
         ]),
    dict(ch=4, html=ng_note(3, hl=3, stk_s=(3, 1)),
         lines=[
             ("S", "四つ目の一言も…。", 0),
             ("S", "ボツなのだ…。ボクの決めゼリフ、全部消えちゃったのだ…。", 1, "なみだめ sink"),
             ("M", "大丈夫。言いかえは、もう全部わかってるでしょ。", 1),
         ]),

    # ---------------- 5: LAST ----------------
    dict(ch=5, html=say_card("番外編",
                             "「ここだけの話…」",
                             "公表前の大事な情報を伝えてすすめるのは、禁止"),
         lines=[
             ("S", "じゃあ、最後に。ここだけの話、っていうのは、言ってもいいのだ？お客さまが、よろこびそうなのだ。", 0, "❓"),
             ("M", "中身によるけど、気をつけてほしいのが、会社の、まだ公表されていない大事な情報。", 1),
             ("M", "そういう情報を知って売買すると、インサイダー取引になる。証券会社の人が、そういう情報を伝えてすすめることも、禁止されているんだ。", 1),
             ("S", "ここだけの話は、ここだけにしておくのだ…。", 1, "💦"),
             ("M", "そう。情報の取りあつかいも、証券マンの大事な仕事だよ。", 1),
         ]),
    dict(ch=5, html=say_card("2回目の練習",
                             "「この株、買おうか<br>迷ってるんですけど…」",
                             "ずんだもん、リベンジなのだ"),
         lines=[
             ("M", "じゃあ、もう一回、練習しよう。この株、買おうか迷ってるんですけど…。", 0),
             ("S", "ありがとうございますなのだ。まず、投資のご経験や、どんな目的でお考えか、うかがってもいいですか？", 1),
             ("M", "おっ。", 1),
             ("S", "この株は、値上がりすることも、値下がりすることもあります。リスクについても、ご説明しますね。", 1),
             ("M", "…合格。完璧だよ。", 1, "se:kira"),
             ("S", "やったのだ！…で、ずんだ餅は、いつ渡すのだ？", 1, "jump"),
             ("M", "渡さない。", 1, "se:pashi"),
         ]),
    dict(ch=5, html=ng_note(4, compact=True) +
         '<div class="callout" data-s="1" style="justify-content:center;margin-top:24px">いいことも、リスクも。お客さまに合ったものを、正しく伝える</div>',
         lines=[
             ("S", "4つの一言、全部わかったのだ！", 0, "✨"),
             ("M", "まとめると、いいことだけじゃなくて、リスクも伝えること。そして、お客さまに合ったものを、すすめること。", 1),
             ("S", "売る前に、まず聞く、なのだ！", 1),
             ("M", "そういうこと。", 1),
         ]),
    dict(ch=5, html='''<div class="kw"><div class="lab">そして、いつか来る日</div>
<div class="main">お客さまの株が、<br><b>大きく下がった</b>日</div>
<div class="tagb" data-s="1">そのとき、証券マンは…？</div></div>''',
         lines=[
             ("S", "これで、お客さまの前でも、大丈夫なのだ！", 0, "jump"),
             ("M", "うん。でも、お客さまと長くおつきあいしていると、いつか、こういう日も来るんだ。", 0),
             ("M", "お客さまの株が、大きく下がった日。", 0),
             ("S", "えっ…。そのとき、ボクは、何をすればいいのだ…？", 1, "❓"),
         ]),
    dict(ch=5, html=ng_note(4, new="お客さまの株が、下がったら…？"),
         lines=[
             ("S", "ああっ、不安ノートに、また新しい不安が、ふえたのだ…！", 1, "なみだめ shake"),
             ("M", "それは、第4話で話すね。", 1),
         ]),
    dict(ch=5, end=True, html='''
<div style="position:absolute;top:0;right:76px;text-align:right;font-size:21px;line-height:1.55;color:#C3CDC7;font-weight:500;word-break:keep-all">音声：VOICEVOX:玄野武宏 ／ VOICEVOX:ずんだもん<br>立ち絵：東北ずん子・ずんだもんプロジェクト ／ VirVox Project<br>※この動画はフィクションです。ルールは2026年12月時点のものです。</div>
<div class="head"><span class="ttl">次回　第4話</span></div>
<div class="row" style="gap:50px;align-items:flex-start;margin-top:-6px">
 <div style="width:860px;display:flex;flex-direction:column;gap:18px">
  <div class="box" style="padding:18px 30px"><span style="font-size:52px;font-weight:900;line-height:1.35">お客さまの株が<br><span style="color:#FFE45C">下がったら</span></span></div>
  <div class="box" style="padding:12px 26px"><span style="font-size:32px;font-weight:900">ルールの復習は：<span style="color:#FFE45C">第9回</span> 法令・諸規則 一問一答</span></div>
  <div class="callout" style="margin-top:4px;font-size:32px">コメントで教えてね：言っちゃいそうな一言、ある？</div>
 </div>
 <div class="col" style="display:flex;flex-direction:column;gap:20px">
  <div style="height:190px;border:4px dashed rgba(255,255,255,.55);display:flex;align-items:center;justify-content:center;font-size:30px;color:#D3DCD6;font-weight:700">おすすめ動画</div>
  <div style="height:190px;border:4px dashed rgba(255,255,255,.55);display:flex;align-items:center;justify-content:center;font-size:30px;color:#D3DCD6;font-weight:700">チャンネル登録はこちら</div>
 </div>
</div>''',
         lines=[
             ("M", "この動画がよかったら、高評価とチャンネル登録をよろしくね。今日のルールは、第9回の、法令・諸規則の一問一答でも復習できるよ。", 0, "cta"),
             ("S", "ボクが言ってしまいそうな一言、ほかにもあったら、コメントで教えてほしいのだ！", 0, "jump"),
             ("M", "それじゃあ、また第4話で。", 0),
             ("S", "絶対に見てほしいのだ！", 0, "jump"),
             ("M", "その絶対は、セーフ。", 0, "se:pashi"),
         ], tail=6.0),
]
assert all(not sc["lines"] for sc in SCENES if sc.get("kind") == "section")

# TTS reading fixes (display text -> spoken text); every entry is checked with audio_query before use
YOMI = [
    ("○×", "マルバツ"), ("○", "マル"), ("×", "バツ"),
    ("日本証券業協会", "にほん証券業協会"), ("しまいそうな一言", "しまいそうなひとこと"),
]
