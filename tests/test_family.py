"""Two computers and the real family server code. Needs: npm install in family-server."""
import os, shutil, socket, subprocess, time, urllib.request, urllib.error, json, pytest, family as Y
HERE = os.path.join(os.path.dirname(__file__), '..', 'family-server')
WR = os.environ.get('WRANGLER') or os.path.join(HERE, 'node_modules', '.bin', 'wrangler')
pytestmark = pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
CODE = 'test-family-code-123456'

@pytest.fixture(scope='module')
def link(tmp_path_factory):
    d = tmp_path_factory.mktemp('server'); shutil.copytree(os.path.join(HERE, 'src'), d / 'src'); shutil.copy(os.path.join(HERE, 'wrangler.jsonc'), d)
    (d / '.dev.vars').write_text(f'FAMILY_CODE="{CODE}"\n')
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    p = subprocess.Popen([os.path.abspath(WR), 'dev', '--port', str(port), '--ip', '127.0.0.1', '--local'], cwd=d, stdout=open(d / 'log', 'w'), stderr=subprocess.STDOUT, env={**os.environ, 'CI': '1', 'WRANGLER_SEND_METRICS': 'false'}, start_new_session=True)
    for _ in range(60):
        try: urllib.request.urlopen(f'http://127.0.0.1:{port}/', timeout=2); break
        except OSError: time.sleep(1)
    else: pytest.fail((d / 'log').read_text())
    yield f'http://127.0.0.1:{port}/join/{CODE}'
    os.killpg(p.pid, 15)

class PC:
    def __init__(s, d, link, name): s.r = {}; s.n = 0; s.name = name; s.o = {'familyLink': link, 'me': name}; s.why = {}; s.f = Y.Family(str(d / f'{name}.json'), lambda: [json.loads(json.dumps(x)) for x in s.r.values()], s.save, s.new, lambda: s.o, lambda i: s.why.get(i, ''), lambda i: s.why.pop(i, 0))
    def new(s): s.n += 1; return f'{s.name.lower()}copy{s.n:04}'
    def save(s, r): s.r[r['id']] = json.loads(json.dumps(r))
    def write(s, id, title, *steps, **k): s.save({**s.r.get(id, {}), 'id': id, 'title': title, 'ingredients': [{'amount': '1', 'unit': 'cup', 'item': 'flour'}], 'steps': list(steps), **k})
    def sync(s, skip=''): s.f.sync(skip); assert Y.state['error'] == '', Y.state['error']

def test_sharing(link, tmp_path):
    a, b = PC(tmp_path, link, 'Ann'), PC(tmp_path, link, 'Bob')
    a.write('pie0001', 'Pie', 'Bake.', source='C:/secret', look={'bg': 'red'}); a.write('mine001', 'Private', 'x.', private=True); a.write('half001', '', 'x.')
    a.sync(); b.sync()
    assert list(b.f.box['recipes']) == ['pie0001']                                   # not the private one, not the unnamed one
    assert not {'source', 'look'} & set(b.f.box['recipes']['pie0001']['data']) and a.f.status()['waiting'] == 0
    # Bob opens it and improves it; Ann gets that
    b.save({**b.f.box['recipes']['pie0001']['data'], 'id': 'pie0001', 'family': b.f.base('pie0001')}); b.write('pie0001', 'Pie', 'Bake an hour.'); b.why['pie0001'] = 'Was raw inside'; b.sync(); assert not b.why; a.sync()
    assert a.r['pie0001']['steps'] == ['Bake an hour.'] and a.r['pie0001']['look'] == {'bg': 'red'}
    # both change it at once: nobody's words are lost
    a.write('pie0001', 'Pie', 'Ann way.'); b.write('pie0001', 'Pie', 'Bob way.'); a.sync(); b.sync()
    assert b.r['pie0001']['steps'] == ['Ann way.'] and [r['steps'] for r in b.r.values() if r['title'] == 'Pie (my version)'] == [['Bob way.']]
    # deleting here leaves the family copy, and it does not come back by itself
    del a.r['pie0001']; a.sync(); assert 'pie0001' not in a.r and 'pie0001' in a.f.box['recipes']
    v = Y.call(link, '/v1/recipes/pie0001/versions')['versions']; assert [x['rev'] for x in v] == [3, 2, 1] and v[0]['by'] == 'Ann' and v[1]['data']['why'] == 'Was raw inside'
    # uploading off
    a.o['upload'] = False; a.write('cake001', 'Cake', 'Mix.'); a.sync(); assert a.f.status()['waiting'] == 1 and 'cake001' not in a.f.box['recipes']
    # many at once arrive in pages
    a.o['upload'] = True
    for n in range(60): a.write(f'many{n:04}', f'Recipe {n}', 'Go.')
    a.sync(); b.sync(); assert len(b.f.box['recipes']) == 62

def test_server_guards(link):
    base, _, code = link.partition('/join/')
    def req(m, p, body=None, c=code):
        try:
            with urllib.request.urlopen(urllib.request.Request(base + p, body, {'Authorization': 'Bearer ' + c}, method=m)) as f: return f.status
        except urllib.error.HTTPError as e: return e.code
    assert req('GET', '/v1/recipes', c='wrong-code-000000') == 403 and req('GET', '/join/wrong') == 403 and req('GET', '/join/' + code) == 200
    for m in ('DELETE', 'POST', 'PATCH'): assert req(m, '/v1/recipes/pie0001') == 405
    assert req('PUT', '/v1/recipes/pie0001', b'{"base":0,"by":"x","data":{"title":""}}') == 400 and req('PUT', '/v1/recipes/pie0001', b'x' * 100001) == 413
    with pytest.raises(ValueError, match='not right'): Y.call(base + '/join/wrong-code-000000', '/v1/recipes')
    with pytest.raises(ValueError, match='not a family link'): Y.call('https://example.com/', '/v1/recipes')
