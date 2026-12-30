"""Run after installing on Windows: does the installed app really replace and restart itself?"""
import hashlib, http.server, json, os, subprocess, sys, threading, time, urllib.request
exe, setup = sys.argv[1:3]; data = open(setup, 'rb').read(); hits = []
class S(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        hits.append(s.path); u = f'http://127.0.0.1:{s.server.server_port}/setup.exe'
        b = data if s.path == '/setup.exe' else json.dumps((lambda d: [d, {**d, 'tag_name': 'v1.5.0'}] if '?' in s.path else d)({'tag_name': 'v99.0.0', 'assets': [{'name': 'RecipeBoxSetup.exe', 'browser_download_url': u, 'digest': 'sha256:' + hashlib.sha256(data).hexdigest()}]})).encode()
        s.send_response(200); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
h = http.server.ThreadingHTTPServer(('127.0.0.1', 0), S); threading.Thread(target=h.serve_forever, daemon=True).start()
pids = lambda: {l.split('","')[1] for l in subprocess.run(['tasklist', '/fi', 'imagename eq Recipe Box.exe', '/fo', 'csv', '/nh'], capture_output=True, text=True).stdout.splitlines() if 'Recipe Box' in l}
def api(p, b={}): return json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8737/api/' + p, json.dumps(b).encode(), {'Content-Type': 'application/json'}), timeout=60))
def up(n=90):
    for _ in range(n):
        try: return urllib.request.urlopen('http://127.0.0.1:8737/hello', timeout=2).read()
        except OSError: time.sleep(1)
    f = os.path.expanduser(r'~\Documents\Recipe Box\App data\problem.txt')
    sys.exit(f'Recipe Box is not running. Programs: {pids()}. Asked for: {hits}. {open(f).read()[-3000:] if os.path.exists(f) else "No problem was written down."}')
subprocess.Popen([exe], env={**os.environ, 'RECIPEBOX_NOWINDOW': '1', 'RECIPEBOX_UPDATE_API': f'http://127.0.0.1:{h.server_port}/latest'}); up(); before = pids()
r = api('save', {'title': 'Keep me', 'ingredients': [{'amount': '1', 'unit': 'cup', 'item': 'rice'}], 'steps': ['Boil.']})
u = api('update', {'force': True}); assert u['newer'] == '99.0.0' and u['ask'] and not u['auto'], u        # asks, unless told otherwise
api('settings', {'updates': 'auto'}); assert api('update')['auto']
def swap(**q):
    before = pids(); api('update/install', q)
    for _ in range(90):
        time.sleep(1)
        if pids() and not pids() & before: return up()
    sys.exit('It did not restart')
swap()
up(); assert '/setup.exe' in hits and any(x['id'] == r['id'] for x in api('recipes')); assert api('update', {'force': True})['auto'] is False
# going back runs the older installer, and then it stays there
assert [x['version'] for x in api('update/older')] == ['1.5.0']; swap(back='1.5.0'); assert api('settings')['updates'] == 'stay' and not api('update', {'force': True})['ask'] and any(x['id'] == r['id'] for x in api('recipes'))
print('UPDATE WORKED', before, '->', pids())
