"""Only for looking into it. Removed before this goes to main."""
import os, re, sys, wave, subprocess, tempfile, numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app')]
import webimport as W, live_posts as T
from playwright.sync_api import sync_playwright
from concurrent.futures import ThreadPoolExecutor
from faster_whisper import WhisperModel
L = [u for u in dict.fromkeys(T.LINKS if isinstance(T.LINKS, list) else T.LINKS.split()) if re.search(r'facebook|instagram', u)][int(sys.argv[1])::4]
M = WhisperModel('small', compute_type='int8')
def ears(u):
    try:
        d = tempfile.mkdtemp(); p = d + '/v.mp4'; open(p, 'wb').write(W.video(u)); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-t', '301', '-ar', '16000', '-ac', '1', p + '.wav'], check=True, timeout=60)
        with wave.open(p + '.wav') as f: x = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
        if len(x) > 300 * 16000: print('LONG'); return ''
        s, i = M.transcribe(x, vad_filter=True); t = ' '.join(a.text.strip() for a in s); print('EAR', i.language, f'{len(x)/16000:.0f}s', len(t.split()), t[:250]); return t if len(t.split()) > 11 else ''
    except Exception as e: print('EARERR', repr(e)[:150]); return ''
cache = {}
def page(u):
    if u in cache: return cache[u]
    try: a, h = W.fetch(u); return {'url': a, 'html': h}
    except Exception as e: return {'error': str(e)}
with ThreadPoolExecutor(6) as p: cache = dict(zip(L, p.map(page, L)))
with sync_playwright() as p:
    g = p.chromium.launch(channel='chrome').new_page(); g.goto('about:blank'); g.expose_function('getPage', page); g.expose_function('getEars', ears)
    g.evaluate("()=>{window.api=async(p,q)=>{const r=await getPage(q.url);if(r.error)throw Error(r.error);return r}}")
    for f in ('text.js', 'reader.js', 'post.js'): g.add_script_tag(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'web', f))
    g.evaluate("()=>Post.useEars(v=>getEars(v))")
    for u in L:
        r = g.evaluate("async u=>{try{const r=await Post.open(u);return{t:r.title,i:r.ingredients.map(x=>[x.amount,x.unit,x.item].filter(Boolean).join(' ').slice(0,38)),s:r.steps,q:r.unsure||[]}}catch(e){return{e:e.message}}}", u)
        if 'e' in r: print('NO', u[-60:], r['e'][:90], flush=True)
        else:
            v = any('said in the video, so' in x for x in r['q']); print('SPOKEN' if v else 'YES', u[-60:], '|', r['t'][:50], '|', len(r['i']), '|', '; '.join(r['i']) if v else '', '|', ' / '.join(r['s'])[:500] if v else '', flush=True)
