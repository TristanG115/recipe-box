"""Run after installing on Windows: does the installed app really replace and restart itself?"""
import random, hashlib, http.server, json, os, subprocess, sys, threading, time, urllib.request
exe, setup = sys.argv[1:3]; NEW = (sys.argv[3:] or ['99.0.0'])[0]; data = open(setup, 'rb').read(); hits = []; SCAN = int(os.environ.get('N', '1')) % 2; AGAIN = False
class S(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        hits.append(s.path); u = f'http://127.0.0.1:{s.server.server_port}/setup.exe'
        b = data if s.path == '/setup.exe' else json.dumps((lambda d: [d, {**d, 'tag_name': 'v1.5.0'}] if '?' in s.path else d)({'tag_name': 'v' + NEW, 'assets': [{'name': 'RecipeBoxSetup.exe', 'browser_download_url': u, 'digest': 'sha256:' + hashlib.sha256(data).hexdigest()}]})).encode()
        s.send_response(200); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
h = http.server.ThreadingHTTPServer(('127.0.0.1', 0), S); threading.Thread(target=h.serve_forever, daemon=True).start()
pids = lambda: {l.split('","')[1] for l in subprocess.run(['tasklist', '/fi', 'imagename eq Recipe Box.exe', '/fo', 'csv', '/nh'], capture_output=True, text=True).stdout.splitlines() if 'Recipe Box' in l}
def api(p, b={}): return json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8737/api/' + p, json.dumps(b).encode(), {'Content-Type': 'application/json'}), timeout=60))
def up(n=90):
    for _ in range(n):
        try: return urllib.request.urlopen('http://127.0.0.1:8737/hello', timeout=2).read()
        except OSError: time.sleep(1)
    import ctypes, glob
    from ctypes import wintypes as W
    u = ctypes.windll.user32; CB = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def text(h): b = ctypes.create_unicode_buffer(3000); u.GetWindowTextW(h, b, 3000); return b.value
    def top(h, _):
        q = W.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(q))
        if str(q.value) in pids(): print('WINDOW', repr(text(h))); u.EnumChildWindows(h, CB(lambda c, _: print('   ', repr(text(c))) or True), 0)
        return True
    u.EnumWindows(CB(top), 0)
    d = os.path.join(os.path.dirname(exe), '_internal'); print('FILES', len(glob.glob(d + '/**/*', recursive=True)), {n: os.path.getsize(os.path.join(d, n)) if os.path.exists(os.path.join(d, n)) else None for n in ('python312.dll', 'base_library.zip', 'VCRUNTIME140.dll')})
    for l in sorted(glob.glob(os.path.expandvars(r'%TEMP%\Setup Log*')), key=os.path.getmtime)[-1:]: print('LOG', open(l, errors='replace').read()[-9000:])
    f = os.path.expanduser(r'~\Documents\Recipe Box\App data\problem.txt')
    sys.exit(f'Recipe Box is not running. Programs: {pids()}. Asked for: {hits}. {open(f).read()[-3000:] if os.path.exists(f) else "No problem was written down."}')
subprocess.Popen([exe], env={**os.environ, 'RECIPEBOX_NOWINDOW': '1', 'RECIPEBOX_UPDATE_API': f'http://127.0.0.1:{h.server_port}/latest'}); up(); before = pids()
first = urllib.request.urlopen('http://127.0.0.1:8737/hello').read().decode().split()[-1]; many = [api('save', {'title': f'Crème “{n}” 🍮', 'ingredients': [{'amount': '1 1/2', 'unit': 'cup', 'item': 'flour'}], 'steps': ['Mix.', 'x' * n]}) for n in range(40)]; api('save', {**many[0], 'steps': ['Changed.']}); api('delete', {'id': many[1]['id']}); had = {x['id']: x for x in api('recipes')}
def whole():
    now = {x['id']: x for x in api('recipes')}; lost = [i for i, x in had.items() if i not in now or any(now[i].get(k) != x[k] for k in ('title', 'ingredients', 'steps'))]
    if lost: sys.exit(f'The update lost or changed {len(lost)} recipes: {lost[:5]}')
r = api('save', {'title': 'Keep me', 'ingredients': [{'amount': '1', 'unit': 'cup', 'item': 'rice'}], 'steps': ['Boil.']})
api('settings', {'updates': 'ask'}); u = api('update', {'force': True}); assert u['newer'] == NEW and u['ask'] and not u['auto'], u        # asks, unless told otherwise
api('settings', {'updates': 'auto'}); assert api('update')['auto']
held = []
def glob_logs():
    import glob
    return glob.glob(os.path.expandvars(r'%TEMP%\Setup Log*'))
def scanner():
    """What a virus scanner does: it opens a file the moment it is new. The program must not be started before it is done."""
    p = os.path.join(os.path.dirname(exe), '_internal', 'python312.dll'); end = time.time() + 60
    while os.path.exists(p) and time.time() < end: time.sleep(.005)
    while time.time() < end:
        try:
            with open(p, 'r+b'): held.append(1); time.sleep(random.choice((.5, 1, 1.4, 1.8, 2.5, 4)))
            again = time.time() + 9
            while time.time() < again:                      # and once more, when the program is started
                if AGAIN and pids():
                    try:
                        with open(p, 'r+b'): held.append(2); time.sleep(3); return
                    except OSError: pass
                time.sleep(.01)
            return
        except OSError: time.sleep(.005)
def swap(**q):
    before = pids(); SCAN and threading.Thread(target=scanner, daemon=True).start(); api('update/install', q)
    for _ in range(90):
        time.sleep(1)
        if pids() and not pids() & before: return up()
    sys.exit('It did not restart')
swap()
up(); whole(); last = urllib.request.urlopen('http://127.0.0.1:8737/hello').read().decode().split()[-1]; Z = [f for f in os.listdir(os.path.join(api('settings')['folder'], 'App data', 'backups')) if f.startswith(f'before {last}')]
assert first == last or Z, 'no copy was made before the update'
assert '/setup.exe' in hits and any(x['id'] == r['id'] for x in api('recipes')); assert api('update', {'force': True})['auto'] is False
# going back runs the older installer, and then it stays there
assert [x['version'] for x in api('update/older')] == ['1.5.0']; swap(back='1.5.0'); assert api('settings')['updates'] == 'stay' and not api('update', {'force': True})['ask'] and any(x['id'] == r['id'] for x in api('recipes'))
whole(); 
for n in range(40):
    t = time.time(); swap(back='1.5.0'); whole(); print('again', n, round(time.time() - t), flush=True)
print('TRIES', [l.split('   ')[-1].strip() for f in glob_logs() for l in open(f, errors='replace') if 'at try' in l]); print('UPDATE WORKED', first, last, before, '->', pids())
