"""Tiny numpy synthesiser for the Aarrekartta soundtrack.

Everything is generated from oscillators and noise: additive/subtractive
instruments with ADSR envelopes, filtered-noise percussion, an FFT
convolution reverb with a synthetic impulse response, and a tempo delay.
Music buffers are *circular*: whatever rings past the loop end is folded
back onto the start, so the rendered track loops seamlessly.
"""
import numpy as np

SR = 44100
TWO_PI = 2 * np.pi


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def db(x):
    return 20 * np.log10(max(x, 1e-12))


# ----------------------------------------------------------------- utilities
def adsr(n_hold, a, d, s, r, n_total=None):
    """Envelope: attack a s, decay d s to sustain s, hold, release r s."""
    na, nd, nr = int(a * SR) + 1, int(d * SR) + 1, int(r * SR) + 1
    n_hold = max(n_hold, 1)
    env = np.full(n_hold + nr, s, dtype=np.float64)
    att = np.linspace(0, 1, na, endpoint=False) ** 1.5
    dec = 1 - (1 - s) * (1 - np.exp(-np.linspace(0, 5, nd)))
    head = np.concatenate([att, dec])
    k = min(len(head), n_hold)
    env[:k] = head[:k]
    level = env[n_hold - 1]
    env[n_hold:] = level * np.exp(-np.linspace(0, 7, nr))
    if n_total is not None:
        env = env[:n_total] if len(env) >= n_total else np.pad(env, (0, n_total - len(env)))
    return env


def fft_filter(x, lo=None, hi=None, order=2, peak=None):
    """Zero-phase filter in the frequency domain.
    lo: high-pass corner, hi: low-pass corner, peak: (freq, gain, q) bump."""
    n = len(x)
    nfft = 1 << int(np.ceil(np.log2(max(n, 2))))
    X = np.fft.rfft(x, nfft)
    f = np.fft.rfftfreq(nfft, 1 / SR)
    H = np.ones_like(f)
    if hi is not None:
        H /= np.sqrt(1 + (f / hi) ** (2 * order))
    if lo is not None:
        ff = np.maximum(f, 1e-3)
        H /= np.sqrt(1 + (lo / ff) ** (2 * order))
    if peak is not None:
        pf, pg, pq = peak
        H *= 1 + (pg - 1) * np.exp(-0.5 * ((np.log2(np.maximum(f, 1) / pf)) * pq) ** 2)
    return np.fft.irfft(X * H, nfft)[:n]


def circular_filter(x, lo=None, hi=None, order=2):
    """Same as fft_filter but circular (keeps a loop seamless)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    H = np.ones_like(f)
    if hi is not None:
        H /= np.sqrt(1 + (f / hi) ** (2 * order))
    if lo is not None:
        H /= np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * order))
    return np.fft.irfft(X * H, len(x))


def additive(freq, n, amps, vib=0.0, vib_rate=5.5, vib_delay=0.2,
             detune=0.0, decays=None, rng=None, fmax=15000.0, glide=None):
    """Sum of harmonics k*f with amplitudes amps[k-1].
    decays: per-harmonic exponential decay rates (1/s) for plucked tones."""
    t = np.arange(n) / SR
    f_inst = np.full(n, freq * (1 + detune))
    if glide is not None:  # (from_ratio, time)
        r0, gt = glide
        f_inst *= 1 + (r0 - 1) * np.exp(-t / gt)
    if vib > 0:
        ramp = np.clip((t - vib_delay) / 0.25, 0, 1)
        ph0 = rng.uniform(0, TWO_PI) if rng is not None else 0.0
        f_inst *= 1 + vib * ramp * np.sin(TWO_PI * vib_rate * t + ph0)
    phase = TWO_PI * np.cumsum(f_inst) / SR
    out = np.zeros(n)
    for k, a in enumerate(amps, start=1):
        if a == 0 or k * freq > fmax:
            continue
        p0 = rng.uniform(0, TWO_PI) if rng is not None else 0.0
        comp = a * np.sin(k * phase + p0)
        if decays is not None:
            comp *= np.exp(-decays[k - 1] * t)
        out += comp
    return out


# --------------------------------------------------------------- instruments
def fiddle(freq, dur, vel=1.0, rng=None):
    n_hold = int(dur * SR)
    rel = 0.12
    n = n_hold + int(rel * SR) + 1
    ks = np.arange(1, 31)
    amps = (1.0 / ks) * np.exp(-ks * freq / 5200.0)
    amps *= 1 + 1.4 * np.exp(-0.5 * ((ks * freq - 2800) / 900.0) ** 2)  # bridge hill
    amps *= 1 + 0.8 * np.exp(-0.5 * ((ks * freq - 450) / 150.0) ** 2)   # body
    x = additive(freq, n, amps, vib=0.0045, vib_rate=5.6, vib_delay=0.12, rng=rng)
    bow = fft_filter(rng.standard_normal(n) if rng is not None else np.random.standard_normal(n),
                     lo=freq * 2, hi=6000) * 0.04
    env = adsr(n_hold, 0.035, 0.08, 0.8, rel, n)
    # bow pressure swell on longer notes
    if dur > 0.4:
        t = np.arange(n) / SR
        env *= 0.9 + 0.1 * np.sin(np.pi * np.clip(t / dur, 0, 1))
    return (x + bow) * env * vel * 0.32


def accordion(freq, dur, vel=1.0, rng=None):
    n_hold = int(dur * SR)
    rel = 0.06
    n = n_hold + int(rel * SR) + 1
    ks = np.arange(1, 25)
    amps = np.where(ks % 2 == 1, 1.0 / ks, 0.55 / ks) * np.exp(-ks * freq / 4500.0)
    x = additive(freq, n, amps, detune=-0.0028, rng=rng)
    x += additive(freq, n, amps, detune=+0.0031, rng=rng)
    x += 0.5 * additive(freq * 0.5, n, amps[:12], rng=rng)  # low reed
    env = adsr(n_hold, 0.018, 0.05, 0.85, rel, n)
    return x * env * vel * 0.16


def whistle(freq, dur, vel=1.0, rng=None):
    n_hold = int(dur * SR)
    rel = 0.08
    n = n_hold + int(rel * SR) + 1
    x = additive(freq, n, [1.0, 0.18, 0.07, 0.03], vib=0.004, vib_rate=5.0,
                 vib_delay=0.18, rng=rng)
    noise = rng.standard_normal(n) if rng is not None else np.random.standard_normal(n)
    breath = fft_filter(noise, lo=freq * 0.8, hi=freq * 3) * 0.12
    env = adsr(n_hold, 0.03, 0.06, 0.85, rel, n)
    chiff = np.exp(-np.arange(n) / (0.02 * SR)) * 0.3
    return (x + breath * (0.5 + chiff * 3)) * env * vel * 0.35


def pluck(freq, dur, vel=1.0, rng=None, bright=1.0, nharm=24, length=None,
          pos=0.18, body=0.0):
    """Plucked string (bass, guitar, harp): harmonics decay faster when high."""
    L = length if length is not None else max(dur + 0.25, 0.6)
    n = int(L * SR)
    ks = np.arange(1, nharm + 1)
    amps = np.abs(np.sin(np.pi * ks * pos)) / ks ** 1.1
    amps *= np.exp(-ks * freq / (3500.0 * bright))
    decays = 1.6 + 0.9 * ks ** 1.3 * (freq / 220.0) ** 0.5
    x = additive(freq, n, amps, decays=decays, rng=rng)
    # damp after the written duration (finger stops the string)
    t = np.arange(n) / SR
    damp = np.where(t < dur, 1.0, np.exp(-(t - dur) / 0.07))
    att = np.clip(t / 0.003, 0, 1)
    if body:
        x = x + body * fft_filter(x, lo=80, hi=300)
    return x * damp * att * vel * 0.5


def bowed_bass(freq, dur, vel=1.0, rng=None):
    n_hold = int(dur * SR)
    rel = 0.25
    n = n_hold + int(rel * SR) + 1
    ks = np.arange(1, 30)
    amps = (1.0 / ks) * np.exp(-ks * freq / 1400.0)
    x = additive(freq, n, amps, vib=0.003, vib_rate=4.8, vib_delay=0.3, rng=rng)
    env = adsr(n_hold, 0.12, 0.2, 0.85, rel, n)
    return x * env * vel * 0.35


def celesta(freq, dur, vel=1.0, rng=None):
    L = 1.8
    n = int(L * SR)
    t = np.arange(n) / SR
    ratios = [1.0, 2.0, 3.99, 6.1]
    amps = [1.0, 0.3, 0.12, 0.05]
    dec = [2.2, 3.5, 6.0, 9.0]
    x = np.zeros(n)
    for r, a, d in zip(ratios, amps, dec):
        if r * freq < 16000:
            x += a * np.sin(TWO_PI * freq * r * t) * np.exp(-d * t)
    x *= np.clip(t / 0.002, 0, 1)
    return x * vel * 0.3


def brass(freq, dur, vel=1.0, rng=None, bright=1.0):
    n_hold = int(dur * SR)
    rel = 0.1
    n = n_hold + int(rel * SR) + 1
    t = np.arange(n) / SR
    f_inst = freq * (1 + 0.02 * np.exp(-t / 0.03) * -1)  # lips slide up into pitch
    f_inst *= 1 + 0.004 * np.clip((t - 0.15) / 0.2, 0, 1) * np.sin(TWO_PI * 5.2 * t)
    phase = TWO_PI * np.cumsum(f_inst) / SR
    fc = (500 + 2500 * bright * (1 - np.exp(-t / 0.05))) * (0.6 + 0.4 * vel)
    x = np.zeros(n)
    for k in range(1, 30):
        if k * freq > 14000:
            break
        x += np.sin(k * phase) / k * np.exp(-(k * freq) / fc)
    env = adsr(n_hold, 0.03, 0.1, 0.8, rel, n)
    return x * env * vel * 0.4


def pad(freq, dur, vel=1.0, rng=None, cutoff=1400.0):
    n_hold = int(dur * SR)
    rel = 1.2
    n = n_hold + int(rel * SR) + 1
    ks = np.arange(1, 20)
    amps = (1.0 / ks) * np.exp(-ks * freq / cutoff)
    x = np.zeros(n)
    for dt in (-0.006, 0.0, 0.0055):
        x += additive(freq, n, amps, detune=dt, rng=rng)
    env = adsr(n_hold, 0.7, 0.5, 0.9, rel, n)
    return x * env * vel * 0.09


def tremolo_strings(freq, dur, vel=1.0, rng=None, rate=12.0):
    n_hold = int(dur * SR)
    rel = 0.15
    n = n_hold + int(rel * SR) + 1
    ks = np.arange(1, 24)
    amps = (1.0 / ks) * np.exp(-ks * freq / 2200.0)
    x = additive(freq, n, amps, detune=-0.003, rng=rng) + additive(freq, n, amps, detune=0.003, rng=rng)
    t = np.arange(n) / SR
    trem = 0.55 + 0.45 * np.abs(np.sin(np.pi * rate * t))
    env = adsr(n_hold, 0.05, 0.1, 0.9, rel, n)
    return x * env * trem * vel * 0.12


# ---------------------------------------------------------------- percussion
def bodhran(vel=1.0, rng=None, low=True, length=0.5):
    n = int(length * SR)
    t = np.arange(n) / SR
    f0, f1 = (70, 95) if low else (120, 120)
    f = f0 + f1 * np.exp(-t / 0.025)
    body = np.sin(TWO_PI * np.cumsum(f) / SR) * np.exp(-t / (0.16 if low else 0.07))
    body += 0.35 * np.sin(TWO_PI * np.cumsum(f * 1.58) / SR) * np.exp(-t / 0.05)
    noise = rng.standard_normal(n)
    slap = fft_filter(noise, lo=200, hi=2500 if low else 3500) * np.exp(-t / 0.012)
    x = body * (0.9 if low else 0.5) + slap * (0.35 if low else 0.6)
    return x * np.clip(t / 0.0015, 0, 1) * vel * 0.55


def tom(vel=1.0, rng=None, pitch=90.0, length=0.9):
    n = int(length * SR)
    t = np.arange(n) / SR
    f = pitch * (1 + 0.6 * np.exp(-t / 0.04))
    body = np.sin(TWO_PI * np.cumsum(f) / SR) * np.exp(-t / 0.28)
    slap = fft_filter(rng.standard_normal(n), lo=100, hi=1800) * np.exp(-t / 0.03)
    return (body + 0.4 * slap) * np.clip(t / 0.002, 0, 1) * vel * 0.6


def shaker(vel=1.0, rng=None, length=0.12):
    n = int(length * SR)
    t = np.arange(n) / SR
    x = fft_filter(rng.standard_normal(n), lo=4500, hi=12000)
    env = (t / 0.018) * np.exp(1 - t / 0.018)  # swish shape (peaks at 18 ms)
    return x * env * vel * 0.18


def tambourine(vel=1.0, rng=None, length=0.3):
    n = int(length * SR)
    t = np.arange(n) / SR
    hiss = fft_filter(rng.standard_normal(n), lo=6000, hi=14000) * np.exp(-t / 0.05)
    jingle = np.zeros(n)
    for fj in (5200, 6350, 7900, 9300, 10800):
        jingle += np.sin(TWO_PI * fj * (1 + rng.uniform(-0.01, 0.01)) * t + rng.uniform(0, 6.28))
    # many little discs hitting at slightly different times -> rough AM
    am = 0.6 + 0.4 * np.sign(np.sin(TWO_PI * 38 * t + rng.uniform(0, 6.28)))
    jingle *= am * np.exp(-t / 0.09) * 0.12
    return (hiss * 0.6 + jingle) * np.clip(t / 0.001, 0, 1) * vel * 0.3


def thunder(rng, length=4.0, vel=1.0):
    n = int(length * SR)
    t = np.arange(n) / SR
    w = rng.standard_normal(n)
    x = fft_filter(w, lo=25, hi=180, order=2)
    crack = fft_filter(w, lo=300, hi=2500) * np.exp(-t / 0.15) * 0.25
    env = (1 - np.exp(-t / 0.08)) * np.exp(-t / 1.3)
    rumble = 1 + 0.5 * np.sin(TWO_PI * 1.7 * t) * np.sin(TWO_PI * 0.6 * t)
    x = x * env * rumble + crack
    return x / (np.max(np.abs(x)) + 1e-9) * vel * 0.5


def sea_wind(n, rng, lo=150, hi=1100, swell_periods=(16, 7), depth=0.6):
    """Circular, loopable pink-ish noise with slow swells (sea + wind)."""
    w = rng.standard_normal(n)
    X = np.fft.rfft(w)
    f = np.fft.rfftfreq(n, 1 / SR)
    H = 1 / np.sqrt(np.maximum(f, 20) / 20)
    H /= np.sqrt(1 + (f / hi) ** 4)
    H /= np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** 4)
    x = np.fft.irfft(X * H, n)
    x /= np.max(np.abs(x)) + 1e-9
    t = np.arange(n) / SR
    T = n / SR
    mod = np.ones(n)
    for p in swell_periods:  # whole number of swells per loop -> seamless
        cycles = max(1, round(T / p))
        mod += depth * 0.5 * np.sin(TWO_PI * cycles * t / T + rng.uniform(0, 6.28))
    return x * mod / (1 + depth)


# ----------------------------------------------------------------- the mixer
class Track:
    """Stereo circular buffer of length n (the loop) plus tail space."""

    def __init__(self, seconds, tail=6.0):
        self.n = int(round(seconds * SR))
        self.buses = {}
        self.tail = int(tail * SR)

    def bus(self, name):
        if name not in self.buses:
            self.buses[name] = np.zeros((2, self.n + self.tail))
        return self.buses[name]

    def add(self, bus, sig, t, pan=0.0, gain=1.0):
        b = self.bus(bus)
        start = int(round(t * SR)) % self.n
        L = min(len(sig), b.shape[1] - start)
        ang = (pan + 1) * np.pi / 4
        b[0, start:start + L] += sig[:L] * np.cos(ang) * gain
        b[1, start:start + L] += sig[:L] * np.sin(ang) * gain

    def folded(self, name):
        b = self.buses[name]
        out = b[:, :self.n].copy()
        rest = b[:, self.n:]
        k = 0
        while k < rest.shape[1]:
            m = min(self.n, rest.shape[1] - k)
            out[:, :m] += rest[:, k:k + m]
            k += m
        return out


def make_ir(seconds=2.2, rt60=1.8, seed=7, bright=0.5):
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = np.zeros((2, n))
    for ch in range(2):
        w = rng.standard_normal(n)
        dark = fft_filter(w, hi=2500)
        brt = fft_filter(w, hi=9000)
        decay = np.exp(-6.9 * t / rt60)
        mix = brt * np.exp(-t / 0.25) * bright + dark * (1 - bright * np.exp(-t / 0.25))
        ir[ch] = mix * decay * np.clip((t - 0.012) / 0.02, 0, 1)
        for d, g in ((0.017, 0.5), (0.029, 0.35), (0.041, 0.3), (0.057, 0.22)):
            k = int((d + 0.003 * ch) * SR)
            ir[ch, k] += g * (1 if rng.random() > 0.5 else -1)
    ir /= np.sqrt(np.sum(ir ** 2) / 2)
    return ir


def circular_convolve(x, ir):
    """Circular convolution of stereo x (2,n) with stereo IR (2,m), m<n."""
    n = x.shape[1]
    out = np.zeros_like(x)
    for ch in range(2):
        h = np.zeros(n)
        m = min(n, ir.shape[1])
        h[:m] = ir[ch, :m]
        out[ch] = np.fft.irfft(np.fft.rfft(x[ch]) * np.fft.rfft(h), n)
    return out


def circular_delay(x, delay_s, feedback=0.35, repeats=4, pingpong=True):
    d = int(delay_s * SR)
    out = np.zeros_like(x)
    g = 1.0
    for i in range(1, repeats + 1):
        g *= feedback
        shifted = np.roll(x, d * i, axis=1)
        if pingpong and i % 2 == 1:
            shifted = shifted[::-1]
        out += shifted * g
    return out


def oneshot(sig_stereo, peak_db=-3.0, fade_in=0.002, fade_out=0.03):
    """Normalise a non-looping sound effect, with tiny fades (no clicks)."""
    x = np.array(sig_stereo, dtype=np.float64)
    if x.ndim == 1:
        x = np.vstack([x, x])
    n = x.shape[1]
    fi, fo = int(fade_in * SR), int(fade_out * SR)
    x[:, :fi] *= np.linspace(0, 1, fi)
    x[:, n - fo:] *= np.linspace(1, 0, fo)
    x *= 10 ** (peak_db / 20) / (np.max(np.abs(x)) + 1e-12)
    return x


def write_wav(path, stereo):
    import wave
    x = np.clip(stereo, -1, 1)
    pcm = (x.T * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
