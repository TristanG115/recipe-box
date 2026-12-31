"""No update may ever lose a recipe. Every release there has been fills a server and a computer, and is then updated to the code of today.
Nothing here may be made easier to get a release out. If one of these fails, the release is wrong, not the test."""
import base64, glob, hashlib, io, json, os, pathlib, re, shutil, signal, socket, sqlite3, subprocess, sys, tarfile, time, urllib.error, urllib.request, zipfile, pytest
import app, family as Y
from version import VERSION
from test_family import PC, CODE, PHONE, WR, HERE
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
git = lambda *a: subprocess.run(['git', *a], cwd=ROOT, capture_output=True)
num = lambda v: [int(x) for x in re.findall(r'\d+', v)]
TAGS = [t for t in sorted(git('tag').stdout.decode().split(), key=num) if re.fullmatch(r'v\d+\.\d+\.\d+', t)]
if os.environ.get('GITHUB_ACTIONS') and sys.platform == 'linux': assert len(TAGS) >= 16, 'The earlier releases are needed here: fetch-depth 0'
def released(tag, part, to):
    with tarfile.open(fileobj=io.BytesIO(git('archive', tag, *part).stdout)) as t: t.extractall(to, filter='data')
SRC = {}                                                   # releases whose server is the same are tried once, as the newest of them
for t in TAGS:
    k = git('rev-parse', t + ':family-server/src').stdout.decode().strip()
    if re.fullmatch('[0-9a-f]{40}', k): SRC[k] = t
SERVERS = list(SRC.values()); V2 = [t for t in SERVERS if num(t) >= [1, 3, 0]]
wr = pytest.mark.skipif(not os.path.exists(WR) or not shutil.which('node'), reason='wrangler is not installed')
JPG = base64.b64encode(b'\xff\xd8\xff\xe0' + b'a picture' * 50).decode(); JID = hashlib.sha256(JPG.encode()).hexdigest()[:32]
ODD = 'Crème brûlée “à la Zoë” 🍮 \\ " <b> 焼き芋'

def port():
    with socket.socket() as s: s.bind(('127.0.0.1', 0)); return s.getsockname()[1]
class Server:
    """A family server with its own database, which can be stopped, updated and started again."""
    def __init__(s, d): s.d = d; s.n = port(); s.url = f'http://127.0.0.1:{s.n}'; s.p = None; os.makedirs(d, exist_ok=True)
    def use(s, tag):
        t = s.d + '-' + tag; released(tag, ['family-server'], t); f = os.path.join(t, 'family-server')
        for x in ('src', 'public'): shutil.rmtree(os.path.join(s.d, x), ignore_errors=True)
        shutil.copytree(os.path.join(f, 'src'), os.path.join(s.d, 'src')); shutil.copytree(os.path.join(f, 'public'), os.path.join(s.d, 'public')) if os.path.isdir(os.path.join(f, 'public')) else None
        w = open(os.path.join(f, 'wrangler.jsonc'), encoding='utf-8').read(); w = re.sub(r'("database_name"\s*:\s*"[^"]+")', r'\1, "database_id": "11111111-2222-3333-4444-555555555555"', w) if '"database_id"' not in w else w
        open(os.path.join(s.d, 'wrangler.jsonc'), 'w', encoding='utf-8').write(re.sub(r'"ai"\s*:\s*\{[^}]*\},?', '', w))
        open(os.path.join(s.d, '.dev.vars'), 'w').write(f'START_CODE="{CODE}"\nFAMILY_CODE="{CODE}"\nADMIN_TOTP="{PHONE}"\n'); return s
    def update(s, fresh=HERE):
        """The real thing: the same checks and the same copying as the updater that runs on GitHub."""
        js = "import(process.argv[1]).then(m=>{const[a,b]=process.argv.slice(2),r=m.check(a,b);if(!r.same)m.put(a,b,r.settings);console.log(JSON.stringify({a:r.a,b:r.b}))}).catch(e=>{console.error(e.message);process.exit(1)})"
        r = subprocess.run(['node', '-e', js, pathlib.Path(HERE, 'tools', 'update.mjs').resolve().as_uri(), s.d, os.path.abspath(fresh)], capture_output=True, text=True)
        w = os.path.join(s.d, 'wrangler.jsonc'); t = open(w, encoding='utf-8').read(); open(w, 'w', encoding='utf-8').write(re.sub(r'"ai"\s*:\s*\{[^}]*\},?', '', t)); return r
    def start(s):
        s.p = subprocess.Popen([os.path.abspath(WR), 'dev', '--port', str(s.n), '--ip', '127.0.0.1', '--local'], cwd=s.d, stdout=open(s.d + '.log', 'w'), stderr=subprocess.STDOUT, env={**os.environ, 'CI': '1', 'WRANGLER_SEND_METRICS': 'false'}, start_new_session=True)
        for _ in range(120):
            try: urllib.request.urlopen(s.url + '/', timeout=2); return s
            except urllib.error.HTTPError: return s
            except OSError: time.sleep(.5)
        pytest.fail(open(s.d + '.log').read()[-2000:])
    def stop(s, how=signal.SIGTERM):
        if s.p:
            try: subprocess.run(['taskkill', '/T', '/F', '/PID', str(s.p.pid)], capture_output=True) if os.name == 'nt' else os.killpg(s.p.pid, how)
            except ProcessLookupError: pass
            s.p.wait(); s.p = None
            for _ in range(60):
                with socket.socket() as k:
                    if k.connect_ex(('127.0.0.1', s.n)): return
                time.sleep(.25)
    def db(s):
        L = [f for f in glob.glob(os.path.join(s.d, '.wrangler', 'state', 'v3', 'd1', '**', '*.sqlite'), recursive=True) if 'metadata' not in f]; assert len(L) == 1, L     # a second one would mean that it lost its own
        return sqlite3.connect(L[0])
    def rows(s):
        """Everything in the database, table by table"""
        d = s.db(); assert d.execute('PRAGMA integrity_check').fetchone() == ('ok',); d.row_factory = sqlite3.Row
        try: return {t: [dict(r) for r in d.execute(f'SELECT * FROM "{t}"')] for (t,) in d.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall() if not t.startswith(('_cf', 'sqlite_', 'd1_'))}
        finally: d.close()
@pytest.fixture()
def server(tmp_path):
    s = Server(str(tmp_path / 'server')); yield s; s.stop()
def ask(host, path, body=None, key='', method=None):
    try: return Y.call(host, path, body, key, method)
    except ValueError: return None                         # that release did not have it yet
def fill(s, tag, who='Ann'):
    """Uses whatever that release offered, and says what was put in."""
    c = Y.accept(f'{s.url}/start/{CODE}', who, 'The Zoë’s & Co'); k = c['key']; put = lambda i, d, base=0: Y.call(s.url, f'/v2/recipes/{i}', {'data': d, 'base': base}, k, 'PUT')
    R = {f'dish{n:04}': {'title': f'{ODD} {n}' if n % 2 else f'Pie {n}', 'ingredients': [{'amount': '1 1/2', 'unit': 'cup', 'item': 'flour'}], 'steps': ['Mix.', ODD], 'notes': 'x' * n} for n in range(6)}
    for i, d in R.items(): put(i, d)
    R['dish0001'] = {**R['dish0001'], 'steps': ['Changed.']}; put('dish0001', R['dish0001'], 1)
    ask(s.url, '/v2/cooks/cook0001', {'recipe': 'dish0001', 'data': {'date': '2026-12-01', 'stars': 5, 'note': ODD}}, k, 'PUT'); ask(s.url, f'/v2/recipes/dish0002/pictures/{JID}', JPG, k, 'PUT')
    ask(s.url, '/v2/shelf/book/book0001', {'data': {'title': ODD, 'recipes': list(R)}}, k, 'PUT'); ask(s.url, '/v2/recipes/dish0005/trash', {}, k); ask(s.url, '/v2/invites', {'kind': 'join'}, k)
    return c, R
def nothing_lost(before, after, may_change=('guard', 'invites')):
    for t, L in before.items():
        if t in may_change: continue
        left = [json.dumps(r, sort_keys=True) for r in after.get(t, [])]
        for r in L: x = json.dumps({**r}, sort_keys=True); assert x in left or any({**json.loads(y), **r} == json.loads(y) for y in left), (t, r)
def reads(s, c, R, gone=('dish0005',)):
    """What a person sees: every recipe word for word, its history, its pictures"""
    got = {r['id']: r['data'] for r in Y.call(s.url, '/v2/recipes?after=0', None, c['key'])['recipes']}; assert {**got, **R} == got
    assert [v['rev'] for v in Y.call(s.url, '/v2/recipes/dish0001/versions', None, c['key'])['versions']][-2:] == [2, 1]
VER = lambda s: json.load(urllib.request.urlopen(s.url + '/version', timeout=20))

@wr
@pytest.mark.parametrize('tag', V2)
def test_a_server_of_every_release(server, tag):
    s = server; s.use(tag).start(); c, R = fill(s, tag); s.stop(); before = s.rows(); assert len(before['versions']) == 7
    r = s.update(); assert not r.returncode, r.stderr
    s.start(); assert VER(s) == {'version': VERSION, 'guarded': True, 'open': False}; reads(s, c, R)
    me = Y.call(s.url, '/v2/me', None, c['key']); assert me['creator'] and me['family']['name'] == 'The Zoë’s & Co'
    if before.get('pictures'): assert Y.call(s.url, f'/v2/recipes/dish0002/pictures/{JID}', None, c['key']) == JPG
    if before.get('trash'): Y.call(s.url, '/v2/recipes/dish0005/restore', {}, c['key'])
    d = {**R['dish0001'], 'steps': ['After the update.']}; assert Y.call(s.url, '/v2/recipes/dish0001', {'data': d, 'base': 2}, c['key'], 'PUT')['rev'] == 3        # and it can go on
    s.stop(); nothing_lost({k: v for k, v in before.items() if k != 'trash'}, s.rows())

@wr
@pytest.mark.parametrize('tag', [t for t in SERVERS if t not in V2])
def test_the_first_servers_keep_what_they_had(server, tag):
    """These had one shared code and another kind of database. The new server does not read it, but it must not touch it either."""
    s = server; s.use(tag).start(); urllib.request.urlopen(urllib.request.Request(s.url + '/v1/recipes/dish0001', json.dumps({'data': {'title': ODD}, 'base': 0, 'by': 'Ann'}).encode(), {'Authorization': 'Bearer ' + CODE}, method='PUT'), timeout=20)
    s.stop(); before = s.rows(); assert len(before['revisions']) == 1; r = s.update(); assert not r.returncode, r.stderr; s.start(); c, R = fill(s, tag); reads(s, c, R); s.stop(); nothing_lost(before, s.rows())

@wr
def test_one_server_through_every_release(server):
    """One database that has seen them all, with people adding things in between. Then back to the last release, and forward again."""
    s = server; C = []; before = {}
    for n, tag in enumerate(V2):
        s.use(tag).start(); C.append(fill(s, tag, f'Ann{n}'))
        for c, R in C: reads(s, c, R)
        s.stop(); now = s.rows(); nothing_lost(before, now); before = now
    r = s.update(); assert not r.returncode, r.stderr
    for again in ('new', V2[-1], 'new'):
        if again != 'new': s.use(again)
        elif s.p is None and os.path.exists(os.path.join(s.d, 'src', 'version.js')) is False: r = s.update(); assert not r.returncode, r.stderr
        s.start()
        for c, R in C: reads(s, c, R)
        s.stop(); now = s.rows(); nothing_lost(before, now); before = now

@wr
def test_the_database_itself_refuses(server):
    """What if a future version has a mistake in it, and asks for something terrible?"""
    s = server; s.use(V2[-1]); s.update(); s.start(); c, R = fill(s, 'now'); s.stop(); before = s.rows(); d = s.db(); f = c['id']
    for q in ('DELETE FROM versions', 'DELETE FROM versions WHERE rev = 1', "UPDATE versions SET data = '{}'", 'UPDATE versions SET family = family', 'DELETE FROM pictures', "UPDATE pictures SET data = ''", 'DELETE FROM cooks', "UPDATE cooks SET data = ''",
              'DELETE FROM families', 'DELETE FROM members', 'DELETE FROM shelf', "UPDATE trash SET until = '2020-01-01T00:00:00.000Z'", f"INSERT INTO trash VALUES ('{f}', 'dish0001', 'x', 'x', '2020-01-01', '2020-02-01T00:00:00.000Z')", f"INSERT INTO closing VALUES ('{f}', 'x', '2020-01-01', '2020-02-01T00:00:00.000Z')"):
        with pytest.raises(sqlite3.IntegrityError, match='Recipe Box keeps this'): d.execute(q)
        d.rollback()
    d.close(); after = s.rows(); assert before == after
    # what is really due still goes, and only that
    d = s.db(); d.execute('DROP TRIGGER stay_trash'); d.execute("UPDATE trash SET until = '2020-01-01T00:00:00.000Z' WHERE id = 'dish0005'"); d.commit(); d.close(); s.start(); assert Y.call(s.url, '/v2/trash', None, c['key'])['gone'] == ['dish0005']; reads(s, c, {k: v for k, v in R.items() if k != 'dish0005'})
    assert VER(s)['guarded']; s.stop(); now = s.rows(); assert {r['id'] for r in now['versions']} == set(R) - {'dish0005'} and len(now['pictures']) == 1      # and the missing rule was put back

@wr
def test_the_power_goes_off_during_an_update(server):
    s = server; s.use(V2[0]).start(); c, R = fill(s, V2[0]); s.stop(); before = s.rows(); r = s.update(); assert not r.returncode, r.stderr
    for wait in (0, .02, .1, .3):
        s.start(); p = subprocess.Popen([sys.executable, '-c', f'import urllib.request as u;u.urlopen("{s.url}/version",timeout=5)'], stderr=subprocess.DEVNULL); time.sleep(wait); s.stop(getattr(signal, 'SIGKILL', signal.SIGTERM)); p.wait(); nothing_lost(before, s.rows())
    s.start(); assert VER(s)['guarded']; reads(s, c, R)

@wr
def test_a_server_that_lost_its_database(server, tmp_path):
    """The worst that can happen on the other side: everything is empty. Nobody's computer may follow it."""
    s = server; s.use(V2[-1]).start(); a = PC(tmp_path, 'Ann'); fa = a.join(f'{s.url}/start/{CODE}', 'Bakers'); a.write('pie0001', 'Pie', 'Bake.'); a.write('own0001', 'Mine', 'x', to=[]); a.sync(); s.stop()
    shutil.rmtree(os.path.join(s.d, '.wrangler')); s.start(); a.sync(ok=False); assert fa.error and fa.box['recipes']['pie0001']['data']['title'] == 'Pie' and 'own0001' in a.r
    again = Y.Family(fa.id, str(a.d), a); assert 'pie0001' in again.box['recipes']

# ---- the updater says no when it should ----
@pytest.fixture()
def copy(tmp_path):
    m, f = tmp_path / 'mine', tmp_path / 'fresh'
    for d in (m, f): shutil.copytree(HERE, d, ignore=shutil.ignore_patterns('node_modules', '.wrangler'))
    (m / 'src' / 'version.js').write_text("export const VERSION = '1.2.0';\n"); w = (m / 'wrangler.jsonc').read_text(encoding='utf-8'); (m / 'wrangler.jsonc').write_text(w.replace('"database_name": "family-recipes"', '"database_name": "my-own", "database_id": "abc-123"').replace('"name": "family-recipes"', '"name": "millers"', 1), encoding='utf-8')
    s = Server.__new__(Server); s.d = str(m); s.fresh = f; return s
def state(d): return {os.path.relpath(os.path.join(b, n), d): open(os.path.join(b, n), 'rb').read() for b, _, N in os.walk(d) for n in N}
node = pytest.mark.skipif(not shutil.which('node') or sys.platform == 'win32', reason='the updater runs on GitHub, on Linux')
@node
def test_updater_keeps_the_name_and_the_database(copy):
    r = copy.update(copy.fresh); assert not r.returncode, r.stderr; w = open(copy.d + '/wrangler.jsonc', encoding='utf-8').read(); assert '"my-own"' in w and '"abc-123"' in w and '"millers"' in w and VERSION in open(copy.d + '/src/version.js').read()
    was = state(copy.d); r = copy.update(copy.fresh); assert json.loads(r.stdout)['a'] == VERSION and state(copy.d) == was
BAD = {
    'drops a table': ('src/index.js', lambda t: t + "\nconst x = 'DROP TABLE versions';", 'could lose recipes'), 'deletes at once': ('src/index.js', lambda t: t + "\nconst x = 'DELETE FROM versions WHERE family = ?1';", 'could lose recipes'),
    'deletes by a made-up name': ('src/extras.js', lambda t: t + "\nconst x = n => `DELETE FROM ${n} WHERE family = ?1`;", 'could lose recipes'), 'changes history': ('src/index.js', lambda t: t + "\nconst x = 'UPDATE versions SET data = ?1';", 'could lose recipes'),
    'writes over': ('src/index.js', lambda t: t + "\nconst x = 'INSERT OR REPLACE INTO versions VALUES (?1)';", 'could lose recipes'), 'changes a table': ('src/index.js', lambda t: t + "\nconst x = 'ALTER TABLE versions RENAME TO old';", 'could lose recipes'),
    'takes storage away': ('wrangler.jsonc', lambda t: t.replace('"new_sqlite_classes": ["KitchenTimer"] }', '"new_sqlite_classes": ["KitchenTimer"] }, { "tag": "v2", "deleted_classes": ["KitchenTimer"] }'), 'take away storage'),
    'has no database': ('wrangler.jsonc', lambda t: t.replace('"binding": "DB"', '"binding": "OTHER"'), 'database'), 'is older': ('src/version.js', lambda t: "export const VERSION = '1.1.9';", 'never goes back'), 'is cut off': ('public/app/index.html', None, 'not complete')}
@node
@pytest.mark.parametrize('what', BAD)
def test_updater_refuses_a_version_that(copy, what):
    f, change, why = BAD[what]; p = copy.fresh / f
    if change: t = p.read_text(encoding='utf-8'); n = change(t); assert n != t; p.write_text(n, encoding='utf-8')
    else: p.unlink()
    was = state(copy.d); r = copy.update(copy.fresh)
    assert r.returncode and why in r.stderr, r.stderr
    now = state(copy.d); assert {k: v for k, v in now.items() if k != 'wrangler.jsonc'} == {k: v for k, v in was.items() if k != 'wrangler.jsonc'}
@node
def test_the_whole_updater_on_a_copy(copy, tmp_path):
    """With git, the way it runs on GitHub: other people's servers wait a day, a bad version changes nothing, and running it twice does nothing"""
    up = tmp_path / 'hub.git'; g = lambda *a: subprocess.run(['git', *a], cwd=copy.d, capture_output=True, text=True, check=True).stdout.strip(); subprocess.run(['git', 'init', '-q', '--bare', str(up)], check=True)
    g('init', '-q', '-b', 'main'); g('config', 'user.email', 'a@example.com'); g('config', 'user.name', 'A'); g('add', '-A'); g('commit', '-qm', 'one'); g('remote', 'add', 'origin', str(up)); g('push', '-qu', 'origin', 'main'); rel = tmp_path / 'rel'; rel.mkdir(); copy.fresh.rename(rel / 'family-server')
    def run(owner='someone', ago=1, how='schedule'): return subprocess.run(['node', str(rel / 'family-server' / 'tools' / 'update.mjs'), copy.d, str(rel)], capture_output=True, text=True, env={**os.environ, 'PUBLISHED': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() - ago * 3600)), 'GITHUB_EVENT_NAME': how, 'GITHUB_REPOSITORY_OWNER': owner})
    assert 'after a day' in run().stdout and g('rev-list', '--count', 'origin/main') == '1'
    x = rel / 'family-server' / 'src' / 'index.js'; good = x.read_text(encoding='utf-8'); x.write_text(good + "\n'DROP TABLE versions'", encoding='utf-8'); r = run(ago=30); assert r.returncode == 1 and '::error::' in r.stdout and not g('status', '--porcelain') and g('rev-list', '--count', 'origin/main') == '1'
    x.write_text(good, encoding='utf-8'); r = run(ago=30); assert f'1.2.0 -> {VERSION}' in r.stdout, r.stdout + r.stderr
    assert g('rev-list', '--count', 'origin/main') == '2' and 'Up to date' in run(ago=30).stdout and g('rev-list', '--count', 'origin/main') == '2'
def test_the_page_offers_the_same_file():
    a, b = (open(os.path.join(ROOT, *p), encoding='utf-8').read() for p in (('app', 'web', 'server-update.txt'), ('family-server', '.github', 'workflows', 'update.yml'))); assert a == b and len(a) < 3000

# ---- computers ----
class Old:
    """An earlier release of the Windows app, running on its own data"""
    def __init__(s, code, data): s.n = port(); s.p = subprocess.Popen([sys.executable, os.path.join(code, 'app', 'app.py')], stdout=subprocess.DEVNULL, stderr=open(data + '.err', 'w'), env={**os.environ, 'RECIPEBOX_DATA': data, 'RECIPEBOX_PORT': str(s.n), 'RECIPEBOX_NOWINDOW': '1', 'RECIPEBOX_UPDATE_API': 'http://127.0.0.1:9/x', 'RECIPEBOX_FEEDBACK_AT': 'http://127.0.0.1:9/x'}); s.err = data + '.err'
    def __enter__(s):
        for _ in range(100):
            try: s.ask('recipes'); return s
            except urllib.error.HTTPError: return s
            except OSError: time.sleep(.1)
        pytest.fail(open(s.err).read())
    def __exit__(s, *a): s.p.kill(); s.p.wait()
    def ask(s, path, b={}, ok=True):
        try:
            with urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{s.n}/api/{path}', json.dumps(b).encode(), {'Content-Type': 'application/json'}), timeout=30) as f: return json.load(f)
        except urllib.error.HTTPError:
            if ok: raise
def use(o):
    """A person uses it for a while"""
    ing = [{'amount': '1 1/2', 'unit': 'cup', 'item': 'flour'}, {'amount': '', 'unit': '', 'item': 'salt to taste'}]
    A = [o.ask('save', {'title': t, 'category': 'Dessert', 'servings': '8', 'ingredients': ing, 'steps': ['Mix.', ODD], 'notes': 'From an old card.'}) for t in ('Pie', ODD, 'Soup', 'Stew')]
    o.ask('save', {**A[0], 'steps': ['Changed once.']}); o.ask('delete', {'id': A[3]['id']})
    pic = o.ask('picture/add', {'data': JPG}, ok=False) or o.ask('picture', {'data': JPG}, ok=False); o.ask('cook', {'recipe': A[0]['id'], 'stars': 5, 'note': ODD, 'date': '2026-12-01'}, ok=False); o.ask('book/save', {'title': ODD, 'recipes': [A[0]['id']]}, ok=False)
    return {r['id']: r for r in o.ask('recipes')}, A[3]['id']
MADE = ('recipes', 'history', 'deleted', 'earlier versions', 'pictures', 'old files')
def made(d):
    """Every file with something a person made, wherever that release kept it"""
    home = os.path.join(d, 'App data') if os.path.isdir(os.path.join(d, 'App data')) else d
    return {os.path.relpath(os.path.join(b, n), home).replace(os.sep, '/'): open(os.path.join(b, n), 'rb').read() for x in MADE for b, _, N in os.walk(os.path.join(home, x)) for n in N}
def same(a, b): return {k: v for k, v in b.items() if k in a} == a
@pytest.mark.skipif(not TAGS, reason='the earlier releases are not here')
@pytest.mark.parametrize('tag', TAGS)
def test_a_computer_of_every_release(tmp_path, tag):
    d = str(tmp_path / 'Recipe Box'); released(tag, ['app', 'CHANGELOG.md'] if num(tag) >= [1, 1, 0] and git('cat-file', '-e', tag + ':CHANGELOG.md').returncode == 0 else ['app'], tmp_path / 'code')
    with Old(str(tmp_path / 'code'), d) as o: R, binned = use(o)
    assert len(R) >= 3; files = made(d)
    with Old(ROOT, d) as n:
        now = {r['id']: r for r in n.ask('recipes')}; assert set(now) == set(R)
        for i, r in R.items(): assert same({k: v for k, v in r.items() if k in ('title', 'category', 'servings', 'ingredients', 'steps', 'notes', 'created')}, now[i]), (r, now[i])
        after = made(d); assert set(files) <= set(after) and all(json.loads(after[f]) == json.loads(b) or same(json.loads(b), json.loads(after[f])) for f, b in files.items() if f.endswith('.json') and f.startswith(('recipes/', 'deleted/', 'earlier')))
        Z = glob.glob(os.path.join(d, 'App data', 'backups', f'before {VERSION}*.zip')); assert len(Z) == 1
        with zipfile.ZipFile(Z[0]) as z: assert {f: z.read(f) for f in files} == files                          # the copy holds exactly what the old release left
        n.ask('restore', {'id': binned}, ok=False); n.ask('save', {**now[next(iter(R))], 'steps': ['After the update.']})
    with Old(ROOT, d) as n: assert len(glob.glob(os.path.join(d, 'App data', 'backups', 'before *.zip'))) == 1 and {r['id'] for r in n.ask('recipes')} >= set(R)

@pytest.mark.skipif(not TAGS, reason='the earlier releases are not here')
def test_one_computer_through_every_release(tmp_path):
    d = str(tmp_path / 'Recipe Box'); R = {}
    for t in TAGS + [None]:
        if t: released(t, ['app'], tmp_path / t)
        with Old(str(tmp_path / t) if t else ROOT, d) as o:
            now = {r['id']: r for r in o.ask('recipes')}; assert set(R) <= set(now)
            for i, r in R.items(): assert now[i]['title'] == r['title'] and now[i]['steps'] == r['steps'] and now[i]['ingredients'] == r['ingredients'], t
            s = o.ask('save', {'title': f'{ODD} {t}', 'ingredients': [{'amount': '1', 'unit': 'cup', 'item': 'rice'}], 'steps': [str(t)]}); R = {**{r['id']: r for r in o.ask('recipes')}, s['id']: s}
    assert len(R) >= len(TAGS) + 1

def test_an_update_that_goes_wrong_is_put_right(tmp_path, monkeypatch):
    """Even if a new version threw files away or cut them in half on its first start, they come back"""
    was = app.DATA, app.VERSION; d = str(tmp_path / 'Recipe Box')
    try:
        app.place(d); app.setup(); app.option(ran='1.0.0'); A = [app.save({'title': f'Dish {n}', 'steps': ['x'], 'ingredients': []}) for n in range(6)]; app.add_picture(JPG); app.api('delete', {'id': A[5]['id']}); files = made(d); real = app.setup
        def broken():
            real(); f = [os.path.join(app.REC, r['id'] + '.json') for r in A]; os.remove(f[0]); open(f[1], 'w').close(); open(f[2], 'w').write('{"title": "Dis'); os.remove(os.path.join(app.PICS, JID + '.jpg')); shutil.rmtree(app.DEL); os.makedirs(app.DEL)
        monkeypatch.setattr(app, 'setup', broken); app.start(); now = made(d); assert {k: now.get(k) for k in files} == files and len(app.recipes()) == 5 and 'were put back' in open(os.path.join(app.APP, 'problem.txt')).read()
        # a crash before it was finished: the copy from before is kept, and it is tried again
        app.option(ran='1.0.0'); monkeypatch.setattr(app, 'setup', lambda: 1 / 0)
        with pytest.raises(ZeroDivisionError): app.start()
        monkeypatch.setattr(app, 'setup', real); app.start(); assert made(d) == {**now, **{k: v for k, v in made(d).items() if k in now}} and len(app.recipes()) == 5
        # no room for a copy: it still starts, and nothing is touched
        app.option(ran='1.0.0'); monkeypatch.setattr(app.zipfile.ZipFile, 'write', lambda *a, **k: (_ for _ in ()).throw(OSError(28, 'No space left')))
        monkeypatch.setattr(app, 'backup', lambda: None); app.start(); assert len(app.recipes()) == 5
    finally: app.place(was[0]); app.families.clear()
def test_a_damaged_file_is_not_written_over(tmp_path):
    p = str(tmp_path / 'times made.json'); open(p, 'w').write('[{"id": "a", "note": "wort'); assert app.jload(p, []) == []; app.jsave(p, [1]); assert open(p + '.damaged').read().endswith('wort') and app.jload(p) == [1]

# ---- phones ----
@wr
@pytest.mark.parametrize('tag', [t for t in ('v1.7.0', 'v1.9.0', 'v1.12.0', TAGS[-1] if TAGS else '') if t in TAGS])
def test_a_phone_with_an_unsent_recipe(server, tag, tmp_path):
    """Someone wrote a recipe without a signal. Then the server and the app on the phone are updated."""
    pw = pytest.importorskip('playwright.sync_api'); s = server; s.use(tag).start(); a = PC(tmp_path, 'Ann'); fa = a.join(f'{s.url}/start/{CODE}', 'Bakers'); a.write('pie0001', 'Pie', 'Bake.'); a.sync()
    def until(g, js):
        for _ in range(100):
            try:
                if g.evaluate(js): return
            except pw.Error: pass
            g.wait_for_timeout(200)
        raise AssertionError(js)
    with pw.sync_playwright() as w:
        b = w.chromium.launch(channel='chrome'); x = b.new_context(viewport={'width': 390, 'height': 844}); g = x.new_page(); g.goto(f"{s.url}/app/#device={fa.ask('/v2/devices', {})['code']}"); g.click('#i1'); g.wait_for_selector('.r'); until(g, 'navigator.serviceWorker.controller!==null')
        x.set_offline(True); g.evaluate("webApi('save',{title:'Written on a train',ingredients:[{amount:'2',unit:'cup',item:'oats'}],steps:['Stir.']})"); g.wait_for_timeout(500); g.close(); s.stop(); r = s.update(); assert not r.returncode, r.stderr; s.start(); x.set_offline(False)
        # the old app must not get a chance to send it: only the new one, with what the old one had stored
        g = x.new_page(); g.goto(s.url + '/version'); g.evaluate("Promise.all([navigator.serviceWorker.getRegistrations().then(L=>Promise.all(L.map(r=>r.unregister()))),caches.keys().then(L=>Promise.all(L.map(k=>caches.delete(k))))])"); assert not a.sync() and len(fa.box['recipes']) == 1
        for _ in range(3): g.goto(s.url + '/app/'); g.wait_for_selector('.r'); g.wait_for_timeout(1200)
        assert VERSION in g.evaluate('caches.keys()')[-1]; until(g, "webApi('family').then(f=>!f.busy&&!f.waiting&&f.recipes.length===2)"); b.close()
    a.sync(); assert {r['data']['title']: r['data']['steps'] for r in fa.box['recipes'].values()} == {'Pie': ['Bake.'], 'Written on a train': ['Stir.']}
