"""Which window is opened, and by whom. What the window itself does is tried on Windows, by tests/windows_window.py."""
import http.server, json, socket, sys, threading
import app, window as D

def opens(monkeypatch, can):
    got = []; monkeypatch.setattr(D, 'show', lambda u, instead, another=False: got.append(('own', u, another)) or can); monkeypatch.setattr(app, 'show_page', lambda u, own=False: got.append(('browser', u, own)))
    monkeypatch.delenv('RECIPEBOX_NOWINDOW'); monkeypatch.setattr(sys, 'argv', ['app.py']); app.start(); app.option(opens=''); return got
def test_it_opens_its_own_window_and_no_browser(monkeypatch):
    got = opens(monkeypatch, True); u = f'http://127.0.0.1:{app.PORT}/'; app.window(); app.window('#taken'); assert got == [('own', u, False), ('own', u + '#taken', True)]
    got.clear(); app.option(opens='usual'); app.window(); assert got == [('browser', u, False)]; app.option(opens='')
def test_a_computer_that_cannot_draw_it_uses_the_browser(monkeypatch):
    got = opens(monkeypatch, False); app.window(); assert [g[0] for g in got] == ['own', 'browser'] and got[1][2] is True
def test_starting_it_twice_shows_the_window_there_is(monkeypatch):
    got = opens(monkeypatch, True); app.api('window', {'at': ''}); app.api('window', {'at': '#invite=https://a.example.dev/join/abcdefghijklmnop'}); app.api('window', {'at': 'javascript:alert(1)'})
    assert [g[1].split('/', 3)[3] for g in got] == ['', '#invite=https://a.example.dev/join/abcdefghijklmnop', '']
    asked = []
    class S(http.server.BaseHTTPRequestHandler):
        def log_message(s, *a): pass
        def do_POST(s): asked.append((s.path, json.loads(s.rfile.read(int(s.headers['Content-Length']))))); s.send_response(200); s.end_headers(); s.wfile.write(b'{}')
    h = http.server.HTTPServer(('127.0.0.1', 0), S); threading.Thread(target=h.serve_forever, daemon=True).start(); monkeypatch.setattr(app, 'PORT', h.server_port); got.clear()
    app.ask_window(); assert asked == [('/api/window', {'at': ''})] and not got
    h.shutdown(); h.server_close(); app.ask_window(); assert len(got) == 1          # nobody answers: this one shows a window itself
def test_one_that_hangs_gets_a_window_that_says_so(monkeypatch):
    got = opens(monkeypatch, True); s = socket.socket(); s.bind(('127.0.0.1', 0)); s.listen(5); monkeypatch.setattr(app, 'PORT', s.getsockname()[1]); monkeypatch.setattr(app, 'start', lambda: 1 / 0)
    app.main(); assert len(got) == 1 and got[0][0] == 'own'; s.close(); assert not app.stuck()
def test_the_old_edge_window_makes_way(monkeypatch):
    got = opens(monkeypatch, True); shut = []; monkeypatch.setattr(D, 'close_other', shut.append); q = {'title': 'Recipe Box abcdefgh12', 'at': ''}
    monkeypatch.setattr(D, 'can', lambda: False); assert app.api('moved', q) == {'moved': False} and not got          # it cannot have its own window: the old one stays
    monkeypatch.setattr(D, 'can', lambda: True); assert app.api('moved', q) == {'moved': True} and len(got) == 1
    for _ in range(50):
        if shut: break
        threading.Event().wait(.02)
    assert shut == [q['title']]; app.option(opens='usual'); assert app.api('moved', q) == {'moved': False}; app.option(opens='')
def test_websites_can_be_opened():
    """open() in app.js opens a recipe, so window.open() would do that too."""
    import os, re
    d = os.path.join(os.path.dirname(app.__file__), 'web')
    for n in ('app.js', 'family.js', 'more.js', 'share.js', 'kit.js', 'links.js', 'kitchen.js'): assert not re.search(r'window\.open\(', open(os.path.join(d, n), encoding='utf8').read()), n
