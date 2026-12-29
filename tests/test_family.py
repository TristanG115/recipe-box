"""Two computers and the real family server code. Needs: npm install in family-server."""
import os, shutil, socket, subprocess, time, urllib.request, urllib.error, json, pytest, family as Y
HERE = os.path.join(os.path.dirname(__file__), '..', 'family-server')
WR = os.environ.get('WRANGLER') or os.path.join(HERE, 'node_modules', '.bin', 'wrangler')
pytestmark = pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
CODE = 'test-start-code-1234567890'

@pytest.fixture(scope='module')
def host(tmp_path_factory):
    d = tmp_path_factory.mktemp('server'); shutil.copytree(os.path.join(HERE, 'src'), d / 'src'); shutil.copy(os.path.join(HERE, 'wrangler.jsonc'), d)
    (d / '.dev.vars').write_text(f'START_CODE="{CODE}"\n')
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    p = subprocess.Popen([os.path.abspath(WR), 'dev', '--port', str(port), '--ip', '127.0.0.1', '--local'], cwd=d, stdout=open(d / 'log', 'w'), stderr=subprocess.STDOUT, env={**os.environ, 'CI': '1', 'WRANGLER_SEND_METRICS': 'false'}, start_new_session=True)
    for _ in range(60):
        try: urllib.request.urlopen(f'http://127.0.0.1:{port}/', timeout=2); break
        except OSError: time.sleep(1)
    else: pytest.fail((d / 'log').read_text())
    yield f'http://127.0.0.1:{port}'
    os.killpg(p.pid, 15)

class PC:
    """One computer. Can be in several families."""
    def __init__(s, d, name):
        s.r, s.n, s.name, s.c, s.k, s.why, s.f, s.d = {}, 0, name, {}, [], {}, {}, d / name; os.makedirs(s.d)
        s.load = lambda: [json.loads(json.dumps(x)) for x in s.r.values()]; s.conf = lambda i: s.c[i]; s.change = lambda i, **k: s.c[i].update(k)
        s.reasons = lambda i, f: s.why.get(i, ''); s.sent = lambda i, f: s.why.pop(i, 0); s.cooks = lambda: json.loads(json.dumps(s.k))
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
    a, b = PC(tmp_path, 'Ann'), PC(tmp_path, 'Bob'); fa = a.join(f'{host}/start/{CODE}', 'Bakers'); fb = b.join(invite(fa)); return a, b, fa, fb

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
    urllib.request.urlopen(link).read()                                                                        # a chat app previewing the link does not use it up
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
    assert req('PUT', '/v2/recipes/pie0001', b'{"base":0,"data":{"title":""}}') == 400 and req('PUT', '/v2/recipes/pie0001', b'x' * 100001) == 413 and req('PUT', '/v2/recipes/pie0001', b'[') == 400
    assert req('POST', '/v2/recover', json.dumps({'code': 'wrong', 'family': fa.id}).encode()) == 403
    r = Y.call(host, '/v2/recover', {'code': CODE, 'family': fa.id}); assert Y.accept(f"{host}/join/{r['code']}", 'New owner')['role'] == 'owner'
