"""Who is working on what, and one release for everything that is finished. AGENTS.md says when to use this.

  python tools/work.py                                         everyone's work, and what waits for the next release
  python tools/work.py start NAME --goal "..." --files A B     say what you are going to change, before you change it
  python tools/work.py done --new "..." --new "..."            say that it is finished, and what people will notice
  python tools/work.py update                                  bring in main, and rebuild the generated files
  python tools/work.py test [what pytest takes]                run the tests, as the next version would be
  python tools/work.py check                                   what GitHub checks: a note is there, and the version was left alone
  python tools/work.py release [1.26.0]                        only when Tristan asks: one version from every finished note
"""
import argparse, datetime, fnmatch, os, re, subprocess, sys, time
ROOT = os.path.abspath(os.environ.get('WORK_ROOT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
MAIN = 'origin/main'; BUILT = ('family-server/public/', 'family-server/src/version.js')      # written by tools/web.py
RECENT = 14 * 86400

class Stop(Exception): pass

def git(*a, ok=False):
    r = subprocess.run(['git', *a], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode and not ok: raise Stop(f'git {a[0]} did not work:\n{(r.stderr or r.stdout).strip()}')
    return '' if r.returncode else r.stdout.strip()
def works(*a): return not subprocess.run(['git', *a], cwd=ROOT, capture_output=True).returncode
def path(*p): return os.path.join(ROOT, *p)
def read(p):
    with open(path(p), encoding='utf-8') as f: return f.read()
def write(p, s):
    os.makedirs(os.path.dirname(path(p)), exist_ok=True)
    with open(path(p), 'w', encoding='utf-8', newline='\n') as f: f.write(s)
def fetch(): git('fetch', '-q', '--prune', '--tags', 'origin', '+refs/heads/*:refs/remotes/origin/*')
def branch():
    b = git('branch', '--show-current')
    if b in ('', 'main'): raise Stop('Make a branch of your own first: git switch -c NAME origin/main')
    return b
def clean():
    if git('status', '--porcelain'): raise Stop('Commit your changes first.')

def parse(name, text):
    head, _, new = text.partition("## What's new"); f = dict(re.findall(r'^(Status|Files):[ \t]*(.*)$', head, re.M)); goal = re.search(r'^# (.+)$', head, re.M)
    return {'name': name, 'goal': goal[1].strip() if goal else '', 'status': f.get('Status', '').strip().lower(), 'files': [x.strip() for x in f.get('Files', '').split(',') if x.strip()],
            'new': [l[2:].strip() for l in new.splitlines() if l.startswith('- ') and l[2:].strip()]}
def text(n): return f"# {n['goal']}\nStatus: {n['status']}\nFiles: {', '.join(n['files'])}\n\n## What's new\n" + ''.join(f'- {l}\n' for l in n['new'])
def is_note(p): return re.fullmatch(r'work/[^/]+\.md', p)
def notes(ref):
    L = [p for p in git('ls-tree', '-r', '--name-only', ref, '--', 'work/').splitlines() if is_note(p)]
    return {p[5:-3]: parse(p[5:-3], git('show', f'{ref}:{p}')) for p in L}
def used():
    """Every name that ever reached main. Those are finished, even if an old branch still has the note."""
    return {p[5:-3] for p in git('log', '--format=', '--name-only', '--diff-filter=A', MAIN, '--', 'work/').splitlines() if is_note(p)} | set(notes(MAIN))
def changed(ref): return [p for p in git('diff', '--name-only', f'{MAIN}...{ref}', ok=True).splitlines() if not p.startswith(BUILT + ('work/',))]
def ago(t):
    h = max(0, time.time() - t) / 3600
    return 'just now' if h < 1 else f'{h:.0f} h ago' if h < 48 else f'{h / 24:.0f} days ago'

def others():
    """(notes that are not on main yet, recent branches that have no note)"""
    gone = used(); found = {}; plain = []
    B = [b for b in git('for-each-ref', '--format=%(refname:short)', '--no-merged', MAIN, 'refs/remotes/origin').splitlines() if b not in (MAIN, 'origin', 'origin/HEAD')]
    for b in B:
        t = int(git('log', '-1', '--format=%ct', b)); mine = {k: n for k, n in notes(b).items() if k not in gone}
        for k, n in mine.items():
            at = int(git('log', '-1', '--format=%ct', b, '--', f'work/{k}.md') or 0)
            if k not in found or at > found[k]['at']: found[k] = {**n, 'branch': b[7:], 'at': at, 'time': t, 'touched': changed(b) if len(mine) == 1 else []}
        if not mine and time.time() - t < RECENT and not any(o != b and works('merge-base', '--is-ancestor', b, o) and (o < b or not works('merge-base', '--is-ancestor', o, b)) for o in B): plain.append({'branch': b[7:], 'time': t, 'touched': changed(b)})
    return found, plain
def same(a, b):
    a, b = a.replace('\\', '/').strip('/'), b.replace('\\', '/').strip('/')
    return a == b or a.startswith(b + '/') or b.startswith(a + '/') or fnmatch.fnmatch(a, b) or fnmatch.fnmatch(b, a)
def clashes(files, found, plain, skip=(), here=''):
    out = []
    for o in list(found.values()) + plain:
        if o.get('name') in skip or o['branch'] == here: continue
        both = sorted({f for f in files for g in o.get('files', []) + o['touched'] if same(f, g)})
        if both: out.append(f"{o['branch']} ({o.get('goal') or 'no note'}) also changes: {', '.join(both)}")
    return out

def show(a=None):
    fetch(); found, plain = others(); ready = notes(MAIN)
    for title, L in (('Being worked on', [n for n in found.values() if n['status'] != 'done']), ('Finished, not on main yet', [n for n in found.values() if n['status'] == 'done'])):
        print(f'\n{title}:' + ('' if L else ' nothing'))
        for n in sorted(L, key=lambda n: -n['time']): print(f"  {n['name']}: {n['goal']}\n    branch {n['branch']}, last change {ago(n['time'])}\n    files: {', '.join(n['files'])}")
    if plain:
        print('\nBranches without a note:')
        for p in sorted(plain, key=lambda p: -p['time']): print(f"  {p['branch']}, last change {ago(p['time'])}, {len(p['touched'])} files")
    print('\nOn main, waiting for the next release:' + ('' if ready else ' nothing'))
    for n in ready.values(): print(f"  {n['name']}: {n['goal']}" + ''.join(f'\n    - {l}' for l in n['new']))

def start(a):
    b = branch(); p = f'work/{a.name}.md'
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', a.name): raise Stop('Use small letters, numbers and dashes for the name.')
    fetch(); found, plain = others()
    if a.name in used() or a.name in found or os.path.exists(path(p)): raise Stop(f'{a.name} is taken. Choose another name.')
    write(p, text({'goal': ' '.join(a.goal.split()), 'status': 'working', 'files': [f.replace('\\', '/') for f in a.files], 'new': []}))
    git('add', p); git('commit', '-q', '-m', f'Start: {a.goal}', '--', p); git('push', '-q', '-u', 'origin', b)
    fetch(); found, plain = others(); C = clashes(a.files, found, plain, (a.name,), b)      # again, in case someone started at the same moment
    print(f'{p} is on GitHub, so everyone can see it.')
    if C: print('\nSomeone else is in the same files. Keep your change small there, or build on their branch:\n  ' + '\n  '.join(C))

def done(a):
    b = branch(); fetch(); gone = used(); L = [k for k in (f[:-3] for f in (os.listdir(path('work')) if os.path.isdir(path('work')) else []) if f.endswith('.md')) if k not in gone]
    if a.name: L = [k for k in L if k == a.name]
    if len(L) != 1: raise Stop('Say which one: done NAME. Here: ' + (', '.join(L) or 'none') if len(L) else 'There is no note for this work. Use start first.')
    clean(); n = parse(L[0], read(f'work/{L[0]}.md')); n['status'] = 'done'; n['new'] += [' '.join(x.split()) for x in a.new or []]
    if not n['new'] and not a.nothing_new: raise Stop('Say what people will notice with --new "...", or use --nothing-new if they will not notice anything.')
    n['files'] = changed('HEAD') or n['files']; write(f'work/{L[0]}.md', text(n)); git('add', 'work')
    if git('diff', '--cached', '--name-only'): git('commit', '-q', '-m', f"Done: {n['goal']}")
    git('push', '-q', '-u', 'origin', b); found, plain = others(); C = clashes(n['files'], found, plain, (n['name'],), b)
    print('Marked as done. Open a pull request to main.' + ('\n\nThese change the same files, so whoever is second runs: python tools/work.py update\n  ' + '\n  '.join(C) if C else ''))

def forget():
    """Python keeps a ready-made copy of version.py, and does not notice a change to it within the same second."""
    d = path('app', '__pycache__')
    for f in os.listdir(d) if os.path.isdir(d) else []:
        if f.startswith('version.'): os.remove(os.path.join(d, f))
def rebuild():
    forget()
    r = subprocess.run([sys.executable, path('tools', 'web.py')], cwd=ROOT, capture_output=True, text=True)
    if r.returncode: raise Stop('tools/web.py did not work:\n' + r.stderr)
    forget()
def update(a):
    branch()
    if not works('rev-parse', '-q', '--verify', 'MERGE_HEAD'):
        clean(); fetch()
        if works('merge-base', '--is-ancestor', MAIN, 'HEAD'): print('Already has everything on main.'); return
        subprocess.run(['git', 'merge', '-q', '--no-commit', '--no-ff', MAIN], cwd=ROOT, capture_output=True)
        if not works('rev-parse', '-q', '--verify', 'MERGE_HEAD'): raise Stop(f'git could not start the merge. Try: git merge {MAIN}')
    left = [p for p in git('diff', '--name-only', '--diff-filter=U').splitlines() if not p.startswith(BUILT)]
    if left: raise Stop('Both sides changed these. Fix them, git add them, then run update again:\n  ' + '\n  '.join(left))
    rebuild(); git('add', '-A', '--', *BUILT); git('commit', '-q', '--no-edit'); print('Main is in, and the generated files are rebuilt. Run the tests, then push.')

def version(ref=None):
    return re.search(r'\d+\.\d+\.\d+', git('show', f'{ref}:app/version.py') if ref else read('app/version.py'))[0]
def check(a):
    D = git('diff', '--name-only', f'{MAIN}...HEAD').splitlines(); mine = [p for p in D if is_note(p) and os.path.exists(path(p))]; left = notes('HEAD'); bad = []
    if not D: print('Nothing here that is not on main.'); return
    if version() != version(git('merge-base', MAIN, 'HEAD')):
        if left: bad.append('The version changed, but notes in work/ are still waiting. Put app/version.py and CHANGELOG.md back as they are on main. Only "python tools/work.py release" changes them.')
    else:
        if 'CHANGELOG.md' in D: bad.append('CHANGELOG.md is written at release time. Put your lines in your note in work/ instead.')
        if not mine: bad.append('There is no note for this work. Run: python tools/work.py start NAME --goal "..." --files ...')
    for p in mine:
        n = left[p[5:-3]]
        if not n['goal'] or not n['files'] or n['status'] not in ('working', 'done'): bad.append(f'{p} needs a goal, files, and a status of working or done.')
        if a.done and n['status'] != 'done': bad.append(f'{p} still says working. Run: python tools/work.py done --new "..."')
    if bad: raise Stop('\n'.join(bad))
    print('The note and the version are fine.')

def stamp(v, new):
    """Makes the files here version v. Nothing is committed."""
    log = read('CHANGELOG.md'); i = log.index('\n## ') + 1
    write('CHANGELOG.md', log[:i] + f'## {v} - {datetime.date.today().isoformat()}\n' + ''.join(f'- {l}\n' for l in new) + '\n' + log[i:]); write('app/version.py', f'VERSION = "{v}"\n'); rebuild()
def after(v): x = v.split('.'); return f'{x[0]}.{int(x[1]) + 1}.0'
def kept():
    """The files that stamp changes, as they are now"""
    F = ['CHANGELOG.md', 'app/version.py', BUILT[1]] + [os.path.relpath(os.path.join(b, f), ROOT) for b, _, N in os.walk(path(BUILT[0])) for f in N]; out = {}
    for p in F:
        if os.path.exists(path(p)):
            with open(path(p), 'rb') as f: out[p.replace(os.sep, '/')] = f.read()
    return out
def put_back(was):
    for p in set(kept()) - set(was): os.remove(path(p))
    for p, b in was.items():
        os.makedirs(os.path.dirname(path(p)), exist_ok=True)
        with open(path(p), 'wb') as f: f.write(b)
    forget()
def trial(a=None):
    """Work that waits on main still has the number of the last release, but people will get it as an update. So it is tested as one."""
    plain = lambda K: {p: b if p.endswith(('.png', '.woff2', '.gz')) else b.replace(b'\r\n', b'\n') for p, b in K.items()}
    was = kept(); rebuild(); now = kept()
    if plain(was) != plain(now): put_back(was); raise Stop('The generated files are old. Run python tools/web.py and commit them.')
    v = version()
    if not works('rev-parse', '-q', '--verify', f'refs/tags/v{v}') and not git('ls-remote', 'origin', f'refs/tags/v{v}'): print(f'{v} is not published yet, so it is tested as it is.'); return was
    N = [parse(f[:-3], read(f'work/{f}')) for f in sorted(os.listdir(path('work'))) if f.endswith('.md')] if os.path.isdir(path('work')) else []
    stamp(after(v), [l for n in N for l in n['new']] or ['Small repairs.']); print(f'Tested as {after(v)}, the version after {v}.'); return was
def test(a):
    was = trial()
    try: code = subprocess.run([sys.executable, '-m', 'pytest', *a.args], cwd=ROOT).returncode
    finally: put_back(was)
    if code: raise Stop('The tests did not pass.')

def release(a):
    branch(); clean(); fetch(); now = version(MAIN)
    if git('rev-parse', 'HEAD^{tree}') != git('rev-parse', MAIN + '^{tree}'): raise Stop(f'A release holds only what is on main. Start from there: git switch -c release {MAIN}')
    if not works('rev-parse', '-q', '--verify', f'refs/tags/v{now}'): raise Stop(f'{now} is on main but is not published yet. Wait for it, or see why its build stopped.')
    N = list(notes('HEAD').values()); new = [l for n in N for l in n['new']]; num = lambda v: tuple(map(int, v.split('.'))); x = num(now)
    if not new: raise Stop('Nothing on main is waiting for a release.')
    v = a.version or after(now)
    if not re.fullmatch(r'\d+\.\d+\.\d+', v) or num(v) <= x: raise Stop(f'The version has to be like 1.2.3 and newer than {now}.')
    git('rm', '-q', *(f"work/{n['name']}.md" for n in N)); stamp(v, new); git('add', '-A', '--', 'CHANGELOG.md', 'app/version.py', *BUILT); git('commit', '-q', '-m', f'Recipe Box {v}')
    print(f'{v} is ready on this branch, with {len(N)} pieces of work:\n' + '\n'.join('- ' + l for l in new))
    if len(new) > 12: print(f'\nThe app shows 12 lines and there are {len(new)}. Join some in CHANGELOG.md, most important first, then run tools/web.py and commit.')
    late = [n for n in others()[0].values() if n['status'] == 'done']
    if late: print('\nFinished but not on main, so not in this release: ' + ', '.join(n['name'] for n in late))
    print('\nPush it and open a pull request. Merging that publishes it.')

def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, 'reconfigure'): s.reconfigure(encoding='utf-8', errors='replace')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.set_defaults(run=show); c = p.add_subparsers()
    c.add_parser('list').set_defaults(run=show); c.add_parser('update').set_defaults(run=update)
    s = c.add_parser('start'); s.add_argument('name'); s.add_argument('--goal', required=True); s.add_argument('--files', nargs='+', required=True); s.set_defaults(run=start)
    s = c.add_parser('done'); s.add_argument('name', nargs='?'); s.add_argument('--new', action='append'); s.add_argument('--nothing-new', action='store_true'); s.set_defaults(run=done)
    s = c.add_parser('check'); s.add_argument('--done', action='store_true'); s.set_defaults(run=check)
    s = c.add_parser('test', prefix_chars='\0'); s.add_argument('args', nargs='*'); s.set_defaults(run=test)
    c.add_parser('trial').set_defaults(run=trial)      # for GitHub: leaves the files as the next version
    s = c.add_parser('release'); s.add_argument('version', nargs='?'); s.set_defaults(run=release)
    a = p.parse_args(argv)
    try: a.run(a)
    except Stop as e: print(e, file=sys.stderr); return 1
    return 0
if __name__ == '__main__': sys.exit(main())
