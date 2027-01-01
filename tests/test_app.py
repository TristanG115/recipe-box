import os, json, time, threading, hashlib, pytest
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
import app, webimport as W, updater as U, feedback as F

got = {}
class Site(BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        body = {'/r': b'<h1>caf\xc3\xa9</h1>', '/setup.exe': b'NEW', '/feedback.json': json.dumps({'to': got.get('to', '')}).encode()}.get(s.path)
        if s.path == '/latest':
            u = f'http://127.0.0.1:{s.server.server_port}'
            body = json.dumps({'tag_name': 'v99.0.0', 'body': '', 'assets': [{'name': 'RecipeBoxSetup.exe', 'browser_download_url': u + '/setup.exe', 'digest': 'sha256:' + got.get('sha', '')}]}).encode()
        s.send_response(200 if body else 403); s.send_header('Content-Type', 'text/html; charset=utf-8'); s.end_headers(); s.wfile.write(body or b'')
    def do_POST(s):
        got['path'] = s.path; got['post'] = s.rfile.read(int(s.headers['Content-Length'])); s.send_response(got.get('code', 204)); s.end_headers()
@pytest.fixture(scope='module')
def site():
    h = HTTPServer(('127.0.0.1', 0), Site); threading.Thread(target=h.serve_forever, daemon=True).start(); yield f'http://127.0.0.1:{h.server_port}'; h.shutdown()

def test_fetching_a_page(site):
    u, page = W.fetch(site + '/r'); assert u.endswith('/r') and page == '<h1>café</h1>' and app.api('web/page', {'url': site + '/r'})['html'] == page
    with pytest.raises(ValueError, match='would not let'): W.fetch(site + '/blocked')
    with pytest.raises(ValueError, match='web address'): W.fetch('apple pie')
    first = lambda u: W.names(u)[0]['User-Agent']; meta = ('https://www.instagram.com/reel/x/', 'https://www.threads.com/@a/post/b', 'https://www.facebook.com/share/r/x/', 'https://m.facebook.com/a')
    assert all('RecipeBox/' in h['User-Agent'] and 'Chrome' not in h['User-Agent'] for u in meta for h in W.names(u)) and all(first(u) == W.UA and len(W.names(u)) == 3 for u in ('https://example.com/facebook.com/', 'https://instagram.com.evil.example/'))

def test_a_readable_copy_in_another_language():
    """It runs the right way, and a foreign measure does not get an s."""
    app.start(); r = app.save({'title': 'كعكة', 'ingredients': [{'amount': '2', 'unit': u, 'item': i} for u, i in (('أكواب', 'طحين'), ('koppar', 'mjöl'), ('msk', 'socker'), ('cup', 'flour'), ('scoop', 'ice'))], 'steps': ['اخبز.'], 'notes': ''}); t = open(os.path.join(app.MINE, r['file']), encoding='utf-8').read()
    assert '<ul dir="auto">' in t and '<li>2 أكواب طحين</li><li>2 koppar mjöl</li><li>2 msk socker</li><li>2 cups flour</li><li>2 scoops ice</li>' in t; app.api('delete', {'id': r['id']})
def test_saving_keeps_a_readable_copy():
    app.start(); mine = lambda: sorted(os.listdir(app.MINE))
    r = app.save({'title': 'Soup: "best"?', 'ingredients': [{'amount': '2', 'unit': 'cup', 'item': 'water'}], 'steps': ['Boil.'], 'notes': ''}); assert 'Soup best.html' in mine()
    app.save({**r, 'title': 'Stew', 'file': ''}); assert 'Stew.html' in mine() and not any(n.startswith('Soup') for n in mine())
    app.api('delete', {'id': r['id']}); assert 'Stew.html' not in mine()
    app.api('restore', {'id': r['id']}); assert 'Stew.html' in mine()

def test_feedback(site, monkeypatch):
    """Everything goes to the maker of the app, whoever writes it, family or not."""
    monkeypatch.setattr(F, 'WHERE', site + '/feedback.json'); monkeypatch.setattr(F, '_to', [0, '']); send = lambda **q: app.api('feedback', {'screen': 'Home', **q})
    assert send(text='Too small', image='data:image/png;base64,iVBORw0KGgo=')['sent'] is False          # the project does not say where yet, so it waits
    for bad in ('http://evil.example', 'https://a.example/path', 'file:///x'): got['to'] = bad; F._to[:] = 0, ''; assert F.maker() == ''
    got['to'] = site; F._to[:] = 0, ''; assert send(text='Second') ['sent'] is True and got['path'] == '/feedback'      # and sends the one that was waiting
    q = json.loads(got['post']); assert q['text'].startswith('Second') and set(q) == {'text', 'who', 'family'}
    # the details go along, and the end of them is dropped before a server would refuse the note
    send(text='More', kind='wrong', reply='a@b.co', no='AB23CD', details='Report AB23CD'); q = json.loads(got['post']); assert (q['kind'], q['reply'], q['no'], q['details']) == ('wrong', 'a@b.co', 'AB23CD', 'Report AB23CD')
    d = F.keep(app.NOTES, 'Big', 'data:image/jpeg;base64,/9j/' + 'A' * 860_000, 'Home', '', {'details': 'START' + 'é' * 59_000}); q = F.pack(d); assert q['image'] and q['details'].startswith('START') and len(json.dumps(q)) <= 900_000; os.remove(os.path.join(d, 'not sent yet'))
    got['code'] = 500; r = send(text='Third'); assert r['sent'] is False and r['can'] is True and r['offline'] is False          # the server did answer, so it is not the internet
    F._to[1] = 'http://127.0.0.1:9'; r = send(text='Fourth'); assert r['sent'] is False and r['offline'] is True; F._to[1] = site
    got['code'] = 204; assert app.send_notes() == 0 and app.api('settings', {})['canSend'] is True

def test_a_link_that_did_not_work_is_told_without_a_name(site, monkeypatch):
    monkeypatch.setattr(F, 'WHERE', site + '/feedback.json'); monkeypatch.setattr(F, '_to', [0, '']); got['to'] = site; got.pop('path', 0)
    assert F.missed({'link': 'https://a.example/1', 'why': 'No recipe', 'who': 'Ann'}) is True and got['path'] == '/missed'
    calls = []; monkeypatch.setattr(F, 'missed', calls.append); app.option(missed=False); app.api('link/missed', {'link': 'https://a.example/1'}); time.sleep(.1); assert not calls
    app.option(missed=True); app.api('link/missed', {'link': 'https://a.example/1'}); time.sleep(.2); assert len(calls) == 1
def test_what_this_computer_says_about_itself(tmp_path, monkeypatch):
    """Where the program went wrong, without the name of the person's Windows account and without what is behind a link."""
    home = str(tmp_path / 'Aunt Bea'); monkeypatch.setattr(F.os.path, 'expanduser', lambda p: home if p == '~' else p); p = tmp_path / 'problem.txt'; p.write_text('Traceback ' + home + ' the end', encoding='utf-8'); F.slips.clear()
    try: raise ValueError(f'No {home}/x from https://a.example/p?key=SECRET')
    except ValueError as e: F.slip('open', e)
    t = F.about(str(tmp_path), str(p), 3, False, 0); F.slips.clear(); assert 'Recipes: 3 files' in t and 'open: ValueError: No ~/x from https://a.example/p' in t and 'test_app.py:' in t and 'Traceback ~ the end' in t and 'Bea' not in t and 'SECRET' not in t
    os.utime(p, (1, 1)); assert 'Traceback' not in F.about(str(tmp_path), str(p), 3, False, 0)

def test_opens_the_browser_people_chose(monkeypatch):
    run = []; monkeypatch.setattr(app.subprocess, 'Popen', lambda a: run.append(a)); monkeypatch.setattr(app.webbrowser, 'open', lambda u: run.append(['webbrowser', u])); url = 'http://127.0.0.1:8737/'
    J = os.path.join; monkeypatch.setattr(app.os.path, 'exists', lambda p: 'msedge' in p); monkeypatch.setenv('ProgramFiles(x86)', 'X'); monkeypatch.setenv('ProgramFiles', 'P')
    def says(exe, own=False): run.clear(); app._usual = (exe, exe and 'It'); app.show_page(url, own); assert len(run) == 1; return run[0]
    try:
        assert says(J('F', 'firefox.exe')) == [J('F', 'firefox.exe'), '-new-window', url] and says(J('B', 'brave.exe')) == [J('B', 'brave.exe'), '--app=' + url, '--start-maximized']
        assert says(J('S', 'strange.exe')) == ['webbrowser', url]
        assert 'msedge.exe' in says(J('F', 'firefox.exe'), True)[0] and 'msedge.exe' in says('')[0]          # asked for, or Windows does not say
        with pytest.raises(ValueError): app.api('browse', {'url': 'file:///c:/x.exe'})
        run.clear(); app.api('browse', {'url': 'https://www.instagram.com/p/x/'}); assert run == [['webbrowser', 'https://www.instagram.com/p/x/']]
    finally: app._usual = None
def test_it_is_a_window_of_its_own_unless_someone_wants_their_browser(monkeypatch):
    got = []; monkeypatch.setattr(app, 'show_page', lambda u, own=False: got.append((u, own))); monkeypatch.delenv('RECIPEBOX_NOWINDOW'); monkeypatch.setattr(sys, 'argv', ['app.py'])
    app.start(); app.option(opens=''); app.window(); app.option(opens='usual'); app.window(); app.option(opens='own'); app.window(); assert [o for _, o in got] == [True, False, True]
def test_the_save_button_brings_the_recipe_to_the_window(monkeypatch):
    got = []; monkeypatch.setattr(app, 'show_page', lambda u, own=False: got.append((u, own))); app.start(); app.option(opens=''); o = {'web': 'https://www.instagram.com/p/x/', 'text': 'Soup'}
    assert app.api('hand', {'o': o}) == {'here': True} and not got          # no window to bring it to, as in the tests
    monkeypatch.delenv('RECIPEBOX_NOWINDOW'); assert app.api('hand', {'o': o}) == {'here': False} and got == [(f'http://127.0.0.1:{app.PORT}/#taken', True)]
    assert app.api('handed', {}) == {'o': o} and app.api('handed', {}) == {'o': None}
    app.option(opens='usual'); assert app.api('hand', {'o': o}) == {'here': True} and len(got) == 1

@pytest.mark.skipif(sys.platform != 'win32', reason='Windows only')
def test_windows_says_which_browser():
    exe, name = app.usual(); assert os.path.exists(exe) and name, (exe, name)

def test_update_checks_the_download(site, monkeypatch):
    monkeypatch.setattr(U, 'API', site + '/latest'); monkeypatch.setitem(os.environ, 'RECIPEBOX_UPDATE_API', 'x')
    assert U.check(True)['newer'] == '99.0.0'
    with pytest.raises(ValueError, match='damaged'): U.install()
    got['sha'] = hashlib.sha256(b'NEW').hexdigest(); U.check(True)
    with pytest.raises(ValueError, match='from source'): U.install()
    monkeypatch.delitem(os.environ, 'RECIPEBOX_UPDATE_API')
    with pytest.raises(ValueError, match='unexpected place'): U.install()

SOUP = lambda **k: {'title': 'Bean Soup', 'ingredients': [{'amount': '2', 'unit': 'cup', 'item': 'beans'}], 'steps': ['Simmer.'], 'notes': '', **k}
def test_changes_are_noted(tmp_path):
    app.api('settings', {'me': 'Ann'})
    r = app.api('save', SOUP(author='Rose', made='1962')); assert not r['noted'] and not r.get('updated')      # still being written
    n = app.my_id()
    p = os.path.join(app.REC, r['id'] + '.json'); d = json.load(open(p)); d['created'] = 1; json.dump(d, open(p, 'w'))
    r = app.api('save', {**r, 'author': 'Rose M.'}); assert not r['noted']                                     # filling in history is not a change
    r = app.api('save', {**r, 'steps': ['Simmer 2 hours.']}); assert r['noted'] and r['updated'] == app.today() and r['editors'] == [{'name': 'Ann', 'date': app.today(), 'id': n}]
    app.api('settings', {'track': False}); r = app.api('save', {**r, 'steps': ['Simmer.']}); assert not r['noted']; app.api('settings', {'track': True})
def test_backup_and_import(tmp_path):
    import base64
    app.api('settings', {'backupTo': str(tmp_path)}); z = os.listdir(tmp_path / 'Recipe Box backups'); assert len(z) == 1
    raw = base64.b64encode(open(tmp_path / 'Recipe Box backups' / z[0], 'rb').read()).decode()
    n = len(app.recipes()); assert app.api('import', {'data': raw})['added'] == 0
    x = base64.b64encode(json.dumps([SOUP(title='New one', web='javascript:alert(1)', look={'bg': 'x'}, steps=['Go.', 5], editors='bad')]).encode()).decode()
    assert app.api('import', {'data': x})['added'] == 1 and len(app.recipes()) == n + 1
    r = next(r for r in app.recipes() if r['title'] == 'New one'); assert r['web'] == '' and 'look' not in r and r['editors'] == []
    with pytest.raises(ValueError): app.api('import', {'data': base64.b64encode(b'hello').decode()})
def test_a_recipe_can_be_deleted_and_saved_while_it_is_being_read(monkeypatch):
    """The list reads every recipe, and Windows does not let go of a file until that is done."""
    app.start(); i = app.save({'title': 'Busy Buns', 'ingredients': [], 'steps': ['Mix.']})['id']; p = os.path.join(app.REC, i + '.json'); held = lambda: (f := open(p, encoding='utf-8'), threading.Timer(.3, f.close).start())
    if sys.platform == 'win32':
        with open(p, encoding='utf-8'), pytest.raises(PermissionError): os.replace(p, p + '.x')      # this is why
    held(); app.api('save', {**app.jload(p), 'title': 'Busy Buns 2'}); assert app.jload(p)['title'] == 'Busy Buns 2'
    held(); app.api('delete', {'id': i}); assert not os.path.exists(p); app.api('restore', {'id': i}); assert app.jload(p)['title'] == 'Busy Buns 2'
    real, n = os.replace, []                                # the same without Windows
    def busy(a, b):
        n.append(a)
        if len(n) < 4: raise PermissionError(13, 'in use')
        return real(a, b)
    monkeypatch.setattr(app.os, 'replace', busy); app.api('delete', {'id': i}); assert len(n) == 4 and not os.path.exists(p)
    monkeypatch.setattr(app.time, 'sleep', lambda s: None); monkeypatch.setattr(app.os, 'replace', lambda a, b: (_ for _ in ()).throw(PermissionError(13, 'never')))
    with pytest.raises(PermissionError): app.api('restore', {'id': i})                                # a drive that never lets go is still told

def test_news():
    assert U.news('1.0.0')[0]['version'] == U.VERSION and U.news(U.VERSION) == [] and all(v['items'] for v in U.news())
def test_history_keeps_each_change_and_reason():
    app.api('settings', {'me': 'Ann'}); S = lambda **k: SOUP(title='Hist', **k)
    r = app.api('save', S(session='a1')); assert not r['logged']; i = r['id']
    r = app.api('save', S(id=i, session='a1', notes='typing')); assert len(app.log(i)) == 1                      # same sitting, same entry
    flour = [{'amount': '3', 'unit': 'cup', 'item': 'beans'}]
    r = app.api('save', S(id=i, session='b2', ingredients=flour, notes='typing')); assert r['logged']
    r = app.api('save', S(id=i, session='b2', ingredients=flour, notes='typing', why='Too thin'))
    E = app.api('history', {'id': i})['entries']; assert [e['why'] for e in E] == ['', 'Too thin'] and E[1]['by'] == 'Ann' and E[1]['data']['ingredients'][0]['amount'] == '3'
    assert app.reasons(i, 'f1') == 'Too thin'; app.sent(i, 'f1'); assert app.reasons(i, 'f1') == '' and app.reasons(i, 'f2') == 'Too thin'
    app.api('save', S(id=i, session='c3', ingredients=flour, notes='x')); r = app.api('save', S(id=i, session='c3', ingredients=flour, notes='typing')); assert not r['logged'] and len(app.log(i)) == 2   # changed back
    assert 'why' not in json.load(open(os.path.join(app.REC, i + '.json'))) and 'session' not in json.load(open(os.path.join(app.REC, i + '.json')))
def test_types():
    import rparser as P
    for a, b in {'Pies': ('Dessert', 'Pie'), 'desserts': ('Dessert', ''), 'Main Course': ('Main dish', ''), 'Cookies': ('Dessert', 'Cookies'), 'Soups': ('Soup', ''), 'grilling': ('Grilling', ''), 'Beverages': ('Drink', '')}.items():
        r = P.sort_type({'category': a}); assert (r['category'], r.get('sub', '')) == b, a
def test_backup_brings_history_back(tmp_path):
    import base64
    r = next(x for x in app.recipes() if x['title'] == 'Hist'); app.api('settings', {'backupTo': str(tmp_path)}); app.backup(); before = [e['why'] for e in app.log(r['id'])]
    os.remove(os.path.join(app.REC, r['id'] + '.json')); os.remove(os.path.join(app.HIST, r['id'] + '.json')); d = tmp_path / 'Recipe Box backups'
    assert app.api('import', {'data': base64.b64encode(open(d / os.listdir(d)[0], 'rb').read()).decode()})['added'] == 1 and [e['why'] for e in app.log(r['id'])] == before and before

def test_log_of_times_made():
    r = app.api('save', SOUP(title='Logged', session='z1')); c = app.api('cook', {'recipe': r['id'], 'date': '2026-01-02', 'stars': 3, 'note': 'Bland'})
    assert c['by'] == 'Ann' and c['ver'] == app.api('history', {'id': r['id']})['entries'][-1]['ver']
    app.api('save', SOUP(title='Logged', id=r['id'], session='z2', notes='More salt')); d = app.api('cook', {'recipe': r['id'], 'date': '2026-02-02', 'stars': 5}); assert d['ver'] != c['ver']
    app.api('cook', {'id': c['id'], 'recipe': r['id'], 'stars': 9, 'note': 'x'}); L = {x['id']: x for x in app.api('cooks', {})}; assert L[c['id']]['stars'] == 0 and L[c['id']]['ver'] == c['ver']
    app.api('cook', {'id': c['id'], 'recipe': r['id'], 'deleted': True}); assert [x['id'] for x in app.api('cooks', {})] == [d['id']]
def test_calories(monkeypatch, tmp_path):
    import calories as C, urllib.error, io
    R = lambda s, *L, **k: {'servings': s, 'ingredients': [__import__('rparser').parse_line(x) for x in L], **k}
    e = C.estimate(R('24 cookies', '1 cup butter, softened', '2 large eggs', '1 1/2 cups flour')); assert (e['total'], e['each'], e['unit'], e['sure']) == (1628 + 143 + 682, 102, 'cookie', True)
    assert C.estimate(R('1 1/2 dozen rolls', '1 cup sugar'))['n'] == 18 and C.estimate(R('one 9 inch pie', '1 cup sugar'))['n'] == 0 and C.estimate(R('6 to 8', '1 cup sugar'))['n'] == 7
    assert C.estimate(R('', '1 cup peanut butter'))['total'] == round(258 * 5.88) and C.estimate(R('', '1 (8 oz) package cream cheese'))['total'] == 794
    e = C.estimate(R('', '1 cup zorkfruit', '1 cup sugar', cal={'1 cup sugar': 700})); assert e['total'] == 700 and e['missing'] == 1 and e['rows'][1]['by'] == 'you'
    calls = []
    def fake(q, timeout): calls.append(q.full_url); return io.BytesIO(json.dumps({'foods': [{'description': 'Zorkfruit, raw', 'foodNutrients': [{'nutrientName': 'Energy', 'unitName': 'KCAL', 'value': 60}], 'foodMeasures': [{'disseminationText': '1 cup', 'gramWeight': 200}]}]}).encode())
    monkeypatch.setattr(C.urllib.request, 'urlopen', fake); p = str(tmp_path / 'f.json')
    for _ in range(2): e = C.estimate(R('', '1 cup zorkfruit'), C.Finder(p)); assert e['total'] == 120 and e['rows'][0]['by'] == 'USDA' and e['rows'][0]['foods'][0]['q'] == 'zorkfruit'
    assert len(calls) == 1 and C.estimate(R('', '1 cup blorp'), C.Finder(p, allowed=False))['missing'] == 1 and len(calls) == 1
def test_a_copy_from_the_store(monkeypatch):
    monkeypatch.setattr(U, 'PACKAGE', 'x'); monkeypatch.setitem(U.state, 'version', '99.0.0')
    assert app.api('update', {'force': True})['newer'] == ''
    with pytest.raises(ValueError, match='Microsoft Store'): app.api('update/install', {})
    went = []; monkeypatch.setattr(app.store, 'PACKAGE', 'x'); monkeypatch.setattr(os, 'startfile', went.append, raising=False); app.api('update/store', {})
    assert went == ['ms-windows-store://pdp/?ProductId=9MSQ97HMGR5T'] and app.store.PRODUCT in open(os.path.join(os.path.dirname(__file__), '..', 'tools', 'to_store.py'), encoding='utf-8').read()
    monkeypatch.setattr(app.store, 'PACKAGE', '')
    with pytest.raises(ValueError, match='did not come from'): app.api('update/store', {})
def test_page_never_sees_keys():
    app.option(families=[{'id': 'abc', 'name': 'X', 'host': 'http://127.0.0.1:9', 'key': 'SECRET', 'role': 'owner', 'admin': True, 'me': 'Ann'}], foodKey='SECRET', feedbackLink='SECRET', setup={'code': 'SECRET'}); app.open_families()
    try: assert 'SECRET' not in json.dumps([app.api('settings', {}), app.api('family', {}), app.api('settings', {'families': []})]) and len(app.confs()) == 1
    finally: app.option(families=[], foodKey='', feedbackLink='', setup={}); app.open_families()
def test_invitation_from_windows(monkeypatch):
    for a, x in (('recipebox://join/a.workers.dev/abcdefghijklmnop', '#invite=https://a.workers.dev/join/abcdefghijklmnop'), ('recipebox://join/a.dev/abcdefghijklmnop/', '#invite=https://a.dev/join/abcdefghijklmnop'), ('recipebox://join/a.dev/x" --bad', ''), ('--updated', '')):
        monkeypatch.setattr(sys, 'argv', ['app', a]); assert app.invited() == x

JPG = __import__('base64').b64encode(b'\xff\xd8\xff\xe0' + b'picture' * 9).decode()
def test_pictures_are_checked_and_backed_up(tmp_path):
    i = app.add_picture(JPG); assert app.picture(i) == JPG and app.add_picture(JPG) == i
    for bad in ('PHNjcmlwdD4=', JPG + '!', ''):
        with pytest.raises(ValueError): app.add_picture(bad)
    with pytest.raises(ValueError): app.add_picture(JPG, '0' * 32)
    r = app.save({'title': 'Pictured', 'ingredients': [], 'steps': ['x'], 'pics': [{'id': i, 'print': False}, {'id': '../../x'}]}, True); assert 'data:image/jpeg' in open(os.path.join(app.MINE, r['file']), encoding='utf-8').read()
    app.theme({'theme': {'id': 'myabcdef12', 'name': 'Ours'}}); app.book({'book': {'id': 'book0001', 'title': 'Ours', 'sent': {r['id']: {'no': 1}}}}); z = str(tmp_path / 'all.zip'); app.everything(z); app.book({'id': 'book0001', 'delete': True}); app.theme({'id': 'myabcdef12', 'delete': True}); assert app.api('themes', {}) == []; assert app.api('books', {}) == []; app.api('delete', {'id': r['id']}); os.remove(os.path.join(app.PICS, i + '.jpg'))
    assert app.bring_in(open(z, 'rb').read(), 'all.zip')['added'] == 1 and app.picture(i) == JPG
    assert app.api('themes', {})[0]['name'] == 'Ours'; assert app.api('books', {})[0]['sent'] == {r['id']: {'no': 1}}; b = next(x for x in app.recipes() if x['title'] == 'Pictured'); assert b['pics'] == [{'id': i, 'print': False}]; app.api('delete', {'id': b['id']})

def test_move_is_safe(tmp_path, monkeypatch):
    old = app.DATA; app.save({'title': 'Traveller', 'ingredients': [], 'steps': ['x']}, True); n = len(app.recipes()); (tmp_path / 'a').mkdir(); (tmp_path / 'b' / 'Recipe Box' ).mkdir(parents=True); (tmp_path / 'b' / 'Recipe Box' / 'mine.txt').write_text('keep')
    for to, why in ((str(tmp_path / 'none'), 'not found'), (old, 'outside'), (app.APP, 'outside'), (str(tmp_path / 'b'), 'already a Recipe Box folder')):
        with pytest.raises(ValueError, match=why): app.move(to)
    real = app.digest; monkeypatch.setattr(app, 'digest', lambda p: b'broken' if 'moving' in p else real(p))                    # a drive that writes bad copies
    with pytest.raises(ValueError, match='nothing was moved'): app.move(str(tmp_path / 'a'))
    assert app.DATA == old and len(app.recipes()) == n and os.listdir(tmp_path / 'a') == []; monkeypatch.setattr(app, 'digest', real)
    app.move(str(tmp_path / 'a')); assert app.DATA == str(tmp_path / 'a' / 'Recipe Box') == app.chosen() and len(app.recipes()) == n and not os.path.exists(old)
    # the drive is unplugged, and the app is opened again
    os.rename(tmp_path / 'a', tmp_path / 'away'); app.start(); assert app.lost and app.api('settings', {})['lost'] and not os.path.exists(tmp_path / 'a')
    with pytest.raises(ValueError, match='not connected'): app.api('save', {'title': 'x'})
    with pytest.raises(ValueError, match='plugged in'): app.api('lost', {'do': 'again'})
    app.api('lost', {'do': 'use', 'path': str(tmp_path / 'away')}); assert not app.lost and len(app.recipes()) == n
    app.move(os.path.dirname(old)) if os.path.basename(old) == 'Recipe Box' else (app.choose(old), app.setup()); assert app.DATA == old and not app.chosen()
def test_many_files_can_be_asked_for_at_once():
    """A page loads about 20 files. Windows refuses whoever does not fit in the line, and then the window stays empty."""
    import socket
    s = app.Server(('127.0.0.1', 0), app.H); L = []
    try:
        for _ in range(40): L.append(socket.create_connection(s.server_address, timeout=3))
    finally:
        for c in L: c.close()
        s.server_close()
    assert len(L) == 40

def test_nutrition_on_this_computer(monkeypatch):
    """Asked for once, then kept here."""
    import app, feedback as F, family as Y; calls = []; os.makedirs(app.APP, exist_ok=True); monkeypatch.setattr(F, 'maker', lambda: 'https://x.test'); monkeypatch.setattr(app, 'families', [])
    def call(host, path, body=None, *a, **k): calls.append((path, [f['q'] for f in body['foods']])); return {'facts': [None if f['q'] == 'moon' else {'later': True} if f['q'] == 'late' else {'name': f['q'], 'n': {'203': 1}} for f in body['foods']], 'wait': False}
    monkeypatch.setattr(Y, 'call', call); q = {'foods': [{'q': 'ham', 'kcal': 100}, {'q': 'moon', 'kcal': 0.0}, {'q': 'late', 'kcal': 5}]}
    d = app.api('nutrition', q); assert d['facts'] == {'ham|100': {'name': 'ham', 'n': {'203': 1}}, 'moon|0': None}; app.api('nutrition', q); assert calls == [('/v2/open/nutrition', ['ham', 'moon', 'late']), ('/v2/open/nutrition', ['late'])]
    app.option(lookup=False); app.api('nutrition', {'foods': [{'q': 'new', 'kcal': 1}]}); app.option(lookup=True); assert len(calls) == 2

def test_tries_its_own_name_where_a_browser_is_turned_away():
    """Facebook answers a program that calls itself a browser with "bad request", and so do some websites with recipes."""
    seen = []
    class Picky(BaseHTTPRequestHandler):
        def log_message(s, *a): pass
        def do_GET(s): n = s.headers['User-Agent']; seen.append(n); ok = n.startswith('RecipeBox/') and s.path == '/short' or 'compatible; RecipeBox/' in n and s.path == '/own'; s.send_response(200 if ok else 404 if s.path == '/gone' else 403); s.end_headers(); s.wfile.write(b'ok' if ok else b'')
    h = HTTPServer(('127.0.0.1', 0), Picky); threading.Thread(target=h.serve_forever, daemon=True).start(); u = f'http://127.0.0.1:{h.server_port}'
    try:
        assert W.fetch(u + '/own')[1] == 'ok' and len(seen) == 2; seen.clear(); assert W.fetch(u + '/short')[1] == 'ok' and len(seen) == 3; seen.clear()
        with pytest.raises(ValueError, match='not found'): W.fetch(u + '/gone')
        assert len(seen) == 1
    finally: h.shutdown()
def test_a_video_only_comes_from_where_posts_keep_them():
    for u in ('https://a.example/v.mp4', 'http://x.fbcdn.net/v.mp4', 'https://fbcdn.net.evil.example/v.mp4', 'file:///etc/passwd'):
        with pytest.raises(ValueError, match='could not be opened'): W.video(u)

def test_a_family_is_kept_by_two_at_once(tmp_path):
    """Bringing a recipe back failed when the work in the background wrote the same file at that moment."""
    import family
    f = family.Family('twoatonce', str(tmp_path), None); f.box['recipes'] = {str(i): {'x': 'y' * 200} for i in range(300)}; bad = []
    def go():
        for _ in range(80):
            try: f.keep()
            except Exception as e: bad.append(e)
    T = [threading.Thread(target=go) for _ in range(2)]; [t.start() for t in T]; [t.join() for t in T]
    assert not bad and json.load(open(f.path, encoding='utf-8')) == f.box
