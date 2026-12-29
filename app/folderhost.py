"""A family kept in a shared folder, such as one in Google Drive, OneDrive or Dropbox, instead of on a server.
It answers the same questions the server does. Who can get in is decided by who the folder is shared with.
Every version is its own file and is never rewritten, so two computers do not fight over one file."""
import os, re, json, time, uuid, string, sys, base64, shutil
OK = re.compile(r'[a-z0-9]{6,40}'); MARK = 'recipe box family.json'; _seen = {}
def iso(t=None): return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t if t is not None else time.time()))
def _read(p, keep=False):
    if keep and p in _seen: return _seen[p]
    try:
        with open(p, encoding='utf-8') as f: d = json.load(f)
    except (OSError, ValueError): return None               # half-synced or in use; it will be there next time
    if keep and isinstance(d, dict): _seen[p] = d
    return d if isinstance(d, dict) else None
def _write(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True); t = p + '.tmp'
    with open(t, 'w', encoding='utf-8') as f: json.dump(d, f, ensure_ascii=False)
    os.replace(t, p)
def _names(d):
    try: return sorted(os.listdir(d))
    except OSError: return []

def places():
    """Folders that sync to the cloud on this computer."""
    out = []; home = os.path.expanduser('~'); fake = os.environ.get('RECIPEBOX_CLOUDS')
    if fake: return [{'name': 'Google Drive', 'path': p} for p in fake.split(os.pathsep)]
    for v, n in (('OneDrive', 'OneDrive'), ('OneDriveConsumer', 'OneDrive')):
        if os.environ.get(v) and os.path.isdir(os.environ[v]): out.append({'name': n, 'path': os.environ[v]})
    for n in ('Dropbox', 'Google Drive', 'iCloudDrive'):
        if os.path.isdir(os.path.join(home, n)): out.append({'name': n, 'path': os.path.join(home, n)})
    if sys.platform == 'win32':
        for c in string.ascii_uppercase[3:]:
            if os.path.isdir(f'{c}:\\My Drive'): out.append({'name': 'Google Drive', 'path': f'{c}:\\My Drive'})
    seen = set(); return [p for p in out if not (p['path'].lower() in seen or seen.add(p['path'].lower()))]
def find():
    """Families already shared with this person."""
    out = []; seen = set()
    for p in places():
        roots = [(p['path'], 2)]; up = os.path.dirname(p['path'].rstrip('\\/'))
        if p['name'] == 'Google Drive': roots += [(os.path.join(up, x), 3) for x in ('.shortcut-targets-by-id', 'Shared drives')]
        for r, deep in roots:
            level = [r]
            for _ in range(deep):
                level = [os.path.join(d, n) for d in level for n in _names(d)[:400] if os.path.isdir(os.path.join(d, n))][:800]
                for d in level:
                    m = _read(os.path.join(d, MARK)) if os.path.exists(os.path.join(d, MARK)) else None
                    if m and m.get('id') not in seen: seen.add(m['id']); out.append({'id': m['id'], 'name': str(m.get('name'))[:60], 'path': d, 'where': p['name']})
    return out

def create(parent, name, me):
    if not os.path.isdir(parent): raise ValueError('That folder was not found.')
    if not name.strip() or not me.strip(): raise ValueError('Give the family a name, and type your own name.')
    d = os.path.join(parent, 'Recipe Box - ' + (re.sub(r'[<>:"/\\|?*]', ' ', name).strip(' .') or 'Family'))
    if os.path.exists(os.path.join(d, MARK)): raise ValueError('There is already a family with that name there.')
    f, m = uuid.uuid4().hex[:16], uuid.uuid4().hex[:12]; _write(os.path.join(d, MARK), {'id': f, 'name': name.strip()[:60], 'creator': m, 'at': iso()}); return _member(d, m, me, 'owner')
def join(d, me):
    if not _read(os.path.join(d, MARK)): raise ValueError('There is no Recipe Box family in that folder.')
    if not me.strip(): raise ValueError('Type your name first, so the family knows who you are.')
    if any(p['name'].lower() == me.strip().lower() for p in Folder(d, '').people()): raise ValueError(f'Someone in this family is already called {me.strip()}. Add a last initial, or a word such as "laptop" if this is your second computer.')
    return _member(d, uuid.uuid4().hex[:12], me, 'member')
def _member(d, m, me, role):
    _write(os.path.join(d, 'people', m + '.json'), {'id': m, 'name': me.strip()[:60], 'role': role, 'at': iso()}); f = _read(os.path.join(d, MARK))
    return {'id': f['id'], 'name': f['name'], 'folder': d, 'member': m, 'role': role, 'admin': False, 'me': me.strip()[:60], 'auto': True}

class Folder:
    def __init__(s, root, member): s.root, s.me = root, member
    def p(s, *a): return os.path.join(s.root, *a)
    def info(s):
        f = _read(s.p(MARK))
        if not f: raise ValueError('The family folder could not be opened. Is the drive running and signed in?')
        return f
    def people(s): return sorted((x for x in (_read(s.p('people', n)) for n in _names(s.p('people')) if n.endswith('.json')) if x and not x.get('gone') and x.get('name')), key=lambda x: str(x.get('at')))
    def creator(s, P): c = s.info().get('creator'); return next((x['id'] for x in P if x['id'] == c), next((x['id'] for x in P if x.get('role') == 'owner'), None))
    def versions(s, id):
        """Files made at the same moment on two computers simply line up one after the other."""
        V = [x for x in (_read(s.p('versions', id, n), True) for n in _names(s.p('versions', id)) if n.endswith('.json')) if x and isinstance(x.get('data'), dict)]
        V.sort(key=lambda x: (x.get('rev', 0), str(x.get('at')), str(x.get('member')))); return [{'id': id, 'seq': 0, 'rev': n + 1, 'at': str(x.get('at')), 'by': str(x.get('by')), 'data': x['data']} for n, x in enumerate(V)]
    def trash(s):
        out = []
        for n in _names(s.p('trash')):
            x = _read(s.p('trash', n)) if n.endswith('.json') else None
            if x and OK.fullmatch(n[:-5]): out.append({**x, 'id': n[:-5]})
        return out
    def ask(s, path, b=None, method=None):
        path, _, q = path.partition('?'); f = s.info(); P = s.people(); me = next((x for x in P if x['id'] == s.me), None); b = b or {}
        if not me:
            from family import Gone; raise Gone('You are not in this family any more.')
        top = s.creator(P); boss = top == s.me
        def only(ok, why='Only the person who created this family can do that.'):
            if not ok: raise ValueError(why)
        def person(i): x = next((x for x in P if x['id'] == i), None); only(x, 'No such person'); return x
        if path == '/v2/me': return {'family': {'id': f['id'], 'name': f['name']}, 'me': me['name'], 'role': me['role'], 'admin': False, 'creator': boss, 'server': 4, 'mail': False, 'lock': False, 'closing': '', 'paused': False}
        if path == '/v2/people': return {'you': s.me, 'creator': top, 'people': [{k: x.get(k) for k in ('id', 'name', 'role', 'at')} for x in P], 'invites': [], 'events': []}
        if path == '/v2/name': only(boss); _write(s.p(MARK), {**f, 'name': b['name'].strip()[:60]}); return {}
        if path == '/v2/people/owner': only(boss); _write(s.p('people', b['id'] + '.json'), {**person(b['id']), 'role': 'owner'}); return {}
        if path == '/v2/people/creator': only(boss); _write(s.p('people', b['id'] + '.json'), {**person(b['id']), 'role': 'owner'}); _write(s.p(MARK), {**f, 'creator': b['id']}); return {}
        if path in ('/v2/people/remove', '/v2/leave'):
            x = me if path == '/v2/leave' else person(b['id']); only(x is me or x['id'] == s.me or boss)
            only(not (x['id'] == top and len(P) > 1 and not any(y['role'] == 'owner' and y['id'] != x['id'] for y in P)), 'Make someone else an owner first, so the family still has one.')
            _write(s.p('people', x['id'] + '.json'), {**x, 'gone': iso()}); return {}
        T = s.trash(); off = {x['id']: x for x in T}
        if path == '/v2/trash':
            t = iso()
            for x in T:
                if boss and not x.get('gone') and x.get('until', '9') <= t:
                    for k in ('versions', 'pictures'):
                        for n in _names(s.p(k, x['id'])): os.remove(s.p(k, x['id'], n))
                    _write(s.p('trash', x['id'] + '.json'), {'gone': True, 'at': t}); x['gone'] = True
            return {'trash': [{k: str(x.get(k) or '') for k in ('id', 'title', 'by', 'at', 'until')} for x in T if not x.get('gone')], 'gone': [x['id'] for x in T if x.get('gone')]}
        if path == '/v2/recipes': return {'recipes': [V[-1] for V in (s.versions(i) for i in _names(s.p('versions')) if OK.fullmatch(i)) if V], 'more': False}
        if path == '/v2/cooks':
            return {'cooks': [{'id': n[:-5], 'recipe': str(x.get('recipe')), 'seq': 0, 'by': str(x.get('by')), 'you': x.get('member') == s.me, 'data': x.get('data') or {}} for n, x in ((n, _read(s.p('cooks', n))) for n in _names(s.p('cooks')) if n.endswith('.json')) if x], 'more': False}
        m = re.fullmatch(r'/v2/recipes/([a-z0-9]{6,40})/pictures/([0-9a-f]{32})', path)
        if m:
            w = s.p('pictures', m[1], m[2] + '.jpg')
            if method != 'PUT':
                try:
                    with open(w, 'rb') as g: return base64.b64encode(g.read()).decode()
                except OSError: raise ValueError('That picture has not arrived yet.')
            if not os.path.exists(w):
                os.makedirs(os.path.dirname(w), exist_ok=True)
                with open(w + '.tmp', 'wb') as g: g.write(base64.b64decode(b))
                os.replace(w + '.tmp', w)
            return {}
        m = re.fullmatch(r'/v2/(recipes|cooks)/([a-z0-9]{6,40})(/versions|/trash|/restore)?', path); only(m, 'This works only with a family server.'); kind, i, do = m.groups()
        if kind == 'cooks':
            was = _read(s.p('cooks', i + '.json')); only(not was or was.get('member') == s.me, 'Only the person who wrote that can change it.')
            _write(s.p('cooks', i + '.json'), {'recipe': b['recipe'], 'by': me['name'], 'member': s.me, 'at': iso(), 'data': b['data']}); return {}
        V = s.versions(i)
        if do == '/versions': return {'versions': V[::-1][:200]}
        if do == '/trash': only(boss); only(V, 'No such recipe'); u = iso(time.time() + 30 * 86400); _write(s.p('trash', i + '.json'), {'title': str(V[-1]['data'].get('title'))[:200], 'by': me['name'], 'at': iso(), 'until': u}); return {'until': u}
        if do == '/restore': only(boss); only(i in off and not off[i].get('gone'), 'That recipe is not in the trash.'); os.remove(s.p('trash', i + '.json')); return {}
        only(i not in off, 'That recipe was deleted from this family.')
        if len(V) != b['base']: return {'error': 'Someone else changed this first.', 'current': V[-1] if V else None}
        x = {'rev': len(V) + 1, 'at': iso(), 'by': me['name'], 'member': s.me, 'data': b['data']}; _write(s.p('versions', i, f'{len(V) + 1:06d}-{s.me}.json'), x); return {'id': i, 'seq': 0, **{k: x[k] for k in ('rev', 'at', 'by', 'data')}}
