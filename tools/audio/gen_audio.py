#!/usr/bin/env python3
"""Procedural audio for Farm Tycoon (cozy cartoon mobile feel).

Regenerates every clip in Assets/FarmTycoon/Resources/FarmTycoon/Audio/:
  SFX (mono): click pop harvest collect coins sell level_up quest_complete order_complete
              error plant chop ship_horn boost daily whoosh close
  Music (stereo): music_main.wav - 64 s seamless loop, 90 BPM, F major, I-vi-IV-V.

44.1 kHz, 16-bit PCM, peak-normalized to about -3 dBFS, short fades (no clicks).
Deterministic (fixed seeds).  Usage:  python3 tools/audio/gen_audio.py [--report] [--spectrogram DIR]
Needs numpy + scipy (matplotlib only for --spectrogram).
"""
import argparse
import os
import wave

import numpy as np
from scipy import signal

SR = 44100
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Assets", "FarmTycoon", "Resources", "FarmTycoon", "Audio")
PEAK_DB = -3.0

rng = np.random.default_rng(7)


# --------------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------------
def t_axis(dur):
    return np.arange(int(round(dur * SR))) / SR


def midi_hz(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def env_ad(n, attack, decay_tau):
    """Linear attack (s) then exponential decay with time constant decay_tau (s)."""
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    d = np.exp(-np.maximum(t - attack, 0) / decay_tau)
    return a * d


def fade(x, fin=0.003, fout=0.01):
    x = x.copy()
    ni, no = int(fin * SR), int(fout * SR)
    if ni > 0:
        x[:ni] *= np.sin(np.linspace(0, np.pi / 2, ni)) ** 2
    if no > 0:
        x[-no:] *= np.cos(np.linspace(0, np.pi / 2, no)) ** 2
    return x


def lowpass(x, fc, order=2):
    b, a = signal.butter(order, min(fc, SR * 0.45) / (SR / 2), "low")
    return signal.lfilter(b, a, x, axis=0)


def highpass(x, fc, order=2):
    b, a = signal.butter(order, fc / (SR / 2), "high")
    return signal.lfilter(b, a, x, axis=0)


def bandpass(x, lo, hi, order=2):
    b, a = signal.butter(order, [lo / (SR / 2), min(hi, SR * 0.45) / (SR / 2)], "band")
    return signal.lfilter(b, a, x, axis=0)


def sweep_filter(x, f_start, f_end, q=2.0, block=256):
    """Time-varying band-pass (block-wise biquad with carried state)."""
    y = np.zeros_like(x)
    zi = np.zeros(2)
    n = len(x)
    for s in range(0, n, block):
        frac = s / max(n - 1, 1)
        fc = f_start * (f_end / f_start) ** frac
        w0 = 2 * np.pi * fc / SR
        alpha = np.sin(w0) / (2 * q)
        b = np.array([alpha, 0, -alpha])
        a = np.array([1 + alpha, -2 * np.cos(w0), 1 - alpha])
        y[s:s + block], zi = signal.lfilter(b / a[0], a / a[0], x[s:s + block], zi=zi)
    return y


def place(buf, x, start_s):
    i = int(round(start_s * SR))
    if i >= len(buf):
        return
    m = min(len(x), len(buf) - i)
    buf[i:i + m] += x[:m]


def mix_len(dur):
    return np.zeros(int(round(dur * SR)))


def normalize(x, peak_db=PEAK_DB):
    p = np.max(np.abs(x))
    return x if p == 0 else x * (10 ** (peak_db / 20) / p)


def reverb(x, wet=0.18, decay=0.9, seed=3):
    """Tiny convolution reverb with a synthetic decaying-noise impulse (soft room)."""
    r = np.random.default_rng(seed)
    n = int(decay * SR)
    ir = r.standard_normal(n) * np.exp(-np.arange(n) / SR / (decay / 5))
    ir = lowpass(ir, 5000)
    ir /= np.sqrt(np.sum(ir ** 2))
    if x.ndim == 1:
        w = signal.fftconvolve(x, ir)[: len(x)]
    else:
        w = np.stack([signal.fftconvolve(x[:, c], ir if c == 0 else np.roll(ir, 97))[: len(x)]
                      for c in range(x.shape[1])], axis=1)
    return x + wet * w


# --------------------------------------------------------------------------------------------
# instruments
# --------------------------------------------------------------------------------------------
def pluck(freq, dur, bright=1.0, decay=0.45, nharm=10):
    """Soft guitar/harp-like pluck: harmonics with faster decay for higher partials."""
    t = t_axis(dur)
    x = np.zeros_like(t)
    for k in range(1, nharm + 1):
        f = freq * k * (1 + 0.0004 * k * k)  # slight inharmonicity
        if f > SR * 0.45:
            break
        amp = (1.0 / k ** 1.4) * (bright if k > 1 else 1.0)
        tau = decay / (1 + 0.55 * (k - 1))
        x += amp * np.sin(2 * np.pi * f * t + rng.uniform(0, 0.3)) * np.exp(-t / tau)
    x *= np.clip(t / 0.003, 0, 1)
    return fade(x, 0.0, 0.02)


def marimba(freq, dur, decay=0.35):
    t = t_axis(dur)
    x = np.sin(2 * np.pi * freq * t) * np.exp(-t / decay)
    x += 0.35 * np.sin(2 * np.pi * freq * 3.98 * t) * np.exp(-t / (decay * 0.18))
    x += 0.10 * np.sin(2 * np.pi * freq * 9.9 * t) * np.exp(-t / (decay * 0.06))
    x *= np.clip(t / 0.002, 0, 1)
    return fade(x, 0.0, 0.02)


def bell(freq, dur, decay=0.5):
    """Soft chime (coins)."""
    t = t_axis(dur)
    parts = [(1.0, 1.0, 1.0), (2.0, 0.45, 0.6), (3.01, 0.22, 0.35), (4.2, 0.12, 0.2), (5.43, 0.06, 0.12)]
    x = np.zeros_like(t)
    for r, a, dk in parts:
        x += a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t / (decay * dk))
    x *= np.clip(t / 0.0015, 0, 1)
    return fade(x, 0.0, 0.02)


def pad_voice(freq, dur, attack=0.6, release=0.8, detune=0.004, bright=1800):
    t = t_axis(dur + release)
    x = np.zeros_like(t)
    for d in (-detune, 0.0, detune):
        f = freq * (1 + d)
        ph = rng.uniform(0, 2 * np.pi)
        for k in range(1, 7):  # band-limited soft saw
            x += (1.0 / k) * np.sin(2 * np.pi * f * k * t + ph * k)
    x = lowpass(x, bright, 2)
    env = np.clip(t / attack, 0, 1)
    rel = np.clip((dur + release - t) / release, 0, 1)
    env = env * np.where(t > dur, rel, 1.0)
    return x * env ** 1.5 / 3


def noise(dur, seed=None):
    r = np.random.default_rng(seed) if seed is not None else rng
    return r.standard_normal(int(round(dur * SR)))


# --------------------------------------------------------------------------------------------
# SFX
# --------------------------------------------------------------------------------------------
def sfx_click():
    t = t_axis(0.07)
    x = np.sin(2 * np.pi * 1450 * t * (1 - 0.6 * t)) * env_ad(len(t), 0.001, 0.012)
    x += 0.25 * bandpass(noise(0.07, 1), 2000, 6000) * env_ad(len(t), 0.0005, 0.004)
    return fade(x, 0.0005, 0.01)


def sfx_pop():
    """Build placed: bubbly pop + soft wooden thunk + sparkle."""
    dur = 0.45
    t = t_axis(dur)
    f = 260 + 620 * np.exp(-t / 0.035)  # fast pitch drop = "pop"
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * env_ad(len(t), 0.002, 0.07)
    x += 0.6 * np.sin(2 * np.pi * 110 * t) * env_ad(len(t), 0.002, 0.09)  # thunk
    b = mix_len(dur)
    place(b, 0.35 * bell(midi_hz(84), 0.35, 0.25), 0.06)
    place(b, 0.25 * bell(midi_hz(91), 0.3, 0.2), 0.11)
    return fade(x + b, 0.001, 0.05)


def sfx_harvest():
    """Soft pluck pair + leafy rustle."""
    dur = 0.6
    b = mix_len(dur)
    place(b, 0.8 * pluck(midi_hz(72), 0.5, 0.8, 0.25), 0.0)
    place(b, 0.6 * pluck(midi_hz(79), 0.45, 0.8, 0.22), 0.07)
    r = bandpass(noise(0.3, 11), 2500, 9000) * env_ad(int(0.3 * SR), 0.02, 0.06)
    r *= 1 + 0.6 * np.sin(2 * np.pi * 38 * t_axis(0.3))  # crinkly amplitude
    place(b, 0.18 * r, 0.0)
    return fade(b, 0.001, 0.05)


def sfx_collect():
    """Two-note bright marimba up-step."""
    dur = 0.5
    b = mix_len(dur)
    place(b, marimba(midi_hz(76), 0.4, 0.2), 0.0)
    place(b, marimba(midi_hz(83), 0.4, 0.25), 0.075)
    return fade(b, 0.001, 0.05)


def sfx_coins():
    dur = 0.7
    b = mix_len(dur)
    for i, (m, dt) in enumerate([(88, 0.0), (93, 0.06), (96, 0.115)]):
        place(b, (0.8 - 0.15 * i) * bell(midi_hz(m), 0.55, 0.28), dt)
    b += 0.04 * highpass(noise(dur, 5), 6000) * env_ad(len(b), 0.001, 0.05)
    return fade(b, 0.001, 0.08)


def sfx_sell():
    """Cash register-ish: soft 'ka' + two chimes down-up."""
    dur = 0.75
    b = mix_len(dur)
    k = bandpass(noise(0.05, 9), 1500, 5000) * env_ad(int(0.05 * SR), 0.001, 0.01)
    place(b, 0.5 * k, 0.0)
    place(b, 0.8 * bell(midi_hz(86), 0.6, 0.3), 0.03)
    place(b, 0.9 * bell(midi_hz(91), 0.6, 0.35), 0.13)
    return fade(b, 0.001, 0.08)


def sfx_level_up():
    """Short fanfare: arpeggio F-A-C-F + sustained chord with sparkle."""
    dur = 1.9
    b = mix_len(dur)
    notes = [65, 69, 72, 77]
    for i, m in enumerate(notes):
        place(b, 0.7 * pluck(midi_hz(m), 0.8, 1.0, 0.35), i * 0.09)
        place(b, 0.5 * marimba(midi_hz(m + 12), 0.6, 0.25), i * 0.09)
    st = 0.38
    for m in (65, 69, 72, 77):
        place(b, 0.35 * pad_voice(midi_hz(m), 0.9, 0.05, 0.6, bright=3000), st)
    for i, m in enumerate([89, 93, 96, 101]):
        place(b, 0.18 * bell(midi_hz(m), 0.5, 0.2), st + 0.05 + i * 0.06)
    return fade(reverb(b, 0.2), 0.001, 0.15)


def sfx_quest_complete():
    dur = 1.3
    b = mix_len(dur)
    for i, m in enumerate([72, 76, 79]):
        place(b, 0.7 * marimba(midi_hz(m), 0.6, 0.3), i * 0.1)
    for m in (72, 76, 79, 84):
        place(b, 0.18 * bell(midi_hz(m + 12), 0.9, 0.45), 0.3)
    return fade(reverb(b, 0.18), 0.001, 0.12)


def sfx_order_complete():
    dur = 1.2
    b = mix_len(dur)
    seq = [(67, 0.0), (72, 0.08), (76, 0.16), (79, 0.24)]
    for m, dt in seq:
        place(b, 0.6 * pluck(midi_hz(m), 0.7, 0.9, 0.3), dt)
    place(b, 0.55 * bell(midi_hz(91), 0.8, 0.35), 0.3)
    place(b, 0.45 * bell(midi_hz(96), 0.8, 0.35), 0.36)
    return fade(reverb(b, 0.15), 0.001, 0.12)


def sfx_error():
    """Soft low 'boop-boop' (descending), not harsh."""
    dur = 0.42
    b = mix_len(dur)
    for m, dt in [(57, 0.0), (52, 0.15)]:
        t = t_axis(0.22)
        x = np.sin(2 * np.pi * midi_hz(m) * t) + 0.25 * np.sin(2 * np.pi * midi_hz(m) * 2 * t)
        x *= env_ad(len(t), 0.008, 0.07)
        place(b, fade(x, 0.002, 0.03), dt)
    return fade(lowpass(b, 2000), 0.001, 0.04)


def sfx_plant():
    """Soft dirt pat + little seed 'tik' + low pluck."""
    dur = 0.45
    b = mix_len(dur)
    d = lowpass(noise(0.12, 21), 900) * env_ad(int(0.12 * SR), 0.003, 0.03)
    place(b, 0.9 * d, 0.0)
    place(b, 0.6 * d, 0.09)
    place(b, 0.5 * pluck(midi_hz(67), 0.35, 0.6, 0.18), 0.02)
    place(b, 0.25 * marimba(midi_hz(86), 0.2, 0.08), 0.12)
    return fade(b, 0.001, 0.05)


def sfx_chop():
    """Two soft wooden chops + rustle (clearing trees)."""
    dur = 0.75
    b = mix_len(dur)
    for dt, f0 in [(0.0, 300), (0.2, 270)]:
        t = t_axis(0.18)
        f = f0 + 400 * np.exp(-t / 0.01)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_ad(len(t), 0.001, 0.035)
        x += 0.5 * bandpass(noise(0.18, int(f0)), 800, 3500) * env_ad(len(t), 0.0005, 0.015)
        place(b, x, dt)
    r = bandpass(noise(0.4, 31), 2000, 8000) * env_ad(int(0.4 * SR), 0.05, 0.1)
    place(b, 0.15 * r, 0.25)
    return fade(b, 0.001, 0.06)


def sfx_ship_horn():
    """Warm, distant boat horn (two-tone fifth) with soft swell."""
    dur = 1.8
    t = t_axis(dur)
    x = np.zeros_like(t)
    for f, a in [(midi_hz(46), 1.0), (midi_hz(53), 0.7)]:
        vib = 1 + 0.003 * np.sin(2 * np.pi * 5 * t)
        ph = 2 * np.pi * np.cumsum(f * vib) / SR
        for k in range(1, 8):
            x += a / k ** 1.2 * np.sin(k * ph)
    x = lowpass(x, 1200, 2)
    env = np.clip(t / 0.25, 0, 1) * np.clip((1.45 - t) / 0.35, 0, 1)
    return fade(reverb(x * env, 0.3, 1.2), 0.005, 0.2)


def sfx_boost():
    """Rising shimmer sweep + bright arpeggio."""
    dur = 1.0
    t = t_axis(dur)
    s = sweep_filter(noise(dur, 41), 400, 7000, q=3.0) * np.sin(np.pi * np.clip(t / 0.7, 0, 1)) ** 2
    b = 0.5 * s / (np.max(np.abs(s)) + 1e-9)
    for i, m in enumerate([72, 76, 79, 84, 88]):
        place(b, 0.35 * bell(midi_hz(m), 0.5, 0.25), 0.25 + i * 0.07)
    return fade(b, 0.002, 0.1)


def sfx_daily():
    """Gift: soft sparkle cascade + warm major chord."""
    dur = 1.5
    b = mix_len(dur)
    for i, m in enumerate([96, 91, 88, 84, 91, 96, 100]):
        place(b, 0.22 * bell(midi_hz(m), 0.5, 0.22), i * 0.055)
    for m in (60, 64, 67, 72):
        place(b, 0.3 * pluck(midi_hz(m), 1.0, 0.7, 0.5), 0.35)
    return fade(reverb(b, 0.2), 0.001, 0.15)


def sfx_whoosh():
    dur = 0.32
    t = t_axis(dur)
    x = sweep_filter(noise(dur, 51), 500, 3500, q=1.5)
    x *= np.sin(np.pi * t / dur) ** 2
    return fade(x, 0.002, 0.02)


def sfx_close():
    dur = 0.26
    t = t_axis(dur)
    x = sweep_filter(noise(dur, 61), 3000, 600, q=1.5) * np.sin(np.pi * t / dur) ** 2
    x = x / (np.max(np.abs(x)) + 1e-9)
    tt = t_axis(0.08)
    tick = np.sin(2 * np.pi * 900 * tt * (1 - 1.5 * tt)) * env_ad(len(tt), 0.001, 0.015)
    b = 0.6 * x
    place(b, 0.5 * tick, 0.16)
    return fade(b, 0.002, 0.02)


SFX = {
    "click": sfx_click, "pop": sfx_pop, "harvest": sfx_harvest, "collect": sfx_collect,
    "coins": sfx_coins, "sell": sfx_sell, "level_up": sfx_level_up,
    "quest_complete": sfx_quest_complete, "order_complete": sfx_order_complete, "error": sfx_error,
    "plant": sfx_plant, "chop": sfx_chop, "ship_horn": sfx_ship_horn, "boost": sfx_boost,
    "daily": sfx_daily, "whoosh": sfx_whoosh, "close": sfx_close,
}

# Relative loudness (applied after peak normalization; UI ticks quieter than rewards).
SFX_GAIN_DB = {"click": -6, "whoosh": -6, "close": -6, "error": -2, "plant": -2}


# --------------------------------------------------------------------------------------------
# Music: 90 BPM, F major, 24 bars = 64 s, seamless loop
# --------------------------------------------------------------------------------------------
BPM = 90
BEAT = 60.0 / BPM
BAR = 4 * BEAT

# chords as MIDI (root triad); progression of 24 bars
F, Dm, Bb, C, Am, Gm = ([53, 57, 60], [50, 53, 57], [46, 50, 53], [48, 52, 55], [45, 48, 52], [43, 46, 50])
PROG = [F, Dm, Bb, C] * 2 + [Bb, C, Am, Dm, Gm, C, F, C] + [F, Dm, Bb, C, F, Dm, Gm, C]
SCALE = [0, 2, 4, 5, 7, 9, 11]  # F major relative to F


def melody_notes(seed):
    """Gentle pentatonic-leaning melody; chord tones on strong beats. Returns [(start_beat, midi, len_beats)]."""
    r = np.random.default_rng(seed)
    out = []
    pent = [65, 67, 69, 72, 74, 77, 79, 81]
    motifs = [
        [(0, 2), (2, 1), (3, 1)], [(0, 1.5), (1.5, 0.5), (2, 2)], [(0, 1), (1, 1), (2, 1), (3, 1)],
        [(0, 3), (3, 1)], [(0.5, 1), (1.5, 0.5), (2, 2)],
    ]
    prev = 72
    for bar, chord in enumerate(PROG):
        section = bar // 8
        if section == 1 and bar % 2 == 1 and r.random() < 0.5:
            continue  # breathe in the B section
        mot = motifs[(bar * 3 + section) % len(motifs)] if r.random() < 0.7 else motifs[r.integers(len(motifs))]
        for i, (st, ln) in enumerate(mot):
            if i == 0 or st in (0, 2):
                cands = [n for n in range(60, 86) if (n % 12) in [c % 12 for c in chord]]
            else:
                cands = pent
            cands = sorted(cands, key=lambda n: abs(n - prev) + r.random() * 3)
            n = cands[0] if r.random() < 0.6 else cands[min(1, len(cands) - 1)]
            n = int(np.clip(n, 64, 84))
            out.append((bar * 4 + st, n, ln))
            prev = n
    # final bar resolves toward the top again for a smooth wrap
    return out


def pan(x, p):
    """p in [-1, 1] -> stereo (constant-power)."""
    a = (p + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], axis=1)


def render_music():
    nbars = len(PROG)
    L = nbars * BAR
    tail = 3.0
    buf = np.zeros((int(round((L + tail) * SR)), 2))

    def put(x, start, p=0.0):
        place_st(buf, pan(x, p), start)

    # pads
    for bar, chord in enumerate(PROG):
        voices = [chord[0] + 12, chord[1] + 12, chord[2] + 12, chord[0] + 24]
        for j, m in enumerate(voices):
            put(0.10 * pad_voice(midi_hz(m), BAR, attack=0.7, release=1.0, bright=1500),
                bar * BAR, -0.4 + 0.27 * j)
    # bass: soft round pluck on 1 and 3 (+ passing on the "and of 4" every other bar)
    for bar, chord in enumerate(PROG):
        root = chord[0] - 12 if chord[0] >= 48 else chord[0]
        put(0.42 * lowpass(pluck(midi_hz(root), 1.4, 0.5, 0.6, 6), 600), bar * BAR, 0.0)
        put(0.30 * lowpass(pluck(midi_hz(root + 7), 1.0, 0.5, 0.5, 6), 600), bar * BAR + 2 * BEAT, 0.0)
    # marimba arpeggio (8ths, soft)
    for bar, chord in enumerate(PROG):
        tones = [chord[0] + 12, chord[1] + 12, chord[2] + 12, chord[1] + 12]
        if bar >= 8 and bar < 16:
            tones = [chord[0] + 12, chord[2] + 12, chord[1] + 24, chord[2] + 12]
        for k in range(8):
            if k in (3, 7) and bar % 2 == 0:
                continue
            vel = 0.16 if k % 2 == 0 else 0.11
            put(vel * marimba(midi_hz(tones[k % 4]), 0.6, 0.22), bar * BAR + k * BEAT / 2, 0.35)
    # lead: plucked melody
    for st, m, ln in melody_notes(2024):
        put(0.30 * pluck(midi_hz(m), max(0.6, ln * BEAT + 0.5), 0.7, 0.55, 8), st * BEAT, -0.25)
        # soft octave sparkle on longer notes
        if ln >= 2:
            put(0.04 * bell(midi_hz(m + 12), 1.0, 0.4), st * BEAT + 0.01, 0.3)
    # gentle shaker on off-beats (very quiet)
    for b in range(nbars * 4):
        sh = highpass(noise(0.06), 5000) * env_ad(int(0.06 * SR), 0.01, 0.015)
        put(0.025 * sh, b * BEAT + BEAT / 2, 0.5 if b % 2 else -0.5)

    buf = reverb(buf, wet=0.22, decay=1.6)
    # seamless loop: fold everything past L back onto the start
    n = int(round(L * SR))
    loop = buf[:n].copy()
    over = buf[n:]
    loop[:len(over)] += over
    loop = highpass(lowpass(loop, 9000, 2), 35, 2)
    # level: target RMS ~ -17 dBFS (quiet bed under SFX), soft-limit peaks under -3 dBFS
    rms = np.sqrt(np.mean(loop ** 2))
    loop *= 10 ** (-17 / 20) / rms
    lim = 10 ** (PEAK_DB / 20)
    loop = np.where(np.abs(loop) > 0.6 * lim,
                    np.sign(loop) * (0.6 * lim + 0.4 * lim * np.tanh((np.abs(loop) - 0.6 * lim) / (0.4 * lim))),
                    loop)
    return loop


def place_st(buf, x, start_s):
    i = int(round(start_s * SR))
    m = min(len(x), len(buf) - i)
    if m > 0:
        buf[i:i + m] += x[:m]


# --------------------------------------------------------------------------------------------
# IO + analysis
# --------------------------------------------------------------------------------------------
def write_wav(path, x):
    x = np.clip(x, -1, 1)
    pcm = (x * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1 if x.ndim == 1 else x.shape[1])
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def db(v):
    return 20 * np.log10(max(v, 1e-12))


def analyse(name, x):
    peak = np.max(np.abs(x))
    rms = np.sqrt(np.mean(x ** 2))
    first = np.max(np.abs(x[:16]))
    last = np.max(np.abs(x[-16:]))
    d = np.abs(np.diff(x, axis=0))
    jump = np.max(d)
    return "%-15s %5.2fs  peak %6.1f dB  rms %6.1f dB  edge %.4f/%.4f  maxstep %.3f" % (
        name, len(x) / SR, db(peak), db(rms), first, last, jump)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--spectrogram", metavar="DIR")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    clips = {}
    for name, fn in SFX.items():
        x = normalize(fn()) * 10 ** (SFX_GAIN_DB.get(name, 0) / 20)
        clips[name] = x
        write_wav(os.path.join(OUT, name + ".wav"), x)
    m = render_music()
    clips["music_main"] = m
    write_wav(os.path.join(OUT, "music_main.wav"), m)
    for name, x in clips.items():
        print(analyse(name, x))
    # loop seam check: step across the wrap vs typical step
    seam = np.max(np.abs(m[0] - m[-1]))
    typ = np.percentile(np.abs(np.diff(m, axis=0)), 99.9)
    print("music seam step %.4f (99.9%% typical step %.4f)" % (seam, typ))
    if a.spectrogram:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        os.makedirs(a.spectrogram, exist_ok=True)
        names = list(clips)
        fig, axs = plt.subplots(len(names), 1, figsize=(12, 1.6 * len(names)))
        for ax, n in zip(axs, names):
            x = clips[n] if clips[n].ndim == 1 else clips[n].mean(axis=1)
            ax.specgram(x, NFFT=1024, Fs=SR, noverlap=512, cmap="magma")
            ax.set_ylim(0, 10000)
            ax.set_ylabel(n, rotation=0, ha="right", fontsize=8)
            ax.set_xticks([])
        plt.tight_layout()
        plt.savefig(os.path.join(a.spectrogram, "spectrogram.png"), dpi=70)


if __name__ == "__main__":
    main()
