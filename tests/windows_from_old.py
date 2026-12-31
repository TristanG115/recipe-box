"""Run on Windows: an older Recipe Box is open in the window that Edge draws, and updates itself, as it does for people. What do they see then?
Usage: windows_from_old.py "Recipe Box.exe" old-installer new-installer [folder for pictures]"""
import hashlib, http.server, json, os, shutil, subprocess, sys, tempfile, threading, time
import windows_window as V
exe, old, new, shots = (sys.argv + [''])[1:5]; sys.argv = sys.argv[:2] + [shots]; data = open(new, 'rb').read(); APP = os.path.expanduser(r'~\Documents\Recipe Box\App data'); V.kill() if V.pids() else None
class S(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        u = f'http://127.0.0.1:{s.server.server_port}/setup.exe'; b = data if s.path == '/setup.exe' else json.dumps({'tag_name': 'v100.0.0', 'assets': [{'name': 'RecipeBoxSetup.exe', 'browser_download_url': u, 'digest': 'sha256:' + hashlib.sha256(data).hexdigest()}]}).encode()
        s.send_response(200); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
h = http.server.ThreadingHTTPServer(('127.0.0.1', 0), S); threading.Thread(target=h.serve_forever, daemon=True).start()
quiet = {**os.environ, 'RECIPEBOX_NOWINDOW': '1'}; seen = {k: v for k, v in os.environ.items() if k != 'RECIPEBOX_NOWINDOW'}
subprocess.run(['reg', 'add', r'HKLM\SOFTWARE\Policies\Microsoft\Edge', '/v', 'HideFirstRunExperience', '/t', 'REG_DWORD', '/d', '1', '/f'], capture_output=True)
subprocess.run(['taskkill', '/f', '/im', 'msedge.exe'], capture_output=True); shutil.rmtree(os.path.dirname(APP), ignore_errors=True)
subprocess.Popen([old, '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART'], env=quiet).wait(180); V.until(V.answers, 60, 'the old one'); was = V.answers(); other = os.path.join(tempfile.mkdtemp(), 'other copy'); shutil.copytree(os.path.dirname(exe), other); other = os.path.join(other, 'Recipe Box.exe')
r = V.api('save', {'title': 'Keep me', 'ingredients': [{'amount': '1', 'unit': 'cup', 'item': 'rice'}], 'steps': ['Boil.']}); V.api('settings', {'toured': True, 'onPhone': 'no', 'seen': '99.0.0'}); V.kill()
edge = lambda: [x for _, x in V.windows('msedge.exe', 'chrome.exe')]
subprocess.Popen([exe], env={**seen, 'RECIPEBOX_UPDATE_API': f'http://127.0.0.1:{h.server_port}/latest'}); V.until(edge, 60, 'the old window'); print(was, 'is open:', edge(), 'own windows:', V.windows())
for _ in range(180):                                       # it finds the update, installs it and starts again
    a = V.answers()
    if a and a != was: break
    time.sleep(1)
else: V.snap('it did not update'); sys.exit(f'It did not update. Edge: {edge()}')
t = time.time(); V.until(lambda: V.windows() and not edge(), 60, f'the new window alone, Edge has {edge()}'); time.sleep(6); V.snap(f'updated from {was.decode().split()[-1]}')
W = V.windows(); assert [x for _, x in W] == ['Recipe Box'] and not edge(), (W, edge()); assert not [x for _, x in V.inside(W[0][0]) if 'Opening' in x], 'the page did not come'
assert any(x['id'] == r['id'] for x in V.api('recipes')); V.kill(); print('UPDATED FROM', was, 'to', a, 'and the new window was alone after', round(time.time() - t - 6), 's')

# two copies on one computer, such as one from the Store that is still old. They share the recipes and the address.
alone = {'RECIPEBOX_UPDATE_API': 'http://127.0.0.1:1/'}; mine = lambda: any(x['id'] == r['id'] for x in V.api('recipes')); drawn = lambda: V.windows() and not [x for w, _ in V.windows() for _, x in V.inside(w) if 'Opening' in x]
def watch():
    """Notices every new window of a browser from now on. It closes itself again in a moment, and asking Windows for its programs takes longer than that."""
    def look():
        out = {}
        def one(h, _):
            c = V.ctypes.create_unicode_buffer(100); V.u32.GetClassNameW(h, c, 100)
            if c.value.startswith('Chrome_WidgetWin') and V.u32.IsWindowVisible(h) and ('Recipe Box' in V.text(h) or '127.0.0.1' in V.text(h)): out[h] = V.text(h)
            return True
        V.u32.EnumWindows(V.EACH(one), 0); return out
    before = set(look()); got = {}
    def run():
        end = time.time() + 40
        while time.time() < end: got.update({h: t for h, t in look().items() if h not in before}); time.sleep(.02)
    threading.Thread(target=run, daemon=True).start(); return lambda: list(got.values())
subprocess.Popen([other], env={**quiet, **alone}); V.until(lambda: V.answers() == was, 60, 'the other copy')
subprocess.Popen([new, '/SILENT', '/SUPPRESSMSGBOXES', '/NORESTART'], env={**seen, **alone}).wait(180); V.its_own(set()); V.until(drawn, 30, 'the page of the other copy'); assert V.answers() == was and mine(); print('this copy was updated while the other one ran: one window')
for h, _ in V.windows(): V.u32.PostMessageW(h, 0x10, 0, 0)
V.until(lambda: not V.windows(), 15, 'closing'); subprocess.Popen([exe], env={**seen, **alone}); V.its_own(set()); V.until(drawn, 30, 'the page of the other copy'); assert mine(); print('the other one ran first: one window'); V.kill()
subprocess.Popen([exe], env={**seen, **alone}); one = V.its_own(set()); V.until(lambda: V.answers() == a, 30, 'this copy'); fresh = watch(); subprocess.Popen([other], env={**seen, **alone}); V.until(fresh, 30, 'the window of the other copy'); print('it opened', fresh()); V.until(lambda: not edge(), 30, 'that window making way'); assert V.its_own(set()) == one and mine(); print('this one ran first: one window, the same'); V.kill(); print('TWO COPIES WORKED')
