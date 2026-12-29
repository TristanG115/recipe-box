"""Recipe Box: a small local app. Runs only on this computer (127.0.0.1)."""
import os, sys, json, re, time, uuid, shutil, threading, zipfile, subprocess, webbrowser, mimetypes, html
import urllib.request
from datetime import date
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'lib')]
import rparser as P, scan as S

import webimport as W, updater as U, feedback as F
from version import VERSION

PORT = int(os.environ.get('RECIPEBOX_PORT', 8737))
WEB = os.path.join(HERE, 'web')
def documents():
    """The real Documents folder, even when OneDrive has moved it."""
    if sys.platform == 'win32':
        import ctypes
        b = ctypes.create_unicode_buffer(520)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, b) == 0 and b.value: return b.value
    d = os.path.join(os.path.expanduser('~'), 'Documents')
    return d if os.path.isdir(d) else os.path.expanduser('~')
DATA = os.environ.get('RECIPEBOX_DATA') or os.path.join(documents(), 'Recipe Box')
MINE, APP = os.path.join(DATA, 'My Recipes'), os.path.join(DATA, 'App data')   # one to look in, one to leave alone
PROGRAM = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(HERE)
REC, OLD, DEL, BAK, SAVED, NOTES = (os.path.join(APP, x) for x in ('recipes', 'earlier versions', 'deleted', 'backups', 'old files', 'feedback'))
FOUND, SET, REJ = (os.path.join(APP, x) for x in ('search results.json', 'settings.json', 'rejected.json'))
lock = threading.Lock(); idle = 0; job = None

def jload(p, d=None):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return d
def jsave(p, o):
    t = p + '.tmp'
    with open(t, 'w', encoding='utf-8') as f: json.dump(o, f, indent=1, ensure_ascii=False)
    os.replace(t, p)
def rid(s):
    if not re.fullmatch(r'[a-z0-9]{6,40}', s or ''): raise ValueError('Bad recipe id')
    return s

def setup():
    if os.path.isdir(os.path.join(DATA, 'recipes')) and not os.path.isdir(APP):   # tidy the first version's layout
        os.makedirs(APP)
        for n in ('recipes', 'earlier versions', 'deleted', 'backups', 'old files', 'search results.json', 'settings.json', 'rejected.json'):
            if os.path.exists(os.path.join(DATA, n)): os.replace(os.path.join(DATA, n), os.path.join(APP, n))
    first = not os.path.isdir(REC)
    for d in (REC, OLD, DEL, BAK, SAVED, NOTES, MINE): os.makedirs(d, exist_ok=True)
    if first:
        for r in jload(os.path.join(HERE, 'starter.json'), []): save(r)
    b = os.path.join(BAK, f'recipes {date.today()}.zip')
    if not os.path.exists(b) and os.listdir(REC):
        with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
            for f in os.listdir(REC): z.write(os.path.join(REC, f), f)
        for f in sorted(x for x in os.listdir(BAK) if x.endswith('.zip'))[:-30]: os.remove(os.path.join(BAK, f))

def gone(r):
    f = os.path.join(MINE, os.path.basename((r or {}).get('file') or '?'))
    if os.path.isfile(f): os.remove(f)
def readable(r):
    """A plain copy anyone can open from File Explorer, named after the recipe."""
    e = html.escape; base = re.sub(r'[<>:"/\\|?*\x00-\x1f]', ' ', r.get('title') or '')
    base = re.sub(r'\s+', ' ', base).strip(' .')[:80].strip() or 'Untitled recipe'
    if re.fullmatch(r'(?i)con|prn|aux|nul|com\d|lpt\d', base): base += ' recipe'
    gone(r); n, k = base + '.html', 2
    while os.path.exists(os.path.join(MINE, n)): n = f'{base} ({k}).html'; k += 1
    li = lambda x: ' '.join(v for v in (x.get('amount'), P.plural(x.get('unit'), x.get('amount')), x.get('item')) if v)
    body = ''.join(f'<li>{e(li(x))}</li>' for x in r.get('ingredients', []) if x.get('item'))
    steps = ''.join(f'<p>{e(x)}</p>' for x in r.get('steps', []) if x.strip())
    with open(os.path.join(MINE, n), 'w', encoding='utf-8') as f:
        f.write(f'<!doctype html><meta charset="utf-8"><title>{e(r.get("title") or "")}</title><style>body{{font:18px/1.5 Arial,sans-serif;max-width:800px;margin:40px auto;padding:0 20px}}h1{{color:#3f5a1f}}ul{{color:#3f5a1f;font:italic 20px/1.5 Garamond,Georgia,serif;padding-left:20px}}</style>'
                f'<h1>{e(r.get("title") or "")}</h1><ul>{body}</ul>{steps}<p style="white-space:pre-wrap">{e(r.get("notes") or "")}</p>')
    r['file'] = n
def recipes():
    out = [jload(os.path.join(REC, f)) for f in os.listdir(REC) if f.endswith('.json')]
    return sorted((r for r in out if r), key=lambda r: r['title'].lower())
def save(r):
    r['id'] = rid(r.get('id') or uuid.uuid4().hex[:12]); p = os.path.join(REC, r['id'] + '.json')
    with lock:
        if os.path.exists(p):                              # keep one earlier copy per day
            o = os.path.join(OLD, f"{r['id']} {date.today()}.json")
            if not os.path.exists(o): shutil.copy2(p, o)
        r['file'] = (jload(p, {}) or {}).get('file', ''); readable(r)
        r['changed'] = int(time.time()); jsave(p, r)
    return r

def decide(n, status, recipe=None):
    f = job.found[int(n)]; no = set(jload(REJ, []))
    if recipe: f['recipe'] = recipe; f['title'] = recipe.get('title') or f['title']
    if status == 'accepted' and f['status'] != 'accepted':
        if not f.get('recipe'): raise ValueError('Preview this one first so it can be read.')
        f['recipeId'] = save({**f['recipe'], 'found': f['hash'], 'source': f['path']})['id']
    if status != 'accepted' and f.get('recipeId'):
        p = f.pop('recipeId') + '.json'
        if os.path.exists(os.path.join(REC, p)): gone(jload(os.path.join(REC, p))); os.replace(os.path.join(REC, p), os.path.join(DEL, p))
    (no.add if status == 'rejected' else no.discard)(f['hash'])
    f['status'] = status; jsave(REJ, sorted(no)); jsave(FOUND, job.found); return {'recipeId': f.get('recipeId')}

def api(path, q):
    global job
    if path == 'ping': return {}
    if path == 'recipes': return recipes()
    if path == 'save': return save(q)
    if path == 'delete':
        f = rid(q['id']) + '.json'; gone(jload(os.path.join(REC, f))); os.replace(os.path.join(REC, f), os.path.join(DEL, f)); return {}
    if path == 'restore':
        f = rid(q['id']) + '.json'; os.replace(os.path.join(DEL, f), os.path.join(REC, f)); save(jload(os.path.join(REC, f))); return {}
    if path == 'settings':
        st = jload(SET, {}) or {}
        if 'feedbackLink' in q:
            q['feedbackLink'] = q['feedbackLink'].strip()
            if q['feedbackLink'] and not F.valid(q['feedbackLink']): raise ValueError('That is not a Discord webhook link.')
        if q: st.update(q); jsave(SET, st)
        link = st.pop('feedbackLink', '')                  # never sent back to the page
        return {**st, 'folder': DATA, 'mine': MINE, 'program': PROGRAM, 'version': VERSION, 'canSend': bool(link)}
    if path == 'web': return W.get(q['url'])
    if path == 'update': return U.check(q.get('force'))
    if path == 'update/install': return U.install()
    if path == 'feedback':
        if not q.get('text', '').strip(): raise ValueError('Type a few words first.')
        d = F.keep(NOTES, q['text'].strip(), q.get('image'), q.get('screen', ''))
        left = F.send_waiting(NOTES, (jload(SET, {}) or {}).get('feedbackLink', ''))
        return {'sent': left == 0, 'folder': d}
    if path == 'line': return P.parse_line(q['text'])
    if path == 'parse':
        got = P.parse_any(q['text']) if not q.get('title') else []
        return got[0] if got else P.parse_text(q['text'], q.get('title', ''))
    if path == 'drives': return S.drives()
    if path == 'scan/start':
        roots = [r for r in q['roots'] if os.path.isdir(r)]
        if not roots: raise ValueError('That folder was not found. Check the spelling.')
        if job: job.stop = True
        known = {r['found'] for r in recipes() if r.get('found')}; no = jload(REJ, [])
        job = S.Scan(roots, [DATA, os.path.dirname(HERE)], known, no, lambda f: jsave(FOUND, f)); return {}
    if path == 'scan/stop':
        if job: job.stop = True
        return {}
    if path == 'scan/clear':
        if job: job.stop = True
        job = None
        if os.path.exists(FOUND): os.remove(FOUND)
        return {}
    if path == 'scan': return job.state(int(q.get('since', 0))) if job else {'running': False, 'files': 0, 'total': 0, 'found': []}
    if path == 'decide': return decide(q['id'], q['status'], q.get('recipe'))
    if path == 'show':                                     # point to the original in File Explorer
        t = job.found[int(q['id'])]['path'] if 'id' in q else {'program': PROGRAM, 'feedback': NOTES}.get(q.get('what'), MINE)
        if sys.platform == 'win32': subprocess.Popen(f'explorer /select,"{t}"' if 'id' in q else f'explorer "{t}"')
        else: subprocess.Popen(['xdg-open', os.path.dirname(t) if 'id' in q else t])
        return {}
    if path == 'keep':                                     # copy an old file or folder somewhere safe
        f = job.found[int(q['id'])]; src = f['path']; dst = os.path.join(SAVED, os.path.basename(src))
        n = 2
        while os.path.exists(dst): dst = os.path.join(SAVED, f'{n} {os.path.basename(src)}'); n += 1
        shutil.copytree(src, dst) if os.path.isdir(src) else shutil.copy2(src, dst)
        return {'to': dst}
    raise KeyError(path)

class H(BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def ok_host(s): return s.headers.get('Host') in (f'127.0.0.1:{PORT}', f'localhost:{PORT}')
    def out(s, code, body, kind='application/json'):
        s.send_response(code); s.send_header('Content-Type', kind); s.send_header('Content-Length', str(len(body)))
        s.send_header('Cache-Control', 'no-store'); s.send_header('X-Content-Type-Options', 'nosniff'); s.end_headers(); s.wfile.write(body)
    def file(s, root, rel):
        p = os.path.realpath(os.path.join(root, rel))
        if not p.startswith(os.path.realpath(root) + os.sep) or not os.path.isfile(p): return s.out(404, b'{}')
        k = {'.js': 'text/javascript', '.woff2': 'font/woff2', '.css': 'text/css', '.gz': 'application/octet-stream'}.get(os.path.splitext(p)[1]) or mimetypes.guess_type(p)[0] or 'application/octet-stream'
        with open(p, 'rb') as f: s.out(200, f.read(), k)
    def do_GET(s):
        if not s.ok_host(): return s.out(403, b'{}')
        u = urllib.request.unquote(s.path.split('?')[0])
        if u == '/': return s.file(WEB, 'index.html')
        if u == '/hello': return s.out(200, b'recipe-box ' + VERSION.encode())
        m = re.fullmatch(r'/found/(\d+)', u)
        if m and job and int(m[1]) < len(job.found) and job.found[int(m[1])]['type'] == 'picture':
            f = job.found[int(m[1])]['path']; return s.file(os.path.dirname(f), os.path.basename(f))
        s.file(WEB, u.lstrip('/'))
    def do_POST(s):
        global idle
        # the JSON rule stops other websites from talking to this app
        if not s.ok_host() or not s.headers.get('Content-Type', '').startswith('application/json'): return s.out(403, b'{}')
        idle = 0
        try:
            q = json.loads(s.rfile.read(int(s.headers.get('Content-Length', 0))) or b'{}')
            s.out(200, json.dumps(api(s.path[5:], q)).encode())
        except Exception as e:
            msg = str(e) if isinstance(e, ValueError) else f'Something went wrong ({type(e).__name__}: {e})'
            s.out(400, json.dumps({'error': msg}).encode())

def window():
    if os.environ.get('RECIPEBOX_NOWINDOW'): return
    url = f'http://127.0.0.1:{PORT}/'
    for base in (os.environ.get('ProgramFiles(x86)'), os.environ.get('ProgramFiles')):
        for exe in ('Microsoft\\Edge\\Application\\msedge.exe', 'Google\\Chrome\\Application\\chrome.exe'):
            p = os.path.join(base or '', exe)
            if base and os.path.exists(p): subprocess.Popen([p, '--app=' + url, '--start-maximized']); return
    webbrowser.open(url)

def main():
    global idle, job
    try:
        if urllib.request.urlopen(f'http://127.0.0.1:{PORT}/hello', timeout=2).read().startswith(b'recipe-box'): return window()
    except OSError: pass
    setup()
    if os.path.exists(FOUND): job = S.Scan.saved(jload(FOUND, []))
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    threading.Thread(target=lambda: F.send_waiting(NOTES, (jload(SET, {}) or {}).get('feedbackLink', '')), daemon=True).start()
    if '--updated' not in sys.argv: window()                # after an update the open window reconnects by itself
    while idle < 20 or (job and job.running): time.sleep(30); idle += 1   # quits about 10 minutes after the window closes

if __name__ == '__main__':
    try: main()
    except Exception:
        import traceback
        os.makedirs(APP, exist_ok=True)
        with open(os.path.join(APP, 'problem.txt'), 'a', encoding='utf-8') as f: f.write(time.ctime() + '\n' + traceback.format_exc() + '\n')
        raise
