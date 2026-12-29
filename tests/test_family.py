"""Two computers and the real family server code. Needs: npm install in family-server."""
import base64, hashlib, hmac, re, struct, os, shutil, socket, subprocess, time, urllib.request, urllib.error, json, pytest, family as Y
HERE = os.path.join(os.path.dirname(__file__), '..', 'family-server')
WR = os.environ.get('WRANGLER') or os.path.join(HERE, 'node_modules', '.bin', 'wrangler')
pytestmark = pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
CODE = 'test-start-code-1234567890'; PHONE = 'JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP'

FILES = {}                                                 # where each test server's files are
@pytest.fixture(scope='module')
def host(tmp_path_factory):
    d = tmp_path_factory.mktemp('server'); shutil.copytree(os.path.join(HERE, 'src'), d / 'src'); shutil.copytree(os.path.join(HERE, 'public'), d / 'public'); shutil.copy(os.path.join(HERE, 'wrangler.jsonc'), d)
    (d / '.dev.vars').write_text(f'START_CODE="{CODE}"\nADMIN_TOTP="{PHONE}"\n')
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    p = subprocess.Popen([os.path.abspath(WR), 'dev', '--port', str(port), '--ip', '127.0.0.1', '--local'], cwd=d, stdout=open(d / 'log', 'w'), stderr=subprocess.STDOUT, env={**os.environ, 'CI': '1', 'WRANGLER_SEND_METRICS': 'false'}, start_new_session=True)
    for _ in range(60):
        try: urllib.request.urlopen(f'http://127.0.0.1:{port}/', timeout=2); break
        except OSError: time.sleep(1)
    else: pytest.fail((d / 'log').read_text())
    FILES[f'http://127.0.0.1:{port}'] = d; yield f'http://127.0.0.1:{port}'
    os.killpg(p.pid, 15)

class PC:
    """One computer. Can be in several families."""
    def __init__(s, d, name):
        s.r, s.n, s.name, s.c, s.k, s.why, s.f, s.d = {}, 0, name, {}, [], {}, {}, d / name; os.makedirs(s.d)
        s.load = lambda: [json.loads(json.dumps(x)) for x in s.r.values()]; s.conf = lambda i: s.c[i]; s.change = lambda i, **k: s.c[i].update(k)
        s.reasons = lambda i, f: s.why.get(i, ''); s.sent = lambda i, f: s.why.pop(i, 0); s.cooks = lambda: json.loads(json.dumps(s.k))
    def picture(s, i): return s.__dict__.setdefault('p', {}).get(i, '')
    def add_picture(s, t, i=''):
        got = hashlib.sha256(t.encode()).hexdigest()[:32]; assert not i or i == got; s.__dict__.setdefault('p', {})[got] = t; return got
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
    with pytest.raises(ValueError, match='already called'): PC(tmp_path, 'cat').join(invite(fa))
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
    assert me['me'] == 'Ann' and me['creator'] and not me['admin'] and me['server'] == 5                       # acts as the person, but never as the server owner
    with pytest.raises(ValueError, match='has been used'): Y.call(host, '/v2/link', {'code': code, 'name': 'x', 'group': 'g2'})
    with pytest.raises(ValueError, match='not right'): Y.accept(f'{host}/join/{fa.ask("/v2/devices", {})["code"]}', 'Eve')          # a phone link is not an invitation
    for p, d in (('/v2/devices', {}), ('/v2/people/creator', {'id': 'x'}), ('/v2/close', {'name': 'Bakers'}), ('/v2/devices/remove', {'group': 'g1'})):
        with pytest.raises(ValueError, match='on your computer'): Y.call(host, p, d, got['key'])
    with pytest.raises(ValueError, match='Not found'): Y.call(host, '/v2/admin/login', {'code': '1'}, got['key'])
    assert [d['name'] for d in fa.ask('/v2/devices')['devices']] == ['iPhone'] and fb.ask('/v2/devices')['devices'] == []
    fa.ask('/v2/devices/remove', {'group': 'g1'})
    with pytest.raises(Y.Gone): Y.call(host, '/v2/me', key=got['key'])
    k = Y.call(host, '/v2/link', {'code': fb.ask('/v2/devices', {})['code'], 'name': 'x', 'group': 'g'})['key']; ids = {p['name']: p['id'] for p in fa.ask('/v2/people')['people']}; fa.ask('/v2/people/remove', {'id': ids['Bob']})
    with pytest.raises(Y.Gone): Y.call(host, '/v2/me', key=k)                                                  # removing a person removes their phones
