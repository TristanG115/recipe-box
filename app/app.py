"""Recipe Box: a small local app. Runs only on this computer (127.0.0.1)."""
import os, sys, json, re, time, uuid, shutil, threading, zipfile, subprocess, webbrowser, mimetypes, html, base64, io
import urllib.request, urllib.error
from datetime import date
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'lib')]
import rparser as P, scan as S

import webimport as W, updater as U, feedback as F, family as Y, calories as C, folderhost as G
from version import VERSION

PORT = int(os.environ.get('RECIPEBOX_PORT', 8737))
WEB = os.path.join(HERE, 'web')
def documents():
    """The real Documents folder, even when OneDrive has moved it."""
    if sys.platform == 'win32':
        import ctypes
        b = ctypes.create_unicode_buffer(520)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, b) == 0 and b.value: return b.value
    d = os.path.join(os.path.expanduser('~'), 'Documents')
    return d if os.path.isdir(d) else os.path.expanduser('~')
DATA = os.environ.get('RECIPEBOX_DATA') or os.path.join(documents(), 'Recipe Box')
MINE, APP = os.path.join(DATA, 'My Recipes'), os.path.join(DATA, 'App data')   # one to look in, one to leave alone
PROGRAM = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(HERE)
REC, OLD, DEL, BAK, SAVED, NOTES, HIST = (os.path.join(APP, x) for x in ('recipes', 'earlier versions', 'deleted', 'backups', 'old files', 'feedback', 'history'))
FOUND, SET, REJ, COOKS, FOODS = (os.path.join(APP, x) for x in ('search results.json', 'settings.json', 'rejected.json', 'times made.json', 'foods looked up.json'))
lock = threading.RLock(); idle = 0; job = None

def jload(p, d=None):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return d
def jsave(p, o):
    t = p + '.tmp'
    with open(t, 'w', encoding='utf-8') as f: json.dump(o, f, indent=1, ensure_ascii=False)
    os.replace(t, p)
def rid(s):
    if not re.fullmatch(r'[a-z0-9]{6,40}', s or ''): raise ValueError('Bad recipe id')
    return s

def setup():
    if os.path.isdir(os.path.join(DATA, 'recipes')) and not os.path.isdir(APP):   # tidy the first version's layout
        os.makedirs(APP)
        for n in ('recipes', 'earlier versions', 'deleted', 'backups', 'old files', 'search results.json', 'settings.json', 'rejected.json'):
            if os.path.exists(os.path.join(DATA, n)): os.replace(os.path.join(DATA, n), os.path.join(APP, n))
    first = not os.path.isdir(REC)
    for d in (REC, OLD, DEL, BAK, SAVED, NOTES, HIST, MINE): os.makedirs(d, exist_ok=True)
    if first: option(seen=VERSION)                         # a new install has nothing to catch up on
    backup()

def option(**new):
    with lock:
        st = jload(SET, {}) or {}
        if new: st.update(new); jsave(SET, st)
        return st

def backup():
    """One zip a day here, and a second copy wherever Settings says."""
    n = f'recipes {date.today()}.zip'; b = os.path.join(BAK, n)
    if os.listdir(REC):
        t = b + '.tmp'
        with zipfile.ZipFile(t, 'w', zipfile.ZIP_DEFLATED) as z:
            for f in os.listdir(REC):
                if f.endswith('.json'): z.write(os.path.join(REC, f), f)
            for f in os.listdir(HIST):
                if f.endswith('.json'): z.write(os.path.join(HIST, f), 'history/' + f)
            if os.path.exists(COOKS): z.write(COOKS, 'log/times made.json')
        os.replace(t, b)
        trim(BAK)
    to = option().get('backupTo')
    if to and os.path.exists(b):
        try:
            d = os.path.join(to, 'Recipe Box backups'); os.makedirs(d, exist_ok=True); shutil.copy2(b, os.path.join(d, n)); trim(d); option(backupError='', backupLast=int(time.time()))
        except OSError: option(backupError='The second backup could not be saved. Is that drive plugged in?')
def trim(d):
    for f in sorted(x for x in os.listdir(d) if re.fullmatch(r'recipes \d{4}-\d\d-\d\d\.zip', x))[:-30]: os.remove(os.path.join(d, f))
def backup_places():
    out = [{'path': p, 'name': 'OneDrive'} for p in {os.environ.get('OneDrive') or os.environ.get('OneDriveConsumer')} if p and os.path.isdir(p)]
    here = os.path.splitdrive(os.path.abspath(DATA))[0].lower()
    return out + [{'path': d['path'], 'name': f"{d['name']} ({d['path']})"} for d in S.drives() if d['kind'] in ('Hard drive', 'USB or removable', 'Network drive', 'Folder') and (sys.platform != 'win32' or os.path.splitdrive(d['path'])[0].lower() != here)]

def gone(r):
    f = os.path.join(MINE, os.path.basename((r or {}).get('file') or '?'))
    if os.path.isfile(f): os.remove(f)
def readable(r):
    """A plain copy anyone can open from File Explorer, named after the recipe."""
    e = html.escape; base = re.sub(r'[<>:"/\\|?*\x00-\x1f]', ' ', r.get('title') or '')
    base = re.sub(r'\s+', ' ', base).strip(' .')[:80].strip() or 'Untitled recipe'
    if re.fullmatch(r'(?i)con|prn|aux|nul|com\d|lpt\d', base): base += ' recipe'
    gone(r); n, k = base + '.html', 2
    while os.path.exists(os.path.join(MINE, n)): n = f'{base} ({k}).html'; k += 1
    li = lambda x: ' '.join(v for v in (x.get('amount'), P.plural(x.get('unit'), x.get('amount')), x.get('item')) if v)
    body = ''.join(f'<li>{e(li(x))}</li>' for x in r.get('ingredients', []) if x.get('item'))
    off = r.get('hide') or {}; get = lambda k, o=None: '' if off.get(o or k) else (r.get(k) or '')
    top = ''.join(f'<p style="white-space:pre-wrap">{e(x)}</p>' for x in ('. '.join(v for v in (get('servings') and 'Makes ' + get('servings'), get('time') and 'Takes ' + get('time')) if v), get('intro')) if x)
    steps = ''.join(f'<p>{e(x)}</p>' for x in r.get('steps', []) if x.strip())
    with open(os.path.join(MINE, n), 'w', encoding='utf-8') as f:
        f.write(f'<!doctype html><meta charset="utf-8"><title>{e(r.get("title") or "")}</title><style>body{{font:18px/1.5 Arial,sans-serif;max-width:800px;margin:40px auto;padding:0 20px}}h1{{color:#3f5a1f}}ul{{color:#3f5a1f;font:italic 20px/1.5 Garamond,Georgia,serif;padding-left:20px}}</style>'
                f'<h1>{e(r.get("title") or "")}</h1>{top}<ul>{body}</ul>{steps}<p style="white-space:pre-wrap">{e(get("notes"))}</p>')
    r['file'] = n
def recipes():
    out = [jload(os.path.join(REC, f)) for f in os.listdir(REC) if f.endswith('.json')]
    return sorted((r for r in out if r), key=lambda r: r['title'].lower())
CORE = ('title', 'intro', 'servings', 'time', 'ingredients', 'steps', 'notes')
def stamp(t=None): return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t or time.time()))
def log(id): return jload(os.path.join(HIST, id + '.json'), []) or []
def note_change(old, r, session, why):
    """One history entry per sitting. Typing more in the same sitting updates that entry."""
    E = log(r['id']); now = Y.body(r); me = (option().get('me') or '').strip()
    if not E and old:                                      # start with whatever is known from before
        for f in sorted(x for x in os.listdir(OLD) if x.startswith(r['id'] + ' ')):
            o = jload(os.path.join(OLD, f))
            if o and (not E or E[-1]['data'] != Y.body(o)): E.append({'at': stamp(o.get('changed')), 'by': '', 'why': '', 'data': Y.body(o)})
        if not E or E[-1]['data'] != Y.body(old): E.append({'at': stamp(old.get('changed')), 'by': '', 'why': '', 'data': Y.body(old)})
    last = E[-1] if E else None
    if last and last.get('session') == session and time.time() - last.get('t', 0) < 6 * 3600:
        if len(E) > 1 and E[-2]['data'] == now: E.pop()
        else:
            if last['data'] != now or last['why'] != why: last.pop('sent', None)
            last.update(data=now, at=stamp(), t=time.time(), why=why, by=me)
    elif not last or last['data'] != now: E.append({'at': stamp(), 't': time.time(), 'by': me, 'why': why, 'session': session, 'data': now})
    else: return False
    jsave(os.path.join(HIST, r['id'] + '.json'), E[-500:]); return len(E) > 1 and E[-1].get('session') == session
def reasons(id, fid): return '; '.join(e['why'] for e in log(id) if e.get('why') and e.get('session') and fid not in was_sent(e))[:1000]
def was_sent(e): return e['sent'] if isinstance(e.get('sent'), list) else []
def sent(id, fid):
    with lock:
        E = log(id)
        if E: jsave(os.path.join(HIST, id + '.json'), [{**e, 'sent': sorted({*was_sent(e), fid})} for e in E])
def cooks(): return jload(COOKS, []) or []
def save_cooks(L):
    with lock: jsave(COOKS, L)
def history(id):
    E = [{k: e.get(k, '') for k in ('at', 'by', 'why', 'data')} for e in log(id)]; away = ''
    for f in families:
        if id not in f.box['recipes']: continue
        try:
            for v in f.ask(f'/v2/recipes/{id}/versions')['versions']:
                E.append({'at': re.sub(r'\.\d+Z$', 'Z', str(v['at'])[:40]), 'by': str(v['by'])[:60], 'why': str(v['data'].get('why') or '')[:1000], 'data': Y.body(v['data'])})
        except ValueError: away = 'The family could not be reached, so changes made on other computers may be missing.'
    if not E:
        r = jload(os.path.join(REC, id + '.json')) or online(id)
        if r: E = [{'at': stamp(r.get('changed')) if r.get('changed') else '', 'by': '', 'why': '', 'data': Y.body(r)}]
    E.sort(key=lambda e: e['at']); out = []
    for e in E:                                            # the same change, seen here and online, is one change
        if out and out[-1]['data'] == e['data']: out[-1]['by'] = out[-1]['by'] or e['by']; out[-1]['why'] = out[-1]['why'] or e['why']
        else: out.append(e)
    return {'entries': [{**e, 'ver': Y.body_mark(e['data'])} for e in out], 'away': away}
def today(): d = date.today(); return f'{d:%B} {d.day}, {d.year}'
def save(r, by_hand=False):
    """by_hand: a person changed it on screen, so note who and when."""
    r['id'] = rid(r.get('id') or uuid.uuid4().hex[:12]); p = os.path.join(REC, r['id'] + '.json'); noted = logged = False
    session, why = str(r.pop('session', '') or 'x')[:40], str(r.pop('why', '') or '').strip()[:500]
    if not isinstance(r.get('title'), str) or not isinstance(r.get('ingredients'), list) or not isinstance(r.get('steps'), list): raise ValueError('That is not a recipe.')
    with lock:
        old = jload(p)
        if by_hand:
            for k in ('online', 'fams', 'by', 'at', 'rev', 'family', 'private'): r.pop(k, None)
            r['families'] = (old or {}).get('families') or {f.id: f.base(r['id']) for f in families if f.base(r['id'])}
            r['created'] = (old or {}).get('created') or (0 if r['families'] else int(time.time()))
            if not isinstance(r.get('to'), list): r['to'] = old['to'] if old and isinstance(old.get('to'), list) else list(r['families']) or default_to()
            r['to'] = [x for x in r['to'] if x in {f.id for f in families}]
            was = old or online(r['id']); o = option()
            if was and o.get('track', True) and (time.time() - r['created'] > 43200 or ((log(r['id']) or [{}])[0].get('by') or (o.get('me') or '').strip()) != (o.get('me') or '').strip()) and any(Y.shared(was)[k] != Y.shared(r)[k] for k in CORE):
                r['updated'] = today(); noted = True; me = (o.get('me') or '').strip()
                if me:
                    E = [e for e in r.get('editors') or [] if isinstance(e, dict)]; hit = next((e for e in E if (e.get('name') or '').lower() == me.lower()), None)
                    if hit: hit['date'] = today()
                    else: E.append({'name': me, 'date': today()})
                    r['editors'] = E
        if by_hand: logged = note_change(old or online(r['id']), r, session, why)
        if old:                                            # keep one earlier copy per day
            o = os.path.join(OLD, f"{r['id']} {date.today()}.json")
            if not os.path.exists(o): shutil.copy2(p, o)
        r['file'] = (old or {}).get('file', ''); readable(r)
        r['changed'] = int(time.time()); jsave(p, r)
    return {**r, 'noted': noted, 'logged': logged}

families = []
def confs(): return option().get('families') or []
def conf(id): return next((c for c in confs() if c['id'] == id), {})
def change(id, **new):
    with lock: option(families=[{**c, **new} if c['id'] == id else c for c in confs()])
def default_to(): return [c['id'] for c in confs() if c.get('auto', True)]
def online(id): return next((f.box['recipes'][id]['data'] for f in families if id in f.box['recipes']), None)
class Env:
    load = staticmethod(lambda: recipes()); save = staticmethod(lambda r: save(r)); new_id = staticmethod(lambda: uuid.uuid4().hex[:12])
    conf = staticmethod(conf); change = staticmethod(change); reasons = staticmethod(reasons); sent = staticmethod(sent); cooks = staticmethod(cooks); save_cooks = staticmethod(save_cooks)
def open_families():
    global families
    old = {f.id: f for f in families}; families = [old.get(c['id']) or Y.Family(c['id'], APP, Env) for c in confs()]
def settle_choices():
    """Recipes that were here before the choice existed go wherever new recipes go."""
    with lock:
        for r in recipes():
            if not isinstance(r.get('to'), list) and confs(): save({**r, 'to': [] if r.get('private') else default_to()})
def join(q):
    me, name = (q.get('me') or '').strip(), (q.get('name') or '').strip()
    c = G.create(q['parent'], name, me) if q.get('parent') else G.join(q['folder'], me) if q.get('folder') else Y.accept(q.get('link'), me, name)
    if any(x['id'] == c['id'] for x in confs()): raise ValueError('You are already in that family.')
    first = not confs()
    with lock:
        for r in recipes():
            to = r.get('to') if isinstance(r.get('to'), list) else []
            want = q.get('all') and not r.get('private') and not (isinstance(r.get('to'), list) and not to and not first)
            save({**r, 'to': to + [c['id']] if want else to})
        option(families=confs() + [c], me=option().get('me') or c['me'], rejoin=False)
    open_families(); sync(); return {'name': c['name'], 'id': c['id'], 'folder': c.get('folder', '')}
def leave(id):
    f = next(f for f in families if f.id == id)
    try: f.ask('/v2/leave', {})
    except Y.Gone: pass
    with lock:
        option(families=[c for c in confs() if c['id'] != id]); open_families()
        for r in recipes():
            if id in (r.get('to') or []): save({**r, 'to': [x for x in r['to'] if x != id]})
def sync(skip=''): settle_choices(); threading.Thread(target=Y.sync_all, args=(list(families), skip), daemon=True).start()
def family_status():
    L = recipes(); C1 = {c['id']: c for c in confs()}; got = {}
    for f in families:
        for i, c in f.box['recipes'].items():
            if i in (f.box.get('trash') or {}): continue
            if i in got: got[i]['fams'].append(f.id)
            else: got[i] = {**c['data'], 'id': i, 'by': c['by'], 'at': c['at'], 'rev': c['rev'], 'fams': [f.id]}
    return {'on': bool(families), 'busy': Y.state['busy'], 'rejoin': bool(option().get('rejoin')), 'recipes': list(got.values()), 'waiting': len({r['id'] for f in families for r in f.waiting(L)}),
            'families': [{**{k: C1[f.id].get(k) for k in ('id', 'name', 'role', 'admin', 'me', 'creator', 'folder', 'closing', 'paused', 'mail', 'lock')}, 'old': not C1[f.id].get('folder') and C1[f.id].get('server', Y.SERVER) < Y.SERVER, 'trash': [{'id': i, **x} for i, x in (f.box.get('trash') or {}).items()], 'auto': C1[f.id].get('auto', True), 'error': f.error, 'recipes': len(f.box['recipes'])} for f in families]}
def family_do(q):
    f = next((f for f in families if f.id == q.get('family')), None)
    if not f: raise ValueError('You are not in that family.')
    do = q['do']; host = conf(f.id).get('host', '')
    if do == 'people': return f.ask('/v2/people')
    if do in ('invite', 'start'): d = f.ask('/v2/invites', {'kind': 'start' if do == 'start' else 'join'}); return {'link': f"{host}/{'start' if do == 'start' else 'join'}/{d['code']}", 'until': d['until']}
    if do == 'mail': return f.ask('/v2/invites/mail', {'code': q['link'].rsplit('/', 1)[-1], 'email': q['email']})
    if do in ('trash', 'restore'): d = f.ask(f"/v2/recipes/{rid(q['id'])}/{do}", {}); f.bin(); return d
    if do in ('close', 'keep'): d = f.ask('/v2/' + do, {'name': q.get('name', '')}); change(f.id, closing=d.get('until', '')); return d
    if do == 'admin': return admin(f, q)
    if do in ('remove', 'owner', 'creator'): return f.ask('/v2/people/' + do, {'id': q['who']})
    if do == 'cancel': return f.ask('/v2/invites/cancel', {'id': q['who']})
    if do == 'name': f.ask('/v2/name', {'name': q['name']}); change(f.id, name=q['name'][:60]); return {}
    if do == 'auto': change(f.id, auto=bool(q['on'])); return {}
    if do == 'leave': leave(f.id); return {}
    raise KeyError(do)
_admin = {}                                                # only ever in memory, and gone after 10 minutes
def admin(f, q):
    if q['act'] == 'login': d = f.ask('/v2/admin/login', {'code': q.get('code', '')}); _admin[f.id] = d['session']; return {'until': d['until']}
    body = None if q['act'] == 'families' else {'family': q['which'], **{k: q[k] for k in ('on', 'name') if k in q}}
    if q['act'] not in ('families', 'people', 'pause', 'invite', 'keep', 'close'): raise KeyError(q['act'])
    try: d = f.ask('/v2/admin/' + q['act'], body, more={'X-Admin-Session': _admin.get(f.id, '')})
    except Y.Login: return {'login': True}
    if 'code' in d: d = {'link': f"{conf(f.id)['host']}/join/{d['code']}", 'until': d['until']}
    return d
def check_server(url):
    m = re.match(r'\s*(https://[a-z0-9.-]+\.[a-z]+|http://127\.0\.0\.1:\d+)', url or '', re.I)
    if not m: raise ValueError('That does not look like a server address. It should start with https://')
    try:
        with urllib.request.urlopen(urllib.request.Request(m[1] + '/', headers={'User-Agent': 'RecipeBox/' + VERSION}), timeout=15) as r1: t = r1.read(20000).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e: t = e.read(20000).decode('utf-8', 'replace')
    except OSError: raise ValueError('That address could not be reached. A new server can take a minute to start, so try again.')
    if 'Almost ready' in t: raise ValueError('The server is there, but its START_CODE is missing or shorter than 16 characters.')
    if 'Family recipes' not in t: raise ValueError('Something else is at that address. Check that you copied the right one.')
    return {'host': m[1]}

def cook(q):
    """One time someone made a recipe: when, how it turned out, and which version it was."""
    with lock:
        L = cooks(); id = q.get('id') or uuid.uuid4().hex[:12]; was = next((c for c in L if c['id'] == id), None)
        if was and not was.get('mine'): raise ValueError('Only the person who wrote that can change it.')
        d = Y.tidy_cook({**(was or {}), **{k: q[k] for k in ('date', 'stars', 'note', 'deleted') if k in q}}); r = jload(os.path.join(REC, rid(q['recipe']) + '.json')) or online(q['recipe'])
        if not was and r: d['ver'] = Y.body_mark(r)
        new = {'id': id, 'recipe': q['recipe'], 'by': option().get('me') or '', 'mine': True, 'sent': (was or {}).get('sent') or {}, **d}
        save_cooks([c for c in L if c['id'] != id] + [new]); return new
def calories(q):
    o = option(); return C.estimate({**Y.tidy(q['recipe']), 'cal': Y.tidy(q['recipe'])['cal']}, C.Finder(FOODS, o.get('foodKey', ''), o.get('lookup', True)))

def bring_in(raw, name):
    """Recipes from a file this app saved, or from one of its backups."""
    got = []; past = {}
    try:
        if raw[:2] == b'PK':
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                for i in z.infolist()[:5000]:
                    if not i.filename.endswith('.json') or i.file_size > 5_000_000: continue
                    if i.filename.startswith('log/'):
                        have1 = {c['id'] for c in cooks()}; save_cooks(cooks() + [{**Y.tidy_cook(c), **{k: str(c.get(k) or '')[:60] for k in ('id', 'recipe', 'by')}, 'mine': bool(c.get('mine')), 'sent': c.get('sent') if isinstance(c.get('sent'), dict) else {}} for c in json.loads(z.read(i)) if isinstance(c, dict) and re.fullmatch(r'[a-z0-9]{6,40}', str(c.get('id'))) and c['id'] not in have1])
                    elif i.filename.startswith('history/'): past[i.filename[8:-5]] = json.loads(z.read(i))
                    else: got.append(json.loads(z.read(i)))
        else:
            d = json.loads(raw.decode('utf-8-sig')); got = d if isinstance(d, list) else [d]
        got = [g for g in got if isinstance(g, dict) and isinstance(g.get('ingredients'), list) and g.get('title')]
    except (ValueError, zipfile.BadZipFile): got = []
    if not got: raise ValueError('No Recipe Box recipes were found in that file.')
    have = {Y.mark(r) for r in recipes()}; n = 0; ids = {r['id'] for r in recipes()}
    for g in got:
        if Y.mark(g) in have: continue
        r = {**Y.tidy(g), 'created': int(time.time()), 'to': default_to()}
        if isinstance(g.get('unsure'), list): r['unsure'] = [str(u)[:500] for u in g['unsure'][:20]]
        if re.fullmatch(r'[a-z0-9]{6,40}', str(g.get('id') or '')) and g['id'] not in ids: r['id'] = g['id']; r['families'] = {f.id: f.base(r['id']) for f in families if f.base(r['id'])}
        save(r); n += 1; h = past.get(r.get('id'))
        if isinstance(h, list) and not log(r['id']):
            h = [{**{k: str(e.get(k) or '')[:1000] for k in ('at', 'by', 'why')}, 'data': Y.body(e['data'])} for e in h if isinstance(e, dict) and isinstance(e.get('data'), dict)]
            jsave(os.path.join(HIST, r['id'] + '.json'), h)
    return {'added': n, 'same': len(got) - n}

def decide(n, status, recipe=None):
    f = job.found[int(n)]; no = set(jload(REJ, []))
    if recipe: f['recipe'] = recipe; f['title'] = recipe.get('title') or f['title']
    if status == 'accepted' and f['status'] != 'accepted':
        if not f.get('recipe'): raise ValueError('Preview this one first so it can be read.')
        f['recipeId'] = save({**f['recipe'], 'found': f['hash'], 'source': f['path'], 'created': int(time.time()), 'to': default_to()})['id']
    if status != 'accepted' and f.get('recipeId'):
        p = f.pop('recipeId') + '.json'
        if os.path.exists(os.path.join(REC, p)): gone(jload(os.path.join(REC, p))); os.replace(os.path.join(REC, p), os.path.join(DEL, p))
    (no.add if status == 'rejected' else no.discard)(f['hash'])
    f['status'] = status; jsave(REJ, sorted(no)); jsave(FOUND, job.found); return {'recipeId': f.get('recipeId')}

def api(path, q):
    global job
    if path == 'ping': return {}
    if path == 'recipes': return recipes()
    if path == 'save': return save(q, True)
    if path == 'delete':
        f = rid(q['id']) + '.json'; gone(jload(os.path.join(REC, f))); os.replace(os.path.join(REC, f), os.path.join(DEL, f)); return {}
    if path == 'restore':
        f = rid(q['id']) + '.json'; os.replace(os.path.join(DEL, f), os.path.join(REC, f)); save(jload(os.path.join(REC, f))); return {}
    if path == 'settings':
        if 'feedbackLink' in q:
            q['feedbackLink'] = q['feedbackLink'].strip()
            if q['feedbackLink'] and not F.valid(q['feedbackLink']): raise ValueError('That is not a Discord webhook link.')
        if 'backupTo' in q and q['backupTo'] and not os.path.isdir(q['backupTo']): raise ValueError('That folder was not found.')
        for k in ('families', 'familyLink', 'rejoin'): q.pop(k, None)
        st = dict(option(**q))
        if q.get('backupTo'): backup(); st = dict(option())
        sends = bool(st.pop('feedbackLink', '')); st.pop('families', None); st['foodKey'] = bool(st.get('foodKey'))     # keys never go back to the page
        return {**st, 'folder': DATA, 'mine': MINE, 'program': PROGRAM, 'version': VERSION, 'canSend': sends, 'joined': bool(families)}
    if path == 'places': return backup_places()
    if path == 'family': return family_status()
    if path == 'family/sync': sync(q.get('open', '')); return {}
    if path == 'family/join': return join(q)
    if path == 'family/check': return check_server(q.get('url'))
    if path == 'family/clouds': return {'places': G.places(), 'found': [x for x in G.find() if x['id'] not in {c['id'] for c in confs()}]}
    if path == 'family/do': return family_do(q)
    if path == 'cooks': return [c for c in cooks() if not c.get('deleted')]
    if path == 'cook': return cook(q)
    if path == 'calories': return calories(q)
    if path == 'history': return history(rid(q['id']))
    if path == 'import': return bring_in(base64.b64decode(q['data']), q.get('name', ''))
    if path == 'news': return U.news(None if q.get('all') else option().get('seen', '1.0.0'))
    if path == 'web': return W.get(q['url'])
    if path == 'update':
        u = U.check(q.get('force')); u['auto'] = bool(u['newer']) and option().get('autoUpdate', True) and option().get('tried') != u['newer']
        return u
    if path == 'update/install':
        option(tried=U.state['version'])                   # if it does not work, do not try again on every start
        return U.install()
    if path == 'feedback':
        if not q.get('text', '').strip(): raise ValueError('Type a few words first.')
        d = F.keep(NOTES, q['text'].strip(), q.get('image'), q.get('screen', ''))
        left = F.send_waiting(NOTES, option().get('feedbackLink', ''))
        return {'sent': left == 0, 'folder': d}
    if path == 'line': return P.parse_line(q['text'])
    if path == 'parse':
        got = P.parse_any(q['text']) if not q.get('title') else []
        return got[0] if got else P.parse_text(q['text'], q.get('title', ''))
    if path == 'drives': return S.drives()
    if path == 'scan/start':
        roots = [r for r in q['roots'] if os.path.isdir(r)]
        if not roots: raise ValueError('That folder was not found. Check the spelling.')
        if job: job.stop = True
        known = {r['found'] for r in recipes() if r.get('found')}; no = jload(REJ, [])
        job = S.Scan(roots, [DATA, os.path.dirname(HERE)], known, no, lambda f: jsave(FOUND, f)); return {}
    if path == 'scan/stop':
        if job: job.stop = True
        return {}
    if path == 'scan/clear':
        if job: job.stop = True
        job = None
        if os.path.exists(FOUND): os.remove(FOUND)
        return {}
    if path == 'scan': return job.state(int(q.get('since', 0))) if job else {'running': False, 'files': 0, 'total': 0, 'found': []}
    if path == 'decide': return decide(q['id'], q['status'], q.get('recipe'))
    if path == 'show':                                     # point to the original in File Explorer
        what = q.get('what'); pick = None                  # pick: the file to highlight inside its folder
        if what == 'recipe':
            f = os.path.join(MINE, os.path.basename((jload(os.path.join(REC, rid(q['id']) + '.json'), {}) or {}).get('file') or '?')); pick = f if os.path.isfile(f) else None
        elif 'id' in q: pick = job.found[int(q['id'])]['path']
        t = pick or {'program': PROGRAM, 'feedback': NOTES, 'family': conf(q.get('family', '')).get('folder') or MINE}.get(what, MINE)
        if sys.platform == 'win32': subprocess.Popen(f'explorer /select,"{t}"' if pick else f'explorer "{t}"')
        else: subprocess.Popen(['xdg-open', os.path.dirname(t) if pick else t])
        return {}
    if path == 'keep':                                     # copy an old file or folder somewhere safe
        f = job.found[int(q['id'])]; src = f['path']; dst = os.path.join(SAVED, os.path.basename(src))
        n = 2
        while os.path.exists(dst): dst = os.path.join(SAVED, f'{n} {os.path.basename(src)}'); n += 1
        shutil.copytree(src, dst) if os.path.isdir(src) else shutil.copy2(src, dst)
        return {'to': dst}
    raise KeyError(path)

class H(BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def ok_host(s): return s.headers.get('Host') in (f'127.0.0.1:{PORT}', f'localhost:{PORT}')
    def out(s, code, body, kind='application/json'):
        s.send_response(code); s.send_header('Content-Type', kind); s.send_header('Content-Length', str(len(body)))
        s.send_header('Cache-Control', 'no-store'); s.send_header('X-Content-Type-Options', 'nosniff'); s.end_headers(); s.wfile.write(body)
    def file(s, root, rel):
        p = os.path.realpath(os.path.join(root, rel))
        if not p.startswith(os.path.realpath(root) + os.sep) or not os.path.isfile(p): return s.out(404, b'{}')
        k = {'.js': 'text/javascript', '.woff2': 'font/woff2', '.css': 'text/css', '.gz': 'application/octet-stream'}.get(os.path.splitext(p)[1]) or mimetypes.guess_type(p)[0] or 'application/octet-stream'
        with open(p, 'rb') as f: s.out(200, f.read(), k)
    def do_GET(s):
        if not s.ok_host(): return s.out(403, b'{}')
        u = urllib.request.unquote(s.path.split('?')[0])
        if u == '/': return s.file(WEB, 'index.html')
        if u == '/export':
            b = json.dumps([{**Y.tidy(r), 'id': r['id']} for r in recipes()], indent=1, ensure_ascii=False).encode()
            s.send_response(200); s.send_header('Content-Type', 'application/json'); s.send_header('Content-Disposition', f'attachment; filename="My recipes {date.today()}.json"')
            s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b); return
        if u == '/hello': return s.out(200, b'recipe-box ' + VERSION.encode())
        m = re.fullmatch(r'/found/(\d+)', u)
        if m and job and int(m[1]) < len(job.found) and job.found[int(m[1])]['type'] == 'picture':
            f = job.found[int(m[1])]['path']; return s.file(os.path.dirname(f), os.path.basename(f))
        s.file(WEB, u.lstrip('/'))
    def do_POST(s):
        global idle
        # the JSON rule stops other websites from talking to this app
        if not s.ok_host() or not s.headers.get('Content-Type', '').startswith('application/json'): return s.out(403, b'{}')
        idle = 0
        try:
            q = json.loads(s.rfile.read(int(s.headers.get('Content-Length', 0))) or b'{}')
            s.out(200, json.dumps(api(s.path[5:], q)).encode())
        except Exception as e:
            msg = str(e) if isinstance(e, ValueError) else f'Something went wrong ({type(e).__name__}: {e})'
            s.out(400, json.dumps({'error': msg}).encode())

def invited():
    """recipebox://join/host/code, when someone presses the green button on an invitation page."""
    for a in sys.argv[1:]:
        m = re.fullmatch(r'recipebox://(join|start)/([a-z0-9.-]+\.[a-z]+)/([A-Za-z0-9_-]{12,200})/?', a, re.I)
        if m: return f'#invite=https://{m[2]}/{m[1].lower()}/{m[3]}'
    return ''
def window():
    if os.environ.get('RECIPEBOX_NOWINDOW'): return
    url = f'http://127.0.0.1:{PORT}/' + invited()
    for base in (os.environ.get('ProgramFiles(x86)'), os.environ.get('ProgramFiles')):
        for exe in ('Microsoft\\Edge\\Application\\msedge.exe', 'Google\\Chrome\\Application\\chrome.exe'):
            p = os.path.join(base or '', exe)
            if base and os.path.exists(p): subprocess.Popen([p, '--app=' + url, '--start-maximized']); return
    webbrowser.open(url)

def start():
    setup(); old = os.path.join(APP, 'family.json')
    if option().get('familyLink'):                         # version 1.2 used one shared link; keep everything it had brought in
        have = {r['id'] for r in recipes()}
        for i, c in ((jload(old, {}) or {}).get('recipes') or {}).items():
            if i not in have and re.fullmatch(r'[a-z0-9]{6,40}', i): save({**Y.tidy(c['data']), 'id': i, 'created': 1})
        option(familyLink='', rejoin=True)
    open_families()

def main():
    global idle, job
    try:
        if urllib.request.urlopen(f'http://127.0.0.1:{PORT}/hello', timeout=2).read().startswith(b'recipe-box'): return window()
    except OSError: pass
    start()
    if os.path.exists(FOUND): job = S.Scan.saved(jload(FOUND, []))
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    threading.Thread(target=lambda: F.send_waiting(NOTES, option().get('feedbackLink', '')), daemon=True).start()
    if '--updated' not in sys.argv: window()                # after an update the open window reconnects by itself
    while idle < 20 or (job and job.running) or Y.state['busy']: time.sleep(30); idle += 1   # quits about 10 minutes after the window closes

if __name__ == '__main__':
    try: main()
    except Exception:
        import traceback
        os.makedirs(APP, exist_ok=True)
        with open(os.path.join(APP, 'problem.txt'), 'a', encoding='utf-8') as f: f.write(time.ctime() + '\n' + traceback.format_exc() + '\n')
        raise
