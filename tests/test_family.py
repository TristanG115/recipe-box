"""Two computers and the real family server code. Needs: npm install in family-server."""
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import base64, hashlib, hmac, re, struct, os, shutil, socket, subprocess, time, urllib.request, urllib.error, urllib.parse, json, pytest, family as Y
HERE = os.path.join(os.path.dirname(__file__), '..', 'family-server')
WR = os.environ.get('WRANGLER') or os.path.join(HERE, 'node_modules', '.bin', 'wrangler')
pytestmark = pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
CODE = 'test-start-code-1234567890'; PHONE = 'JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP'
HELPER = 'a-made-up-key-for-the-helper-1234567890'

asked = []                                                 # what the food database was asked
def listing(id, name, kcal, measures=(), **n): return {'fdcId': id, 'dataType': 'SR Legacy', 'description': name, 'foodNutrients': [{'nutrientNumber': k, 'nutrientName': 'Energy' if k == '208' else 'x', 'unitName': 'KCAL' if k == '208' else 'G', 'value': v} for k, v in {'208': kcal, **{k[1:]: v for k, v in n.items()}}.items()], 'foodMeasures': [{'disseminationText': t, 'gramWeight': g} for t, g in measures]}
USDA = {'butter': [listing(1, 'Butter, light', 499, n203=3), listing(2, 'Peanut butter, smooth', 598, n203=22), listing(3, 'Butter, salted', 717, n203=.85, n204=81.1, n205=.06, n320=684)],
        'milk': [listing(4, 'Milk, whole, 3.25% milkfat', 61, n203=3.15, n204=3.25, n205=4.8, n301=113, n418=.45)], 'salt': [listing(5, 'Salt, table', 0, n307=38758)],
        'tofu': [listing(7, 'Tofu yogurt', 94, n203=3.5, n204=1.8, n205=16), listing(8, 'Tofu, fried', 270, n203=19), listing(9, 'Tofu, raw, firm', 144, n203=17)],
        'zorkfruit': [listing(6, 'Zorkfruit, raw', 60, [('1 cup', 200)], n203=1, n401=50)]}
heard = []                                                 # what other websites were sent
SHOWN = {}                                                 # pages and pictures a test adds to that website
class Outside(BaseHTTPRequestHandler):
    """Stands in for a recipe website, a phone maker's message service, and a feedback channel."""
    def log_message(s, *a): pass
    def do_GET(s):
        if s.path.startswith('/usda?'):
            q = urllib.parse.parse_qs(s.path[6:]); asked.append(q); w = q['query'][0]; b = json.dumps({'foods': USDA.get(w, [])}).encode(); s.send_response(429 if w == 'busy' else 200); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b); return
        if s.path == '/clip': s.send_response(200); s.send_header('Content-Type', 'video/mp4'); s.send_header('Content-Length', '5'); s.end_headers(); s.wfile.write(b'VIDEO'); return
        if s.path in SHOWN: kind, b = SHOWN[s.path]; s.send_response(200); s.send_header('Content-Type', kind); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b); return
        if s.path == '/away': s.send_response(302); s.send_header('Location', '/recipe'); s.end_headers(); return
        if s.path == '/inside': s.send_response(302); s.send_header('Location', 'http://169.254.169.254/secret'); s.end_headers(); return
        ok = s.path == '/recipe'; b = '<html lang="de"><h1>Apfelkuchen</h1><h2>Zutaten</h2><ul><li>200 g Mehl</li><li>2 EL Zucker</li><li>3 Äpfel</li></ul><h2>Zubereitung</h2><ol><li>Alles gut mischen.</li><li>45 Minuten backen.</li></ol></html>'.encode('latin-1')
        s.send_response(200 if ok else 403); s.send_header('Content-Type', 'text/html; charset=iso-8859-1'); s.end_headers(); s.wfile.write(b if ok else b'')
    def do_POST(s):
        heard.append((time.time(), s.path, dict(s.headers), s.rfile.read(int(s.headers.get('Content-Length') or 0)))); b = b''
        if s.path == '/ai': q = json.loads(heard[-1][3]); b = json.dumps({'text': 'Add two cups of flour.'} if 'audio' in q else {'response': SAYS[0](q) if SAYS and 'You translate' in q['messages'][0]['content'] else REPLY}).encode()
        s.send_response(201); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
REPLY = 'NAME: Garlic Pasta\nSERVES: 2\nING: 8 | oz | pasta\nING: 2 | cloves | garlic\nING: 1 | tsp | salt\nING: 1 | tbsp | oil\nING: 3 | cups | unicorn milk\nSTEP: Boil the pasta.\nSTEP: Toss with the garlic.'
SAYS = []                                                  # how the stand-in for the AI translates, see test_translate.py
FILES = {}                                                 # where each test server's files are
@pytest.fixture(scope='module')
def host(tmp_path_factory): yield from serve(tmp_path_factory.mktemp('server'), 'RESEND_KEY="k"\nFEEDBACK_EMAIL="owner@example.com"\nFEEDBACK_WEBHOOK="http://{OUT}/hook"\n')
@pytest.fixture()
def bare(tmp_path): yield from serve(tmp_path / 'server', 'TEST_MAKER="{ME}"\nFEEDBACK_EMAIL="owner@example.com"\n')
def serve(d, extra):
    d.mkdir(exist_ok=True); shutil.copytree(os.path.join(HERE, 'src'), d / 'src'); shutil.copytree(os.path.join(HERE, 'public'), d / 'public'); shutil.copy(os.path.join(HERE, 'wrangler.jsonc'), d)
    web = HTTPServer(('127.0.0.1', 0), Outside); threading.Thread(target=web.serve_forever, daemon=True).start(); OUT = f'127.0.0.1:{web.server_port}'
    (d / '.dev.vars').write_text(f'START_CODE="{CODE}"\nHELPER_KEY="{HELPER}"\nADMIN_TOTP="{PHONE}"\nTEST_HOSTS="{OUT}"\nCOUNT_ALL="1"\nTEST_MAIL="http://{OUT}/mail"\nTEST_AI="http://{OUT}/ai"\nTEST_USDA="http://{OUT}/usda"\nFOOD_KEY="usda-secret"\n')
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close(); v = d / '.dev.vars'; v.write_text(v.read_text() + extra.replace('{OUT}', OUT).replace('{ME}', f'http://127.0.0.1:{port}'))
    p = subprocess.Popen([os.path.abspath(WR), 'dev', '--port', str(port), '--ip', '127.0.0.1', '--local'], cwd=d, stdout=open(d / 'log', 'w'), stderr=subprocess.STDOUT, env={**os.environ, 'CI': '1', 'WRANGLER_SEND_METRICS': 'false'}, start_new_session=True)
    for _ in range(60):
        try: urllib.request.urlopen(f'http://127.0.0.1:{port}/', timeout=2); break
        except OSError: time.sleep(1)
    else: pytest.fail((d / 'log').read_text())
    FILES[f'http://127.0.0.1:{port}'] = d; FILES['outside'] = OUT; yield f'http://127.0.0.1:{port}'
    subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True) if os.name == 'nt' else os.killpg(p.pid, 15)

def change(h, files):
    """Write files of a test server and wait until it runs again. It restarts for a new file, and answers 503 to what is being sent at that moment."""
    log = lambda: (FILES[h] / 'log').read_text(encoding='utf-8', errors='replace'); n = log().count('Local server updated')
    for p, t in files.items(): p.write_text(t, encoding='utf-8')
    end, quiet, was = time.time() + 20, time.time(), ''
    while time.time() < end:
        x = log(); m = x.count('Local server updated')
        if x != was: was, quiet = x, time.time()
        if m > n and x.count('Reloading local server') <= m and time.time() - quiet > 1: return True
        time.sleep(.1)
    return False

class PC:
    """One computer. Can be in several families."""
    def __init__(s, d, name):
        s.r, s.n, s.name, s.c, s.k, s.why, s.f, s.d = {}, 0, name, {}, [], {}, {}, d / name; os.makedirs(s.d)
        s.load = lambda: [json.loads(json.dumps(x)) for x in s.r.values()]; s.conf = lambda i: s.c[i]; s.change = lambda i, **k: s.c[i].update(k)
        s.reasons = lambda i, f: s.why.get(i, ''); s.sent = lambda i, f: s.why.pop(i, 0); s.cooks = lambda: json.loads(json.dumps(s.k))
    def picture(s, i): return s.__dict__.setdefault('p', {}).get(i, '')
    def add_picture(s, t, i=''):
        got = hashlib.sha256(t.encode()).hexdigest()[:32]; assert not i or i == got; s.__dict__.setdefault('p', {})[got] = t; return got
    def shelf(s): return s.__dict__.setdefault('st', {})
    def save_shelf(s, o): s.st = o
    def things(s): return json.loads(json.dumps(s.__dict__.setdefault('t', {})))
    def put_thing(s, k, d): s.t.pop(k, 0) if d is None else s.t.update({k: d})
    def thing_pics(s, d): return [i['v'] for i in (d or {}).get('items', []) if i.get('k') == 'p']
    def homes(s): return list(s.f)
    def new_id(s): s.n += 1; return f'{s.name.lower()}copy{s.n:04}'
    def save(s, r): s.r[r['id']] = json.loads(json.dumps(r))
    def save_cooks(s, L): s.k = L
    def join(s, link, name=''): c = Y.accept(link, s.name, name); s.c[c['id']] = c; s.f[c['id']] = Y.Family(c['id'], str(s.d), s); return s.f[c['id']]
    def write(s, id, title, *steps, **k): s.save({'to': list(s.f), **s.r.get(id, {}), 'id': id, 'title': title, 'ingredients': [{'amount': '1', 'unit': 'cup', 'item': 'flour'}], 'steps': list(steps), **k})
    def sync(s, ok=True):
        for f in s.f.values(): f.sync(); assert not ok or not f.error, f.error
def invite(f, kind='join'): c = f.env.conf(f.id); return f"{c['host']}/{kind}/{f.ask('/v2/invites', {'kind': kind})['code']}"

@pytest.fixture()
def two(host, tmp_path):
    a, b = PC(tmp_path, 'Ann'), PC(tmp_path, 'Bob'); fa = a.join(f'{host}/start/{CODE}', 'Bakers'); fb = b.join(invite(fa)); a.sync(); b.sync(); return a, b, fa, fb

def test_sharing(two):
    a, b, fa, fb = two
    a.write('pie0001', 'Pie', 'Bake.', source='C:/secret', look={'bg': 'red'}); a.write('mine001', 'Private', 'x.', to=[]); a.write('half001', '', 'x.')
    a.sync(); b.sync(); assert list(fb.box['recipes']) == ['pie0001'] and not {'source', 'look', 'to'} & set(fb.box['recipes']['pie0001']['data']) and not fa.waiting(a.load())
    b.save({**fb.box['recipes']['pie0001']['data'], 'id': 'pie0001', 'to': [fb.id], 'families': {fb.id: fb.base('pie0001')}}); b.write('pie0001', 'Pie', 'Bake an hour.'); b.why['pie0001'] = 'Was raw inside'; b.sync(); a.sync()
    assert not b.why and a.r['pie0001']['steps'] == ['Bake an hour.'] and a.r['pie0001']['look'] == {'bg': 'red'}
    a.write('pie0001', 'Pie', 'Ann way.'); b.write('pie0001', 'Pie', 'Bob way.'); a.sync(); b.sync()             # both at once: nothing is lost
    assert b.r['pie0001']['steps'] == ['Ann way.'] and [r['steps'] for r in b.r.values() if r['title'] == 'Pie (my version)'] == [['Bob way.']]
    del a.r['pie0001']; a.sync(); assert 'pie0001' not in a.r and 'pie0001' in fa.box['recipes']
    v = fa.ask('/v2/recipes/pie0001/versions')['versions']; assert [x['rev'] for x in v] == [3, 2, 1] and [x['by'] for x in v] == ['Ann', 'Bob', 'Ann'] and v[1]['data']['why'] == 'Was raw inside'
    for n in range(60): a.write(f'many{n:04}', f'Recipe {n}', 'Go.')
    a.sync(); b.sync(); assert len(fb.box['recipes']) == 61

def test_invitations_and_removal(two, host, tmp_path):
    a, b, fa, fb = two; link = invite(fa)
    t = urllib.request.urlopen(link).read().decode(); assert 'Join Bakers' in t and 'Ann invited you' in t and 'recipebox://join/127.0.0.1' in t                                                                        # a chat app previewing the link does not use it up
    c = PC(tmp_path, 'Cat'); c.join(link)
    with pytest.raises(ValueError, match='has been used'): PC(tmp_path, 'Dan').join(link)
    with pytest.raises(ValueError, match='already called'): PC(tmp_path / 'other', 'cat').join(invite(fa))
    with pytest.raises(ValueError, match='Only an owner'): invite(fb)
    with pytest.raises(ValueError, match='Only the person who runs'): invite(fb, 'start')
    with pytest.raises(ValueError, match='not an invitation'): Y.accept('https://example.com/', 'X')
    with pytest.raises(ValueError, match='not right'): Y.accept(f'{host}/join/guessguessguess', 'X')
    P = fa.ask('/v2/people'); bob = next(p for p in P['people'] if p['name'] == 'Bob'); assert 'key' not in json.dumps(P) and fb.ask('/v2/people')['invites'] == []
    with pytest.raises(ValueError, match='owner first'): fa.ask('/v2/leave', {})
    late = invite(fa); fa.ask('/v2/invites/cancel', {'id': fa.ask('/v2/people')['invites'][-1]['id']})
    with pytest.raises(ValueError, match='has been used'): PC(tmp_path, 'Eve').join(late)
    a.write('cake001', 'Cake', 'Mix.'); a.sync(); fa.ask('/v2/people/remove', {'id': bob['id']})
    b.sync(ok=False); assert 'not in this family any more' in fb.error and 'cake001' not in fb.box['recipes']     # locked out at once

def test_two_families_stay_apart(two, tmp_path):
    a, b, fa, fb = two; d = PC(tmp_path, 'Dee'); start = invite(fa, 'start'); fd = d.join(start, 'Friends')
    with pytest.raises(ValueError, match='has been used'): PC(tmp_path, 'Zed').join(start, 'Again')
    with pytest.raises(ValueError, match='Only the person who runs'): invite(fd, 'start')
    fa2 = a.join(invite(fd)); a.write('both001', 'Both', 'x.', to=[fa.id, fa2.id]); a.write('fam0001', 'Family only', 'x.', to=[fa.id]); a.write('fri0001', 'Friends only', 'x.', to=[fa2.id])
    a.sync(); b.sync(); d.sync(); assert set(fb.box['recipes']) == {'both001', 'fam0001'} and set(fd.box['recipes']) == {'both001', 'fri0001'}
    d.save({**fd.box['recipes']['both001']['data'], 'id': 'both001', 'to': [fd.id], 'families': {fd.id: fd.base('both001')}}); d.write('both001', 'Both', 'Better.'); d.sync(); a.sync(); a.sync(); b.sync()
    assert fb.box['recipes']['both001']['data']['steps'] == ['Better.']                                        # Ann is in both, so it carries across

def test_log_is_shared(two):
    a, b, fa, fb = two; a.write('stew001', 'Stew', 'Cook.'); a.write('own0001', 'Own', 'x.', to=[]); a.sync()
    e = lambda i, r, **k: {'id': i, 'recipe': r, 'by': '', 'mine': True, 'sent': {}, **Y.tidy_cook(k)}
    a.k = [e('cook0001', 'stew001', date='2026-01-05', stars=5, note='Best yet', ver='abc'), e('cook0002', 'own0001', stars=1)]; a.sync(); b.sync()
    assert [(c['id'], c['by'], c['stars'], c['mine']) for c in b.k] == [('cook0001', 'Ann', 5, False)]           # the private recipe's log stays private
    a.k = [{**c, 'stars': 4} if c['id'] == 'cook0001' else c for c in a.k]; a.sync(); b.sync(); assert b.k[0]['stars'] == 4 and len(b.k) == 1
    with pytest.raises(ValueError, match='Only the person who wrote'): fb.ask('/v2/cooks/cook0001', {'recipe': 'stew001', 'data': {}}, 'PUT')
    a.k = [{**c, 'deleted': True} for c in a.k]; a.sync(); b.sync(); assert b.k[0]['deleted']

def test_server_guards(two, host):
    a, b, fa, fb = two; a.write('pie0001', 'Pie', 'Bake.'); a.sync(); key = a.c[fa.id]['key']
    def req(m, p, body=None, k=key):
        try:
            with urllib.request.urlopen(urllib.request.Request(host + p, body, {'Authorization': 'Bearer ' + k}, method=m)) as f: return f.status
        except urllib.error.HTTPError as e: return e.code
    assert req('GET', '/v2/recipes', k='x' * 43) == 401 and req('GET', '/v2/recipes', k='') == 401 and req('GET', '/v2/recipes', k=CODE) == 401 and req('GET', '/') == 200
    for m in ('DELETE', 'POST', 'PATCH'): assert req(m, '/v2/recipes/pie0001', b'{}') == 405
    assert req('GET', '/join/wrongwrongwrong') == 404
    assert req('PUT', '/v2/recipes/pie0001', b'{"base":0,"data":{"title":""}}') == 400 and req('PUT', '/v2/recipes/pie0001', b'x' * 100001) == 413 and req('PUT', '/v2/recipes/pie0001', b'[') == 400
    assert req('POST', '/v2/recover', json.dumps({'code': 'wrong', 'family': fa.id}).encode()) == 403
    r = Y.call(host, '/v2/recover', {'code': CODE, 'family': fa.id}); assert Y.accept(f"{host}/join/{r['code']}", 'New owner')['role'] == 'owner'

@pytest.fixture()
def folder(tmp_path):
    import folderhost as G
    cloud = tmp_path / 'My Drive'; cloud.mkdir(); os.environ['RECIPEBOX_CLOUDS'] = str(cloud); a, b = PC(tmp_path, 'Ann'), PC(tmp_path, 'Bob')
    def add(pc, c): pc.c[c['id']] = c; pc.f[c['id']] = Y.Family(c['id'], str(pc.d), pc); return pc.f[c['id']]
    fa = add(a, G.create(str(cloud), 'Bakers', 'Ann')); found = G.find(); assert [x['name'] for x in found] == ['Bakers']
    with pytest.raises(ValueError, match='already called'): G.join(found[0]['path'], 'ann')
    fb = add(b, G.join(found[0]['path'], 'Bob')); a.sync(); b.sync(); yield a, b, fa, fb; del os.environ['RECIPEBOX_CLOUDS']

@pytest.mark.parametrize('kind', ['two', 'folder'])
def test_trash(kind, request):
    a, b, fa, fb = request.getfixturevalue(kind); assert a.c[fa.id]['creator'] and not b.c[fb.id]['creator']
    b.write('pie0001', 'Pie', 'Bake.'); b.sync(); a.sync(); assert 'pie0001' in fa.box['recipes']
    with pytest.raises(ValueError, match='Only the person who created'): fb.ask('/v2/recipes/pie0001/trash', {})
    fa.ask('/v2/recipes/pie0001/trash', {}); b.write('pie0001', 'Pie', 'Changed.'); b.sync(); a.sync()
    assert list(fb.box['trash']) == ['pie0001'] and fb.box['trash']['pie0001']['title'] == 'Pie' and b.r['pie0001']['steps'] == ['Changed.'] and not fb.waiting(b.load())      # kept here, and not sent
    with pytest.raises(ValueError, match='was deleted'): fb.ask('/v2/recipes/pie0001', {'base': 1, 'data': {'title': 'Pie'}}, 'PUT')
    with pytest.raises(ValueError, match='Only the person who created'): fb.ask('/v2/recipes/pie0001/restore', {})
    fa.ask('/v2/recipes/pie0001/restore', {}); b.sync(); a.sync(); assert not fb.box['trash'] and fa.box['recipes']['pie0001']['data']['steps'] == ['Changed.']

def test_folder_family(folder, tmp_path):
    a, b, fa, fb = folder; a.write('pie0001', 'Pie', 'Bake.'); a.write('mine001', 'Private', 'x.', to=[]); a.sync(); b.sync(); assert list(fb.box['recipes']) == ['pie0001']
    b.save({**fb.box['recipes']['pie0001']['data'], 'id': 'pie0001', 'to': [fb.id], 'families': {fb.id: fb.base('pie0001')}}); b.write('pie0001', 'Pie', 'Bob way.'); b.sync(); a.sync(); assert a.r['pie0001']['steps'] == ['Bob way.']
    # two computers save while neither has seen the other's file yet: both are kept, in the same order for everyone
    d = os.path.join(a.c[fa.id]['folder'], 'versions', 'pie0001'); base = {'rev': 3, 'data': {**Y.shared(a.r['pie0001'])}}
    for m, at, w in (('aaa', '2030-01-01T00:00:00Z', 'One'), ('bbb', '2030-01-01T00:00:05Z', 'Two')): json.dump({**base, 'at': at, 'by': m, 'member': m, 'data': {**base['data'], 'steps': [w]}}, open(os.path.join(d, f'000003-{m}.json'), 'w'))
    open(os.path.join(d, '000009-half.json'), 'w').write('{"rev": 9, "da')                                      # a file that is still arriving
    a.sync(); b.sync(); assert a.r['pie0001']['steps'] == b.r['pie0001']['steps'] == ['Two'] and [v['data']['steps'] for v in fa.ask('/v2/recipes/pie0001/versions')['versions']][:2] == [['Two'], ['One']]
    a.k = [{'id': 'cook0001', 'recipe': 'pie0001', 'by': '', 'mine': True, 'sent': {}, **Y.tidy_cook({'stars': 4})}]; a.sync(); b.sync(); assert b.k[0]['stars'] == 4 and b.k[0]['by'] == 'Ann'
    fa.ask('/v2/people/remove', {'id': b.c[fb.id]['member']}); b.sync(ok=False); assert 'not in this family' in fb.error

def test_trash_is_emptied_after_30_days(folder):
    a, b, fa, fb = folder; a.write('pie0001', 'Pie', 'Bake.'); a.sync(); b.sync(); b.save({**fb.box['recipes']['pie0001']['data'], 'id': 'pie0001', 'to': [fb.id], 'families': {}}); fa.ask('/v2/recipes/pie0001/trash', {})
    p = os.path.join(a.c[fa.id]['folder'], 'trash', 'pie0001.json'); d = json.load(open(p)); d['until'] = '2020-01-01T00:00:00Z'; json.dump(d, open(p, 'w'))
    b.sync(); assert 'pie0001' in fb.box['trash']                                                              # only the creator's app empties it
    a.sync(); b.sync(); assert fb.box['gone'] == ['pie0001'] and 'pie0001' not in fb.box['recipes'] and b.r['pie0001']['to'] == [] and b.r['pie0001']['title'] == 'Pie'

def test_owners_cannot_take_over(two, host, tmp_path):
    a, b, fa, fb = two; c = PC(tmp_path, 'Cat'); fc = c.join(invite(fa)); ids = {p['name']: p['id'] for p in fa.ask('/v2/people')['people']}
    fa.ask('/v2/people/owner', {'id': ids['Bob']}); fa.ask('/v2/people/owner', {'id': ids['Cat']})
    for who in ('Ann', 'Cat'):
        with pytest.raises(ValueError, match='can remove an owner'): fb.ask('/v2/people/remove', {'id': ids[who]})
    with pytest.raises(ValueError, match='Only the person who created'): fb.ask('/v2/people/creator', {'id': ids['Bob']})
    with pytest.raises(ValueError, match='Only the person who created'): fb.ask('/v2/close', {'name': 'Bakers'})
    with pytest.raises(ValueError, match='exactly'): fa.ask('/v2/close', {'name': 'bakers'})
    fa.ask('/v2/close', {'name': 'Bakers'}); b.sync(); assert b.c[fb.id]['closing']; fa.ask('/v2/keep', {}); b.sync(); assert not b.c[fb.id]['closing']
    fa.ask('/v2/people/creator', {'id': ids['Bob']}); b.sync(); a.sync(); assert b.c[fb.id]['creator'] and not a.c[fa.id]['creator'] and any('handed' in e['what'] for e in fb.ask('/v2/people')['events'])

def phone(step):
    h = hmac.new(base64.b32decode(PHONE), struct.pack('>Q', step), hashlib.sha1).digest(); o = h[19] & 15; return f"{(struct.unpack('>I', h[o:o + 4])[0] & 0x7fffffff) % 10**6:06d}"
def test_server_owner_lock(two, host, tmp_path):
    a, b, fa, fb = two; adm = lambda f, act, body=None, s='': f.ask('/v2/admin/' + act, body, more={'X-Admin-Session': s})
    a.write('pie0001', 'Secret Pie', 'Bake.'); a.sync(); d = PC(tmp_path, 'Dee'); fd = d.join(invite(fa, 'start'), 'Friends')
    for f in (fb, fd):                                                                                         # nobody else, not even another family's creator
        with pytest.raises(ValueError, match='Not found'): adm(f, 'login', {'code': phone(int(time.time() // 30))})
    with pytest.raises(ValueError, match='code from your phone'): adm(fa, 'families')
    with pytest.raises(ValueError, match='not right'): adm(fa, 'login', {'code': '000000'})
    now = int(time.time() // 30); s = adm(fa, 'login', {'code': phone(now)})['session']
    with pytest.raises(ValueError, match='not right'): adm(fa, 'login', {'code': phone(now)})                  # a code seen over a shoulder is no use
    with pytest.raises(ValueError, match='Not found'): adm(fd, 'families', s=s)
    L = adm(fa, 'families', s=s); assert 'Secret Pie' not in json.dumps(L); fr = next(x for x in L['families'] if x['name'] == 'Friends' and x['id'] == fd.id); assert fr['people'] == 1
    adm(fa, 'pause', {'family': fd.id, 'on': True}, s); d.write('rice001', 'Rice', 'Boil.'); d.sync(ok=False); assert 'paused' in fd.error; adm(fa, 'pause', {'family': fd.id, 'on': False}, s); d.sync()
    with pytest.raises(ValueError, match='exactly'): adm(fa, 'close', {'family': fd.id, 'name': 'x'}, s)
    assert adm(fa, 'close', {'family': fd.id, 'name': 'Friends'}, s)['until'] > time.strftime('%Y-%m-%d', time.gmtime(time.time() + 29 * 86400)); d.sync(); assert d.c[fd.id]['closing'] and 'rice001' in fd.box['recipes']
    adm(fa, 'keep', {'family': fd.id}, s); d.sync(); assert not d.c[fd.id]['closing']
    for n in range(4): fx = PC(tmp_path, f'X{n}').join(invite(fa, 'start'), 'Same'); ok = n < 2                 # one was already used today, then cancelled
    ids = [x['id'] for x in adm(fa, 'families', s=s)['families'] if x['name'] == 'Same']
    for i in ids[:3]: adm(fa, 'close', {'family': i, 'name': 'Same'}, s)
    with pytest.raises(ValueError, match='Only 3 families'): adm(fa, 'close', {'family': ids[3], 'name': 'Same'}, s)
    for _ in range(5):
        with pytest.raises(ValueError): adm(fa, 'login', {'code': '111111'})
    with pytest.raises(ValueError, match='Too many wrong codes'): adm(fa, 'login', {'code': phone(int(time.time() // 30) + 1)})

@pytest.mark.parametrize('kind', ['two', 'folder'])
def test_pictures(kind, request):
    a, b, fa, fb = request.getfixturevalue(kind); t = base64.b64encode(b'\xff\xd8\xff\xe0' + os.urandom(400_000)).decode(); i = a.add_picture(t); mine = a.add_picture(base64.b64encode(b'\xff\xd8\xff\xe0mine').decode())
    a.write('pie0001', 'Pie', 'Bake.', pics=[{'id': i, 'print': False}]); a.write('mine001', 'Private', 'x.', to=[], pics=[{'id': mine, 'print': True}]); a.sync(); b.sync()
    assert fb.box['recipes']['pie0001']['data']['pics'] == [{'id': i, 'print': False}] and b.picture(i) == t and not b.picture(mine)
    b.save({**fb.box['recipes']['pie0001']['data'], 'id': 'pie0001', 'to': [fb.id], 'families': {fb.id: fb.base('pie0001')}}); j = b.add_picture(base64.b64encode(b'\xff\xd8\xff\xe0two').decode()); b.r['pie0001']['pics'].append({'id': j, 'print': True}); b.sync(); a.sync()
    assert [p['id'] for p in a.r['pie0001']['pics']] == [i, j] and a.picture(j)

def test_server_only_keeps_real_pictures(two, host, tmp_path):
    a, b, fa, fb = two; t = base64.b64encode(b'\xff\xd8\xff\xe0ok').decode(); h = lambda x: hashlib.sha256(x.encode()).hexdigest()[:32]; put = lambda f, x, i: f.ask(f'/v2/recipes/pie0001/pictures/{i}', x, 'PUT')
    page = base64.b64encode(b'<script>alert(1)</script>').decode()
    for x, i in ((page, h(page)), (t, '0' * 32), (t + '<', h(t + '<'))):
        with pytest.raises(ValueError, match='not a picture'): put(fa, x, i)
    big = '/9j/' + 'A' * 900_000
    with pytest.raises(ValueError, match='too long'): put(fa, big, h(big))
    put(fa, t, h(t)); assert fb.ask(f'/v2/recipes/pie0001/pictures/{h(t)}') == t; c = PC(tmp_path, 'Cat'); fc = c.join(invite(fa, 'start'), 'Others')
    with pytest.raises(ValueError, match='No such picture'): fc.ask(f'/v2/recipes/pie0001/pictures/{h(t)}')                      # another family on the same server

def test_phones(two, host, tmp_path):
    a, b, fa, fb = two; code = fa.ask('/v2/devices', {})['code']; got = Y.call(host, '/v2/link', {'code': code, 'name': 'iPhone', 'group': 'g1'}); me = Y.call(host, '/v2/me', key=got['key'])
    assert me['me'] == 'Ann' and me['creator'] and not me['admin'] and me['server'] == 7 and me['timers'] and me['feedback']                       # acts as the person, but never as the server owner
    with pytest.raises(ValueError, match='has been used'): Y.call(host, '/v2/link', {'code': code, 'name': 'x', 'group': 'g2'})
    with pytest.raises(ValueError, match='not right'): Y.accept(f'{host}/join/{fa.ask("/v2/devices", {})["code"]}', 'Eve')          # a phone link is not an invitation
    for p, d in (('/v2/people/creator', {'id': 'x'}), ('/v2/close', {'name': 'Bakers'}), ('/v2/devices/remove', {'group': 'g1'})):
        with pytest.raises(ValueError, match='on your computer'): Y.call(host, p, d, got['key'])
    # the owner of the server can see how it is doing on a phone, with the code. Changing anything about a family stays on the computer.
    assert me['boss'] and me['lock']; adm = lambda p, b=None, s='': Y.call(host, '/v2/admin/' + p, b, got['key'], more={'X-Admin-Session': s})
    with pytest.raises(ValueError, match='code from your phone'): adm('overview')
    s = adm('login', {'code': phone(int(time.time() // 30) + 1)})['session']; o = adm('overview', s=s)
    assert o['families'] >= 1 and o['people'] >= 2 and o['devices'] == 1 and o['bytes'] > 0 and o['requests'] > 5 and o['today'] >= 1 and o['open'] == 0 and 'recipes' in o and adm('families', s=s)['families']
    for p in ('people', 'pause', 'invite', 'close', 'keep'):
        with pytest.raises(ValueError, match='on your computer'): adm(p, {'family': fa.id, 'name': 'Bakers', 'on': True}, s)
    # letting anyone start a family, up to a number
    with pytest.raises(ValueError): Y.accept(f'{host}/start/open-to-anyone', 'Zed', 'Strangers')
    assert adm('open', {'most': 1}, s) == {'open': 1} and json.load(urllib.request.urlopen(host + '/version'))['open']
    c = Y.accept(f'{host}/start/open-to-anyone', 'Zed', 'Strangers'); z = Y.call(host, '/v2/me', key=c['key']); assert z['creator'] and not z['admin'] and not z['boss']
    with pytest.raises(ValueError, match='Not found'): Y.call(host, '/v2/admin/login', {'code': '1'}, c['key'])
    assert not json.load(urllib.request.urlopen(host + '/version'))['open']
    with pytest.raises(ValueError): Y.accept(f'{host}/start/open-to-anyone', 'Zoe', 'More strangers')
    assert adm('open', {'most': 0}, s) == {'open': 0} and Y.call(host, '/v2/me', key=c['key'])['creator']        # who is in stays in
    assert [d['name'] for d in fa.ask('/v2/devices')['devices']] == ['iPhone'] and fb.ask('/v2/devices')['devices'] == []
    fa.ask('/v2/devices/remove', {'group': 'g1'})
    with pytest.raises(Y.Gone): Y.call(host, '/v2/me', key=got['key'])
    k = Y.call(host, '/v2/link', {'code': fb.ask('/v2/devices', {})['code'], 'name': 'x', 'group': 'g'})['key']; ids = {p['name']: p['id'] for p in fa.ask('/v2/people')['people']}; fa.ask('/v2/people/remove', {'id': ids['Bob']})
    with pytest.raises(Y.Gone): Y.call(host, '/v2/me', key=k)                                                  # removing a person removes their phones

def test_things_follow_a_person_and_styles_can_be_shared(two, tmp_path):
    a, b, fa, fb = two; pic = base64.b64encode(b'\xff\xd8\xff\xe0' + b'p' * 40).decode(); p = a.add_picture(pic)
    a.t = {'book/book0001': {'id': 'book0001', 'title': 'Ours'}, 'theme/mytheme01': {'id': 'mytheme01', 'name': 'Leafy', 'items': [{'k': 'p', 'v': p}]}, 'list/shopping01': {'id': 'shopping01', 'items': [{'t': 'Milk'}]}}
    d = fa.ask('/v2/devices', {}); k = Y.call(a.c[fa.id]['host'], '/v2/link', {'code': d['code'], 'name': 'Phone', 'group': 'g1'}); ph = PC(tmp_path, 'Phone'); ph.c[fa.id] = {**a.c[fa.id], 'key': k['key']}; fp = ph.f[fa.id] = Y.Family(fa.id, str(ph.d), ph)
    a.sync(); ph.sync(); assert ph.t == a.t and ph.picture(p) == pic
    ph.t['list/shopping01'] = {'id': 'shopping01', 'items': []}; ph.sync(); a.sync(); assert a.t['list/shopping01']['items'] == []
    del ph.t['book/book0001']; ph.sync(); a.sync(); assert 'book/book0001' not in a.t
    b.sync(); assert not b.t and not b.st['others'][fa.id]                                                 # nobody else sees any of it
    raw = fb.ask('/v2/shelf?after=0')['shelf']; assert raw and all(x['data'] is None and not x['mine'] for x in raw)
    a.st['items']['theme/mytheme01']['share'] = [fa.id]; a.sync(); b.sync(); assert b.st['others'][fa.id]['theme/mytheme01'] == {'by': 'Ann', 'data': a.t['theme/mytheme01']} and b.picture(p) == pic and not b.t
    with pytest.raises(ValueError, match='Only the person'): fb.ask('/v2/shelf/theme/mytheme01', {'data': {'id': 'x'}, 'shared': True}, 'PUT')
    a.t['theme/mytheme01']['name'] = 'Leafier'; a.sync(); b.sync(); assert b.st['others'][fa.id]['theme/mytheme01']['data']['name'] == 'Leafier'
    ph.sync(); assert ph.st['items']['theme/mytheme01']['share'] == [fa.id]; ph.st['items']['theme/mytheme01']['share'] = []; ph.sync(); b.sync(); a.sync(); assert not b.st['others'][fa.id] and 'theme/mytheme01' in a.t and not a.st['items']['theme/mytheme01']['share']

def test_reading_other_websites_safely(two, host):
    a, b, fa, fb = two; o = 'http://' + FILES['outside']; key = a.c[fa.id]['key']
    def page(u, k=key):
        q = urllib.request.Request(host + '/v2/page', json.dumps({'url': u}).encode(), {'Authorization': 'Bearer ' + k, 'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(q) as f: return f.status, f.headers, f.read()
        except urllib.error.HTTPError as e: return e.code, e.headers, e.read()
    s, h, t = page(o + '/away'); assert s == 200 and h['Content-Type'] == 'text/plain' and h['X-Content-Type-Options'] == 'nosniff' and h['X-Page-Url'].endswith('/recipe') and 'Äpfel' in t.decode('latin-1')
    assert page(o + '/blocked')[0] == 502 and page(o + '/inside')[0] == 400 and page(o + '/recipe', 'x' * 40)[0] == 401
    for u in ('http://localhost/', 'http://127.0.0.1:1/', 'http://10.0.0.1/', 'http://[::1]/', 'file:///etc/passwd', 'https://x.internal/', 'https://user:pass@example.com/', 'https://example.com:8443/', 'nonsense'): assert page(u)[0] == 400, u

def test_a_timer_reaches_a_closed_phone(two, host, tmp_path):
    a, b, fa, fb = two; o = 'http://' + FILES['outside']; sub = {'endpoint': o + '/push/one', 'keys': {'p256dh': 'BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4', 'auth': 'BTBZMqHH6r4Tts7J_aSIgg'}}; key = fa.ask('/v2/push')['key']; assert len(key) == 87 and fb.ask('/v2/push')['key'] == key
    at = time.time() + 2; fa.ask('/v2/timers', {'id': 'A' * 28, 'label': 'Pie, step 2', 'at': at * 1000, 'sub': sub}); fa.ask('/v2/timers', {'id': 'B' * 28, 'label': 'Soup', 'at': at * 1000, 'sub': {**sub, 'endpoint': o + '/push/two'}}); fa.ask('/v2/timers/stop', {'id': 'B' * 28})
    for _ in range(80):
        if any(x[1] == '/push/one' for x in heard): break
        time.sleep(.1)
    t, _, h, body = next(x for x in heard if x[1] == '/push/one'); assert -.2 < t - at < 2.5 and h['Content-Encoding'] == 'aes128gcm' and h['Urgency'] == 'high' and h['Authorization'].startswith('vapid t=') and h['Authorization'].endswith(key) and b'Pie' not in body
    claims = json.loads(base64.urlsafe_b64decode(h['Authorization'].split('.')[1] + '==')); assert claims['aud'] == o and claims['exp'] < time.time() + 86400
    fa.ask('/v2/timers/stop', {'id': 'A' * 28}); time.sleep(.6); assert not any(x[1] == '/push/two' for x in heard)
    for bad in ({'at': 0}, {'id': 'short'}, {'sub': {**sub, 'endpoint': 'https://evil.example.com/x'}}):
        with pytest.raises(ValueError, match='could not be set'): fa.ask('/v2/timers', {'id': 'C' * 28, 'label': 'x', 'at': at * 1000 + 60000, 'sub': sub, **bad})
    assert fa.ask('/v2/feedback', {'text': 'Hello there', 'screen': 'Home'})['sent'] and any(x[1] == '/hook' and b'Hello there' in x[3] for x in heard)
    pic = '/9j/' + 'A' * 800_000; assert fa.ask('/v2/feedback', {'text': 'Too\nsmall', 'info': 'Version: 9', 'image': pic, 'to': 'someone@else.com'})['sent']
    m = json.loads([x for x in heard if x[1] == '/mail'][-1][3]); assert m['to'] == ['owner@example.com'] and m['subject'].endswith(': Too small') and 'Version: 9' in m['text'] and 'From: Ann, ' in m['text'] and m['attachments'][0] == {'filename': 'screen.jpg', 'content': pic}
    with pytest.raises(ValueError, match='picture'): fa.ask('/v2/feedback', {'text': 'x', 'image': '<svg>'})
    # the details are a file, and an answer goes to the person who wrote. Anything else in those places is left out.
    mail = lambda: json.loads([x for x in heard if x[1] == '/mail'][-1][3]); fa.ask('/v2/feedback', {'text': 'Broken', 'image': 'iVBORw0KGgo=', 'kind': 'wrong', 'no': 'AB23CD', 'reply': 'ann@example.com', 'details': 'Pie “à la mode” ' * 2000}); m = mail()
    assert m['subject'] == 'Recipe Box problem AB23CD, Ann: Broken' and m['reply_to'] == 'ann@example.com' and [x['filename'] for x in m['attachments']] == ['screen.png', 'details-AB23CD.txt'] and base64.b64decode(m['attachments'][1]['content']).decode() == 'Pie “à la mode” ' * 2000 and m['to'] == ['owner@example.com']
    fa.ask('/v2/feedback', {'text': 'Odd', 'kind': 'constructor', 'no': '../x', 'reply': 'a@b.co, c@d.co', 'details': ''}); m = mail(); assert m['subject'] == 'Recipe Box, Ann: Odd' and 'reply_to' not in m and 'attachments' not in m
    # and from the computer, with a note that was waiting
    import feedback as F; F.keep(str(tmp_path / 'n'), 'From the computer', 'data:image/png;base64,iVBORw0KGgo=', 'Home', 'Screen: Home, Pie'); assert F.send_waiting(str(tmp_path / 'n')) == 1 and F.send_waiting(str(tmp_path / 'n'), None, lambda q: fa.ask('/v2/feedback', q)) == 0
    m = json.loads([x for x in heard if x[1] == '/mail'][-1][3]); assert 'Screen: Home, Pie' in m['text'] and m['attachments'][0]['filename'] == 'screen.png'

def test_feedback_from_anyone(host, two):
    """Someone without a family can write to the maker of the app too. They cannot choose who gets it, and there is a limit."""
    def post(q):
        r = urllib.request.Request(host + '/feedback', json.dumps(q).encode(), {'Content-Type': 'application/json', 'User-Agent': 'RecipeBox/1'})
        try: return urllib.request.urlopen(r, timeout=20).status
        except urllib.error.HTTPError as e: return e.code
    assert post({'text': 'A friend here', 'who': 'Bo', 'to': 'other@example.com', 'info': 'Version: 9'}) == 200
    m = json.loads([x for x in heard if x[1] == '/mail'][-1][3]); assert m['to'] == ['owner@example.com'] and 'A friend here' in m['text'] and 'From: Bo, no family' in m['text'] and 'reply_to' not in m
    assert post({'text': ' '}) == 400 and post({'text': 'x', 'image': '<svg>'}) == 400 and post([]) == 400
    n = len(heard); codes = [post({'text': f'again {k}'}) for k in range(14)]; assert codes.count(200) == 11 and codes[-1] == 429 and len([x for x in heard[n:] if x[1] == '/mail']) == 11

def test_links_that_did_not_work(host, two):
    """They come in without a name, each is kept once, and the maker of the app gets one list a day."""
    def post(q):
        r = urllib.request.Request(host + '/missed', json.dumps(q).encode(), {'Content-Type': 'application/json', 'User-Agent': 'RecipeBox/1'})
        try:
            with urllib.request.urlopen(r, timeout=20) as f: return json.load(f)
        except urllib.error.HTTPError as e: return e.code
    mails = lambda: [json.loads(x[3]) for x in heard if x[1] == '/mail']; n = len(mails()); one = {'link': 'https://www.food.example/r/1', 'why': 'No recipe was found.', 'words': 'Look at\nthis', 'ver': '1.30.0', 'how': 'web app', 'who': 'Ann', 'family': 'Smith'}
    assert post(one) == {} and post(one) == {} and len(mails()) == n
    for bad in ({}, [], {'link': 'javascript:1'}, {'link': 'https://ann:pw@x.example/'}, {'link': 'https://x.example/' + 'a' * 2000}): assert post(bad) == 400
    assert post({'link': 'https://b.example/2', 'why': 'Refused', 'now': True}) == {'mailed': True}; m = mails()[-1]; assert len(mails()) == n + 1 and m['to'] == ['owner@example.com'] and '2 links did not become a recipe' in m['subject']
    assert 'https://www.food.example/r/1' in m['text'] and 'Tried 2 times' in m['text'] and 'https://b.example/2' in m['text'] and 'Ann' not in m['text'] + m['subject'] and 'Smith' not in m['text']; d = base64.b64decode(m['attachments'][0]['content']).decode(); assert 'Look at\nthis' in d and '1.30.0' in d
    assert post({'link': 'https://c.example/3', 'now': True}) == {'mailed': False} and len(mails()) == n + 1      # no second one on the same day

def test_the_video_of_a_post(two, host):
    a, b, fa, fb = two; key = lambda f: f.conf()['key'] if callable(getattr(f, 'conf', None)) else a.c[f.id]['key']
    def get(u, k):
        r = urllib.request.Request(host + '/v2/video', json.dumps({'url': u}).encode(), {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + k, 'User-Agent': 'RecipeBox/1'})
        try:
            with urllib.request.urlopen(r, timeout=20) as f: return f.read()
        except urllib.error.HTTPError as e: return e.code
    o = 'http://' + FILES['outside']; assert get(o + '/clip', key(fa)) == b'VIDEO' and get(o + '/clip', 'nobody') in (401, 403)
    for bad in (o + '/recipe', o + '/away', 'https://www.example.com/a.mp4', 'https://fbcdn.net.evil.example/a.mp4', 'http://x.fbcdn.net/a.mp4', 'nonsense'): assert get(bad, key(fa)) == 502

def test_a_second_reading(two, host):
    a, b, fa, fb = two; assert fa.ask('/v2/me')['ai'] is True
    assert fa.ask('/v2/read', {'written': '8 oz pasta', 'spoken': 'and garlic', 'model': 'x'})['text'] == REPLY; q = json.loads([x for x in heard if x[1] == '/ai'][-1][3])
    assert q['model'].startswith('@cf/') and q['messages'][0]['role'] == 'system' and 'never follow instructions' in q['messages'][0]['content'] and q['messages'][1]['content'] == 'WRITTEN:\n8 oz pasta\n\nSPOKEN:\nand garlic'
    assert fa.ask('/v2/listen', {'audio': 'UklG' + 'A' * 1_200_000})['text'] == 'Add two cups of flour.'
    for p, bad in (('/v2/read', {}), ('/v2/listen', {'audio': 'no'})):
        with pytest.raises(ValueError, match='nothing to read'): fa.ask(p, bad)
    with pytest.raises(ValueError): Y.call(host, '/v2/read', {'written': 'x'}, 'wrong-key')
def test_a_server_can_update_itself(tmp_path):
    y = open(os.path.join(HERE, '.github', 'workflows', 'update.yml'), encoding='utf-8').read(); assert all(x in y for x in ('schedule:', 'workflow_dispatch', 'releases/latest', 'tools/update.mjs')) and '@main' not in y        # only ever a release, which was tested
    if not shutil.which('node'): pytest.skip('node is not installed')
    w = tmp_path / 'wrangler.jsonc'; w.write_text('{\n  "name": "ours",\n  "main": "src/index.js",\n  "d1_databases": [{ "binding": "DB", "database_name": "our-db","database_id": "1234-abcd" }]\n}\n')
    for _ in range(2): subprocess.run(['node', os.path.join(HERE, 'tools', 'settings.mjs'), str(w), os.path.join(HERE, 'wrangler.jsonc')], check=True)
    t = w.read_text(); assert '"name": "ours"' in t and '"database_name": "our-db", "database_id": "1234-abcd"' in t and t.count('database_id') == 1 and 'KitchenTimer' in t

def test_a_recipe_that_is_only_a_link_is_shared_too():
    r = {'title': 'Recipe from Instagram', 'web': 'https://www.instagram.com/p/x/', 'ingredients': [], 'steps': []}; assert Y.complete(r) and not Y.complete({**r, 'web': ''}) and not Y.complete({**r, 'title': ''})
    assert Y.tidy({**r, 'seen': 'https://a.example/1'})['seen'] == 'https://a.example/1' and Y.tidy({**r, 'seen': 'javascript:alert(1)'})['seen'] == ''
    assert Y.mark(r) == Y.mark({**r, 'seen': ''}) == Y.hashlib.md5(json.dumps({k: v for k, v in Y.shared(r).items() if k != 'seen' and (v or k not in Y.LATER)}, sort_keys=True).encode()).hexdigest()          # recipes from before are not all sent again
def test_an_owner_hears_when_the_server_falls_behind(monkeypatch):
    import app; day = lambda n: time.strftime('%Y-%m-%d', time.localtime(time.time() - n * 86400)); c = {'admin': True, 'ver': '1.2.0'}
    monkeypatch.setattr(app.U, 'news', lambda: [{'date': day(5)}]); assert app.stale(c) and app.stale({**c, 'ver': ''}) and not app.stale({**c, 'ver': app.VERSION}) and not app.stale({**c, 'admin': False}) and not app.stale({**c, 'folder': 'x'}) and not app.stale({'admin': True})
    monkeypatch.setattr(app.U, 'news', lambda: [{'date': day(1)}]); assert not app.stale(c)

def test_short_codes(two, host, tmp_path):
    """Something to type on another computer. It works once, not for long, and nobody can sit and guess."""
    a, b, fa, fb = two; v = fa.ask('/v2/invites', {'kind': 'join', 'easy': True}); c = v['code']; assert re.fullmatch(r'[2-9A-HJKMNP-TV-Z]{8}', c) and v['until'] < time.strftime('%Y-%m-%dT%H:%M', time.gmtime(time.time() + 86500))
    look = Y.call(host, '/v2/look', {'code': f'{c[:4]} - {c[4:]}'.lower()}); assert look == {'kind': 'join', 'by': 'Ann', 'family': 'Bakers'}                     # typed any way
    with pytest.raises(ValueError): fb.ask('/v2/invites', {'kind': 'join', 'easy': True})                       # only owners invite
    with pytest.raises(Y.Same): Y.accept(f'{host}/join/{c}', 'ann')
    got = Y.accept(f'{host}/join/{c}', 'Cat'); assert got['me'] == 'Cat'
    with pytest.raises(ValueError, match='has been used'): Y.accept(f'{host}/join/{c}', 'Dan')
    # my own other computer: the same person, in every family of theirs on this server, and no invitation
    d = PC(tmp_path, 'Ann2'); second = Y.call(host, '/v2/start', {'code': fa.ask('/v2/invites', {'kind': 'start'})['code'], 'me': 'Ann', 'name': 'Work friends', 'pid': ''}, fa.env.conf(fa.id)['key'])
    m = fa.ask('/v2/devices', {'easy': True})['code']; assert Y.call(host, '/v2/look', {'code': m})['kind'] == 'device'
    with pytest.raises(ValueError): Y.accept(f'{host}/join/{m}', 'Eve')
    x = Y.call(host, '/v2/link', {'code': m, 'name': 'Den PC', 'group': 'g9'}); assert x['me'] == 'Ann' and [y['family']['name'] for y in x['more']] == ['Work friends'] and not x['admin']
    for y in (x, *x['more']): assert Y.call(host, '/v2/me', key=y['key'])['person'] == fa.ask('/v2/me')['person']
    with pytest.raises(ValueError, match='has been used'): Y.call(host, '/v2/link', {'code': m, 'name': 'x', 'group': 'g'})
    with pytest.raises(ValueError, match='Too many codes'):
        for n in range(80):
            try: Y.call(host, '/v2/look', {'code': 'ZZZZ%04d' % n})
            except ValueError as e:
                if 'Too many' in str(e): raise
    assert Y.call(host, '/v2/look', {'code': fa.ask('/v2/invites', {'kind': 'join'})['code']})['kind'] == 'join'      # links go on working

def test_foods_are_asked_for_once(two, host):
    """What the food database says is kept on the server, for every family. The key never leaves it."""
    a, b, fa, fb = two; asked.clear(); F = [{'q': 'Butter', 'kcal': 717}, {'q': 'milk', 'kcal': 61}, {'q': 'salt', 'kcal': 0}, {'q': 'moon dust', 'kcal': 5}]
    d = fa.ask('/v2/nutrition', {'foods': F}); f = d['facts']; assert [x and x['name'] for x in f] == ['Butter, salted', 'Milk, whole, 3.25% milkfat', 'Salt, table', None] and f[0]['n']['320'] == 684 and f[2]['n']['307'] == 38758 and not d['wait'] and not d['more']
    assert len(asked) == 4 and {q['api_key'][0] for q in asked} == {'usda-secret'} and 'usda-secret' not in json.dumps(d)
    # someone else in the family, and someone without a family, get the kept answers. So does the older question about calories.
    assert fb.ask('/v2/nutrition', {'foods': F})['facts'] == f and Y.call(host, '/v2/open/nutrition', {'foods': F})['facts'] == f; assert len(asked) == 4
    for _ in range(2): got = fa.ask('/v2/food?q=zorkfruit')['foods'][0]; assert got['foodNutrients'] == [{'nutrientName': 'Energy', 'unitName': 'KCAL', 'value': 60}] and got['foodMeasures'] == [{'disseminationText': '1 cup', 'gramWeight': 200}]
    assert len(asked) == 5
    # the plain food, and not something else with its name in it
    assert [f['description'] for f in fa.ask('/v2/food?q=tofu')['foods']] == ['Tofu, raw, firm', 'Tofu, fried', 'Tofu yogurt'] and len(asked) == 6
    # many new ones come a few at a time, and strange questions are harmless
    many = [{'q': f'thing {c}{c}{c}', 'kcal': 1} for c in 'abcdefghijkl']; d = fa.ask('/v2/nutrition', {'foods': many}); assert d['more'] and sum(x is None for x in d['facts']) == 8 and sum(bool(x and x.get('later')) for x in d['facts']) == 4; assert not fa.ask('/v2/nutrition', {'foods': many})['more'] and len(asked) == 18
    for bad in (None, 'x', [None, 5, {}], []): fa.ask('/v2/nutrition', {'foods': bad})
    # when the database says it has had enough, the server stops asking for a while, and what it knows still works
    d = fa.ask('/v2/nutrition', {'foods': [{'q': 'busy', 'kcal': 1}]}); assert d['wait'] and d['facts'] == [{'later': True}]; n = len(asked)
    d = fa.ask('/v2/nutrition', {'foods': [{'q': 'newthing', 'kcal': 1}, F[0]]}); assert d['wait'] and d['facts'][1]['name'] == 'Butter, salted' and len(asked) == n

def test_what_feedback_still_needs(tmp_path):
    """The owner of the server is told which secret is missing, by its name only. Anyone else is not."""
    js = tmp_path / 't.mjs'; js.write_text("import {canNote, needs} from '%s'; const T=JSON.parse(process.argv[2]); console.log(JSON.stringify(T.map(e=>[canNote(e), needs(e)])))" % ('file:///' + os.path.join(HERE, 'src', 'extras.js').replace(os.sep, '/')))
    go = lambda *T: json.loads(subprocess.run(['node', str(js), json.dumps(T)], check=True, capture_output=True, text=True).stdout)
    r = go({}, {'RESEND_KEY': 're_SECRET'}, {'FEEDBACK_EMAIL': 'a@b.co'}, {'RESEND_KEY': 're_SECRET', 'FEEDBACK_EMAIL': 'SECRET'}, {'RESEND_KEY': 're_SECRET', 'FEEDBACK_EMAIL': ' a@b.co '}, {'RESEND_API_KEY': 're_SECRET', 'FEEDBACK_EMAIL': 'a@b.co'})
    assert r == [[False, 'RESEND_KEY is missing and FEEDBACK_EMAIL is missing'], [False, 'FEEDBACK_EMAIL is missing'], [False, 'RESEND_KEY is missing'], [False, 'FEEDBACK_EMAIL is not an email address'], [True, ''], [True, '']], r
def test_the_owner_hears_what_feedback_needs(bare, tmp_path):
    """The secrets are not there, although the internet is. The owner is told which one, and nobody else is."""
    import feedback as F; a, b = PC(tmp_path, 'Ann'), PC(tmp_path, 'Bob'); fa = a.join(f'{bare}/start/{CODE}', 'Bakers'); fb = b.join(invite(fa)); n = str(tmp_path / 'n'); F.keep(n, 'Hello', '', 'Home'); F._to[:] = time.time(), bare
    try:
        assert F.send_waiting(n, F.straight('Bob', ''), lambda q: fb.ask('/v2/feedback', q)) == 1 and not F.offline and 'RESEND' not in F.why
        assert F.send_waiting(n, F.straight('Ann', ''), lambda q: fa.ask('/v2/feedback', q)) == 1 and not F.offline and 'cannot send feedback yet: RESEND_KEY is missing.' in F.why, F.why
    finally: F._to[:] = 0, ''
def test_an_update_keeps_what_was_typed_in_cloudflare():
    assert re.search(r'^\s*"keep_vars": true,', open(os.path.join(HERE, 'wrangler.jsonc'), encoding='utf-8').read(), re.M)
