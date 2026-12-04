#!/usr/bin/env python3
"""Listen-proxy checks for static/audio: codec, duration, peak, RMS, loop join.

Usage: python3 tools/music/verify.py static/audio   (needs ffmpeg/ffprobe + numpy)
"""
import json
import pathlib
import re
import subprocess
import sys

import numpy as np

SR = 44100


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_name,channels,sample_rate:format=duration,bit_rate",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True)
    j = json.loads(out.stdout)
    s = j["streams"][0]
    return dict(codec=s["codec_name"], channels=s["channels"], rate=int(s["sample_rate"]),
                duration=float(j["format"]["duration"]), kbps=int(j["format"]["bit_rate"]) / 1000)


def volumedetect(path):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "volumedetect",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    mx = float(re.search(r"max_volume: (-?[\d.]+) dB", err).group(1))
    mean = float(re.search(r"mean_volume: (-?[\d.]+) dB", err).group(1))
    return mx, mean


def decode(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2",
                          "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype="<f4").reshape(-1, 2).T.astype(np.float64)


def dbfs(x):
    return 20 * np.log10(max(float(x), 1e-12))


def band_db(x, lo, hi):
    m = x.mean(axis=0)
    X = np.abs(np.fft.rfft(m[: SR * 30])) ** 2
    f = np.fft.rfftfreq(min(len(m), SR * 30), 1 / SR)
    tot = X.sum()
    return 10 * np.log10(X[(f >= lo) & (f < hi)].sum() / tot + 1e-12)


def loop_join(x):
    """Compare the jump across the loop seam with normal sample steps, and the
    loudness of the last vs first 50 ms."""
    n50 = int(0.05 * SR)
    steps = np.abs(np.diff(x, axis=1))
    typical = np.percentile(steps, 99.9)
    seam = np.max(np.abs(x[:, 0] - x[:, -1]))
    # a click would show as a seam step far above normal steps; use a
    # window to be tolerant of the codec's tiny edge effects
    a = np.sqrt(np.mean(x[:, -n50:] ** 2))
    b = np.sqrt(np.mean(x[:, :n50] ** 2))
    # second difference (a high-pass) across the seam vs. the whole track:
    # a click is a broadband spike, which this exposes even under music.
    joined = np.concatenate([x[:, -64:], x[:, :64]], axis=1)
    d2_seam = np.max(np.abs(np.diff(joined, 2, axis=1))[:, 60:66])
    d2_p999 = np.percentile(np.abs(np.diff(x, 2, axis=1)), 99.9)
    # Loudness may differ legitimately (a downbeat drum hit lands at 0 s),
    # so the loudness pair is reported, not judged.
    return dict(seam_step=seam, p999_step=typical, last50_dbfs=dbfs(a), first50_dbfs=dbfs(b),
                d2_seam=d2_seam, d2_p999=d2_p999,
                ok=bool(seam <= typical and d2_seam <= d2_p999))


def main(folder):
    folder = pathlib.Path(folder)
    total = 0
    ok = True
    for p in sorted(folder.glob("*.ogg")):
        size = p.stat().st_size
        total += size
        pr = probe(p)
        mx, mean = volumedetect(p)
        x = decode(p)
        peak = dbfs(np.max(np.abs(x)))
        rms = dbfs(np.sqrt(np.mean(x ** 2)))
        line = (f"{p.name:24s} {pr['codec']}/{pr['channels']}ch/{pr['rate']}Hz "
                f"{pr['duration']:6.2f}s {pr['kbps']:5.0f}kbps {size/1024:7.1f}KiB "
                f"peak {peak:6.2f}dBFS (volumedetect max {mx:5.1f}) RMS {rms:6.1f}dBFS")
        limit = 1024 * 1024 if p.name.startswith("music") else 100 * 1024
        problems = []
        if size > limit:
            problems.append("TOO BIG")
        if mx > -1.0 or peak > -1.0:
            problems.append("PEAK > -1 dBFS")
        if p.name.startswith("music"):
            lj = loop_join(x)
            line += (f"\n    loop seam step {lj['seam_step']:.4f} (99.9% of steps {lj['p999_step']:.4f}); "
                     f"last 50ms {lj['last50_dbfs']:.1f} dBFS vs first 50ms {lj['first50_dbfs']:.1f} dBFS"
                     f"; seam 2nd-diff {lj['d2_seam']:.4f} (99.9%: {lj['d2_p999']:.4f})"
                     f" -> {'OK' if lj['ok'] else 'CHECK'}")
            line += (f"\n    spectrum share: <150Hz {band_db(x, 20, 150):.1f} dB, "
                     f"150-2k {band_db(x, 150, 2000):.1f} dB, 2-6k {band_db(x, 2000, 6000):.1f} dB, "
                     f">6k {band_db(x, 6000, 20000):.1f} dB")
            if not lj["ok"]:
                problems.append("LOOP SEAM")
        if problems:
            ok = False
            line += "  <-- " + ", ".join(problems)
        print(line)
    print(f"TOTAL {total/1024/1024:.2f} MiB" + ("" if total < 8 * 1024 * 1024 else "  <-- OVER 8 MB"))
    print("ALL CHECKS PASSED" if ok else "SOME CHECKS FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "static/audio"))
