import json, os, signal, subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "static", "themes", "jyvaskyla", "audio")
files = sorted(f for f in os.listdir(root) if f.endswith(".ogg"))
srv = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "rangeserver.py"), "8767", root],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(30):
        try:
            urllib.request.urlopen("http://127.0.0.1:8767/", timeout=1); break
        except Exception:
            time.sleep(0.3)
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        page = b.new_page()
        page.on("pageerror", lambda e: print("pageerror", e))
        page.goto("http://127.0.0.1:8767/")
        res = page.evaluate("""async (files) => {
          const out = {};
          for (const f of files) {
            const a = document.createElement('audio');
            a.preload = 'auto'; a.src = '/' + f;
            document.body.appendChild(a);
            const r = await new Promise(res => {
              const done = (ok) => res({ok, duration: a.duration, readyState: a.readyState,
                                        error: a.error && a.error.code});
              a.addEventListener('canplaythrough', () => done(true), {once: true});
              a.addEventListener('error', () => done(false), {once: true});
              setTimeout(() => done(false), 15000);
            });
            const buf = await (await fetch('/' + f)).arrayBuffer();
            try {
              const ctx = new OfflineAudioContext(2, 44100, 44100);
              const ab = await ctx.decodeAudioData(buf);
              r.webaudio = {duration: ab.duration, channels: ab.numberOfChannels};
            } catch (e) { r.webaudio = String(e); }
            r.canPlayOgg = a.canPlayType('audio/ogg; codecs="vorbis"');
            out[f] = r;
          }
          return out;
        }""", files)
        for f, r in res.items():
            print(f"{f:24s} ok={r['ok']} duration={r['duration']:.2f} readyState={r['readyState']} "
                  f"webaudio={r['webaudio']} canPlay={r['canPlayOgg']}")
        b.close()
finally:
    os.kill(srv.pid, signal.SIGTERM)
    srv.wait()
    print("server pid", srv.pid, "stopped")
