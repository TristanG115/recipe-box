"""Several chats work at once and share one release. Here they are two copies of a small project, with a pretend GitHub between them."""
import os, shutil, subprocess, sys, pytest
HERE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
WEB = """import os, re, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); r = lambda p: open(os.path.join(R, p)).read()
sys.path.insert(0, os.path.join(R, 'app')); import version      # like the real one, which makes Python keep a copy of it
os.makedirs(os.path.join(R, 'family-server/public'), exist_ok=True); os.makedirs(os.path.join(R, 'family-server/src'), exist_ok=True)
open(os.path.join(R, 'family-server/public/sw.js'), 'w').write(r('app/version.py') + r('app/a.js') + r('app/b.js'))
open(os.path.join(R, 'family-server/src/version.js'), 'w').write(r('app/version.py'))
"""
class Chat:
    def __init__(s, d): s.d = str(d); s.git('config', 'user.name', 'A chat'); s.git('config', 'user.email', 'chat@example.com'); s.git('config', 'commit.gpgsign', 'false')
    def git(s, *a): return subprocess.run(['git', *a], cwd=s.d, check=True, capture_output=True, text=True).stdout.strip()
    def put(s, p, t):
        p = os.path.join(s.d, p); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', newline='\n') as f: f.write(t)
    def get(s, p):
        with open(os.path.join(s.d, p), encoding='utf-8') as f: return f.read()
    def save(s, m, *files):
        for p, t in files: s.put(p, t)
        subprocess.run([sys.executable, 'tools/web.py'], cwd=s.d, check=True); s.git('add', '-A'); s.git('commit', '-qm', m)
    def work(s, *a, fails=False):
        r = subprocess.run([sys.executable, 'tools/work.py', *a], cwd=s.d, capture_output=True, text=True, encoding='utf-8', env={k: v for k, v in os.environ.items() if k != 'WORK_ROOT'})
        assert bool(r.returncode) == fails and 'Traceback' not in r.stderr, r.stdout + r.stderr
        return r.stdout + r.stderr
    def branch(s, n): s.git('fetch', '-q', 'origin'); s.git('switch', '-qc', n, '--no-track', 'origin/main')
    def land(s, squash=False):
        """What pressing Merge on GitHub does."""
        b = s.git('branch', '--show-current'); s.git('push', '-q', 'origin', b); s.git('fetch', '-q', 'origin'); s.git('switch', '-q', '--detach', 'origin/main')
        s.git('merge', '-q', '--squash' if squash else '--no-ff', *([] if squash else ['--no-edit']), b)
        if squash: s.git('commit', '-qm', b)
        s.git('push', '-q', 'origin', 'HEAD:refs/heads/main'); s.git('switch', '-q', b); s.git('fetch', '-q', 'origin')

@pytest.fixture
def two(tmp_path):
    subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', str(tmp_path / 'hub')], check=True)
    def chat(n): subprocess.run(['git', 'clone', '-q', str(tmp_path / 'hub'), str(tmp_path / n)], check=True, capture_output=True); return Chat(tmp_path / n)
    a = chat('a'); a.git('checkout', '-qB', 'main'); os.makedirs(os.path.join(a.d, 'tools')); shutil.copy(os.path.join(HERE, 'tools', 'work.py'), os.path.join(a.d, 'tools'))
    a.save('First', ('.gitignore', '__pycache__\n.pytest_cache\n'), ('tools/web.py', WEB), ('app/version.py', 'VERSION = "1.2.3"\n'), ('app/a.js', '1\n'), ('app/b.js', '1\n'), ('CHANGELOG.md', "# What's new\n\nPlain words.\n\n## 1.2.3 - 2026-01-01\n- First.\n"))
    a.git('tag', 'v1.2.3'); a.git('push', '-q', 'origin', 'main', 'v1.2.3'); return a, chat('b')

def test_everyone_sees_what_the_others_do(two):
    a, b = two; assert 'Make a branch' in a.work('start', 'photos', '--goal', 'x', '--files', 'app', fails=True)
    a.branch('one'); assert 'same files' not in a.work('start', 'photos', '--goal', 'Read a photo', '--files', 'app/a.js')
    t = b.work(); assert 'photos: Read a photo' in t and 'branch one' in t and 'app/a.js' in t
    b.branch('two'); t = b.work('start', 'colors', '--goal', 'New colors', '--files', 'app/'); assert 'one (Read a photo) also changes: app/' in t
    assert 'taken' in b.work('start', 'photos', '--goal', 'x', '--files', 'app', fails=True)
    b.branch('three'); b.save('No note', ('app/b.js', '9\n')); b.git('push', '-q', 'origin', 'three'); t = a.work(); assert 'without a note' in t and 'three, last change just now, 1 files' in t
    b.git('push', '-q', 'origin', 'three:four'); t = a.work(); assert ('three,' in t) != ('four,' in t)           # the same work under two names is shown once

@pytest.mark.parametrize('squash', [False, True])
def test_two_chats_share_one_release(two, squash):
    a, b = two
    a.branch('one'); a.work('start', 'photos', '--goal', 'Read a photo', '--files', 'app/a.js'); a.save('Photos', ('app/a.js', '2\n'))
    b.branch('two'); b.work('start', 'colors', '--goal', 'New colors', '--files', 'app/b.js'); b.save('Colors', ('app/b.js', '2\n'))
    assert 'what people will notice' in a.work('done', fails=True); assert 'still says working' in a.work('check', '--done', fails=True); a.work('check')
    a.work('done', '--new', 'Take a photo – it reads it.'); a.work('check', '--done'); a.land(squash)
    b.work('done', '--new', 'Nicer colors.'); assert 'rebuilt' in b.work('update'); assert '2\n2\n' in b.get('family-server/public/sw.js')      # the built file had changed on both sides
    b.work('check', '--done'); b.land(squash); t = a.work(); assert 'Being worked on: nothing' in t and 'not on main yet: nothing' in t and '- Nicer colors.' in t
    assert 'only what is on main' in a.work('release', fails=True)
    a.branch('release'); assert 'newer than' in a.work('release', '1.2.3', fails=True); t = a.work('release'); assert '1.3.0 is ready' in t
    log = a.get('CHANGELOG.md'); assert log.index('## 1.3.0') < log.index('- Nicer colors.') < log.index('## 1.2.3') and '- Take a photo – it reads it.' in log
    assert '1.3.0' in a.get('app/version.py') and '1.3.0' in a.get('family-server/src/version.js') and not a.git('ls-files', 'work') and not a.git('status', '--porcelain')
    a.work('check', '--done'); a.land(squash); t = b.work(); assert 'waiting for the next release: nothing' in t and 'photos' not in t and 'colors' not in t      # the old branches are still there
    b.branch('five'); assert 'not published yet' in b.work('release', fails=True); assert 'taken' in b.work('start', 'photos', '--goal', 'x', '--files', 'app', fails=True)

def test_nobody_picks_a_version(two):
    a, _ = two; a.branch('one'); a.save('Mine', ('app/a.js', '2\n')); assert 'no note' in a.work('check', fails=True)
    a.work('start', 'photos', '--goal', 'Read a photo', '--files', 'app/a.js'); a.work('check')
    a.save('Mine', ('CHANGELOG.md', a.get('CHANGELOG.md') + '- Mine.\n')); assert 'release time' in a.work('check', fails=True)
    a.save('Mine', ('app/version.py', 'VERSION = "1.3.0"\n')); assert 'The version changed' in a.work('check', fails=True)

def test_waiting_work_is_tested_as_the_next_version(two):
    a, _ = two; a.branch('one'); a.work('start', 'photos', '--goal', 'Read a photo', '--files', 'app/a.js'); a.save('Photos', ('app/a.js', '2\n')); a.work('done', '--new', 'Take a photo.')
    T = 'def test_it():\n    v = open("app/version.py").read(); assert "1.3.0" in v and v in open("family-server/public/sw.js").read() and "- Take a photo." in open("CHANGELOG.md").read()\n'
    a.save('Test', ('test_it.py', T), ('.gitignore', '__pycache__\n.pytest_cache\n')); a.work('test', '-q', 'test_it.py'); assert '1.2.3' in a.get('app/version.py') and not a.git('status', '--porcelain')
    a.save('Test', ('test_it.py', 'def test_it(): assert 0\n')); assert 'did not pass' in a.work('test', '-q', fails=True) and not a.git('status', '--porcelain')
    a.put('app/a.js', '3\n'); assert 'generated files are old' in a.work('trial', fails=True); a.git('checkout', '-q', 'app/a.js')
    assert '1.3.0' in a.work('trial') and '1.3.0' in a.get('app/version.py')
    assert subprocess.run([sys.executable, '-c', 'import version; print(version.VERSION)'], cwd=os.path.join(a.d, 'app'), capture_output=True, text=True).stdout.strip() == '1.3.0'; a.git('checkout', '-q', '.')
    a.save('A release', ('app/version.py', 'VERSION = "1.4.0"\n')); assert 'tested as it is' in a.work('trial') and '1.4.0' in a.get('app/version.py')

def test_a_real_conflict_is_left_to_the_chat(two):
    a, b = two
    for c, n, t in ((a, 'one', '2\n'), (b, 'two', '3\n')): c.branch(n); c.work('start', n, '--goal', n, '--files', 'app/a.js'); c.save(n, ('app/a.js', t)); c.work('done', '--new', n)
    a.land(); t = b.work('update', fails=True); assert 'app/a.js' in t and 'sw.js' not in t
    b.put('app/a.js', '5\n'); b.git('add', 'app/a.js'); b.work('update'); assert '5\n' in b.get('family-server/public/sw.js') and not b.git('status', '--porcelain'); b.work('check', '--done')
