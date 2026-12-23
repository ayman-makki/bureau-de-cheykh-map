#!/usr/bin/env python3
"""Synthesizes the map sounds into public/sounds/*.mp3 (needs numpy and ffmpeg)."""
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

SR = 44100
OUT = Path(__file__).resolve().parent.parent / "sounds"
rng = np.random.default_rng(3)


def t(seconds):
    return np.arange(int(SR * seconds)) / SR


def bell(freq, seconds, decay):
    x = t(seconds)
    partials = [(1.0, 1.0), (2.0, 0.45), (2.76, 0.25), (5.4, 0.08)]
    s = sum(a * np.sin(2 * np.pi * freq * k * x) * np.exp(-x * decay * (1 + k / 3)) for k, a in partials)
    attack = np.minimum(1, x / 0.004)
    return s * attack


def lowpass(sig, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    out = np.empty_like(sig)
    acc = 0.0
    for i, v in enumerate(sig):
        acc = (1 - a) * v + a * acc
        out[i] = acc
    return out


def write(name, sig, peak=0.8):
    sig = sig / (np.abs(sig).max() + 1e-9) * peak
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        tmp = f.name
    with wave.open(tmp, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((sig * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-codec:a", "libmp3lame", "-q:a", "5",
                    str(OUT / f"{name}.mp3")], check=True)
    Path(tmp).unlink()


def mix(length, *parts):
    out = np.zeros(int(SR * length))
    for start, s in parts:
        i = int(SR * start)
        out[i:i + len(s)] += s[: len(out) - i]
    return out


def main():
    write("doorbell", mix(2.2, (0, bell(659.3, 1.6, 2.2)), (0.45, bell(523.3, 1.7, 2.0))))
    write("chime", mix(3.2, (0, bell(523.3, 2.0, 1.6)), (0.35, bell(659.3, 2.0, 1.6)), (0.7, bell(784.0, 2.4, 1.3))),
          peak=0.6)
    # door: wooden knock-like thump plus a short creak for opening
    x = t(0.25)
    thump = np.sin(2 * np.pi * 90 * x) * np.exp(-x * 25) + 0.4 * lowpass(rng.normal(size=len(x)), 900) * np.exp(-x * 30)
    xc = t(0.5)
    creak = np.sin(2 * np.pi * (320 + 120 * np.sin(2 * np.pi * 3 * xc)) * xc) * (np.sin(2 * np.pi * 37 * xc) > 0.3)
    creak = lowpass(creak, 1800) * np.minimum(1, xc / 0.05) * np.exp(-xc * 4)
    write("door-open", mix(0.7, (0, 0.6 * creak), (0.45, thump * 0.7)), peak=0.6)
    write("door-close", mix(0.4, (0, thump)), peak=0.7)
    # fountain: soft filtered noise with water droplets, loopable (crossfaded ends)
    length = 8.0
    n = int(SR * length)
    noise = lowpass(rng.normal(size=n), 1400) - lowpass(rng.normal(size=n), 200) * 0.5
    noise *= 0.35 + 0.1 * np.sin(2 * np.pi * 0.25 * np.arange(n) / SR)
    drops = np.zeros(n)
    for start in rng.uniform(0, length - 0.1, 90):
        f0 = rng.uniform(700, 1600)
        d = t(0.06)
        drops_sig = np.sin(2 * np.pi * (f0 + 2500 * d) * d) * np.exp(-d * 70) * rng.uniform(0.2, 0.6)
        i = int(start * SR)
        drops[i:i + len(d)] += drops_sig
    sig = noise + drops * 0.5
    fade = int(SR * 0.5)
    sig[:fade] = sig[:fade] * np.linspace(0, 1, fade) + sig[-fade:] * np.linspace(1, 0, fade)
    write("fountain", sig[:-fade], peak=0.5)
    print("sounds written to", OUT)


if __name__ == "__main__":
    main()
