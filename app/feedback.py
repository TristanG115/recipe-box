"""Keeps each note on this computer, then sends it to the person who makes this app."""
import os, re, sys, json, time, base64, shutil, platform, threading, traceback, collections, urllib.request, urllib.error
from version import VERSION
WHERE = os.environ.get('RECIPEBOX_FEEDBACK_AT', 'https://raw.githubusercontent.com/TristanG115/recipe-box/main/feedback.json')
_lock = threading.Lock(); _to = [0, '']

def maker():
    """Where notes go. The project says so in feedback.json, so that it can change without a new version."""
    if time.time() - _to[0] > 3600:
        try:
            with urllib.request.urlopen(WHERE, timeout=8) as f: to = str(json.load(f).get('to') or '')
            _to[:] = time.time(), to if re.fullmatch(r'https://[a-z0-9.-]+|http://127\.0\.0\.1:\d+', to) else ''
        except (OSError, ValueError): _to[0] = time.time() - 3300
    return _to[1]
def straight(who, family):
    """Sends without going through a family, so it works for everyone."""
    to = maker()
    if not to: return None
    def go(q):
        r = urllib.request.Request(to + '/feedback', json.dumps({**q, 'who': who, 'family': family}).encode(), {'Content-Type': 'application/json', 'User-Agent': 'RecipeBox/' + VERSION})
        with urllib.request.urlopen(r, timeout=30): pass
    return go

def missed(q):
    """A link that did not become a recipe, to the same person. Nothing says whose it was. Lost if nobody answers: it is only a hint."""
    to = maker()
    if not to: return False
    r = urllib.request.Request(to + '/missed', json.dumps({k: str(q.get(k) or '')[:n] for k, n in (('link', 1500), ('why', 300), ('words', 3000), ('ver', 20), ('how', 80))}).encode(), {'Content-Type': 'application/json', 'User-Agent': 'RecipeBox/' + VERSION})
    try:
        with urllib.request.urlopen(r, timeout=20): return True
    except (OSError, ValueError): return False

slips = collections.deque(maxlen=8)                         # where in the program the last things went wrong, kept only until it is closed
def tidy(t):
    """Without the name of the Windows account, and without what is behind a link."""
    h = os.path.expanduser('~')
    for x in {h, h.replace('\\', '\\\\'), h.replace('\\', '/')}:
        if len(x) > 3: t = re.sub(re.escape(x), '~', t, flags=re.I)
    t = re.sub(r'/(join|start)/[\w-]+', r'/\1/(code)', t)    # an invitation lets someone in
    return re.sub(r'(https?://[^\s?#]+)[?#]\S*', r'\1', t)
def slip(path, e):
    at = ' < '.join(f'{os.path.basename(f.filename)}:{f.lineno} {f.name}' for f in reversed(traceback.extract_tb(e.__traceback__)[-6:]))
    slips.append(f'{time.strftime("%H:%M:%S")} {path[:60]}: {type(e).__name__}: {tidy(str(e))[:300]}\n    {at}')
def about(data, problems, count, moved, synced):
    """What this computer can say about itself, to go with a note."""
    L = [f'Computer: {platform.platform()}, {platform.machine()}, Python {platform.python_version()}, {"installed" if getattr(sys, "frozen", False) else "from the code"}', f'Recipes: {count} files, {"in a folder someone chose" if moved else "in the usual folder"}']
    try: L.append(f'Free space: {shutil.disk_usage(data).free // 10**6} MB')
    except OSError: L.append('The folder with the recipes cannot be reached')
    if synced: L.append('Family last brought up to date: ' + time.strftime('%Y-%m-%d %H:%M', time.localtime(synced)))
    out = 'This computer\n' + '\n'.join('  ' + x for x in L)
    if slips: out += '\n\nWhere the program went wrong\n' + '\n'.join('  ' + x for x in slips)
    try:
        if time.time() - os.path.getmtime(problems) < 30 * 86400:
            with open(problems, encoding='utf-8', errors='replace') as f: out += '\n\nThe end of problem.txt\n' + tidy(f.read())[-3000:]
    except OSError: pass
    return out

why = ''; offline = False                                  # what went wrong the last time, and whether nobody answered at all
def keep(folder, text, image, screen, info='', more={}):
    d = os.path.join(folder, time.strftime('%Y-%m-%d %H.%M.%S')); n = 2
    while os.path.exists(d): d = re.sub(r'( \(\d+\))?$', f' ({n})', d, count=1); n += 1
    os.makedirs(d)
    with open(os.path.join(d, 'note.txt'), 'w', encoding='utf-8') as f:
        f.write(f'{text}\n\n{info.strip()[:2500] or 'Screen: ' + screen}\nVersion: {VERSION}\nComputer: {platform.platform()}\n')
    if image:
        with open(os.path.join(d, 'picture.png'), 'wb') as f: f.write(base64.b64decode(image.split(',')[-1]))
    if more.get('details'):
        with open(os.path.join(d, 'details.txt'), 'w', encoding='utf-8') as f: f.write(str(more['details'])[:60_000])
    if rest := {k: str(more[k])[:200] for k in ('kind', 'reply', 'no') if more.get(k)}:
        with open(os.path.join(d, 'more.json'), 'w', encoding='utf-8') as f: json.dump(rest, f)
    open(os.path.join(d, 'not sent yet'), 'w').close()
    return d

def pack(d):
    with open(os.path.join(d, 'note.txt'), encoding='utf-8') as f: q = {'text': f.read()}
    pic = os.path.join(d, 'picture.png')
    if os.path.exists(pic) and os.path.getsize(pic) < 660_000:
        with open(pic, 'rb') as f: q['image'] = base64.b64encode(f.read()).decode()
        if not q['image'].startswith(('/9j/', 'iVBOR')): q.pop('image')
    for n in ('more.json', 'details.txt'):
        try:
            with open(os.path.join(d, n), encoding='utf-8') as f: q.update(json.load(f) if n == 'more.json' else {'details': f.read()})
        except (OSError, ValueError): pass
    while q.get('details') and len(json.dumps(q)) > 900_000: q['details'] = q['details'][:len(q['details']) * 3 // 4]       # a server takes 920,000 letters at most. The end matters least.
    return q

def send_waiting(folder, *ways):
    """Tries each way for each note. Returns how many notes are still waiting."""
    global why, offline
    with _lock:
        left = 0; why = ''; offline = False; heard = False
        for n in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            flag = os.path.join(folder, n, 'not sent yet')
            if not os.path.exists(flag): continue
            for go in filter(None, ways):
                try: go(pack(os.path.join(folder, n))); os.remove(flag); break
                except (OSError, ValueError) as e: why = str(e); heard = heard or isinstance(e, urllib.error.HTTPError) or isinstance(e, ValueError) and 'could not be reached' not in why
            else: left += 1
        offline = left > 0 and not heard; return left
