"""Procedurally generated, royalty-free calm BGM + chime SFX (all original)."""
import numpy as np

SR = 48000


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def ep_note(freq, dur, vel=0.5, sr=SR):
    """FM electric-piano-ish tone."""
    n = int(dur * sr)
    t = np.arange(n) / sr
    idx = 1.4 * np.exp(-t * 3.0) + 0.15
    mod = np.sin(2 * np.pi * freq * 1.0 * t) * idx
    car = np.sin(2 * np.pi * freq * t + mod)
    car += 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t * 4)
    env = (1 - np.exp(-t * 400)) * np.exp(-t * 1.25)
    rel = np.ones(n)
    r = int(0.08 * sr)
    if n > r:
        rel[-r:] = np.linspace(1, 0, r)
    return car * env * rel * vel


def bass_note(freq, dur, vel=0.5, sr=SR):
    n = int(dur * sr)
    t = np.arange(n) / sr
    s = np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * freq * 2 * t)
    env = (1 - np.exp(-t * 120)) * np.exp(-t * 1.6)
    rel = np.ones(n)
    r = int(0.06 * sr)
    if n > r:
        rel[-r:] = np.linspace(1, 0, r)
    return s * env * rel * vel


def reverb(x, sr=SR, decay=1.8, mix=0.28, seed=1):
    rng = np.random.default_rng(seed)
    n = int(decay * sr)
    t = np.arange(n) / sr
    ir = rng.standard_normal(n) * np.exp(-t * 6.9 / decay)
    # soften IR highs
    k = 12
    ir = np.convolve(ir, np.ones(k) / k, mode="same")
    ir /= np.sqrt(np.sum(ir ** 2))
    L = len(x) + n
    nfft = 1 << (L - 1).bit_length()
    wet = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[:len(x)]
    return x * (1 - mix) + wet * mix


def lowpass(x, cutoff, sr=SR):
    a = np.exp(-2 * np.pi * cutoff / sr)
    y = np.empty_like(x)
    acc = 0.0
    # vectorized one-pole via lfilter-like loop in chunks (numpy only)
    from math import fsum  # noqa
    b0 = 1 - a
    for i in range(len(x)):
        acc = b0 * x[i] + a * acc
        y[i] = acc
    return y


def make_loop(bpm=84):
    beat = 60 / bpm
    bar = 4 * beat
    # 8-bar progression (IV - V - iii - vi | ii - iii - IV - V) in C major, voiced warm
    prog = [
        (53, [65, 69, 72, 76]),  # Fmaj7
        (55, [67, 71, 74, 76]),  # G6
        (52, [64, 67, 71, 74]),  # Em7
        (57, [64, 67, 72, 76]),  # Am7
        (50, [65, 69, 72, 74]),  # Dm7
        (52, [64, 67, 71, 74]),  # Em7
        (53, [65, 69, 72, 76]),  # Fmaj7
        (55, [65, 67, 71, 74]),  # G7
    ]
    total = 8 * bar
    out = np.zeros(int(total * SR) + SR * 3)
    rhythm = [(0.0, 1.0), (1.5, 0.55), (2.5, 0.7), (3.5, 0.45)]  # (beat offset, velocity)
    for b, (root, chord) in enumerate(prog):
        t0 = b * bar
        for off, vel in rhythm:
            st = int((t0 + off * beat) * SR)
            for j, nn in enumerate(chord):
                # slight strum
                s = st + int(j * 0.012 * SR)
                note = ep_note(midi(nn), 2.2, vel * 0.16)
                out[s:s + len(note)] += note
        for off, vel in ((0.0, 1.0), (2.0, 0.7), (3.5, 0.45)):
            st = int((t0 + off * beat) * SR)
            note = bass_note(midi(root - 12), 1.4, vel * 0.30)
            out[st:st + len(note)] += note
        # gentle top melody sparkle on bar start
        mel = [76, 74, 71, 72, 74, 71, 72, 74][b]
        st = int((t0 + 2.0 * beat) * SR)
        note = ep_note(midi(mel + 12), 1.6, 0.05)
        out[st:st + len(note)] += note
    # wrap tail into the beginning for seamless loop
    n = int(total * SR)
    tail = out[n:]
    out = out[:n]
    out[:len(tail)] += tail
    out = reverb(out)
    return out


def make_bgm(duration):
    loop = make_loop()
    reps = int(np.ceil(duration * SR / len(loop))) + 1
    x = np.tile(loop, reps)[:int(duration * SR)]
    # fade in/out
    fi, fo = int(2.0 * SR), int(4.0 * SR)
    x[:fi] *= np.linspace(0, 1, fi)
    x[-fo:] *= np.linspace(1, 0, fo)
    return x / (np.max(np.abs(x)) + 1e-9)


def chime(sr=SR):
    """soft two-note bell for chapter cards"""
    out = np.zeros(int(1.8 * sr))
    for k, (nn, st) in enumerate(((84, 0.0), (91, 0.11))):
        f = midi(nn)
        n = int(1.6 * sr)
        t = np.arange(n) / sr
        s = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6)
             + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 10))
        env = (1 - np.exp(-t * 800)) * np.exp(-t * 3.2)
        i = int(st * sr)
        out[i:i + n] += s * env * (0.55 if k == 0 else 0.45)
    out = reverb(out, decay=1.2, mix=0.3, seed=3)
    return out / np.max(np.abs(out))


def pop(sr=SR):
    """tiny soft tick for list reveals"""
    n = int(0.09 * sr)
    t = np.arange(n) / sr
    f = 1400 * np.exp(-t * 18) + 500
    ph = 2 * np.pi * np.cumsum(f) / sr
    s = np.sin(ph) * np.exp(-t * 55) * (1 - np.exp(-t * 3000))
    return s / np.max(np.abs(s))


# ======================================================================
# v3: upbeat BGM + comedy SFX (all procedurally generated / original)
# ======================================================================
def marimba(freq, dur=0.6, vel=0.5, sr=SR):
    n = int(dur * sr)
    t = np.arange(n) / sr
    idx = 2.2 * np.exp(-t * 28)
    mod = np.sin(2 * np.pi * freq * 4.0 * t) * idx
    s = np.sin(2 * np.pi * freq * t + mod) + 0.12 * np.sin(2 * np.pi * freq * 10.0 * t) * np.exp(-t * 60)
    env = (1 - np.exp(-t * 900)) * np.exp(-t * 7.5)
    return s * env * vel


def pluck_bass(freq, dur=0.45, vel=0.5, sr=SR):
    n = int(dur * sr)
    t = np.arange(n) / sr
    s = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t * 10)
    env = (1 - np.exp(-t * 500)) * np.exp(-t * 5.0)
    return s * env * vel


def glock(freq, dur=0.9, vel=0.5, sr=SR):
    n = int(dur * sr)
    t = np.arange(n) / sr
    s = np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * freq * 2.76 * t) * np.exp(-t * 9)
    env = (1 - np.exp(-t * 1500)) * np.exp(-t * 4.5)
    return s * env * vel


def shaker(dur=0.06, vel=0.5, seed=0, sr=SR):
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    t = np.arange(n) / sr
    x = rng.standard_normal(n)
    x = np.diff(x, prepend=0)          # crude high-pass
    x = np.diff(x, prepend=0)
    env = (1 - np.exp(-t * 400)) * np.exp(-t * 70)
    return x * env * vel / 4


def make_loop_pop(bpm=112):
    beat = 60 / bpm
    bar = 4 * beat
    # 8 bars: C G Am F | C G F G  (all chord tones -> always consonant)
    prog = [
        (48, [60, 64, 67]), (43, [59, 62, 67]), (45, [60, 64, 69]), (41, [60, 65, 69]),
        (48, [60, 64, 67]), (43, [59, 62, 67]), (41, [60, 65, 69]), (43, [59, 62, 67]),
    ]
    total = 8 * bar
    out = np.zeros(int(total * SR) + SR * 2)

    def add(sig, t):
        i = int(t * SR)
        out[i:i + len(sig)] += sig[:max(0, len(out) - i)]

    arp_pat = [0, 1, 2, 1, 0, 2, 1, 2]
    for b, (root, ch) in enumerate(prog):
        t0 = b * bar
        # marimba 8th-note arpeggio (octave up), light swing
        for k in range(8):
            sw = 0.04 * beat if k % 2 else 0.0
            nn = ch[arp_pat[k]] + 12
            vel = 0.20 if k % 2 == 0 else 0.13
            add(marimba(midi(nn), 0.5, vel), t0 + k * beat / 2 + sw)
        # bouncy bass: root on 1, fifth on 2.5, root on 3, octave on 4.5
        for off, nn, v in ((0, root, 0.5), (1.5, root + 7, 0.32), (2, root, 0.45), (3.5, root + 12, 0.3)):
            add(pluck_bass(midi(nn), 0.42, v * 0.55), t0 + off * beat)
        # shaker on off-beats, soft
        for k in range(8):
            add(shaker(0.07, 0.22 if k % 2 else 0.1, seed=b * 8 + k), t0 + k * beat / 2)
        # glockenspiel motif (chord tones) every 2 bars
        mel = [[67, 72], [67, 71], [69, 72], [69, 72], [72, 76], [71, 74], [72, 77], [74, 79]][b]
        add(glock(midi(mel[0] + 12), 0.8, 0.07), t0 + 0 * beat)
        add(glock(midi(mel[1] + 12), 0.8, 0.06), t0 + 2.5 * beat)
    n = int(total * SR)
    tail = out[n:]
    out = out[:n]
    out[:len(tail)] += tail
    out = reverb(out, decay=1.1, mix=0.18, seed=5)
    return out


def make_bgm_pop(duration):
    loop = make_loop_pop()
    reps = int(np.ceil(duration * SR / len(loop))) + 1
    x = np.tile(loop, reps)[:int(duration * SR)]
    fi, fo = int(1.0 * SR), int(4.0 * SR)
    x[:fi] *= np.linspace(0, 1, fi)
    x[-fo:] *= np.linspace(1, 0, fo)
    return x / (np.max(np.abs(x)) + 1e-9)


def _norm(x):
    return x / (np.max(np.abs(x)) + 1e-9)


def sfx(name, sr=SR):
    rng = np.random.default_rng(11)
    if name == "don":        # surprise thump (taiko-ish)
        n = int(0.6 * sr); t = np.arange(n) / sr
        f = 50 + 110 * np.exp(-t * 18)
        s = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 7)
        s += 0.25 * rng.standard_normal(n) * np.exp(-t * 60)
        return _norm(s) * 0.95
    if name == "pyon":       # jump: rising blip
        n = int(0.22 * sr); t = np.arange(n) / sr
        f = 380 + 1300 * (t / t[-1]) ** 1.5
        s = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 9) * (1 - np.exp(-t * 800))
        return _norm(s) * 0.55
    if name == "chiin":      # "チーン" little bell
        n = int(2.2 * sr); t = np.arange(n) / sr
        f = 1250
        s = (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.71 * t) * np.exp(-t * 3)
             + 0.25 * np.sin(2 * np.pi * f * 5.2 * t) * np.exp(-t * 6))
        s *= (1 - np.exp(-t * 2000)) * np.exp(-t * 1.6) * (1 + 0.04 * np.sin(2 * np.pi * 5 * t))
        return _norm(reverb(s, decay=1.0, mix=0.2, seed=2)) * 0.5
    if name == "hatena":     # "?" wobbly rising tone
        n = int(0.42 * sr); t = np.arange(n) / sr
        f = 620 + 380 * (t / t[-1]) + 30 * np.sin(2 * np.pi * 14 * t)
        s = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.sin(np.pi * t / t[-1]) ** 0.7
        return _norm(s) * 0.42
    if name == "pin":        # idea ding
        n = int(0.9 * sr); t = np.arange(n) / sr
        s = np.sin(2 * np.pi * 1760 * t) + 0.4 * np.sin(2 * np.pi * 3520 * t) * np.exp(-t * 8)
        s *= (1 - np.exp(-t * 3000)) * np.exp(-t * 5)
        return _norm(s) * 0.45
    if name == "kira":       # sparkle arpeggio
        out = np.zeros(int(0.9 * sr))
        for k, nn in enumerate((84, 88, 91, 96, 100)):
            g = glock(midi(nn), 0.6, 1.0)
            i = int(k * 0.045 * sr)
            out[i:i + len(g)] += g[:len(out) - i] * (0.8 ** k)
        return _norm(out) * 0.4
    if name == "click":      # mouse click (press + release)
        n = int(0.14 * sr); t = np.arange(n) / sr
        s = np.zeros(n)
        for t0, a in ((0.0, 1.0), (0.06, 0.55)):
            i = int(t0 * sr); tt = t[:n - i]
            s[i:] += a * (rng.standard_normal(n - i) * np.exp(-tt * 900) + 0.7 * np.sin(2 * np.pi * 3100 * tt) * np.exp(-tt * 650))
        return _norm(s) * 0.5
    if name == "pashi":      # tsukkomi slap (harisen-ish)
        n = int(0.25 * sr); t = np.arange(n) / sr
        x = rng.standard_normal(n)
        x = np.diff(x, prepend=0)
        s = x * np.exp(-t * 38) * (1 - np.exp(-t * 4000))
        s += 0.5 * np.sin(2 * np.pi * 180 * t) * np.exp(-t * 40)
        return _norm(reverb(s, decay=0.4, mix=0.15, seed=4)) * 0.75
    if name == "tick":       # countdown: wood-block tick
        n = int(0.12 * sr); t = np.arange(n) / sr
        s = np.sin(2 * np.pi * 1180 * t) * np.exp(-t * 55) + 0.35 * np.sin(2 * np.pi * 2650 * t) * np.exp(-t * 90)
        s *= (1 - np.exp(-t * 6000))
        return _norm(s) * 0.5
    if name == "seikai":     # answer reveal: bright two-note chime
        out = np.zeros(int(1.1 * sr))
        for k, nn in enumerate((84, 91)):
            g = glock(midi(nn), 0.9, 1.0)
            i = int(k * 0.11 * sr)
            out[i:i + len(g)] += g[:len(out) - i] * (1.0 if k else 0.8)
        return _norm(reverb(out, decay=0.6, mix=0.15, seed=5)) * 0.55
    if name == "buu":        # wrong answer buzzer (soft)
        n = int(0.55 * sr); t = np.arange(n) / sr
        s = np.sign(np.sin(2 * np.pi * 150 * t)) * 0.5 + np.sin(2 * np.pi * 151.5 * t) * 0.5
        s *= (1 - np.exp(-t * 300)) * np.minimum(1, (0.55 - t) * 12)
        return _norm(s) * 0.32
    raise KeyError(name)
