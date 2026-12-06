#!/usr/bin/env python3
"""生成 4 分钟原创电子宣传配乐（纯合成，无版权素材）。

120 BPM / 4/4 / Am-F-C-G 循环 / 贝斯 + 琶音 + Pad + Kick + Hihat。
输出 ~/leju_sim/out/promo_music.wav (44.1kHz stereo)。
"""
import os
import numpy as np
import wave

SR = 44100
DUR = 240.0
N = int(SR * DUR)
BPM = 120.0
BEAT = 60.0 / BPM          # 0.5s
BAR = BEAT * 4             # 2.0s
OUT = os.path.expanduser("~/leju_sim/out/promo_music.wav")

t = np.arange(N) / SR
audio = np.zeros(N, dtype=np.float64)

# 和弦（Hz）：Am / F / C / G
CHORDS = [
    (220.00, [220.00, 261.63, 329.63]),   # Am
    (174.61, [174.61, 220.00, 261.63]),   # F
    (261.63, [261.63, 329.63, 392.00]),   # C
    (196.00, [196.00, 246.94, 293.66]),   # G
]

rng = np.random.default_rng(20261207)


def add(buf, wave, start):
    i0 = int(start * SR)
    i1 = min(N, i0 + len(wave))
    if i0 < N:
        buf[i0:i1] += wave[:i1 - i0]


def env(n, a, d, s, r):
    e = np.ones(n)
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nd:
        e[na:na + nd] = np.linspace(1, s, nd)
    if nr:
        e[-nr:] = np.linspace(s, 0, nr)
    return e


def kick(f0=150.0, f1=48.0, length=0.32, gain=0.55):
    n = int(length * SR)
    x = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-x * 24)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return gain * np.sin(ph) * np.exp(-x * 9.0)


def hat(length=0.075, gain=0.10):
    n = int(length * SR)
    x = np.arange(n) / SR
    noise = rng.standard_normal(n)
    hp = noise - np.concatenate(([0], noise[:-1]))   # 简易高通
    return gain * hp * np.exp(-x * 55)


def tone(freq, length, gain=0.12, kind="sine"):
    n = int(length * SR)
    x = np.arange(n) / SR
    if kind == "tri":
        w = 2 / np.pi * np.arcsin(np.sin(2 * np.pi * freq * x))
    elif kind == "square":
        w = np.sign(np.sin(2 * np.pi * freq * x)) * 0.6
    else:
        w = np.sin(2 * np.pi * freq * x)
    return gain * w * env(n, 0.008, 0.05, 0.7, min(0.12, length * 0.3))


KICK = kick()
HAT = hat()
nbars = int(DUR / BAR)

print("bars=%d  generating..." % nbars, flush=True)
for bar in range(nbars):
    t0 = bar * BAR
    root, notes = CHORDS[bar % 4]

    # Pad：整小节和弦长音
    for f in notes:
        n = int(BAR * SR)
        x = np.arange(n) / SR
        w = (np.sin(2 * np.pi * f * x) + 0.4 * np.sin(2 * np.pi * f * 2 * x)) * 0.045
        add(audio, w * env(n, 0.25, 0.3, 0.75, 0.5), t0)

    for b in range(4):
        tb = t0 + b * BEAT
        # Kick：1、3 拍
        if b % 2 == 0:
            add(audio, KICK, tb)
        # Hat：每拍两次
        add(audio, HAT, tb)
        add(audio, HAT * 0.7, tb + BEAT / 2)
        # Bass：根音，第 4 拍升八度
        bf = root * (2 if b == 3 else 1) / 2
        add(audio, tone(bf, BEAT * 0.82, 0.20, "sine"), tb)
        # Arp：每拍两个八分音符
        for k in range(2):
            nf = notes[(b * 2 + k) % 3] * 2
            add(audio, tone(nf, BEAT * 0.40, 0.075, "tri"), tb + k * BEAT / 2)

# 淡入淡出
fi = int(3.0 * SR)
fo = int(4.0 * SR)
audio[:fi] *= np.linspace(0, 1, fi)
audio[-fo:] *= np.linspace(1, 0, fo)

audio /= max(1e-6, np.max(np.abs(audio)))
audio *= 0.86

# 立体声：轻微时延展宽
left = audio
right = np.concatenate((np.zeros(int(0.012 * SR)), audio[:-int(0.012 * SR)]))
stereo = np.stack([left, right], axis=1)
pcm = (np.clip(stereo, -1, 1) * 32767).astype("<i2")

with wave.open(OUT, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())

print("WROTE %s  %.1fs  %.1fMB" % (OUT, len(pcm) / SR, os.path.getsize(OUT) / 1e6), flush=True)
