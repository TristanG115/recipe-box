"""Only for looking into it. Removed before this goes to main."""
import json, re, sys, subprocess, urllib.request, concurrent.futures as C
S = {'User-Agent': 'Mozilla/5.0 (compatible; RecipeBox/1.9; +https://github.com/TristanG115/recipe-box)', 'Accept': 'text/html,application/xhtml+xml', 'Accept-Language': 'en-US,en;q=0.9'}
L = '''https://www.facebook.com/share/r/1ADx23macc
https://www.facebook.com/share/r/1D8u551rvY
https://www.facebook.com/reel/1279600495953859
https://www.facebook.com/reel/1380816476443408
https://www.facebook.com/reel/1449664100263555
https://www.facebook.com/reel/1668331678345031
https://www.facebook.com/reel/1782855178945272
https://www.facebook.com/reel/2025761834528465
https://www.facebook.com/chefdong2014/videos/chef-dong-receipe-chicken-fried-rice/2764760273571678/
https://www.facebook.com/notanothercookingshow/videos/roasted-chicken-with-easy-pan-gravy/168415330512681/
https://www.instagram.com/reel/CjIr9ZSr51o'''.split()
def get(u, n=60_000_000):
    with urllib.request.urlopen(urllib.request.Request(u, headers=S), timeout=30) as f: return f.headers.get('Content-Type'), f.read(n)
def one(a):
    n, u = a
    try:
        t = get(u)[1].decode('utf-8', 'replace'); K = {}
        for k in ('browser_native_sd_url', 'browser_native_hd_url', 'playable_url', 'progressive_url', 'captions_url', 'video_versions', 'base_url'):
            K[k] = len(re.findall('"' + k + '"', t))
        aud = re.findall(r'"mime_type":"(audio[^"]*)"', t)[:1]
        m = re.search(r'"(?:browser_native_sd_url|progressive_url|playable_url)":"((?:[^"\\]|\\.)+)"', t) or re.search(r'"video_versions":\[\{[^\]]*?"url":"((?:[^"\\]|\\.)+)"', t)
        if not m: return n, u, K, aud, 'no video', None
        v = json.loads('"' + m[1] + '"'); ct, b = get(v); p = f'/tmp/v{n}.mp4'; open(p, 'wb').write(b); w = p[:-3] + 'wav'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-ar', '16000', '-ac', '1', w], check=True, timeout=60); p = w
        caps = [json.loads('"' + x + '"') for x in re.findall(r'"captions_url":"((?:[^"\\]|\\.)+)"', t)][:1]
        aud = [re.sub(r'\s+', ' ', re.sub(r'(?m)^(\d+|.*-->.*)$', '', get(c)[1].decode('utf-8', 'replace')))[:300] for c in caps] or ['no captions']
        return n, u, K, aud, f'{v.split("/")[2]} {ct} {len(b)}', p
    except Exception as e: return n, u, {}, [], repr(e)[:120], None
with C.ThreadPoolExecutor(6) as p: R = list(p.map(one, list(enumerate(L))[int(sys.argv[1])::3]))
from faster_whisper import WhisperModel
import wave, numpy as np
def sound(p):
    with wave.open(p) as f: return np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
M = WhisperModel('base', compute_type='int8')
for n, u, K, aud, w, p in R:
    said = ''
    if p:
        try: s, i = M.transcribe(sound(p), vad_filter=True); said = f'{i.duration:.0f}s {i.language} ' + ' '.join(x.text.strip() for x in s)
        except Exception as e: said = repr(e)[:80]
    print('VID', u[24:75], K.get('captions_url'), 'CAPTIONS', aud, w, '| SAID', len(said.split()), said[:330].replace('\n', ' '), flush=True)
