"""Keeps local recipes and the shared family collection in step.
Nothing is ever lost: the server keeps every version, and if two people change the same recipe
the other version is kept here as a separate recipe."""
import os, re, json, hashlib, threading, time, urllib.request, urllib.error
from version import VERSION
TEXT = ('title', 'intro', 'servings', 'time', 'category', 'sub', 'notes', 'nutrition', 'author', 'made', 'updated', 'web')
LINK = re.compile(r'(https://[a-z0-9.-]+|http://127\.0\.0\.1:\d+)/join/([^/\s]{12,200})', re.I)
state = {'busy': False, 'error': '', 'last': 0}
_lock = threading.Lock()

def tidy(r):
    """Only known fields, in the right shape. Used on anything that came from someone else."""
    s = lambda v, n=20000: v[:n] if isinstance(v, str) else str(v) if isinstance(v, (int, float)) else ''
    d = lambda v: [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []
    o = {k: s(r.get(k)) for k in TEXT}; o['title'] = o['title'][:200].strip() or 'Untitled recipe'
    if not re.match(r'https?://', o['web']): o['web'] = ''
    o['ingredients'] = [{k: s(i.get(k), 500) for k in ('amount', 'unit', 'item')} for i in d(r.get('ingredients'))[:300]]
    o['steps'] = [s(x) for x in r.get('steps')[:300]] if isinstance(r.get('steps'), list) else []
    o['editors'] = [{k: s(e.get(k), 80) for k in ('name', 'date')} | ({'note': s(e.get('note'), 500)} if e.get('note') else {}) for e in d(r.get('editors'))[:60]]
    return o

BODY = ('title', 'intro', 'servings', 'time', 'category', 'sub', 'ingredients', 'steps', 'notes', 'nutrition')
def body(r):
    """What counts as the recipe itself, for its history."""
    c = shared(r); return {k: c[k] for k in BODY}

def shared(r):
    """The part of a recipe the family sees. Page look and file locations stay on this computer."""
    o = tidy(r); o['ingredients'] = [i for i in o['ingredients'] if i['item'] or i['amount']]
    o['steps'] = [x for x in o['steps'] if x.strip()]; o['editors'] = [e for e in o['editors'] if e['name']]; return o
def mark(r): return hashlib.md5(json.dumps({k: v for k, v in shared(r).items() if v or k not in ('intro', 'sub')}, sort_keys=True).encode()).hexdigest()
def complete(r): c = shared(r); return c['title'] != 'Untitled recipe' and bool(c['ingredients'] or c['steps'])

def call(link, path, body=None):
    m = LINK.fullmatch(link or '')
    if not m: raise ValueError('That is not a family link. It should have /join/ in it.')
    q = urllib.request.Request(m[1] + path, json.dumps(body).encode() if body is not None else None, method='PUT' if body is not None else 'GET',
        headers={'Authorization': 'Bearer ' + m[2], 'Content-Type': 'application/json', 'User-Agent': 'RecipeBox/' + VERSION})
    try:
        with urllib.request.urlopen(q, timeout=20) as f: return json.load(f)
    except urllib.error.HTTPError as e:
        try: d = json.load(e)
        except ValueError: d = {}
        if e.code == 409: return d
        raise ValueError(d.get('error') or 'The family server had a problem. It will try again later.')
    except (OSError, ValueError): raise ValueError('The family recipes could not be reached. It will try again later.')

class Family:
    def __init__(s, path, load, save, new_id, options, reasons=lambda id: '', sent=lambda id: None):
        s.path, s.load, s.save, s.new_id, s.options, s.reasons, s.sent = path, load, save, new_id, options, reasons, sent
        try:
            with open(path, encoding='utf-8') as f: s.box = json.load(f)
        except (OSError, ValueError): s.box = {'after': 0, 'recipes': {}}
    def keep(s):
        with open(s.path + '.tmp', 'w', encoding='utf-8') as f: json.dump(s.box, f, ensure_ascii=False)
        os.replace(s.path + '.tmp', s.path)
    def forget(s): s.box = {'after': 0, 'recipes': {}}; s.keep()
    def base(s, id):
        c = s.box['recipes'].get(id); return {'rev': c['rev'], 'hash': mark(c['data'])} if c else None
    def waiting(s, recipes): return [r for r in recipes if not r.get('private') and complete(r) and (r.get('family') or {}).get('hash') != mark(r)]
    def status(s):
        o = s.options(); L = s.load()
        return {'on': bool(o.get('familyLink')), 'upload': o.get('upload', True), 'waiting': len(s.waiting(L)) if o.get('familyLink') else 0, **state,
                'recipes': [{**c['data'], 'id': i, 'by': c['by'], 'at': c['at'], 'rev': c['rev']} for i, c in s.box['recipes'].items()]}
    def pull(s, link):
        while True:
            d = call(link, f"/v1/recipes?after={s.box['after']}")
            for c in d['recipes']:
                if re.fullmatch(r'[a-z0-9]{6,40}', c['id']): s.box['recipes'][c['id']] = {'rev': c['rev'], 'at': str(c['at'])[:40], 'by': str(c['by'])[:60], 'data': tidy(c['data'])}
                s.box['after'] = max(s.box['after'], c['seq'])
            s.keep()
            if not d.get('more'): return
    def settle(s, skip):
        """Bring newer family versions into the copies on this computer."""
        for r in s.load():
            c = s.box['recipes'].get(r['id'])
            if not c or r.get('private') or r['id'] == skip: continue
            f = r.get('family') or {'rev': 0, 'hash': ''}; mine, theirs = mark(r), mark(c['data'])
            if mine == theirs:
                if f != {'rev': c['rev'], 'hash': mine}: s.save({**r, 'family': {'rev': c['rev'], 'hash': mine}})
            elif c['rev'] > f['rev']:
                if mine != f['hash']:
                    s.save({**r, 'id': s.new_id(), 'title': r['title'] + ' (my version)', 'family': None, 'private': True,
                            'unsure': [f"{c['by']} changed this recipe at the same time as you. This is your version. Copy anything you want to keep into the other one."]})
                s.save({**r, **c['data'], 'family': {'rev': c['rev'], 'hash': theirs}})
    def push(s, link, name):
        for r in s.waiting(s.load()):
            d = call(link, '/v1/recipes/' + r['id'], {'base': (r.get('family') or {}).get('rev', 0), 'by': name, 'data': {**shared(r), 'why': s.reasons(r['id'])}})
            c = d.get('current') or d
            s.box['recipes'][r['id']] = {'rev': c['rev'], 'at': c['at'], 'by': c['by'], 'data': tidy(c['data'])}
            if 'current' not in d:
                s.sent(r['id'])
                now = next((x for x in s.load() if x['id'] == r['id']), None)          # it may have been edited while uploading
                if now: s.save({**now, 'family': {'rev': c['rev'], 'hash': mark(r)}})
        s.keep()
    def sync(s, skip=''):
        o = s.options(); link = o.get('familyLink')
        if not link or not _lock.acquire(blocking=False): return
        state['busy'] = True
        try:
            s.pull(link); s.settle(skip)
            if o.get('upload', True): s.push(link, o.get('me') or 'Someone'); s.settle(skip)
            state.update(error='', last=int(time.time()))
        except ValueError as e: state['error'] = str(e)
        except Exception as e: state['error'] = f'The family recipes had a problem ({type(e).__name__}).'
        finally: state['busy'] = False; _lock.release()
