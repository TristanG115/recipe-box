"""Recipe Box: a small local app. Runs only on this computer (127.0.0.1)."""
import os, sys, json, re, time, uuid, shutil, tempfile, threading, zipfile, subprocess, webbrowser, mimetypes, html, base64, io, hashlib, platform, zlib
import urllib.request, urllib.error
from datetime import date
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'lib')]
import rparser as P, scan as S, apart

import webimport as W, again as K, updater as U, feedback as F, family as Y, calories as C, folderhost as G, alarm as A, store, window as D
import net
from version import VERSION
net.ready()

PORT = int(os.environ.get('RECIPEBOX_PORT', 8737))
WEB = os.path.join(HERE, 'web')
# measures of other languages, as in app/web/translate.js. They never get an English s.
ABROAD = set(('ask|askar|barattoli|barattolo|barra|barras|blik|blikje|blikjes|blikken|bocal|bocaux|boks|bokser|bosje|bosjes|botte|bottes|branche|branches|brev|breve|bund|bundt|bundter|bunt|bunter|burk|'
              'burkar|bustina|bustine|cabeza|cabezas|caixa|caixas|caja|cajas|cartons|cda|cdas|cdita|cditas|cdta|cdtas|chili|chilo|chorrito|chorritos|colher de sopa|colheres de sopa|confezione|confezioni|'
              'cucchiai|cucchiaini|cucchiaino|cucchiaio|cucharada|cucharadas|cucharadita|cucharaditas|dente|dentes|diente|dientes|doos|dosen|dozen|eetlepel|eetlepels|el|eske|esker|fatia|fatias|fed|fedd|'
              'fetta|fette|fl oz|frasco|frascos|funt|funta|funty|g|gallone|gallonen|galloni|gallons|galon|galona|galones|galony|gambi|gambo|glas|glasburk|glasburkar|gousse|gousses|gr|grama|gramas|gramm|'
              'grammes|grammi|grammo|gramo|gramos|hode|hoder|hoved|hoveder|huvud|huvuden|kg|kilos|klyfta|klyftor|klype|klyper|knippa|knippor|knivspids|kop|kopf|kopje|kopjes|kopp|koppar|koppen|kopper|kostek|'
              'kostka|kostki|krm|krop|kroppen|krukke|krukker|kwart|kwarta|kwarty|l|lata|latas|lattina|lattine|libbra|libbre|libra|libras|litres|litri|litro|litros|livre|livres|lon|manojo|manojos|matsked|'
              'matskedar|mazzetti|mazzetto|mazzi|mazzo|messerspitze|ml|msk|msp|nypa|nypor|odrobin|odrobina|odrobiny|once|once liquide|onces|onces liquides|oncia|oncia liquida|onza|onzas|opakowania|'
              'opakowanie|pacchetti|pacchetto|packung|packungen|pacote|pacotes|pak|paket|pakete|pakje|pakjes|pakke|pakken|pakker|panetti|panetto|paquet|paquete|paquetes|paquets|pezzi|pezzo|pfund|pinta|'
              'pintas|pinte|pints|pinty|pitada|pitadas|pizca|pizcas|pizzichi|pizzico|plak|plakje|plakjes|plakken|plaster|plastra|plastry|pond|pose|poser|pote|potes|potten|prise|prisen|pund|puszek|puszka|'
              'puszki|quarti di gallone|quarto di gallone|quarts|quilo|quilos|rebanada|rebanadas|respingo|respingos|sachets|scatola|scatole|schachtel|schachteln|scheibe|scheiben|scheutje|scheutjes|skiva|'
              'skive|skiver|skivor|skvett|snufje|snufjes|sobre|sobres|spicchi|spicchio|spiseske|spiseskeer|spiseskefuld|spiseskje|spiseskjeer|spritzer|spruzzi|spruzzo|spsk|ss|st|staafje|staafjes|stang|'
              'stange|stangen|stengel|stengels|stenger|stilk|stilke|stilker|stk|stuk|stuks|stycken|szczypt|szczypta|szczypty|szklanek|szklanka|szklanki|szt|tablete|tabletes|tallo|tallos|talo|talos|tasse|'
              'tassen|tasses|taza|tazas|tazza|tazze|tbsp|teen|teentje|teentjes|tenen|teske|tesked|teskedar|teskeer|teskefuld|teskje|teskjeer|testa|teste|theelepel|theelepels|tl|torebek|torebka|torebki|'
              'trait|traits|tranche|tranches|ts|tsk|tsp|uncja|uncje|uncji|unidad|unidade|unidades|uns|unse|unser|unze|unzen|zakje|zakjes|zehe|zehen').split('|'))
foreign = lambda u: bool(u) and (not u.isascii() or u.endswith('.') or u.lower() in ABROAD)

def documents():
    """The real Documents folder, even when OneDrive has moved it."""
    if sys.platform == 'win32':
        import ctypes
        b = ctypes.create_unicode_buffer(520)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, b) == 0 and b.value: return b.value
    d = os.path.join(os.path.expanduser('~'), 'Documents')
    return d if os.path.isdir(d) else os.path.expanduser('~')
FIRST = os.environ.get('RECIPEBOX_DATA') or os.path.join(documents(), 'Recipe Box')      # where recipes go unless someone moves them
PLACE = FIRST + '.place' if os.environ.get('RECIPEBOX_DATA') else os.path.join(os.environ.get('APPDATA') or os.path.expanduser('~/.config'), 'Recipe Box', 'place.txt')
PROGRAM = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.dirname(HERE)
def place(d):
    """Points everything at the folder the recipes live in."""
    global DATA, MINE, APP, REC, OLD, DEL, BAK, SAVED, NOTES, HIST, PICS, ORIG, FOUND, SET, REJ, COOKS, FOODS, BOOKS, THEMES, LISTS, SHELF, FACTS
    DATA = d; MINE, APP = os.path.join(d, 'My Recipes'), os.path.join(d, 'App data')         # one to look in, one to leave alone
    REC, OLD, DEL, BAK, SAVED, NOTES, HIST, PICS, ORIG = (os.path.join(APP, x) for x in ('recipes', 'earlier versions', 'deleted', 'backups', 'old files', 'feedback', 'history', 'pictures', 'originals'))
    FOUND, SET, REJ, COOKS, FOODS = (os.path.join(APP, x) for x in ('search results.json', 'settings.json', 'rejected.json', 'times made.json', 'foods looked up.json'))
    BOOKS, THEMES = os.path.join(APP, 'cookbooks.json'), os.path.join(APP, 'themes.json'); LISTS, SHELF = os.path.join(APP, 'shopping.json'), os.path.join(APP, 'shelf.json'); FACTS = os.path.join(APP, 'nutrition looked up.json')
def chosen():
    try:
        with open(PLACE, encoding='utf-8') as f: return f.read().strip()
    except OSError: return ''
def choose(d):
    if d == FIRST:
        if os.path.exists(PLACE): os.remove(PLACE)
    else:
        os.makedirs(os.path.dirname(PLACE), exist_ok=True)
        with open(PLACE + '.tmp', 'w', encoding='utf-8') as f: f.write(d)
        os.replace(PLACE + '.tmp', PLACE)
    place(d)
place(chosen() or FIRST)
lost = False                                               # the recipes were moved to a drive that is not here now
moving = False; active = 0
lock = threading.RLock(); idle = 0; job = None

def jload(p, d=None):
    try:
        with open(p, encoding='utf-8') as f: return json.load(f)
    except ValueError:                                     # damaged, for example by a failing drive. Keep what is left of it before anything is written over it
        try: os.path.exists(p + '.damaged') or shutil.copyfile(p, p + '.damaged')
        except OSError: pass
        return d
    except OSError: return d
def swap(a, b):
    """Windows refuses to move a file while something reads it, such as the list or a virus scanner. That takes a moment, so try again."""
    for n in range(40):
        try: return os.replace(a, b)
        except PermissionError:
            if n == 39: raise
            time.sleep(.05)
def jsave(p, o):
    t = p + '.tmp'
    with open(t, 'w', encoding='utf-8') as f: json.dump(o, f, indent=1, ensure_ascii=False); f.flush(); os.fsync(f.fileno())      # really on the drive before it takes the place of the old one
    swap(t, p)
def rid(s):
    if not re.fullmatch(r'[a-z0-9]{6,40}', s or ''): raise ValueError('Bad recipe id')
    return s

OURS = ('recipes', 'history', 'deleted', 'earlier versions', 'pictures', 'old files')      # folders that hold something a person made
KEPT = ('times made.json', 'cookbooks.json', 'themes.json', 'shopping.json', 'shelf.json')
def before_update():
    """The first time a new version runs, and before it changes anything: a full copy of what the old one left. The newest five stay."""
    home = APP if os.path.isdir(APP) else DATA             # the first version kept everything one folder higher
    was = str((jload(os.path.join(home, 'settings.json'), {}) or {}).get('ran') or 'an earlier version')
    if was == VERSION or not os.path.isdir(os.path.join(home, 'recipes')): return ''
    F = [os.path.join(b, n) for d in OURS for b, _, N in os.walk(os.path.join(home, d)) for n in N if not n.endswith('.tmp')] + [os.path.join(home, n) for n in KEPT if os.path.exists(os.path.join(home, n))]
    if not F: return ''
    b = os.path.join(home, 'backups'); os.makedirs(b, exist_ok=True); z = os.path.join(b, f'before {VERSION}, from {re.sub("[^0-9a-z. ]", "", was)[:20]}.zip')
    if os.path.exists(z): z = f'{z[:-4]}, {time.strftime("%Y-%m-%d %H.%M.%S")}.zip'      # an earlier try, or someone went back: that copy stays too
    with zipfile.ZipFile(z + '.tmp', 'w', zipfile.ZIP_DEFLATED) as o:
        for f in F: o.write(f, os.path.relpath(f, home).replace(os.sep, '/'), zipfile.ZIP_STORED if f.endswith('.jpg') else None)
    with zipfile.ZipFile(z + '.tmp') as o:
        if o.testzip(): raise OSError('The copy could not be read back.')
    os.replace(z + '.tmp', z)
    for x in sorted((os.path.join(b, x) for x in os.listdir(b) if x.startswith('before ') and x.endswith('.zip')), key=os.path.getmtime)[:-5]: os.remove(x)
    return z
def after_update(z):
    """Compares with that copy, and puts back any recipe or picture that is missing or cannot be read."""
    n = 0; name = os.path.basename(z)
    with zipfile.ZipFile(os.path.join(BAK, name)) as o:
        for x in o.namelist():
            d, _, f = x.partition('/')
            if d not in OURS and x not in KEPT: continue
            p = os.path.join(APP, *x.split('/')); there = os.path.exists(p) or d == 'recipes' and os.path.exists(os.path.join(DEL, f)) or d == 'deleted' and os.path.exists(os.path.join(REC, f))
            if there and (not p.endswith('.json') or not os.path.exists(p) or jload(p) is not None): continue
            old = o.read(x)
            if there:
                try: json.loads(old)
                except ValueError: continue                # it was already damaged before
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p + '.tmp', 'wb') as g: g.write(old)
            os.replace(p + '.tmp', p); n += 1
    if n:
        with open(os.path.join(APP, 'problem.txt'), 'a', encoding='utf-8') as g: g.write(f'{time.ctime()}\nThe update to {VERSION} had lost {n} files. They were put back from {name}.\n')
    return n
def setup():
    if os.path.isdir(os.path.join(DATA, 'recipes')) and not os.path.isdir(APP):   # tidy the first version's layout
        os.makedirs(APP)
        for n in ('recipes', 'earlier versions', 'deleted', 'backups', 'old files', 'search results.json', 'settings.json', 'rejected.json'):
            if os.path.exists(os.path.join(DATA, n)): os.replace(os.path.join(DATA, n), os.path.join(APP, n))
    first = not os.path.isdir(REC)
    for d in (REC, OLD, DEL, BAK, SAVED, NOTES, HIST, PICS, ORIG, MINE): os.makedirs(d, exist_ok=True)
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
            if os.path.exists(BOOKS): z.write(BOOKS, 'books/cookbooks.json')
            if os.path.exists(THEMES): z.write(THEMES, 'themes/themes.json')
        os.replace(t, b)
        trim(BAK)
    to = option().get('backupTo')
    if to and os.path.exists(b):
        try:
            d = os.path.join(to, 'Recipe Box backups'); os.makedirs(d, exist_ok=True); shutil.copy2(b, os.path.join(d, n)); trim(d)
            if os.listdir(PICS) or os.listdir(ORIG): everything(os.path.join(d, 'Everything, with pictures.zip'))
            option(backupError='', backupLast=int(time.time()))
        except OSError: option(backupError='The second backup could not be saved. Is that drive plugged in?')
def everything(to):
    """One file with every recipe, its history and its pictures. Bring in recipes from a file reads it back."""
    with zipfile.ZipFile(to + '.tmp' if isinstance(to, str) else to, 'w', zipfile.ZIP_DEFLATED) as z:
        for d, k in ((REC, 'recipes/'), (HIST, 'history/')):
            for f in os.listdir(d):
                if f.endswith('.json'): z.write(os.path.join(d, f), k + f)
        for f in os.listdir(PICS):
            if f.endswith('.jpg'): z.write(os.path.join(PICS, f), 'pictures/' + f, zipfile.ZIP_STORED)
        for f in os.listdir(ORIG):
            if not f.endswith('.tmp'): z.write(os.path.join(ORIG, f), 'originals/' + f)
        if os.path.exists(COOKS): z.write(COOKS, 'log/times made.json')
        if os.path.exists(BOOKS): z.write(BOOKS, 'books/cookbooks.json')
        if os.path.exists(THEMES): z.write(THEMES, 'themes/themes.json')
    if isinstance(to, str): os.replace(to + '.tmp', to)
def trim(d):
    for f in sorted(x for x in os.listdir(d) if re.fullmatch(r'recipes \d{4}-\d\d-\d\d\.zip', x))[:-30]: os.remove(os.path.join(d, f))
def backup_places():
    out = [{'path': p, 'name': 'OneDrive'} for p in {os.environ.get('OneDrive') or os.environ.get('OneDriveConsumer')} if p and os.path.isdir(p)]
    here = os.path.splitdrive(os.path.abspath(DATA))[0].lower()
    return out + [{'path': d['path'], 'name': f"{d['name']} ({d['path']})"} for d in S.drives() if d['kind'] in ('Hard drive', 'USB or removable', 'Network drive', 'Folder') and (sys.platform != 'win32' or os.path.splitdrive(d['path'])[0].lower() != here)]

def picture(id):
    """A picture as base64 text, which is also how it travels."""
    try:
        with open(os.path.join(PICS, id + '.jpg'), 'rb') as f: return base64.b64encode(f.read()).decode()
    except OSError: return ''
def add_picture(text, id=''):
    """Only JPEG. Its name is a fingerprint of what is inside, so the same picture is kept once."""
    got = hashlib.sha256(text.encode()).hexdigest()[:32]
    if not text.startswith('/9j/') or len(text) > 900_000 or not re.fullmatch(r'[A-Za-z0-9+/]+={0,2}', text) or (id and id != got): raise ValueError('That picture could not be read.')
    p = os.path.join(PICS, got + '.jpg')
    if not os.path.exists(p):
        with open(p + '.tmp', 'wb') as f: f.write(base64.b64decode(text))
        os.replace(p + '.tmp', p)
    return got

def files_in(root): return [os.path.relpath(os.path.join(d, f), root) for d, _, F1 in os.walk(root) for f in F1]
def digest(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        while c := f.read(1 << 20): h.update(c)
    return h.digest()
def move(to):
    """Moves all the recipes to another folder. Nothing is removed from the old place until every file in the new one has been checked."""
    global moving
    to = os.path.abspath((to or '').strip().strip('"')); old = DATA; low = lambda p: os.path.normcase(os.path.abspath(p)) + os.sep
    new = to if os.path.basename(to).lower() == 'recipe box' else os.path.join(to, 'Recipe Box')
    if not os.path.isdir(to): raise ValueError('That folder was not found.')
    if low(new) == low(old): raise ValueError('Your recipes are already there.')
    if low(new).startswith(low(old)) or low(new).startswith(low(PROGRAM)): raise ValueError('Choose a folder outside the Recipe Box folders.')
    if os.path.isdir(new) and os.listdir(new): raise ValueError('There is already a Recipe Box folder there with something in it. Choose another place.')
    if job and job.running: raise ValueError('Recipe Box is still looking for old recipes. Stop that first, or wait until it is done.')
    if not Y._lock.acquire(timeout=60): raise ValueError('Your families are being updated. Try again in a minute.')
    moving = True; tmp = new + ' (moving)'
    try:
        for _ in range(100):
            if active <= 1: break
            time.sleep(.1)
        with lock:
            L = files_in(old)
            try:
                if shutil.disk_usage(to).free < sum(os.path.getsize(os.path.join(old, f)) for f in L) + 20_000_000: raise ValueError('There is not enough room there.')
                if os.path.isdir(tmp): shutil.rmtree(tmp)  # left by a move that was cut off
                shutil.copytree(old, tmp)
                if any(digest(os.path.join(old, f)) != digest(os.path.join(tmp, f)) for f in L): raise OSError
                if os.path.isdir(new): os.rmdir(new)
                os.replace(tmp, new); choose(new)
            except OSError:
                shutil.rmtree(tmp, ignore_errors=True); raise ValueError('Your recipes could not be copied there, so nothing was moved. Check that you can save files in that folder.')
            left = 0
            for f in L:                                    # only what was checked is removed
                try: os.remove(os.path.join(old, f))
                except OSError: left += 1
            for d, _, _ in os.walk(old, topdown=False):
                try: os.rmdir(d)
                except OSError: pass
            global families
            families = []; open_families()
    finally: moving = False; Y._lock.release()
    return {'mine': MINE, 'left': old if left else ''}

def find_again():
    """A flash drive can come back under another letter."""
    rest = os.path.splitdrive(DATA)[1]
    for d in [DATA] + [os.path.join(d['path'], rest.lstrip('\\/')) for d in S.drives() if sys.platform == 'win32']:
        if os.path.isdir(os.path.join(d, 'App data', 'recipes')): return d
    return ''
def lost_do(q):
    global lost
    if q['do'] == 'again': d = find_again()
    elif q['do'] == 'use': d = next((x for x in (q['path'], os.path.join(q['path'], 'Recipe Box')) if os.path.isdir(os.path.join(x, 'App data', 'recipes'))), '')
    else: d = FIRST
    if not d: raise ValueError('Your recipes are not there. Check that the drive is plugged in.' if q['do'] == 'again' else 'There are no Recipe Box recipes in that folder.')
    choose(d); lost = False; start(); return {}
def folders(p):
    """For choosing a folder inside the app."""
    if not p:
        seen = set(); L = [{'name': 'Documents', 'path': documents()}, {'name': 'Desktop', 'path': os.path.join(os.path.expanduser('~'), 'Desktop')}] + G.places() + [{'name': f"{d['name']} ({d['path']})", 'path': d['path']} for d in S.drives() if d['kind'] != 'CD or DVD']
        return {'path': '', 'up': None, 'folders': [x for x in L if os.path.isdir(x['path']) and not (x['path'].lower() in seen or seen.add(x['path'].lower()))]}
    p = os.path.abspath(p)
    try: L = sorted((e.name for e in os.scandir(p) if e.is_dir() and not e.name.startswith(('.', '$')) and not (sys.platform == 'win32' and e.stat(follow_symlinks=False).st_file_attributes & 6)), key=str.lower)
    except OSError: raise ValueError('That folder could not be opened.')
    up = os.path.dirname(p); return {'path': p, 'up': '' if up == p else up, 'folders': [{'name': n, 'path': os.path.join(p, n)} for n in L[:2000]]}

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
    li = lambda x: ' '.join(v for v in (x.get('amount'), x.get('unit') if foreign(x.get('unit')) else P.plural(x.get('unit'), x.get('amount')), x.get('item')) if v)
    body = ''.join(f'<li>{e(li(x))}</li>' for x in r.get('ingredients', []) if x.get('item'))
    off = r.get('hide') or {}; get = lambda k, o=None: '' if off.get(o or k) else (r.get(k) or '')
    top = ''.join(f'<p dir="auto" style="white-space:pre-wrap">{e(x)}</p>' for x in ('. '.join(v for v in (get('servings') and 'Makes ' + get('servings'), get('time') and 'Takes ' + get('time')) if v), get('intro')) if x)
    steps = ''.join(f'<p dir="auto">{e(x)}</p>' for x in r.get('steps', []) if x.strip())
    pics = '' if off.get('pics') else ''.join(f'<img src="data:image/jpeg;base64,{t}" style="max-width:100%;max-height:420px;display:block;margin:12px 0">' for t in (picture(p['id']) for p in Y.tidy(r)['pics']) if t)
    with open(os.path.join(MINE, n), 'w', encoding='utf-8') as f:
        f.write(f'<!doctype html><meta charset="utf-8"><title>{e(r.get("title") or "")}</title><style>body{{font:18px/1.5 Arial,sans-serif;max-width:800px;margin:40px auto;padding:0 20px}}h1{{color:#3f5a1f}}ul{{color:#3f5a1f;font:italic 20px/1.5 Garamond,Georgia,serif;padding-left:20px}}</style>'
                f'<h1 dir="auto">{e(r.get("title") or "")}</h1>{pics}{top}<ul dir="auto">{body}</ul>{steps}<p dir="auto" style="white-space:pre-wrap">{e(get("notes"))}</p>')
    r['file'] = n
def recipes():
    out = [jload(os.path.join(REC, f)) for f in os.listdir(REC) if f.endswith('.json')]
    return sorted((r for r in out if r), key=lambda r: r['title'].lower())
CORE = ('title', 'intro', 'servings', 'time', 'ingredients', 'steps', 'notes')
def stamp(t=None): return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t or time.time()))
def log(id): return jload(os.path.join(HIST, id + '.json'), []) or []
def note_change(old, r, session, why, clash=False):
    """One history entry per sitting. Typing more in the same sitting updates that entry."""
    E = log(r['id']); now = Y.body(r); me = (option().get('me') or '').strip()
    if not E and old:                                      # start with whatever is known from before
        for f in sorted(x for x in os.listdir(OLD) if x.startswith(r['id'] + ' ')):
            o = jload(os.path.join(OLD, f))
            if o and (not E or E[-1]['data'] != Y.body(o)): E.append({'at': stamp(o.get('changed')), 'by': '', 'why': '', 'data': Y.body(o)})
        if not E or E[-1]['data'] != Y.body(old): E.append({'at': stamp(old.get('changed')), 'by': '', 'why': '', 'data': Y.body(old)})
    if clash and E[-1]['data'] != Y.body(old): E.append({'at': stamp(old.get('changed')), 'by': '', 'why': '', 'data': Y.body(old)})      # saved somewhere else and about to be replaced, so keep it here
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
def book(q):
    """A cookbook: which recipes are in it, how it looks, and what has been printed."""
    with lock:
        L = jload(BOOKS, []) or []; id = rid(q['id'] if q.get('delete') else q['book']['id']); out = [b for b in L if b['id'] != id]
        if not q.get('delete'):
            b = {k: q['book'].get(k) for k in ('id', 'name', 'title', 'sub', 'style', 'both', 'parts', 'local', 'fams', 'mode', 'ids', 'sent', 'next', 'at', 'cover', 'toc', 'pic')}
            n = next((n for n, x in enumerate(L) if x['id'] == id), len(L)); out.insert(n, b)
        jsave(BOOKS, out); return {}
def keep_list(q):
    with lock: jsave(LISTS, [{'id': 'shopping01', 'items': q['items'][:500]}]); return {}
def nutrition(q):
    """What is in 100 grams of each food. From this computer if it was asked before, or else from a family's server, which keeps every answer too."""
    key = lambda f: f"{f['q']}|{int(float(f['kcal']) + .5)}"; seen = jload(FACTS, {}) or {}; t = time.time(); wait = False
    good = lambda k: k in seen and t - seen[k]['t'] < (180 if seen[k]['f'] else 14) * 86400
    need = [{'q': str(f['q'])[:80], 'kcal': f['kcal']} for f in q['foods'][:40] if not good(key(f))]
    if need and option().get('lookup', True):
        f = next((f for f in families if not conf(f.id).get('folder') and conf(f.id).get('server', 0) >= 7), None); host = '' if f else F.maker()
        if not f and not host: raise ValueError('Nutrition comes from a family server, and none could be reached. Try again later.')
        try:
            d = f.ask('/v2/nutrition', {'foods': need}) if f else Y.call(host, '/v2/open/nutrition', {'foods': need}); wait = bool(d.get('wait'))
            for a, b in zip(need, d['facts']):
                if b is None or 'n' in b: seen[key(a)] = {'t': t, 'f': b and {'name': str(b['name'])[:120], 'n': {str(k)[:6]: v for k, v in b['n'].items() if isinstance(v, (int, float))}}}
            with lock: jsave(FACTS, {**(jload(FACTS, {}) or {}), **seen})
        except ValueError:
            if len(need) == len(q['foods'][:40]): raise
            wait = True                                    # what is known is better than nothing
    return {'facts': {key(f): seen[key(f)]['f'] for f in q['foods'][:40] if key(f) in seen}, 'wait': wait}
KINDS = {'book': 'BOOKS', 'theme': 'THEMES', 'list': 'LISTS'}
def things(): return {f"{k}/{x['id']}": x for k, p in KINDS.items() for x in jload(globals()[p], []) or [] if isinstance(x, dict) and x.get('id')}
def put_thing(key, data):
    """A cookbook, style or list that this person changed on another of their devices."""
    kind, id = key.split('/'); p = globals()[KINDS[kind]]
    with lock:
        L = jload(p, []) or []; n = next((n for n, x in enumerate(L) if x.get('id') == id), len(L))
        L[n:n + 1] = [] if data is None else [{**data, 'id': id}]; jsave(p, L)
def thing_pics(d):
    """The pictures a style uses."""
    if not isinstance(d, dict): return []
    L = [i.get('v') for i in d.get('items') or [] if isinstance(i, dict) and i.get('k') == 'p'] + [(d.get('back') or {}).get('id') if isinstance(d.get('back'), dict) else None]
    return list(dict.fromkeys(x for x in L if re.fullmatch(r'[0-9a-f]{32}', str(x))))[:30]
def homes(): return [c['id'] for c in confs() if not c.get('folder')]
def all_themes():
    o = jload(SHELF, {}) or {}; it = o.get('items') or {}; mine = [{**t, 'share': (it.get('theme/' + t['id']) or {}).get('share') or []} for t in jload(THEMES, []) or []]; have = {t['id'] for t in mine}; fams = {c['id']: c['name'] for c in confs()}
    return mine + [{**x['data'], 'from': fams[f], 'by': x['by']} for f, T in (o.get('others') or {}).items() if f in fams for k, x in T.items() if x['data'].get('id') not in have]
def share_theme(q):
    with lock:
        o = jload(SHELF, {}) or {}; i = o.setdefault('items', {}).setdefault('theme/' + q['id'], {'home': next(iter(homes()), ''), 'sent': {}, 'share': []}); i['share'] = [f for f in i['share'] if f != q['family']] + ([q['family']] if q['on'] else []); jsave(SHELF, o)
    sync(); return {}
def theme(q):
    """A style someone made. The page checks everything in it before drawing it."""
    with lock:
        L = jload(THEMES, []) or []; id = str(q['id'] if q.get('delete') else q['theme']['id'])
        if not re.fullmatch(r'my[a-z0-9]{6,20}', id): raise KeyError(id)
        n = next((n for n, x in enumerate(L) if x['id'] == id), len(L)); L[n:n + 1] = [] if q.get('delete') else [q['theme']]
        if len(json.dumps(L)) > 20_000_000: raise ValueError('That is more drawings than Recipe Box can keep. Remove a style you no longer use.')
        jsave(THEMES, L); return {}
def peek(link):
    """The name of the family an invitation is for, from the page the link opens."""
    m = re.search(r'(https://[a-z0-9.-]+\.[a-z]+|http://127\.0\.0\.1:\d+)/join/[A-Za-z0-9_-]{12,200}', link or '', re.I)
    if not m: return {'name': ''}
    try:
        with urllib.request.urlopen(urllib.request.Request(m[0], headers={'User-Agent': 'RecipeBox/' + VERSION}), timeout=8) as f: h = re.search(r'<h1>Join (.*?)</h1>', f.read(30000).decode('utf-8', 'replace'))
    except OSError: return {'name': ''}
    return {'name': html.unescape(h[1])[:60] if h else ''}
def today(): d = date.today(); return f'{d:%B} {d.day}, {d.year}'
def my_id():
    """The number of the person who uses this computer. A family's server may know them by another one already, and then that one counts."""
    p = next((c['person'] for c in confs() if c.get('person')), '') or option().get('pid') or ''
    return p if Y.ID.fullmatch(p) else option(pid=uuid.uuid4().hex[:16])['pid']
def new_name(n):
    """The same name everywhere. Each family has to be free of it, and nothing changes if one is not."""
    n = re.sub(r'\s+', ' ', n or '').strip()[:60]
    if not n: raise ValueError('Type your name first, so everyone can see who wrote what.')
    done = []
    for f in families:
        c = conf(f.id)
        if c.get('folder') or c.get('me') == n or not c.get('person'): continue
        try: f.ask('/v2/people/me', {'name': n}); done.append((f, c.get('me')))
        except ValueError:
            for g, old in done: g.ask('/v2/people/me', {'name': old})
            raise
    for f, _ in done: change(f.id, me=n)
    return n
WHO = {}                                                       # the window that saved each recipe last
def save(r, by_hand=False):
    """by_hand: a person changed it on screen, so note who and when."""
    r['id'] = rid(r.get('id') or uuid.uuid4().hex[:12]); p = os.path.join(REC, r['id'] + '.json'); noted = logged = False
    session, why = str(r.pop('session', '') or 'x')[:40], str(r.pop('why', '') or '').strip()[:500]
    if not isinstance(r.get('title'), str) or not isinstance(r.get('ingredients'), list) or not isinstance(r.get('steps'), list): raise ValueError('That is not a recipe.')
    with lock:
        old = jload(p); clash = bool(by_hand and old and r.get('changed') and r['changed'] != old.get('changed') and WHO.get(r['id']) != session); WHO[r['id']] = session if by_hand else ''
        if by_hand:
            for k in ('online', 'fams', 'by', 'at', 'rev', 'family', 'private'): r.pop(k, None)
            r['families'] = (old or {}).get('families') or {f.id: f.base(r['id']) for f in families if f.base(r['id'])}
            r['created'] = (old or {}).get('created') or (0 if r['families'] else int(time.time()))
            if not isinstance(r.get('to'), list): r['to'] = old['to'] if old and isinstance(old.get('to'), list) else list(r['families']) or default_to()
            r['to'] = [x for x in r['to'] if x in {f.id for f in families}]
            was = old or online(r['id']); o = option(); me = (o.get('me') or '').strip()
            if not was and me and not r.get('wrote'): r['wrote'], r['wid'] = me, my_id()                       # who wrote it down here. "author" is whose recipe it is
            if was and o.get('track', True) and (time.time() - r['created'] > 43200 or ((log(r['id']) or [{}])[0].get('by') or (o.get('me') or '').strip()) != (o.get('me') or '').strip()) and any(Y.shared(was)[k] != Y.shared(r)[k] for k in CORE):
                r['updated'] = today(); noted = True; me = (o.get('me') or '').strip()
                if me:
                    E = [e for e in r.get('editors') or [] if isinstance(e, dict)]; hit = next((e for e in E if e.get('id') == my_id() or (e.get('name') or '').lower() == me.lower()), None)
                    if hit: hit.update(name=me, date=today(), id=my_id())
                    else: E.append({'name': me, 'date': today(), 'id': my_id()})
                    r['editors'] = E
        if by_hand: logged = note_change(old or online(r['id']), r, session, why, clash)
        if old:                                            # keep one earlier copy per day
            o = os.path.join(OLD, f"{r['id']} {date.today()}.json")
            if not os.path.exists(o): shutil.copy2(p, o)
        if old and old.get('orig') and not r.get('orig'): r['orig'] = old['orig']      # it may have been added while this recipe was open
        r['file'] = (old or {}).get('file', ''); readable(r)
        r['changed'] = round(time.time(), 3); jsave(p, r)
    return {**r, 'noted': noted, 'logged': logged, 'clash': clash}

def unpacked(page):
    """A page that came packed from the family server. Never more than 20 MB, whatever it says."""
    d = zlib.decompressobj(31); return d.decompress(base64.b64decode(page), 20_000_000).decode('utf-8', 'replace')

def deleted():
    L = [(jload(os.path.join(DEL, f)), os.path.getmtime(os.path.join(DEL, f))) for f in os.listdir(DEL) if f.endswith('.json')]
    return [{'id': r['id'], 'title': r.get('title') or '', 'at': int(t)} for r, t in sorted((x for x in L if isinstance(x[0], dict) and x[0].get('id')), key=lambda x: -x[1])]

families = []
def unreached(q):
    """Joining did not work because the server was not reached. The maker of the app hears why, without the link or a name. If this program cannot send it, the page tries: it connects the way the browser does."""
    if not option().get('missed', True): return {'off': True}
    host = re.match(r'https://[a-z0-9.-]+|http://127\.0\.0\.1:\d+', str(q.get('host') or ''), re.I); host = host[0] if host else F.maker() or ''
    way = net.look(host) if host else 'No address is known'
    d = F.keep(NOTES, 'Recipe Box could not join a family. It sent this by itself.\n\n' + F.tidy(str(q.get('why') or ''))[:400] + '\n\n' + way, None, 'Join a family', more={'details': way + '\n\n' + F.about(DATA, os.path.join(APP, 'problem.txt'), len(recipes()), DATA != FIRST, Y.state['last'])})
    note = F.pack(d); go = F.straight('', '')
    os.remove(os.path.join(d, 'not sent yet'))             # notes that wait go out later with a name, and this one never has one
    try:
        if go: go(note); return {'sent': True}
    except (OSError, ValueError): pass
    return {'sent': False, 'to': F.maker() or host, 'note': note}
def by_family(can='feedback', path='/v2/feedback'):
    """Asks the first family whose server can do this."""
    f = next((f for f in families if next((c for c in confs() if c['id'] == f.id), {}).get(can)), None); return f and (lambda q: f.ask(path, q))
def send_notes():
    f = next(iter(confs()), {}); return F.send_waiting(NOTES, F.straight(f.get('me') or option().get('me') or '', f.get('name') or ''), by_family())
def confs(): return option().get('families') or []
def conf(id): return next((c for c in confs() if c['id'] == id), {})
def change(id, **new):
    with lock: option(families=[{**c, **new} if c['id'] == id else c for c in confs()])
def default_to(): return [c['id'] for c in confs() if c.get('auto', True)]
def online(id): return next((f.box['recipes'][id]['data'] for f in families if id in f.box['recipes']), None)
class Env:
    load = staticmethod(lambda: recipes()); save = staticmethod(lambda r: save(r)); new_id = staticmethod(lambda: uuid.uuid4().hex[:12])
    conf = staticmethod(conf); change = staticmethod(change); reasons = staticmethod(reasons); sent = staticmethod(sent); cooks = staticmethod(cooks); save_cooks = staticmethod(save_cooks); shelf = staticmethod(lambda: jload(SHELF, {}) or {}); save_shelf = staticmethod(lambda o: jsave(SHELF, o)); things = staticmethod(things); put_thing = staticmethod(put_thing); thing_pics = staticmethod(thing_pics); homes = staticmethod(homes); picture = staticmethod(picture); add_picture = staticmethod(add_picture)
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
    c = G.create(q['parent'], name, me) if q.get('parent') else G.join(q['folder'], me) if q.get('folder') else q['made'] if q.get('made') else Y.accept(q.get('link'), me, name, {c['host']: c['key'] for c in confs() if c.get('host') and not c.get('device')}, my_id())
    if any(x['id'] == c['id'] for x in confs()): raise ValueError('You are already in that family.')
    first = not confs()
    with lock:
        for r in recipes():
            to = r.get('to') if isinstance(r.get('to'), list) else []
            want = q.get('all') and not r.get('private') and not (isinstance(r.get('to'), list) and not to and not first)
            save({**r, 'to': to + [c['id']] if want else to})
        option(families=confs() + [c], me=c['me'] if c.get('device') else option().get('me') or c['me'], rejoin=False)       # connected as someone who is already in: then this computer uses their name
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
            'families': [{**{k: C1[f.id].get(k) for k in ('id', 'name', 'role', 'admin', 'me', 'creator', 'folder', 'closing', 'paused', 'mail', 'lock', 'ai', 'translate', 'person', 'people', 'asks', 'home', 'server')}, 'stale': stale(C1[f.id]), 'old': not C1[f.id].get('folder') and C1[f.id].get('server', Y.SERVER) < 3, 'web': not C1[f.id].get('folder') and C1[f.id].get('server', 0) >= 5, 'shelf': not C1[f.id].get('folder') and C1[f.id].get('server', 0) >= 6, 'noWeb': not C1[f.id].get('folder') and C1[f.id].get('server', Y.SERVER) < 5, 'noPics': not C1[f.id].get('folder') and C1[f.id].get('server', Y.SERVER) < 4, 'trash': [{'id': i, **x} for i, x in (f.box.get('trash') or {}).items()], 'auto': C1[f.id].get('auto', True), 'error': f.error, 'recipes': len(f.box['recipes'])} for f in families]}
def stale(c):
    """Whether the server of the person who runs it stopped getting new versions. It has three days for that."""
    n = U.news(); num = lambda v: [int(x) for x in re.findall(r'\d+', v or '0')]
    return bool(c.get('admin') and not c.get('folder') and 'ver' in c and num(c['ver']) < num(VERSION) and n and n[0]['date'] and (date.today() - date.fromisoformat(n[0]['date'])).days >= 3)
def family_do(q):
    f = next((f for f in families if f.id == q.get('family')), None)
    if not f: raise ValueError('You are not in that family.')
    do = q['do']; host = conf(f.id).get('host', '')
    if do == 'people': return f.ask('/v2/people')
    if do in ('invite', 'start'): d = f.ask('/v2/invites', {'kind': 'start' if do == 'start' else 'join'}); return {'link': f"{host}/{'start' if do == 'start' else 'join'}/{d['code']}", 'until': d['until']}
    if do == 'code':
        d = f.ask('/v2/devices', {'easy': True}) if q.get('me') else f.ask('/v2/invites', {'kind': 'join', 'easy': True})
        if len(d['code']) > 8: raise ValueError('The server of this family is too old for codes. Use the link for now.')
        return {'code': d['code'][:4] + '-' + d['code'][4:], 'until': d['until']}
    if do == 'mail': return f.ask('/v2/invites/mail', {'code': q['link'].rsplit('/', 1)[-1], 'email': q['email']})
    if do == 'answer': return f.ask('/v2/asks/answer', {'id': q['id'], 'yes': q.get('yes') is True})
    if do in ('trash', 'restore'): d = f.ask(f"/v2/recipes/{rid(q['id'])}/{do}", {}); f.bin(); return d
    if do in ('close', 'keep'): d = f.ask('/v2/' + do, {'name': q.get('name', '')}); change(f.id, closing=d.get('until', '')); return d
    if do == 'admin': return admin(f, q)
    if do in ('device', 'devices', 'deviceoff'):           # a phone signs in to every family on the same server at once
        G1 = [x for x in families if conf(x.id).get('host') == host and conf(x.id).get('server', Y.SERVER) >= 5]
        if do == 'device': C2 = [x.ask('/v2/devices', {}) for x in G1]; return {'link': f"{host}/app/#device={'.'.join(c['code'] for c in C2)}", 'until': C2[0]['until'], 'names': [conf(x.id)['name'] for x in G1]}
        if do == 'devices': return {'devices': list({d['grp']: d for x in G1 for d in x.ask('/v2/devices')['devices']}.values())}
        for x in G1: x.ask('/v2/devices/remove', {'group': q['who']})
        return {}
    if do in ('remove', 'owner', 'creator'): return f.ask('/v2/people/' + do, {'id': q['who']})
    if do == 'cancel': return f.ask('/v2/invites/cancel', {'id': q['who']})
    if do == 'name': f.ask('/v2/name', {'name': q['name']}); change(f.id, name=q['name'][:60]); return {}
    if do == 'auto': change(f.id, auto=bool(q['on'])); return {}
    if do == 'leave': leave(f.id); return {}
    raise KeyError(do)
_admin = {}                                                # only ever in memory, and gone after 10 minutes
def admin(f, q):
    if q['act'] == 'login': d = f.ask('/v2/admin/login', {'code': q.get('code', '')}); _admin[f.id] = d['session']; return {'until': d['until']}
    body = None if q['act'] in ('families', 'overview') else {'family': q.get('which', ''), **{k: q[k] for k in ('on', 'name', 'most') if k in q}}
    if q['act'] not in ('families', 'overview', 'open', 'people', 'pause', 'invite', 'keep', 'close'): raise KeyError(q['act'])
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
        d = Y.tidy_cook({**(was or {}), **{k: q[k] for k in ('date', 'stars', 'note', 'deleted', 'pics') if k in q}}); r = jload(os.path.join(REC, rid(q['recipe']) + '.json')) or online(q['recipe'])
        if not was and r: d['ver'] = Y.body_mark(r)
        new = {'id': id, 'recipe': q['recipe'], 'by': option().get('me') or '', 'mine': True, 'sent': (was or {}).get('sent') or {}, **d}
        save_cooks([c for c in L if c['id'] != id] + [new]); return new
def calories(q):
    o = option(); return C.estimate({**Y.tidy(q['recipe']), 'cal': Y.tidy(q['recipe'])['cal']}, C.Finder(FOODS, o.get('foodKey', ''), o.get('lookup', True)))

def bring_in(raw, name):
    """Recipes from a file this app saved, or from one of its backups."""
    got = []; past = {}; kept = {}
    try:
        if raw[:2] == b'PK':
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                for i in z.infolist()[:20000]:
                    if re.fullmatch(r'pictures/[0-9a-f]{32}\.jpg', i.filename) and i.file_size < 700_000:
                        add_picture(base64.b64encode(z.read(i)).decode(), i.filename[9:-4]); continue
                    if i.filename.startswith('originals/'):
                        if i.filename == 'originals/list.json': kept = json.loads(z.read(i))
                        elif KEPT_NAME.fullmatch(i.filename[10:]) and i.file_size <= ORIGINAL and not os.path.exists(os.path.join(ORIG, i.filename[10:])):
                            with open(os.path.join(ORIG, i.filename[10:]), 'wb') as g: g.write(z.read(i))
                        continue
                    if not i.filename.endswith('.json') or i.file_size > 5_000_000: continue
                    if i.filename.startswith('books/'):
                        for b in json.loads(z.read(i)):
                            if isinstance(b, dict) and re.fullmatch(r'[a-z0-9]{6,40}', str(b.get('id'))) and b['id'] not in {x['id'] for x in jload(BOOKS, []) or []}: book({'book': b})
                    elif i.filename.startswith('themes/'):
                        for t in json.loads(z.read(i)):
                            if isinstance(t, dict) and re.fullmatch(r'my[a-z0-9]{6,20}', str(t.get('id'))) and t['id'] not in {x['id'] for x in jload(THEMES, []) or []}: theme({'theme': t})
                    elif i.filename.startswith('log/'):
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
        i = save(r)['id']; n += 1; h = past.get(r.get('id')); k = kept.get(str(g.get('id'))) if isinstance(kept, dict) else None
        if isinstance(k, dict) and KEPT_NAME.fullmatch(str(k.get('file'))): remember(i, {'file': k['file'], 'name': str(k.get('name') or '')[:200], 'pics': int(k.get('pics') or 0)})
        if isinstance(h, list) and not log(r['id']):
            h = [{**{k: str(e.get(k) or '')[:1000] for k in ('at', 'by', 'why')}, 'data': Y.body(e['data'])} for e in h if isinstance(e, dict) and isinstance(e.get('data'), dict)]
            jsave(os.path.join(HIST, r['id'] + '.json'), h)
    return {'added': n, 'same': len(got) - n}

# ---- the file an old recipe was copied from. A copy of it stays with the recipe, exactly as it was, so anyone can look back at it.
ORIGINAL = 40_000_000; KEPT_NAME = re.compile(r'[0-9a-f]{32}(?:\.[a-z0-9]{1,8})?')
def originals(): return jload(os.path.join(ORIG, 'list.json'), {}) or {}
def remember(id, x):
    with lock: jsave(os.path.join(ORIG, 'list.json'), {**originals(), id: x})
def keep_original(id, name, b, pics=0, **more):
    """The same file is kept once, however many recipes came from it."""
    if not b or len(b) > ORIGINAL: return
    ext = os.path.splitext(name)[1].lower(); f = hashlib.sha256(b).hexdigest()[:32] + (ext if re.fullmatch(r'\.[a-z0-9]{1,8}', ext) else ''); p = os.path.join(ORIG, f)
    if not os.path.exists(p):
        with open(p + '.tmp', 'wb') as g: g.write(b)
        os.replace(p + '.tmp', p)
    remember(id, {'file': f, 'name': name[:200], 'pics': pics, **more})
def tuck(id, f): keep_original(id, *S.Scan.file(f), f.get('pics', 0) if f.get('type') == 'picture' else 0)
def words_of(f):
    """What the file says about this one recipe."""
    try: o = S.Scan.saved([]).original(f); return '\n'.join(o['text'].split('\n')[o['from']:o['to']]).strip()
    except (ValueError, OSError): return ''                # the drive it was on is not here now, or the file was changed since
def base(f): return os.path.basename((f.get('inner') or f['path']).replace('\\', '/').replace('|', '/'))
def attach(L):
    """Puts the original with recipes that are already here: pairs of a recipe and the file it came from. Nothing else in those recipes changes, not even their date."""
    n = 0; L = sorted(L, key=lambda x: (x[1]['path'], x[1].get('inner') or '')); was = file = None
    for id, f in L:
        have = originals().get(id)
        if have:
            if f.get('hash') and f['hash'] not in have.get('also', []): remember(id, {**have, 'also': [*have.get('also', []), f['hash']]})      # known by this from now on
            continue
        try:
            if was != (f['path'], f.get('inner')): was = f['path'], f.get('inner'); file = None; file = S.Scan.file(f) if os.path.getsize(f['path']) <= 10 * ORIGINAL else None
        except (ValueError, OSError): pass
        if not file or not 0 < len(file[1]) <= ORIGINAL: continue
        text = words_of(f) if f.get('type') == 'recipe' and sum(x[1]['path'] == f['path'] for x in L) <= 30 else ''
        keep_original(id, *file, f.get('pics', 0) if f.get('type') == 'picture' else 0, new=True, also=[f['hash']] if f.get('hash') else []); n += 1
        with lock:
            p = os.path.join(REC, id + '.json'); r = jload(p)
            if r and not r.get('orig'): r['orig'] = {'name': base(f)[:120], 'pics': [], 'text': text[:8000]}; jsave(p, r)
    return n
def tuck_older():
    """Recipes that were accepted before the original was kept. If their file is still there, it is copied now."""
    have = originals(); F = {f['hash']: f for f in job.found} if job else {}; L = []
    for r in recipes():
        p = r.get('source')
        if not p or r['id'] in have: continue
        pic = os.path.splitext(p)[1].lower() in S.PICS; f = F.get(r.get('found')) or ({'path': p, 'type': 'picture' if pic else 'recipe', 'pics': int(pic), 'hash': r.get('found') or ''} if not S.U.zipped(p) else None)
        if f: L.append((r['id'], f))
    attach(L)
def known_files():
    """The files of the recipes that are here: which recipe each of them belongs to."""
    out = {}; also = originals()
    for r in recipes():
        for h in {r.get('found'), *also.get(r['id'], {}).get('also', [])} - {None, ''}: out.setdefault(h, []).append(r['id'])
    return out
def recognizer():
    """Made when the first recipe is found, so that the search starts right away."""
    box = []
    def same(r, path):
        if not box:
            R = recipes(); mine = {x['id'] for x in R}
            box.append(K.Known([(x['id'], [x] + [e['data'] for e in log(x['id']) if isinstance(e.get('data'), dict)], x.get('source'), True) for x in R]
                               + [(x['id'], [x], '', False) for x in family_status()['recipes'] if x['id'] not in mine]))
        return box[0].find(r, path)
    return same
def found_again(again):
    """After a search: the files of recipes that were already accepted. A picture can hold more than one of them."""
    ids = known_files(); R = {r['id']: r for r in recipes()}; L = []
    for h, f in again.items():
        for i in f.get('ids') or ids.get(h, []):
            if i in R: L.append((i, f)); L += [(r['id'], {**f, 'hash': r.get('found') or ''}) for r in R.values() if f.get('type') == 'picture' and r['id'] != i and r.get('source') and r['source'] == R[i].get('source')]
    attach(L)
def same_one(f, undo=False):
    """Someone says that what was found is a recipe they already have."""
    i = f.get('maybe'); x = originals().get(i or '')
    if undo:
        if f['status'] != 'same': return {}
        if x and x.get('also') == [f['hash']]:
            with lock: L = originals(); L.pop(i, None); jsave(os.path.join(ORIG, 'list.json'), L); r = jload(os.path.join(REC, i + '.json'))
            if r and (r.get('orig') or {}).get('name') == base(f)[:120]: del r['orig']; jsave(os.path.join(REC, i + '.json'), r)
        elif x: remember(i, {**x, 'also': [h for h in x.get('also', []) if h != f['hash']]})
        f['status'] = 'new'
    else:
        if not i or not (os.path.exists(os.path.join(REC, i + '.json')) or online(i)): raise ValueError('That recipe is not here any more.')
        S.Scan.file(f); attach([(i, f)]); f['status'] = 'same'; x = originals().get(i)
        if x and x.pop('new', None): remember(i, x)        # they just did this themselves
    with lock: jsave(FOUND, job.found)
    return {'title': (jload(os.path.join(REC, i + '.json')) or online(i) or {}).get('title', '')}
def originals_here():
    """Which recipes have one, which got one without anybody asking, and which pictures still have to be made small for the other devices."""
    O = originals(); out = {'ids': list(O), 'fresh': [], 'need': []}
    for i, x in O.items():
        if not x.get('new') and not x.get('pics'): continue
        r = jload(os.path.join(REC, i + '.json')); t = r or online(i)
        if t and x.get('new'): out['fresh'].append({'id': i, 'title': t['title']})
        if r and x.get('pics') and not (r.get('orig') or {}).get('pics'): out['need'].append({'id': i, 'pics': min(int(x['pics']), 8)})
    out['fresh'].sort(key=lambda x: x['title'].lower()); return out
def original(id):
    x = originals().get(id)
    if not x or not KEPT_NAME.fullmatch(str(x.get('file'))) or not os.path.exists(os.path.join(ORIG, x['file'])): raise ValueError('The original of this recipe was not kept.')
    return x, os.path.join(ORIG, x['file'])
def original_page(id, k=None):
    """What it looks like: one of its pictures, or the page."""
    x, p = original(id)
    with open(p, 'rb') as g: b = g.read()
    if k is not None: return S.R.picture(x['name'], b, k)
    r = jload(os.path.join(REC, id + '.json')) or online(id) or {}; h = S.G.page(x['name'], b) if not S.O.is_part(x['name']) else None
    return 'text/html; charset=utf-8', (h or S.G.plain((Y.tidy(r)['orig'].get('text') or S.P.as_text(r)))).encode('utf-8', 'replace')

def decide(n, status, recipe=None, photos=()):
    f = job.found[int(n)]; no = set(jload(REJ, []))
    if recipe: f['recipe'] = recipe; f['title'] = recipe.get('title') or f['title']; f['poor'] = False
    if status == 'accepted' and f['status'] != 'accepted':
        if not f.get('recipe'): raise ValueError('Preview this one first so it can be read.')
        ids = [p for p in photos if Y.PIC.fullmatch(str(p))][:8]; text = ''
        if not ids and sum(x['path'] == f['path'] for x in job.found) <= 30: text = words_of(f)      # a cookbook file with hundreds of recipes would have to be read again for each of them
        orig = {'name': base(f), 'pics': ids, 'text': text}
        f['recipeId'] = save({**f['recipe'], **({'pics': [{'id': ids[0], 'print': False}]} if ids and not f['recipe'].get('pics') else {}), 'orig': orig, 'found': f['hash'], 'source': f['path'], 'created': int(time.time()), 'to': default_to()})['id']
        try: tuck(f['recipeId'], f)
        except (ValueError, OSError): pass
    if status != 'accepted' and f.get('recipeId'):
        p = f.pop('recipeId') + '.json'
        if os.path.exists(os.path.join(REC, p)): gone(jload(os.path.join(REC, p))); swap(os.path.join(REC, p), os.path.join(DEL, p))
    (no.add if status == 'rejected' else no.discard)(f['hash'])
    f['status'] = status; jsave(REJ, sorted(no)); jsave(FOUND, job.found); return {'recipeId': f.get('recipeId')}

def problem(text):
    """Written down for a note to the maker, without the names of folders."""
    with open(os.path.join(APP, 'problem.txt'), 'a', encoding='utf-8') as f: f.write(f'{time.ctime()}\n{text}\n')
def late():
    """Recipes that were accepted before, and what is missing in them that Recipe Box now saw in the file."""
    out = []
    for r in recipes():
        new = {k: v for k, v in (getattr(job, 'late', {}).get(r.get('found')) or {}).items() if not str(r.get(k) or '').strip()} if r.get('found') else {}
        if new: out.append({'id': r['id'], 'title': r['title'], **new})
    return out

def api(path, q):
    global job
    if lost and path not in ('ping', 'folders'):
        if path == 'settings': return {'lost': DATA, 'version': VERSION}
        if path == 'lost': return lost_do(q)
        raise ValueError('Your recipes are on a drive that is not connected.')
    if path == 'folders': return folders(q.get('path', ''))
    if path == 'folders/new':
        n = re.sub(r'[<>:"/\\|?*\x00-\x1f]', ' ', q['name']).strip(' .')
        if not n: raise ValueError('Type a name for the folder.')
        d = os.path.join(q['path'], n)
        try: os.makedirs(d, exist_ok=True)
        except OSError: raise ValueError('A folder could not be made there.')
        return folders(d)
    if path == 'move': return move(q.get('path'))
    if path == 'picture': return {'id': add_picture(q['data'])}
    if path == 'ping': return {}
    if path == 'recipes': return recipes()
    if path == 'save': return save(q, True)
    if path == 'delete':
        f = rid(q['id']) + '.json'; gone(jload(os.path.join(REC, f))); swap(os.path.join(REC, f), os.path.join(DEL, f)); os.utime(os.path.join(DEL, f)); return {}
    if path == 'deleted': return deleted()
    if path == 'restore':
        f = rid(q['id']) + '.json'; swap(os.path.join(DEL, f), os.path.join(REC, f)); save(jload(os.path.join(REC, f))); return {}
    if path == 'settings':
        if 'backupTo' in q and q['backupTo'] and not os.path.isdir(q['backupTo']): raise ValueError('That folder was not found.')
        for k in ('families', 'familyLink', 'rejoin', 'setup', 'pid'): q.pop(k, None)
        if 'me' in q: q['me'] = new_name(q['me'])
        st = dict(option(**q))
        if q.get('backupTo'): backup(); st = dict(option())
        st.pop('feedbackLink', None); st.pop('setup', None); st.pop('families', None); st['foodKey'] = bool(st.get('foodKey'))     # keys never go back to the page
        return {**st, 'folder': DATA, 'mine': MINE, 'program': PROGRAM, 'version': VERSION, 'canSend': bool(F._to[1] or by_family()), 'usual': usual()[1], 'store': bool(store.PACKAGE), 'joined': bool(families), 'pid': my_id()}
    if path == 'places': return backup_places()
    if path == 'family': return family_status()
    if path == 'family/sync': sync(q.get('open', '')); return {}
    if path == 'family/join': return join(q)
    if path == 'family/code':                             # a server that is not finished yet: closing the window must not lose its start code. Forgotten once the family is made.
        if 'code' in q: option(setup={'code': str(q['code'])[:200], 'host': str(q.get('host') or '')[:200]} if q['code'] else {})
        return option().get('setup') or {}
    if path == 'family/check': return check_server(q.get('url'))
    if path == 'family/clouds': return {'places': G.places(), 'found': [x for x in G.find() if x['id'] not in {c['id'] for c in confs()}]}
    if path == 'family/do': return family_do(q)
    if path == 'cooks': return [c for c in cooks() if not c.get('deleted')]
    if path == 'cook': return cook(q)
    if path == 'books': return jload(BOOKS, []) or []
    if path == 'book': return book(q)
    if path == 'lists': return jload(LISTS, []) or []
    if path == 'list': return keep_list(q)
    if path == 'theme/share': return share_theme(q)
    if path == 'pdf': return make_pdf(q)
    if path == 'alarm/set': return A.put(q['id'], q.get('label', ''), q['at'], os.path.join(WEB, 'icon-180.png'))
    if path == 'alarm/stop': return A.stop(q['id'])
    if path == 'themes': return all_themes()
    if path == 'theme': return theme(q)
    if path == 'family/thatsme':                          # the name is taken, and it is this same person on another device
        m = Y.LINK.search(q.get('link') or ''); key = q.get('key') or uuid.uuid4().hex + uuid.uuid4().hex
        if not q.get('key'):
            if not m: raise ValueError('That is not an invitation link.')
            Y.call(m[1], '/v2/asks/new', {'code': m[3], 'me': q['me'], 'key': key, 'name': platform.node()[:40] or 'Computer', 'group': uuid.uuid4().hex[:16]}); return {'key': key, 'host': m[1]}
        d = Y.call(m[1], '/v2/asks/state', {'key': key})
        if d['state'] == 'yes': return {'state': 'yes', **join({**q, 'made': {**Y.settled(m[1], d), 'device': True}})}
        return {'state': d['state']}
    if path == 'family/open':                             # a family that just works, on the server of the person who makes the app, if there is room
        host = F.maker()
        if q.get('look'):
            try: return {'open': bool(host and Y.call(host, '/version').get('open'))}
            except ValueError: return {'open': False}
        return join({**q, 'link': f'{host}/start/open-to-anyone'})
    if path == 'family/short':                             # a short code is typed without an address: it belongs to a server this computer knows, or to the usual one
        code = re.sub(r'[^0-9A-Z]', '', str(q.get('code') or '').upper()); why = None
        for host in dict.fromkeys([c['host'] for c in confs() if c.get('host')] + [F.maker()]):
            if not host: continue
            try: d = Y.call(host, '/v2/look', {'code': code}); return {'kind': d['kind'], 'by': d['by'], 'name': d['family'], 'link': f"{host}/{'start' if d['kind'] == 'start' else 'join'}/{code}", 'host': host}
            except ValueError as e: why = why or e
        raise why or ValueError('That code could not be checked. Look at the internet connection, or use the link.')
    if path == 'family/link':                             # this computer is another one of someone who is already in
        d = Y.call(q['host'], '/v2/link', {'code': q['code'], 'name': platform.node()[:40] or 'Computer', 'group': uuid.uuid4().hex[:16]}); got = None
        for x in [d, *(d.get('more') or [])]:
            if not any(c['id'] == x['family']['id'] for c in confs()): one = join({**q, 'made': {**Y.settled(q['host'], x), 'device': True}}); got = got or one
        if not got: raise ValueError('This computer is already in that family.')
        return got
    if path == 'family/unreached': return unreached(q)
    if path == 'family/peek': return peek(q.get('link'))
    if path == 'calories': return calories(q)
    if path == 'nutrition': return nutrition(q)
    if path == 'history': return history(rid(q['id']))
    if path == 'import': return bring_in(base64.b64decode(q['data']), q.get('name', ''))
    if path == 'news': return U.news(None if q.get('all') else option().get('seen', '1.0.0'))
    if path.startswith('home/'):                          # a post that did not open here: the helper of the family's server can try
        f = next((f for f in families if conf(f.id).get('home')), None)
        if not f: raise ValueError('That does not work right now.')
        if path == 'home/new': return f.ask('/v2/home', {'url': q['url'], 'id': str(q.get('id') or '')})
        if path == 'home/list': return f.ask('/v2/home')
        if path == 'home/clear': return f.ask('/v2/home/clear', {'id': q['id']})
        if path == 'home/page': d = f.ask('/v2/home/' + rid(q['id'])); return {'url': d.get('final') or d['url'], 'html': unpacked(d['page'])}
    if path == 'web/video': return {'data': base64.b64encode(W.video(str(q['url']))).decode()}
    if path == 'web/picture': return {'data': base64.b64encode(W.picture(str(q['url'])[:3000])).decode()}
    if path == 'web/page': url, page = W.fetch(q['url']); return {'url': url, 'html': page}
    if path == 'update':
        u = U.check(q.get('force')); o = option(); how = o.get('updates', 'auto')
        u['auto'] = bool(u['newer']) and how == 'auto' and o.get('tried') != u['newer']
        u['ask'] = bool(u['newer']) and (how == 'ask' and o.get('skipped') != u['newer'] or how == 'auto' and not u['auto']); u['items'] = U.lines(u['notes'])
        return u
    if path == 'update/store': return store.updates()
    if path == 'update/install':
        if q.get('back'):                                  # stay there: neither this version nor the older one should update by itself
            got = U.install(q['back']); option(updates='stay', autoUpdate=False, seen=q['back'], ran=q['back']); return got          # and when it moves on again, a new copy is made first
        option(tried=U.state['version'])                   # if it does not work, do not try again on every start
        got = U.install()
        if D.opened: option(reopen=True)
        return got
    if path == 'update/older': return [{'version': x['version'], 'date': x['date']} for x in U.older()]
    if path in ('post/read', 'post/listen', 'post/see'):
        do = by_family('ai', '/v2/' + path[5:])
        if not do: raise ValueError('Your family\u2019s server cannot do that yet.')
        return do({k: q[k] for k in ('written', 'spoken', 'audio', 'images') if q.get(k)})
    if path == 'post/translate':
        do = by_family('translate', '/v2/translate')
        if not do: raise ValueError('Your family\u2019s server cannot do that yet.')
        return do({'to': q['to'], 'lines': q['lines']})
    if path == 'browse':                                  # a link pressed in the window without tabs opens where the person is signed in
        if not re.match(r'https?://[^\s]+$', q['url']) or len(q['url']) > 3000: raise ValueError('That link cannot be opened.')
        webbrowser.open(q['url']); return {}
    if path == 'tab':                                     # the same app as an ordinary page, so the button can be put on the bookmarks bar
        webbrowser.open(f'http://127.0.0.1:{PORT}/#button'); return {}
    if path == 'hand':                                    # what the Save button took in the browser is opened in the app's own window
        if os.environ.get('RECIPEBOX_NOWINDOW') or not own(): return {'here': True}
        handed[:] = [q['o']]; window('#taken'); return {'here': False}
    if path == 'window':                                  # someone started Recipe Box while it was running
        at = str(q.get('at') or ''); window(at if at.startswith('#invite=https://') else ''); return {}
    if path == 'moved':                                   # the window that Edge drew for an older version makes way for the one of this version
        if os.environ.get('RECIPEBOX_NOWINDOW') or not own() or not D.can(): return {'moved': False}
        at = str(q.get('at') or ''); window(at if at.startswith('#invite=https://') else ''); threading.Thread(target=D.close_other, args=(str(q['title']),), daemon=True).start(); return {'moved': True}
    if path == 'handed': return {'o': handed.pop() if handed else None}
    if path == 'link/missed':
        if option().get('missed', True): threading.Thread(target=F.missed, args=(q,), daemon=True).start()
        return {}
    if path == 'feedback':
        if not q.get('text', '').strip(): raise ValueError('Type a few words first.')
        d = F.keep(NOTES, q['text'].strip(), q.get('image'), q.get('screen', ''), str(q.get('info') or ''), q)
        left = send_notes()
        return {'sent': left == 0, 'can': bool(F._to[1] or by_family()), 'folder': d, 'offline': F.offline, 'why': F.why if 'email service' in F.why or 'cannot send feedback' in F.why else ''}
    if path == 'about': return {'text': F.about(DATA, os.path.join(APP, 'problem.txt'), len(recipes()), DATA != FIRST, Y.state['last'])}
    if path == 'line': return P.parse_line(q['text'])
    if path == 'parse':
        got = P.parse_any(q['text']) if not q.get('title') else []
        return got[0] if got else P.parse_text(q['text'], q.get('title', ''))
    if path == 'drives': return S.drives()
    if path == 'scan/start':
        roots = [r for r in q['roots'] if os.path.isdir(r)]
        if not roots: raise ValueError('That folder was not found. Check the spelling.')
        if job: job.stop = True
        job = apart.Apart(roots, [DATA, os.path.dirname(HERE)], known_files(), jload(REJ, []), lambda f: jsave(FOUND, f), recognizer(), found_again, note=problem); return {}
    if path == 'scan/stop':
        if job: job.stop = True
        return {}
    if path == 'scan/clear':
        if job: job.stop = True
        job = None
        if os.path.exists(FOUND): os.remove(FOUND)
        return {}
    if path == 'scan': return {**job.state(int(q.get('since', 0))), 'late': len(late()) if not job.running else 0} if job else {'running': False, 'files': 0, 'total': 0, 'shown': 0, 'late': 0, 'found': []}
    if path == 'scan/original': return job.original(job.found[int(q['id'])])
    if path == 'scan/read':                                # the words in a picture, read on the screen
        f = job.learn(job.found[int(q['id'])], str(q.get('text') or '')[:200_000], str(q.get('title') or ''), q.get('post'))
        if q.get('text') or not f.get('quiet'):
            with lock: jsave(FOUND, job.found)             # nothing to keep of a photo without words
        return f
    if path == 'scan/late':
        if 'ids' not in q: return late()
        n = 0
        with lock:
            for x in late():
                r = next((r for r in recipes() if r['id'] == x['id']), None) if x['id'] in q['ids'] else None
                if r: save({**r, **{k: x[k] for k in ('author', 'made') if k in x}}); n += 1
        return {'done': n}
    if path == 'scan/same': return same_one(job.found[int(q['id'])], bool(q.get('undo')))
    if path == 'decide': return decide(q['id'], q['status'], q.get('recipe'), q.get('photos') or ())
    if path == 'original': x, _ = original(rid(q['id'])); return {'name': x['name'], 'pics': x.get('pics', 0)}
    if path == 'originals': return originals_here()
    if path == 'originals/seen':
        with lock: jsave(os.path.join(ORIG, 'list.json'), {i: {k: v for k, v in x.items() if k != 'new'} for i, x in originals().items()})
        return {}
    if path == 'original/pics':                            # its pictures, made small
        with lock:
            p = os.path.join(REC, rid(q['id']) + '.json'); r = jload(p); L = [x for x in q['pics'] if Y.PIC.fullmatch(str(x))][:8]
            if r and L and not (r.get('orig') or {}).get('pics'): r['orig'] = {'name': '', 'text': '', **(r.get('orig') or {}), 'pics': L}; jsave(p, r)
        return {}
    if path == 'original/keep': keep_original(rid(q['id']), os.path.basename(str(q['name'])), base64.b64decode(q['data'])); return {}
    if path == 'show':                                     # point to the original in File Explorer
        what = q.get('what'); pick = None                  # pick: the file to highlight inside its folder
        if what == 'recipe':
            f = os.path.join(MINE, os.path.basename((jload(os.path.join(REC, rid(q['id']) + '.json'), {}) or {}).get('file') or '?')); pick = f if os.path.isfile(f) else None
        elif what == 'original': pick = original(rid(q['id']))[1]
        elif 'id' in q: pick = job.found[int(q['id'])]['path']
        elif what == 'closed': pick = job.closed[int(q['n'])]
        t = pick or {'printed': os.path.join(os.path.dirname(MINE), 'Books to print'), 'program': PROGRAM, 'feedback': NOTES, 'family': conf(q.get('family', '')).get('folder') or MINE}.get(what, MINE)
        if sys.platform == 'win32': subprocess.Popen(f'explorer /select,"{t}"' if pick else f'explorer "{t}"')
        else: subprocess.Popen(['xdg-open', os.path.dirname(t) if pick else t])
        return {}
    if path == 'keep':                                     # copy an old file or folder somewhere safe
        return {'to': S.copy(job.found[int(q['id'])]['path'], SAVED)}
    raise KeyError(path)

class H(BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def ok_host(s): return s.headers.get('Host') in (f'127.0.0.1:{PORT}', f'localhost:{PORT}')
    def out(s, code, body, kind='application/json', lock=''):
        s.send_response(code); s.send_header('Content-Type', kind); s.send_header('Content-Length', str(len(body)))
        s.send_header('Cache-Control', 'no-store'); s.send_header('X-Content-Type-Options', 'nosniff'); lock and s.send_header('Content-Security-Policy', lock); s.end_headers(); s.wfile.write(body)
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
            if lost: return s.out(404, b'{}')
            if os.listdir(PICS) or os.listdir(ORIG): z = io.BytesIO(); everything(z); b = z.getvalue(); kind = 'zip'
            else: b = json.dumps([{**Y.tidy(r), 'id': r['id']} for r in recipes()], indent=1, ensure_ascii=False).encode(); kind = 'json'
            s.send_response(200); s.send_header('Content-Type', 'application/' + kind); s.send_header('Content-Disposition', f'attachment; filename="My recipes {date.today()}.{kind}"')
            s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b); return
        m = re.fullmatch(r'/pictures/([0-9a-f]{32})\.jpg', u)
        if m: return s.file(PICS, m[1] + '.jpg')
        m = re.fullmatch(r'/pages/([0-9a-f]{32})', u)
        if m and m[1] in pages: return s.out(200, pages[m[1]], 'text/html; charset=utf-8')
        if u == '/hello': return s.out(200, b'recipe-box ' + VERSION.encode())
        m = re.fullmatch(r'/found/(\d+)/page', u)
        if m:
            try: return s.out(200, job.page(job.found[int(m[1])]).encode('utf-8', 'replace'), 'text/html; charset=utf-8', S.G.LOCK)
            except Exception: return s.out(404, b'{}')
        m = re.fullmatch(r'/found/(\d+)(?:/(\d+))?', u)
        if m:
            try: kind, b = job.picture(job.found[int(m[1])], int(m[2] or 0)); return s.out(200, b, kind)
            except Exception: return s.out(404, b'{}')
        m = re.fullmatch(r'/originals/([a-z0-9]{6,40})/(page|\d+)', u)
        if m:
            try: kind, b = original_page(m[1], None if m[2] == 'page' else int(m[2])); return s.out(200, b, kind, S.G.LOCK if m[2] == 'page' else '')
            except Exception: return s.out(404, b'{}')
        s.file(WEB, u.lstrip('/'))
    def do_POST(s):
        global idle, active
        # the JSON rule stops other websites from talking to this app
        if not s.ok_host() or not s.headers.get('Content-Type', '').startswith('application/json'): return s.out(403, b'{}')
        idle = 0
        if moving: return s.out(400, b'{"error": "Your recipes are being moved. One moment."}')
        active += 1
        try:
            q = json.loads(s.rfile.read(int(s.headers.get('Content-Length', 0))) or b'{}')
            s.out(200, json.dumps(api(s.path[5:], q)).encode())
        except Exception as e:
            F.slip(s.path[5:], e)
            msg = str(e) if isinstance(e, ValueError) else f'The folder with your recipes cannot be reached: {DATA}. Is the drive plugged in?' if isinstance(e, OSError) and not lost and not os.path.isdir(REC) else f'Something went wrong ({type(e).__name__}: {e})'
            s.out(400, json.dumps({'error': msg, **({'same': True} if isinstance(e, Y.Same) else {})}).encode())
        finally: active -= 1

def browser():
    if os.environ.get('RECIPEBOX_BROWSER'): return os.environ['RECIPEBOX_BROWSER']
    for base in (os.environ.get('ProgramFiles(x86)'), os.environ.get('ProgramFiles')):
        for exe in ('Microsoft\\Edge\\Application\\msedge.exe', 'Google\\Chrome\\Application\\chrome.exe'):
            p = os.path.join(base or '', exe)
            if base and os.path.exists(p): return p
pages = {}                                                 # a page waiting to become a PDF, only for a moment
def make_pdf(q):
    """Turns the pages of a book into a PDF, using the browser that is already on the computer."""
    b = browser(); w, h = float(q['w']), float(q['h'])
    if not b: raise ValueError('Microsoft Edge or Google Chrome is needed to make the file.')
    if not (2 <= w <= 40 and 2 <= h <= 40): raise ValueError('That page size cannot be used.')
    d = os.path.join(os.path.dirname(MINE), 'Books to print'); os.makedirs(d, exist_ok=True); name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', ' ', str(q.get('name') or 'Cookbook'))[:100].strip(' .') or 'Cookbook'
    to = os.path.join(d, name + '.pdf'); key = uuid.uuid4().hex; tmp = tempfile.mkdtemp(dir=APP if store.PACKAGE else None); part = os.path.join(tmp, 'book.pdf')
    pages[key] = f'<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="/app.css"><style>@page{{size:{w}in {h}in;margin:0}}html,body{{background:#fff}}#print{{display:block!important}}</style><body class="export"><div id="print">{q["html"]}</div>'.encode()
    try:
        subprocess.run([b, '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', *(['--no-sandbox'] if sys.platform != 'win32' else []), '--user-data-dir=' + os.path.join(tmp, 'p'), '--no-pdf-header-footer', '--virtual-time-budget=20000', '--print-to-pdf=' + part, f'http://127.0.0.1:{PORT}/pages/{key}'], timeout=180, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if not os.path.exists(part) or os.path.getsize(part) < 1000: raise ValueError('The file could not be made. Use Print instead, and choose Save as PDF as the printer.')
        try: shutil.move(part, to)
        except PermissionError: raise ValueError(f'{name}.pdf is open in another program. Close it and try again.')
        return {'path': to, 'name': name + '.pdf'}
    except subprocess.TimeoutExpired: raise ValueError('That took too long. Try a book with fewer pictures.')
    finally: pages.pop(key, None); shutil.rmtree(tmp, ignore_errors=True)
def invited():
    """recipebox://join/host/code, when someone presses the green button on an invitation page."""
    for a in sys.argv[1:]:
        m = re.fullmatch(r'recipebox://(join|start)/([a-z0-9.-]+\.[a-z]+)/([A-Za-z0-9_-]{12,200})/?', a, re.I)
        if m: return f'#invite=https://{m[2]}/{m[1].lower()}/{m[3]}'
    return ''
APPS = {'msedge.exe': 'Microsoft Edge', 'chrome.exe': 'Google Chrome', 'brave.exe': 'Brave', 'vivaldi.exe': 'Vivaldi'}   # these can show a page in a window of its own
TABS = {'firefox.exe': 'Firefox', 'librewolf.exe': 'LibreWolf', 'waterfox.exe': 'Waterfox', 'floorp.exe': 'Floorp', 'zen.exe': 'Zen'}
_usual = None
def usual():
    """The browser this person chose in Windows: its program, and its name."""
    global _usual
    if _usual is None:
        _usual = ('', '')
        if sys.platform == 'win32':
            try:
                import ctypes; n = ctypes.c_ulong(1024); b = ctypes.create_unicode_buffer(1024)
                if ctypes.windll.shlwapi.AssocQueryStringW(0x1000, 2, 'https', None, b, ctypes.byref(n)) == 0 and os.path.exists(b.value):
                    x = os.path.basename(b.value).lower(); _usual = (b.value, APPS.get(x) or TABS.get(x) or 'your usual browser')
            except (OSError, AttributeError): pass
    return _usual
def show_page(url, own=False):
    """Opens the app. "own" is a window without tabs or an address, drawn by Edge or Chrome. Otherwise it is a page in the browser people already use."""
    exe, name = usual(); x = os.path.basename(exe).lower()
    ways = [[exe, '--app=' + url, '--start-maximized']] if x in APPS else [[exe, '-new-window', url]] if x in TABS else []
    if own or not exe:
        for base in (os.environ.get('ProgramFiles(x86)'), os.environ.get('ProgramFiles')):
            for e in ('Microsoft\\Edge\\Application\\msedge.exe', 'Google\\Chrome\\Application\\chrome.exe'):
                p = os.path.join(base or '', e)
                if base and os.path.exists(p): ways.insert(0, [p, '--app=' + url, '--start-maximized']); break
            else: continue
            break
    for w in ways:
        try: subprocess.Popen(w); return w
        except OSError: pass
    webbrowser.open(url); return ['webbrowser', url]
def own(): return option().get('opens') != 'usual'         # a window of its own, like any other program, unless someone chose their browser
def window(at=''):
    if os.environ.get('RECIPEBOX_NOWINDOW'): return
    at = at or invited(); url = f'http://127.0.0.1:{PORT}/' + at
    if not own() or not D.show(url, lambda: show_page(url, True), bool(at)): show_page(url, own())
def stuck():
    """Something has our address but gives no answer, so it is a Recipe Box that hangs."""
    import socket
    try: socket.create_connection(('127.0.0.1', PORT), 3).close(); return True
    except OSError: return False
def ask_window():
    """Recipe Box is running already. That one shows its window, so there are never two of the same."""
    if os.environ.get('RECIPEBOX_NOWINDOW'): return
    try:
        if sys.platform == 'win32': import ctypes; ctypes.windll.user32.AllowSetForegroundWindow(-1)      # Windows only lets the program that was just started say who may come to the front
        urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{PORT}/api/window', json.dumps({'at': invited()}).encode(), {'Content-Type': 'application/json'}), timeout=5).read()
    except OSError: window(); D.stay()                     # an older one, or it is busy
handed = []

def start():
    global lost, job
    if chosen() and not os.path.isdir(REC):                # never start an empty collection just because a drive is unplugged
        d = find_again()
        if not d: lost = True; return
        choose(d)
    try: z = before_update()
    except OSError: z = ''                                 # no room for a copy. The recipes themselves are not touched by an update
    setup(); old = os.path.join(APP, 'family.json')
    if option().get('familyLink'):                         # version 1.2 used one shared link; keep everything it had brought in
        have = {r['id'] for r in recipes()}
        for i, c in ((jload(old, {}) or {}).get('recipes') or {}).items():
            if i not in have and re.fullmatch(r'[a-z0-9]{6,40}', i): save({**Y.tidy(c['data']), 'id': i, 'created': 1})
        option(familyLink='', rejoin=True)
    if z: after_update(z)
    if option().get('ran') != VERSION: option(ran=VERSION)
    open_families()
    if os.path.exists(FOUND) and not job: job = S.Scan.saved(jload(FOUND, [])); job.same = recognizer()

class Server(ThreadingHTTPServer): request_queue_size = 128   # a page asks for about 20 files at once, and Windows refuses those that do not fit in the line
def main():
    global idle
    try:
        if urllib.request.urlopen(f'http://127.0.0.1:{PORT}/hello', timeout=2).read().startswith(b'recipe-box'): return ask_window()
    except OSError as e:
        if (isinstance(e, TimeoutError) or isinstance(getattr(e, 'reason', None), TimeoutError)) and stuck(): D.slow = 5; window(); return D.stay()      # its window says so, and can start it again
    start()
    srv = Server(('127.0.0.1', PORT), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    threading.Thread(target=lambda: lost or send_notes(), daemon=True).start()
    threading.Thread(target=lambda: lost or tuck_older(), daemon=True).start()
    again = option().get('reopen') if not lost else False
    if again: option(reopen=False)
    if '--updated' not in sys.argv or again: window()       # the window goes away during an update. One drawn by the browser stays, and reconnects by itself
    while idle < 20 or D.opened or (job and job.running) or Y.state['busy']: time.sleep(30); idle += 1   # quits about 10 minutes after the window closes

if __name__ == '__main__':
    import multiprocessing; multiprocessing.freeze_support()      # a helper of a big search starts here too, and never gets past this line
    try: main()
    except Exception:
        import traceback
        os.makedirs(APP, exist_ok=True)
        with open(os.path.join(APP, 'problem.txt'), 'a', encoding='utf-8') as f: f.write(time.ctime() + '\n' + traceback.format_exc() + '\n')
        raise
