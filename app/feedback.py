"""Keeps each note on this computer, then sends it to the person who makes this app."""
import os, re, json, time, base64, platform, threading, urllib.request, urllib.error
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

why = ''; offline = False                                  # what went wrong the last time, and whether nobody answered at all
def keep(folder, text, image, screen, info=''):
    d = os.path.join(folder, time.strftime('%Y-%m-%d %H.%M.%S')); n = 2
    while os.path.exists(d): d = re.sub(r'( \(\d+\))?$', f' ({n})', d, count=1); n += 1
    os.makedirs(d)
    with open(os.path.join(d, 'note.txt'), 'w', encoding='utf-8') as f:
        f.write(f'{text}\n\n{info.strip()[:2500] or 'Screen: ' + screen}\nVersion: {VERSION}\nComputer: {platform.platform()}\n')
    if image:
        with open(os.path.join(d, 'picture.png'), 'wb') as f: f.write(base64.b64decode(image.split(',')[-1]))
    open(os.path.join(d, 'not sent yet'), 'w').close()
    return d

def pack(d):
    with open(os.path.join(d, 'note.txt'), encoding='utf-8') as f: q = {'text': f.read()}
    pic = os.path.join(d, 'picture.png')
    if os.path.exists(pic) and os.path.getsize(pic) < 660_000:
        with open(pic, 'rb') as f: q['image'] = base64.b64encode(f.read()).decode()
        if not q['image'].startswith(('/9j/', 'iVBOR')): q.pop('image')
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
