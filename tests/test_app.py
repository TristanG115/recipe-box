import os, json, threading, hashlib, pytest
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
import app, webimport as W, updater as U, feedback as F

PAGE = '''<html><head><title>x</title><script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":"WebPage","name":"My life story"},
{"@type":["Recipe"],"name":"Baker&#39;s Oatmeal Cookies","recipeYield":["24","24 cookies"],"recipeCategory":"Dessert","totalTime":"PT1H15M","author":[{"@type":"Person","name":"Ann Baker"}],"recipeIngredient":["1 1/2 cups brown sugar, packed","3 cups old-fashioned oats","1 tsp salt"],
"recipeInstructions":[{"@type":"HowToSection","name":"Dough","itemListElement":[{"@type":"HowToStep","text":"Mix the <b>brown sugar</b> and salt."},{"@type":"HowToStep","text":"Stir in the oats."}]},{"@type":"HowToStep","text":"Bake 10 minutes."}],
"nutrition":{"@type":"NutritionInformation","calories":"120 kcal","fatContent":"5 g"}}]}</script></head><body><p>When I was a girl...</p></body></html>'''
MICRO = '''<div itemscope itemtype="http://schema.org/Recipe"><h1 itemprop="name">Fudge</h1><ul><li itemprop="ingredients">2 cups sugar</li><li itemprop="ingredients">1 cup <a href="#">milk</a></li></ul><div itemprop="recipeInstructions"><p>Boil it.</p><p>Cool it.<img src=x></p></div></div>'''
PLAIN = '<nav>Home 2 cups</nav><h1>Chili</h1><p>I love fall.</p><h3>Ingredients</h3><ul><li>2 lbs beef</li><li>3 cans beans</li><li>1 tsp cumin</li></ul><h3>Directions</h3><p>Brown the beef.</p><p>Add the rest and simmer.</p><footer>Share this</footer>'
got = {}
class Site(BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        body = {'/r': PAGE.encode(), '/setup.exe': b'NEW'}.get(s.path)
        if s.path == '/latest':
            u = f'http://127.0.0.1:{s.server.server_port}'
            body = json.dumps({'tag_name': 'v99.0.0', 'body': '', 'assets': [{'name': 'RecipeBoxSetup.exe', 'browser_download_url': u + '/setup.exe', 'digest': 'sha256:' + got.get('sha', '')}]}).encode()
        s.send_response(200 if body else 403); s.send_header('Content-Type', 'text/html; charset=utf-8'); s.end_headers(); s.wfile.write(body or b'')
    def do_POST(s):
        got['post'] = s.rfile.read(int(s.headers['Content-Length'])); s.send_response(got.get('code', 204)); s.end_headers()
@pytest.fixture(scope='module')
def site():
    h = HTTPServer(('127.0.0.1', 0), Site); threading.Thread(target=h.serve_forever, daemon=True).start(); yield f'http://127.0.0.1:{h.server_port}'; h.shutdown()

def test_website_takes_only_the_recipe(site):
    r = W.get(site + '/r')
    assert r['title'] == "Baker's Oatmeal Cookies" and r['servings'] == '24 cookies' and r['web'].endswith('/r')
    assert r['ingredients'][0] == {'amount': '1 1/2', 'unit': 'cup', 'item': 'brown sugar, packed'}
    assert r['steps'] == ['Mix the brown sugar and salt.', 'Stir in the oats.', 'Bake 10 minutes.'] and '120 Calories' in r['nutrition'] and r['time'] == '1 hour 15 minutes' and r['author'] == 'Ann Baker'
def test_older_and_plain_pages():
    r = W.parse_page(MICRO); assert r['title'] == 'Fudge' and len(r['ingredients']) == 2 and r['steps'] == ['Boil it.', 'Cool it.']
    r = W.parse_page(PLAIN); assert r['title'] == 'Chili' and [i['item'] for i in r['ingredients']] == ['beef', 'beans', 'cumin'] and len(r['steps']) == 2
def test_website_errors_are_plain(site):
    with pytest.raises(ValueError, match='would not let'): W.get(site + '/blocked')
    with pytest.raises(ValueError, match='web address'): W.get('apple pie')
    with pytest.raises(ValueError, match='No recipe'): W.parse_page('<p>hello</p>')

def test_saving_keeps_a_readable_copy():
    app.start(); mine = lambda: sorted(os.listdir(app.MINE))
    r = app.save({'title': 'Soup: "best"?', 'ingredients': [{'amount': '2', 'unit': 'cup', 'item': 'water'}], 'steps': ['Boil.'], 'notes': ''}); assert 'Soup best.html' in mine()
    app.save({**r, 'title': 'Stew', 'file': ''}); assert 'Stew.html' in mine() and not any(n.startswith('Soup') for n in mine())
    app.api('delete', {'id': r['id']}); assert 'Stew.html' not in mine()
    app.api('restore', {'id': r['id']}); assert 'Stew.html' in mine()

def test_feedback(site):
    assert app.api('feedback', {'text': 'Too small', 'image': 'data:image/png;base64,AAAA', 'screen': 'Home'})['sent'] is False
    with pytest.raises(ValueError): app.api('settings', {'feedbackLink': 'https://evil.example/hook'})
    st = app.api('settings', {'feedbackLink': site + '/hook'}); assert st['canSend'] and 'feedbackLink' not in st
    assert app.api('feedback', {'text': 'Second', 'screen': 'Home'})['sent'] is True      # also sends the one that was waiting
    assert b'Second' in got['post']; got['code'] = 500
    assert app.api('feedback', {'text': 'Third'})['sent'] is False; got['code'] = 204
    assert F.send_waiting(app.NOTES, site + '/hook') == 0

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
    p = os.path.join(app.REC, r['id'] + '.json'); d = json.load(open(p)); d['created'] = 1; json.dump(d, open(p, 'w'))
    r = app.api('save', {**r, 'author': 'Rose M.'}); assert not r['noted']                                     # filling in history is not a change
    r = app.api('save', {**r, 'steps': ['Simmer 2 hours.']}); assert r['noted'] and r['updated'] == app.today() and r['editors'] == [{'name': 'Ann', 'date': app.today()}]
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
    for _ in range(2): e = C.estimate(R('', '1 cup zorkfruit'), C.Finder(p)); assert e['total'] == 120 and e['rows'][0]['by'] == 'USDA'
    assert len(calls) == 1 and C.estimate(R('', '1 cup blorp'), C.Finder(p, allowed=False))['missing'] == 1 and len(calls) == 1
def test_page_never_sees_keys():
    app.option(families=[{'id': 'abc', 'name': 'X', 'host': 'http://127.0.0.1:9', 'key': 'SECRET', 'role': 'owner', 'admin': True, 'me': 'Ann'}], foodKey='SECRET', feedbackLink='SECRET'); app.open_families()
    try: assert 'SECRET' not in json.dumps([app.api('settings', {}), app.api('family', {}), app.api('settings', {'families': []})]) and len(app.confs()) == 1
    finally: app.option(families=[], foodKey='', feedbackLink=''); app.open_families()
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
