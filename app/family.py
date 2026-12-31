"""Keeps local recipes and shared family collections in step. A person can be in several families.
Nothing is ever lost: the server keeps every version, and if two people change the same recipe
the other version is kept here as a separate recipe."""
import os, re, json, hashlib, threading, time, urllib.request, urllib.error
from version import VERSION
from folderhost import Folder
TEXT = ('title', 'intro', 'servings', 'time', 'category', 'sub', 'notes', 'nutrition', 'calories', 'author', 'made', 'updated', 'web', 'seen', 'wrote', 'wid')      # wrote and wid are the person who wrote it down, by name and by number; seen is the post that led to the page in web
LATER = ('intro', 'sub', 'calories', 'cal', 'pics', 'seen', 'wrote', 'wid', 'orig')       # fields added over time; empty ones do not count as a change
PIC = re.compile(r'[0-9a-f]{32}')
ID = re.compile(r'[0-9a-f]{16}')                           # the number of a person
LINK = re.compile(r'(https://[a-z0-9.-]+|http://127\.0\.0\.1:\d+)/(join|start)/([^/\s?#]{8,200})/?', re.I)
SERVER = 7                                                 # the newest server this app knows; older ones still work
state = {'busy': False, 'again': False, 'last': 0}
_lock = threading.Lock()

def _s(v, n=20000): return v[:n] if isinstance(v, str) else str(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else ''
def tidy(r):
    """Only known fields, in the right shape. Used on anything that came from someone else."""
    d = lambda v: [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []
    o = {k: _s(r.get(k)) for k in TEXT}; o['title'] = o['title'][:200].strip() or 'Untitled recipe'
    for k in ('web', 'seen'):
        if not re.match(r'https?://', o[k]): o[k] = ''
    o['ingredients'] = [{k: _s(i.get(k), 500) for k in ('amount', 'unit', 'item')} for i in d(r.get('ingredients'))[:300]]
    o['steps'] = [_s(x) for x in r.get('steps')[:300]] if isinstance(r.get('steps'), list) else []
    o['wrote'] = o['wrote'][:60]; o['wid'] = o['wid'] if ID.fullmatch(o['wid']) else ''
    o['editors'] = [{k: _s(e.get(k), 80) for k in ('name', 'date')} | ({'id': e['id']} if ID.fullmatch(str(e.get('id') or '')) else {}) | ({'note': _s(e.get('note'), 500)} if e.get('note') else {}) for e in d(r.get('editors'))[:60]]
    # by and web: who made a photo that came from a free collection, and where it is
    o['pics'] = [{'id': p['id'], 'print': p.get('print') is not False} | ({'by': _s(p['by'], 200)} if _s(p.get('by')) else {}) | ({'web': _s(p['web'], 500)} if re.match(r'https://', _s(p.get('web'))) else {}) for p in d(r.get('pics'))[:12] if PIC.fullmatch(str(p.get('id')))]
    # orig: what the recipe was copied from. Its pictures, or its words. The file itself stays on the computer it was found on
    g = r.get('orig') if isinstance(r.get('orig'), dict) else {}; g = {'name': _s(g.get('name'), 120), 'pics': [x for x in g['pics'][:8] if PIC.fullmatch(str(x))] if isinstance(g.get('pics'), list) else [], 'text': _s(g.get('text'), 8000)}
    o['orig'] = g if g['pics'] or g['text'] else {}
    c = r.get('cal'); o['cal'] = {_s(k, 600): v for k, v in list(c.items())[:300] if isinstance(v, (int, float)) and 0 <= v < 1e6} if isinstance(c, dict) else {}
    return o

BODY = ('title', 'intro', 'servings', 'time', 'category', 'sub', 'ingredients', 'steps', 'notes', 'nutrition')
def body(r):
    """What counts as the recipe itself, for its history."""
    c = shared(r); return {k: c[k] for k in BODY} | ({'pics': c['pics']} if c['pics'] else {})
def body_mark(r): return hashlib.md5(json.dumps(body(r), sort_keys=True).encode()).hexdigest()[:16]

def shared(r):
    """The part of a recipe the family sees. Page look and file locations stay on this computer."""
    o = tidy(r); o['ingredients'] = [i for i in o['ingredients'] if i['item'] or i['amount']]
    o['steps'] = [x for x in o['steps'] if x.strip()]; o['editors'] = [e for e in o['editors'] if e['name']]; return o
def mark(r): return hashlib.md5(json.dumps({k: v for k, v in shared(r).items() if v or k not in LATER}, sort_keys=True).encode()).hexdigest()
def pic_ids(r): r = tidy(r); return list(dict.fromkeys([p['id'] for p in r['pics']] + (r['orig'].get('pics') or [])))
def complete(r): c = shared(r); return c['title'] != 'Untitled recipe' and bool(c['ingredients'] or c['steps'] or c['web'])
def tidy_cook(c):
    st = c.get('stars'); d = _s(c.get('date'), 10)
    p = [x for x in c['pics'] if PIC.fullmatch(str(x))][:6] if isinstance(c.get('pics'), list) else []      # only there when there are any, so an entry without pictures is what it always was
    return {'date': d if re.fullmatch(r'\d{4}-\d\d-\d\d', d) else '', 'stars': st if isinstance(st, int) and 0 <= st <= 5 else 0, 'note': _s(c.get('note'), 2000), 'ver': _s(c.get('ver'), 40), 'deleted': bool(c.get('deleted'))} | ({'pics': p} if p else {})
def cook_mark(c): return mark({'title': json.dumps(tidy_cook(c), sort_keys=True)})

BIN = threading.Lock(); KEEP = threading.Lock()
class Gone(ValueError): pass
class Login(ValueError): pass
class Same(ValueError): """Someone in the family already has that name. It may be this person, on another device."""
def call(host, path, body=None, key='', method=None, more=None):
    pic = '/pictures/' in path                             # plain text both ways
    q = urllib.request.Request(host + path, (body if pic else json.dumps(body)).encode() if body is not None else None, method=method or ('POST' if body is not None else 'GET'),
        headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json', 'User-Agent': 'RecipeBox/' + VERSION, **(more or {})})
    try:
        with urllib.request.urlopen(q, timeout=90 if path in ('/v2/read', '/v2/listen', '/v2/see', '/v2/translate') else 20) as f: return f.read(1_000_000).decode('ascii', 'replace') if pic and body is None else json.load(f)
    except urllib.error.HTTPError as e:
        try: d = json.load(e)
        except ValueError: d = {}
        if e.code == 409 and 'current' in d: return d
        if d.get('login'): raise Login(d['error'])
        if d.get('same'): raise Same(d['error'])
        raise (Gone if d.get('gone') else ValueError)(d.get('error') or 'The family server had a problem. It will try again later.')
    except (OSError, ValueError): raise ValueError('The family recipes could not be reached. It will try again later.')

def accept(link, me, name='', keys=None, pid=''):
    """Turns an invitation into this person's own key."""
    m = LINK.search((link or '').strip())                  # a whole pasted message is fine, as long as the link is in it
    if not m: raise ValueError('That is not an invitation link. It should have /join/ or /start/ in it.')
    if not (me or '').strip(): raise ValueError('Type your name first, so the family knows who you are.')
    d = call(m[1], '/v2/' + m[2].lower(), {'code': m[3], 'me': me.strip(), 'name': name, 'pid': pid}, (keys or {}).get(m[1], ''))       # a key this computer already has there shows that it is the same person
    return settled(m[1], d)
def settled(host, d):
    return {'id': d['family']['id'], 'name': d['family']['name'], 'host': host, 'key': d['key'], 'role': d['role'], 'admin': d['admin'], 'creator': bool(d.get('creator')), 'me': d['me'], 'person': str(d.get('person') or '')[:16], 'auto': True}

class Family:
    """One family. env offers: load, save, new_id, conf(id), change(id, **), reasons, sent, cooks, save_cooks."""
    def __init__(s, id, folder, env):
        s.id, s.env, s.error = id, env, ''; s.path = os.path.join(folder, f'family {id}.json')
        try:
            with open(s.path, encoding='utf-8') as f: s.box = json.load(f)
        except (OSError, ValueError): s.box = {'after': 0, 'cooks': 0, 'recipes': {}}
    def keep(s):
        with KEEP:                                         # a button and the work in the background can both end here at once
            with open(s.path + '.tmp', 'w', encoding='utf-8') as f: json.dump(s.box, f, ensure_ascii=False)
            os.replace(s.path + '.tmp', s.path)
    def ask(s, path, body=None, method=None, more=None):
        c = s.env.conf(s.id)
        if c.get('folder'): return Folder(c['folder'], c['member']).ask(path, body, method)
        return call(c['host'], path, body, c['key'], method, more)
    def off(s): return {*(s.box.get('trash') or {}), *(s.box.get('gone') or [])}
    def bin(s):
        """What the family's creator has deleted. It stays in the trash for 30 days."""
        with BIN: s._bin()                                 # one at a time, so an older answer never replaces a newer one
    def _bin(s):
        d = s.ask('/v2/trash')
        s.box['trash'] = {x['id']: {k: str(x.get(k) or '')[:200] for k in ('title', 'by', 'until')} for x in d['trash']}; s.box['gone'] = [str(x)[:40] for x in d['gone']]
        for i in s.box['gone']: s.box['recipes'].pop(i, None)
        for r in s.env.load():                             # a copy on this computer is this person's own, so it stays
            if r['id'] in s.box['gone'] and s.wants(r): s.env.save({**r, 'to': [x for x in r['to'] if x != s.id], 'families': {k: v for k, v in (r.get('families') or {}).items() if k != s.id}})
        s.keep()
    def known(s, r): return (r.get('families') or {}).get(s.id) or {'rev': 0, 'hash': ''}
    def wants(s, r): return s.id in (r.get('to') or [])
    def base(s, id): c = s.box['recipes'].get(id); return {'rev': c['rev'], 'hash': mark(c['data'])} if c else None
    def waiting(s, L): o = s.off(); return [r for r in L if s.wants(r) and r['id'] not in o and complete(r) and s.known(r)['hash'] != mark(r)]
    def linked(s, r, rev, h): return {**r, 'families': {**(r.get('families') or {}), s.id: {'rev': rev, 'hash': h}}}
    def pull(s):
        while True:
            d = s.ask(f"/v2/recipes?after={s.box['after']}")
            for c in d['recipes']:
                if re.fullmatch(r'[a-z0-9]{6,40}', c['id']): s.box['recipes'][c['id']] = {'rev': c['rev'], 'at': str(c['at'])[:40], 'by': str(c['by'])[:60], 'data': tidy(c['data'])}
                s.box['after'] = max(s.box['after'], c['seq'])
            s.keep()
            if not d.get('more'): return
    def settle(s, skip):
        """Bring newer family versions into the copies on this computer."""
        for r in s.env.load():
            c = s.box['recipes'].get(r['id'])
            if not c or not s.wants(r) or r['id'] == skip or r['id'] in (s.box.get('trash') or {}): continue
            f = s.known(r); mine, theirs = mark(r), mark(c['data'])
            if mine == theirs:
                if f != {'rev': c['rev'], 'hash': mine}: s.env.save(s.linked(r, c['rev'], mine))
            elif c['rev'] > f['rev']:
                if mine != f['hash']:
                    s.env.save({**r, 'id': s.env.new_id(), 'title': r['title'] + ' (my version)', 'families': {}, 'to': [],
                                'unsure': [f"{c['by']} changed this recipe at the same time as you. This is your version. Copy anything you want to keep into the other one."]})
                # an older app does not know about the original and leaves it out. It is kept here, and goes back with the next change
                s.env.save(s.linked({**r, **c['data'], **({'orig': r['orig']} if r.get('orig') and not c['data']['orig'] else {})}, c['rev'], theirs))
    def pictures(s, up):
        """up: send this person's pictures. Otherwise fetch the ones this computer does not have."""
        have = s.box.setdefault('pics', {}); off = s.off(); no = ''
        L = [(r['id'], pic_ids(r)) for r in s.env.load() if s.wants(r) and complete(r)] if up else [(i, pic_ids(c['data'])) for i, c in s.box['recipes'].items()]
        L += [(c['recipe'], tidy_cook(c).get('pics') or []) for c in s.env.cooks() if c['recipe'] in s.box['recipes'] and not c.get('deleted') and (not up or c.get('mine'))]      # pictures of the times it was made
        for i, P in L:
            if i in off: continue
            for p in P:
                w = f'/v2/recipes/{i}/pictures/{p}'; there = p in have.get(i, [])
                try:
                    if up and not there:
                        t = s.env.picture(p)
                        if not t: continue
                        s.ask(w, t, 'PUT')
                    elif not up and not s.env.picture(p): s.env.add_picture(s.ask(w), p)
                    elif not up: continue
                    if not there: have.setdefault(i, []).append(p)
                except Gone: raise
                except ValueError as e: no = no or (str(e) if up else '')      # recipes still go through
        s.keep(); return no
    def push(s):
        for r in s.waiting(s.env.load()):
            d = s.ask('/v2/recipes/' + r['id'], {'base': s.known(r)['rev'], 'data': {**shared(r), 'why': s.env.reasons(r['id'], s.id)}}, 'PUT')
            c = d.get('current') or d
            s.box['recipes'][r['id']] = {'rev': c['rev'], 'at': c['at'], 'by': c['by'], 'data': tidy(c['data'])}
            if 'current' not in d:
                s.env.sent(r['id'], s.id)
                now = next((x for x in s.env.load() if x['id'] == r['id']), None)      # it may have been edited while uploading
                if now: s.env.save(s.linked(now, c['rev'], mark(r)))
        s.keep()
    def cooks(s):
        while True:
            d = s.ask(f"/v2/cooks?after={s.box.get('cooks', 0)}"); L = {c['id']: c for c in s.env.cooks()}
            for c in d['cooks']:
                was = L.get(c['id']) or {}; new = tidy_cook(c['data'])      # one's own entry, changed on another device, such as a photo that was added on the phone. What was changed here since stays
                if re.fullmatch(r'[a-z0-9]{6,40}', c['id']) and (not was.get('mine') or c.get('you') and (was.get('sent') or {}).get(s.id) == cook_mark(was)):
                    L[c['id']] = {'id': c['id'], 'recipe': str(c['recipe'])[:40], 'by': str(c['by'])[:60], 'mine': bool(c.get('you')), 'sent': {**(was.get('sent') or {}), s.id: cook_mark(new)}, **new}
                s.box['cooks'] = max(s.box.get('cooks', 0), c['seq'])
            s.env.save_cooks(list(L.values())); s.keep()
            if not d.get('more'): break
        R = {r['id'] for r in s.env.load() if s.wants(r)} | set(s.box['recipes'])
        for c in s.env.cooks():
            h = cook_mark(c)
            if not c.get('mine') or c['recipe'] not in R or c['recipe'] not in s.box['recipes'] or (c.get('sent') or {}).get(s.id) == h: continue
            if c['deleted'] and s.id not in (c.get('sent') or {}): continue             # never shared, so nothing to take back
            s.ask('/v2/cooks/' + c['id'], {'recipe': c['recipe'], 'data': tidy_cook(c)}, 'PUT')
            s.env.save_cooks([{**x, 'sent': {**(x.get('sent') or {}), s.id: h}} if x['id'] == c['id'] else x for x in s.env.cooks()])
    def shelf(s):
        """This person's own cookbooks, styles and shopping list, so their computer and phone have the same ones.
        Each has one home family it travels through. A style can also be shared, and then others in that family see it."""
        st = s.env.shelf(); things = s.env.things(); items = st.setdefault('items', {}); theirs = st.setdefault('others', {}).setdefault(s.id, {}); m = lambda d: hashlib.md5(json.dumps(d, sort_keys=True).encode()).hexdigest()
        while True:
            d = s.ask(f"/v2/shelf?after={s.box.get('shelf', 0)}")
            for x in d['shelf']:
                s.box['shelf'] = max(s.box.get('shelf', 0), x['seq'])
                if x['kind'] not in ('book', 'theme', 'list') or not re.fullmatch(r'[a-z0-9]{6,40}', x['id']): continue
                k = x['kind'] + '/' + x['id']; new = x['data'] if isinstance(x['data'], dict) else None
                if not x['mine']:
                    if x['kind'] == 'theme' and new: theirs[k] = {'by': str(x['by'])[:60], 'data': new}
                    else: theirs.pop(k, None)
                    continue
                i = items.setdefault(k, {'home': s.id, 'sent': {}, 'share': []}); was = i['sent'].get(s.id); now = things.get(k)
                told = i.setdefault('told', {})
                if told.get(s.id, False) == (s.id in i['share']) or s.id not in told and not i['share']: i['share'] = [f for f in i['share'] if f != s.id] + ([s.id] if x['shared'] else [])      # unless it was just changed here
                told[s.id] = bool(x['shared'])
                if was is None and now is not None and m(now) != m(new): i['sent'][s.id] = ''; continue      # made in both places: this one is sent
                if was is not None and (m(now) if now is not None else 'gone') != was: continue                # changed here since, so this one is sent
                s.env.put_thing(k, new); i['sent'][s.id] = m(new) if new is not None else 'gone'
                if new is None: things.pop(k, None)
                else: things[k] = new
            if not d.get('more'): break
        for k in {*things, *items}:
            i = items.get(k); now = things.get(k)
            if not i:
                if now is None: continue
                i = items[k] = {'home': s.id, 'sent': {}, 'share': []}
            if i['home'] not in s.env.homes(): i['home'] = s.id
            if s.id != i['home'] and s.id not in i['share'] and not (i.get('told') or {}).get(s.id): continue
            h = m(now) if now is not None else 'gone'; shared = s.id in i['share']
            if i['sent'].get(s.id) == h and (i.get('told') or {}).get(s.id, False) == shared: continue
            if now is None and s.id not in i['sent']: continue
            for p in s.env.thing_pics(now):
                w = f"/v2/recipes/{k.split('/')[1]}/pictures/{p}"
                if p not in i.setdefault('pics', {}).get(s.id, []) and s.env.picture(p): s.ask(w, s.env.picture(p), 'PUT'); i['pics'].setdefault(s.id, []).append(p)
            s.ask('/v2/shelf/' + k, {'data': now, 'shared': shared}, 'PUT'); i['sent'][s.id] = h; i.setdefault('told', {})[s.id] = shared
        for k, d in [(k, d) for k, d in things.items() if (items.get(k) or {}).get('home') == s.id] + [(k, x['data']) for k, x in theirs.items()]:
            for p in s.env.thing_pics(d):
                if not s.env.picture(p):
                    try: s.env.add_picture(s.ask(f"/v2/recipes/{k.split('/')[1]}/pictures/{p}"), p)
                    except Gone: raise
                    except ValueError: pass                # the style still works without it
        s.env.save_shelf(st); s.keep()
    def sync(s, skip=''):
        try:
            d = s.ask('/v2/me'); s.env.change(s.id, name=str(d['family']['name'])[:60], role=d['role'], admin=d['admin'], me=str(d['me'])[:60], creator=bool(d.get('creator')), server=int(d.get('server') or 2), mail=bool(d.get('mail')), lock=bool(d.get('lock')), closing=str(d.get('closing') or '')[:40], paused=bool(d.get('paused')), timers=bool(d.get('timers')), feedback=d.get('feedback') == 2, ai=d.get('ai') is True, translate=d.get('translate') is True, ver=str(d.get('version') or '')[:20], home=str(d.get('home') or '')[:40], person=str(d.get('person') or '')[:16], people={str(k)[:16]: _s(v, 60) for k, v in list((d.get('people') or {}).items())[:400]}, asks=[{'id': _s(a.get('id'), 40), 'name': _s(a.get('name'), 40), 'at': _s(a.get('at'), 40)} for a in (d.get('asks') or [])[:5]])
            s.pull()
            if (d.get('server') or 2) >= 3: s.bin()
            s.settle(skip); pics = (d.get('server') or 2) >= 4; no = s.pictures(True) if pics else ''
            s.push(); s.settle(skip); s.cooks()
            if pics: no = s.pictures(True) or no; s.pictures(False)
            s.error = no
            if (d.get('server') or 2) >= 6: s.shelf()
        except ValueError as e: s.error = str(e)
        except Exception as e: s.error = f'The family recipes had a problem ({type(e).__name__}).'

def sync_all(families, skip=''):
    if not families: return
    if not _lock.acquire(blocking=False): state['again'] = True; return       # something changed while it was busy, so go once more
    state['busy'] = True
    try:
        while True:
            state['again'] = False
            for f in families: f.sync(skip)
            if not state['again']: break
        state['last'] = int(time.time())
    finally: state['busy'] = False; _lock.release()
