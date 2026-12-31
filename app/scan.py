"""Looks through drives for recipes. Only ever reads."""
import io, os, re, sys, threading, hashlib, json, time, shutil, zipfile
from datetime import datetime
import rparser as P, readers as R, oldprogram as O, who as W, pages as G, unpack as U
from steps import clear

PROGRAM = {'.mxp','.mx2','.mz2','.mmf','.exp'}                   # recipe exports we can read
LOCKED = {'.mcf':'MasterCook cookbook','.mc2':'MasterCook cookbook','.lcb':'Living Cookbook file','.rar':'Packed recipes','.7z':'Packed recipes','.heic':'Picture from an iPhone','.mdb':'Database with recipes','.accdb':'Database with recipes'}
DOCS = {'.txt','.md','.csv','.eml','.odt','.xlsx','.docm','.dot','.doc','.docx','.rtf','.wps','.wpd','.wp','.wp5','.wri','.htm','.html','.pdf'}
PICS = {'.jpg','.jpeg','.png','.bmp','.gif','.webp'}
SKIP = {'system volume information','node_modules','winsxs','$windows.~bt','.git','recovery','perflogs','site-packages'} | ({'proc','sys','dev'} if sys.platform != 'win32' else set())
SPARE = U.SPARE; MAIL = {'.eml', '.emlx', '.msg', '.oft'}; TIFF = {'.tif', '.tiff'}
PROGDIR = {'program files','program files (x86)'}
CLUE = ('recipe','cookbook','cooking','recipie','reciepe','recepie','receipe','recipies','rezept','recette','receta','ricett','kochbuch')
# a scanner or a phone gave these pictures a name, or someone gave them the name of a dish. They are read, but only shown when there is a recipe on them.
_SCANNED = re.compile(r'(?i)^(?:scan|scanned|img[_ -]?scan|camscanner|screen ?shot|screen ?clip|snip|capture|doc(?:ument)?|page|fax|card|whatsapp image|photo of)(?:[\W_\d]|$)'); _WHERE = re.compile(r'(?i)(?:^|[\\/])(?:scans?|scanned documents|my scans|screenshots|camscanner|kitchen|baking|cookies|desserts?|dinners?|food|meals?|holiday (?:food|baking)|cook\w*|grand(?:ma|mother|pa)\w*|nana|oma)[^\\/]*$')
def likely(d, f): n = os.path.splitext(f)[0]; return bool(_SCANNED.match(n) or _WHERE.search(d) or W.kind(W.named(n))[0])
HOLDS = {'.pdf','.docx','.docm','.odt','.xlsx','.doc','.dot','.wps','.rtf'}      # documents that can have a recipe in them as a picture
UNREAD = 'Scanned PDF, may be a recipe'                    # what a scan was called before Recipe Box could read them
SHY = 300                                                  # how many pictures without the word recipe anywhere near them are worth reading

def day(*T):
    """The earliest of these times, as a date. A computer without a clock wrote 1980 on everything."""
    T = [t for t in T if t and 315705600 < t < time.time() + 90000]
    if not T: return ''
    d = datetime.fromtimestamp(min(T)); return f'{d:%B} {d.day}, {d.year}'
def made(st): return day(st.st_mtime, getattr(st, 'st_birthtime', 0) or (st.st_ctime if sys.platform == 'win32' else 0))

def drives():
    fake = os.environ.get('RECIPEBOX_ROOTS')
    if fake: return [{'path': p, 'name': os.path.basename(p) or p, 'kind': 'Folder'} for p in fake.split(os.pathsep)]
    if sys.platform != 'win32': return [{'path': os.path.expanduser('~'), 'name': 'Home folder', 'kind': 'Folder'}]
    import ctypes
    k = ctypes.windll.kernel32; out = []
    k.SetErrorMode(1)                                      # no "insert a disk" popups
    kinds = {2: 'USB or removable', 3: 'Hard drive', 4: 'Network drive', 5: 'CD or DVD'}
    mask = k.GetLogicalDrives()
    for i in range(26):
        if not mask >> i & 1: continue
        root = chr(65 + i) + ':\\'; t = k.GetDriveTypeW(root)
        if t not in kinds: continue
        buf = ctypes.create_unicode_buffer(261)
        ok = k.GetVolumeInformationW(root, buf, 261, None, None, None, None, 0)
        if ok: out.append({'path': root, 'name': buf.value or kinds[t], 'kind': kinds[t]})
    return out

# Windows refuses paths over 260 letters, unless they are written like this
def far(p): return '\\\\?\\' + p if sys.platform == 'win32' and len(p) > 240 and not p.startswith('\\\\') else p
def disk(p): return os.path.dirname(p) == p
def copy(src, to):
    """Copies a file or a folder into the folder to. An old cookbook is several files that need each other, so they go together."""
    d = os.path.dirname(src) if O.is_part(os.path.basename(src)) else src; book = d != src or os.path.isdir(far(d)) and disk(d)
    name = os.path.basename(d) or 'Old cookbook'; dst = os.path.join(to, name); n = 2
    while os.path.exists(dst): dst = os.path.join(to, f'{n} {name}'); n += 1
    if book:                                               # only its own files, never a whole disk
        os.mkdir(dst)
        for f in os.listdir(far(d)):
            if f.lower().endswith(('.rp', '.rpw', '.rpd')): shutil.copy2(far(os.path.join(d, f)), dst)
    else: (shutil.copytree if os.path.isdir(far(d)) else shutil.copy2)(far(d), dst)
    return dst
COOKBOOK = 'Cookbook from The Recipe Processor'
HOMES = {'users', 'documents and settings'}
# what one file of each kind costs in seconds, until this computer has shown what it really is
COST = {'.pdf': .4, '.zip': .2, '.htm': .02, '.html': .02, '.md': .005, '.csv': .005}

# ---- a big search is shared by several processes, because Python only thinks on one core at a time
def memory():
    """How much is free, in MB."""
    if sys.platform != 'win32':
        try: return os.sysconf('SC_AVPHYS_PAGES') * os.sysconf('SC_PAGE_SIZE') >> 20
        except (ValueError, OSError, AttributeError): return 1000
    import ctypes
    class M(ctypes.Structure): _fields_ = [('n', ctypes.c_ulong), ('load', ctypes.c_ulong), *((x, ctypes.c_ulonglong) for x in 'total free pt pf vt vf ve'.split())]
    m = M(); m.n = ctypes.sizeof(m); return m.free >> 20 if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)) else 1000
def helpers(n, secs):
    """How many processes read n files that take about secs seconds. One core stays free for the person at the computer."""
    cores = os.cpu_count() or 1
    if n < 200 or secs < 4 or cores < 2: return 0
    k = min(8, max(2, cores - 1), memory() // 300); return k if k > 1 else 0
STUCK = 90                                                 # seconds without any news from the helpers. Then a file has them going round in circles
def end(x):
    """Ends helpers that do not listen any more. They only ever read, so nothing is lost."""
    for p in list((x._processes or {}).values()): p.kill()
_halt = None
def _begin(halt):
    """The start of a helper. It works in the background, and goes when Recipe Box goes."""
    global _halt; _halt = halt; import multiprocessing as M
    if sys.platform == 'win32':
        import ctypes; k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = ctypes.c_void_p; k.SetPriorityClass(ctypes.c_void_p(k.GetCurrentProcess()), 0x4000)
    else: os.nice(5)
    boss = M.parent_process(); boss and threading.Thread(target=lambda: (boss.join(), os._exit(0)), daemon=True).start()
def crewed(n):
    import multiprocessing as M; from concurrent.futures import ProcessPoolExecutor
    c = M.get_context('spawn'); halt = c.Event(); x = ProcessPoolExecutor(n, c, _begin, (halt,)); x.halt = halt; return x
def _part(L):
    """Reads some files in a helper. What it finds is only written down here. Recipe Box itself decides what is new."""
    def one(t):
        a = time.perf_counter(); s = Scan.saved([]); s.stop = _halt.is_set(); out = []; s.add = lambda h, late=None, twin=None, **k: out.append((h, late, twin, k))
        if os.environ.get('RECIPEBOX_TEST_CRASH', '?') in t[0]: os._exit(3)
        if os.environ.get('RECIPEBOX_TEST_STUCK', '?') in t[0]: time.sleep(600)
        if not s.stop: s.one(*t)
        return out, s.unreadable, t[1], time.perf_counter() - a
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as T: return list(T.map(one, L))      # while one waits for the disk, another one reads

class Scan:
    """First makes a list of every file, which takes seconds, and then reads the ones that could hold a recipe. So it knows how much is left."""
    def __init__(s, roots, own, known=(), rejected=(), keep=None, same=None, done=None):
        """same: tells whether a recipe is one that someone already has. done: gets the files of those, when the search ends."""
        s.clear(); s.same = same; s.done = done; s.roots = roots; s.own = {os.path.normcase(os.path.abspath(o)) for o in own}; s.stop = False; s.running = True
        s.seen = set(known); s.had = set(known); s.no = set(rejected); s.keep = keep
        threading.Thread(target=s.run, daemon=True).start()
    def clear(s):
        s.files = s.unreadable = s.already = s.listed = s.todo = 0; s.where = ''; s.found = []; s.closed = []; s.step = 'list'; s.part = 0.; s.lock = threading.RLock(); s.kinds = {}; s.busy = 1; s.drives = {}; s.seen = set(); s.had = set(); s.no = set(); s.late = {}; s.twins = set(); s.want = s.hit = None; s.shy = {}; s.crew = 0; s.same = s.done = None; s.again = {}; s.skip = {}; s.past = set(); s.slow = False
    def at(s, path, what): pass                            # these two are for apart.py: where the search is now, and which files are done
    def did(s, path): pass
    @classmethod
    def saved(c, found):                                   # a list left over from last time
        s = c.__new__(c); s.clear(); s.stop = True; s.running = False; s.found = found; s.part = 1.; s.seen = {f['hash'] for f in found}
        for f in found:
            if f['type'] == 'other' and f['title'] == UNREAD: f.update(type='picture', pics=1, title=W.named(os.path.splitext(f['file'])[0]) or 'Scan')
        return s
    def state(s, since=0):
        since = int(since)
        with s.lock:
            secs = 0; part = 1.
            if s.running and s.step == 'list': part = sum(w * f for w, f in s.drives.values()) * .2
            elif s.running:
                done = secs = 0
                for n, all_, spent, e in s.kinds.values(): c = spent / n if n > 4 else e; done += n * c; secs += (all_ - n) * c
                part = .2 + .8 * done / ((done + secs) or 1); secs /= s.busy
            s.part = max(s.part, min(part, 1.))            # a bar that goes back is confusing
            return {'running': s.running, 'step': s.step, 'seen': s.listed, 'files': s.files, 'left': s.todo - s.files, 'secs': round(secs, 1), 'part': s.part, 'closed': s.closed, 'unreadable': s.unreadable,
                    'already': s.already, 'where': s.where, 'total': len(s.found), 'shown': sum(not f.get('quiet') for f in s.found), 'found': s.found[since:since + 200]}
    def add(s, h, late=None, twin=None, **k):
        """late: what an earlier version did not see in a recipe that someone already has. twin: the same for every copy of this file."""
        h = hashlib.md5(h.encode('utf-8', 'replace')).hexdigest()
        with s.lock:
            if h in s.had and late: s.late[h] = {**late, **s.late.get(h, {})}
            if h in s.had: s.again.setdefault(h, {**k, 'hash': h})
            if h in s.seen or twin and twin in s.twins: s.already += 1; return
            ids, maybe = s.same(k['recipe'], k['path']) if s.same and k.get('recipe') else ([], None)
            if ids: s.seen.add(h); s.again[h] = {**k, 'hash': h, 'ids': ids}; s.already += 1; return
            if maybe: k['maybe'] = maybe
            if k.get('quiet'):                             # a folder full of photos of dinner does not push out the scans
                g = os.path.basename(k.get('inner') or k['path']); w = os.path.splitext(g)[1].lower() in PICS and not _SCANNED.match(g); s.shy[w] = s.shy.get(w, 0) + 1
                if s.shy[w] > SHY: return
            s.seen.add(h); s.twins.add(twin); n = k.get('inner'); file = os.path.basename(k['path']) or k['path']
            k.update(id=len(s.found), hash=h, status='rejected' if h in s.no else 'new', file=f'{n.rsplit("/", 1)[-1]} in {file}' if n else file, folder=os.path.dirname(k['path'])); s.found.append(k); return k
    def bad(s):
        with s.lock: s.unreadable += 1
    def run(s):
        try:
            size = {}
            for r in s.roots:
                try: size[r] = shutil.disk_usage(r).used if os.path.dirname(os.path.abspath(r)) == os.path.abspath(r) else 1e9
                except OSError: size[r] = 1e9
            s.drives = {r: [size[r] / (sum(size.values()) or 1), 0.] for r in s.roots}; todo = []
            if s.slow: [s.walk(r, todo) for r in s.roots]
            else: s.each([lambda r=r: s.walk(r, todo) for r in s.roots])      # every drive at the same time
            if s.stop: return
            todo = [t for t in todo if t[1] not in s.past and t[1] not in s.skip]; s.at('', '')
            todo.sort(key=lambda t: t[0])                  # the likeliest first, and among those in the order of the folders
            with s.lock:
                for t in todo: k = s.kinds.setdefault(t[2], [0, 0, 0., COST.get(t[2], .01)]); k[1] += 1
                s.todo = len(todo); s.busy = 1 if s.slow else 16      # most of the time goes to waiting until Windows has checked a file for viruses
                s.step = 'read'
            secs = sum((k[1] * k[3] for k in s.kinds.values())); n = helpers(len(todo), secs)
            if n: todo = s.share(todo, n)
            it = iter(todo); turn = threading.Lock()
            def work():
                while not s.stop:
                    with turn: t = next(it, None)
                    if not t: return
                    a = time.perf_counter(); s.where = t[1]; s.at(t[1], 'read'); s.one(*t[1:]); s.did(t[1])
                    with s.lock: s.files += 1; k = s.kinds[t[2]]; k[0] += 1; k[2] += time.perf_counter() - a
            s.each([work] * s.busy)
        finally:
            if s.keep and not (s.stop and not s.found): s.keep(s.found)
            try: s.done and s.done(s.again)
            finally: s.running = False
    def share(s, todo, n):
        """Lets n processes read the files. Gives back what they did not get to, when they cannot be used here."""
        from concurrent.futures import wait, FIRST_COMPLETED; from concurrent.futures.process import BrokenProcessPool
        try:
            x = crewed(n); x.submit(_part, []).result(60)
        except Exception: return todo
        s.crew = n; was = s.busy; s.busy = n * 4; size = 8; at = 0; alone = []; lone = False; out = {}; news = time.time()
        try:
            while not s.stop and (at < len(todo) or alone or out):
                lone = lone and bool(out)                  # nothing else is read beside a file that may be the one that crashes
                while (alone or at < len(todo)) and not lone and len(out) < (1 if alone else n * 2):
                    if alone: L = [alone.pop()]; lone = True
                    else: L = todo[at:at + size]; at += size
                    s.where = L[0][1]
                    try: out[x.submit(_part, [t[1:] for t in L])] = L
                    except BrokenProcessPool:              # one crashed just now. These were not started
                        alone += L; lone = bool(out)
                        if not out: x.shutdown(False); x = crewed(n)
                        break
                ready = wait(out, .1, FIRST_COMPLETED)[0]
                if ready or not out: news = time.time()
                elif time.time() - news > STUCK: end(x); news = time.time()      # from here on it is the same as a crash
                for f in ready:
                    L = out.pop(f)
                    try: got = f.result()
                    except BrokenProcessPool:              # one of these files is too much for a helper. Each gets another try, by itself
                        L = [L, *out.values()]; out.clear(); x.shutdown(False)
                        if len(L) == 1 and len(L[0]) == 1: s.bad(); s.files += 1; s.did(L[0][0][1])
                        else: alone += [t for l in L for t in l]
                        x = crewed(n); break
                    for t, (add, bad, ext, secs) in zip(L, got):
                        for h, late, twin, k in add: s.add(h, late, twin, **k)
                        with s.lock: s.unreadable += bad; s.files += 1; k = s.kinds[ext]; k[0] += 1; k[2] += secs
                        s.did(t[1])
            return []
        except Exception:                                  # no more helpers. The rest is read the usual way
            s.crew = 0; s.busy = was; return [t for l in out.values() for t in l] + alone + todo[at:]
        finally:
            x.halt.set(); wait(out, 2); L = [f for f in out if not f.done()]
            if L: end(x)                                   # someone pressed Stop while a file was stuck
            x.shutdown(False, cancel_futures=True)
    def each(s, jobs):
        T = [threading.Thread(target=j, daemon=True) for j in jobs]
        for t in T: t.start()
        for t in T: t.join()
    def walk(s, root, todo):
        """Goes through all folders. A folder shares its part of the bar among the folders in it."""
        left = [(root, 1., False)]; bar = s.drives[root]
        while left and not s.stop:
            d, part, inprog = left.pop(); subs, files = [], {}
            if s.skip.get(d) == 'open': bar[1] += part; continue
            s.at(d, 'open')
            try:
                with os.scandir(far(d)) as it:
                    for e in it:
                        try:
                            if e.is_dir(follow_symlinks=False):
                                if not getattr(e, 'is_junction', bool)(): subs.append(e.name)
                            else: files[e.name] = e
                        except OSError: s.bad()
            except OSError:
                s.bad(); bar[1] += part
                if os.path.basename(os.path.dirname(d)).lower() in HOMES and os.path.isdir(far(d)): s.closed.append(d)
                continue
            s.where = d; s.listed += len(files); low = {x.lower() for x in subs}; name = os.path.basename(d).lower()
            if name == 'windows' and low & {'system32', 'system'}: subs = []; files = {}      # Windows itself, but not a folder that only has the name
            elif name == 'appdata': subs = [x for x in subs if x.lower() in ('local', 'roaming')]
            elif name == 'local' and os.path.basename(os.path.dirname(d)).lower() == 'appdata': subs = [x for x in subs if x.lower() in ('virtualstore', 'microsoft')]; files = {}      # here Windows keeps what an old program thinks it wrote into Program Files
            elif name == 'roaming' and os.path.basename(os.path.dirname(d)).lower() == 'appdata': subs = [x for x in subs if x.lower() == 'thunderbird']; files = {}      # saved mail
            elif name == 'microsoft' and re.search(r'(?i)appdata[\\/]local[\\/]microsoft$', d): subs = [x for x in subs if x.lower() == 'windows live mail']; files = {}
            subs = [x for x in subs if x.lower() not in SKIP and os.path.normcase(os.path.abspath(os.path.join(d, x))) not in s.own]
            for x in subs: left.append((os.path.join(d, x), part / len(subs), inprog or x.lower() in PROGDIR))
            if not subs: bar[1] += part
            if d in s.skip: continue
            s.at(d, 'names')
            try: s.sort(d, files, inprog, todo)
            except Exception: s.bad()
    def sort(s, d, files, inprog, todo):
        """Which files of a folder are worth reading, and how soon. 0 is first."""
        parts = {f.lower().rpartition('.')[0]: f for f in files if O.is_part(f)}; mine = []
        if 'ingred' in parts:
            p = os.path.join(d, parts['ingred'])
            try: s.book(p, d, parts)
            except OSError: s.bad()
        elif os.path.basename(d).lower().startswith('rpw') or any(f.lower().endswith('.rpw') for f in files): s.add(d, type='other', title='The Recipe Processor folder', path=d)
        odd = {}
        for f, e in files.items():
            ext = os.path.splitext(f)[1].lower()
            if ext in SPARE and os.path.splitext(f[:-len(ext)])[1].lower() in DOCS | U.MORE: ext = os.path.splitext(f[:-len(ext)])[1].lower()      # cake.doc.bak
            elif ext in SPARE and re.search(r'\.[a-z]\w\w+$', f[:-len(ext)].lower()) and os.path.splitext(f[:-len(ext)])[1].lower() in U.NEVER: continue
            known = ext in PROGRAM or ext in DOCS or ext in PICS or ext in LOCKED or ext == '.zip' or ext in U.MORE
            if not known and (ext in U.NEVER or inprog): continue
            p = os.path.join(d, f); l = p.lower(); clue = any(c in l for c in CLUE)
            if not known:                                  # odd endings only count where people keep their own things, and nobody has a hundred of them in one folder
                odd[ext] = odd.get(ext, 0) + 1
                if U.CODE.search(p) or odd[ext] > 60: continue
            if ext in LOCKED:
                if ext == '.mc2' or 'mastercook' in l or clue: s.add(p, type='other', title=LOCKED[ext], path=p)
                continue                                   # .mcf is used by unrelated programs too
            if ext in PICS:
                if not inprog and (clue or likely(d, f)):
                    try:
                        st = e.stat(follow_symlinks=False)
                        if clue or R.SMALL < st.st_size < 30_000_000: s.add(p, type='picture', title=W.named(os.path.splitext(f)[0]) or 'Picture', path=p, pics=1, date=made(st), quiet=not clue)
                    except OSError: s.bad()
                continue
            if inprog and not clue and ext not in PROGRAM: continue
            try: st = e.stat(follow_symlinks=False)
            except OSError: s.bad(); continue
            if not known and st.st_size > 5_000_000 and ext: continue
            if st.st_size > (500_000_000 if ext == '.zip' else 200_000_000 if ext in U.PACKS or not ext else 60_000_000 if ext in PROGRAM else 15_000_000) or not st.st_size: continue
            away = getattr(st, 'st_file_attributes', 0) & 0x401000      # only in OneDrive, so opening it has to fetch it first
            kind = (6 if away or not known else 0 if ext in PROGRAM else 1 if clue else 5 if ext == '.pdf' else 4 if ext == '.zip' else 3 if ext in COST else 2); mine.append((kind, st.st_size // 200_000, p, ext, clue))
        # a folder with a great many web pages is the handbook of some program, so all but the first ones come last
        n = 0
        for k, z, p, ext, clue in mine: n += k == 3; todo.append(((5.5 + n / 1e6 if k == 3 and n > 20 else k, z), p, ext, clue))
    def book(s, p, d, parts):
        T = [os.stat(far(os.path.join(d, f))) for f in parts.values()]; s.cookbook(p, {k: open(far(os.path.join(d, f)), 'rb').read() for k, f in parts.items()}, day(*(x.st_mtime for x in T)))
    def cookbook(s, p, files, date=''):
        try: got = O.cookbook(files)
        except ValueError: s.add(p, type='other', title=COOKBOOK, path=p); return
        s.keepers(got, p, '', date)
    def keepers(s, got, p, text='', date='', inner='', **k):
        for r in got:
            sure = r.pop('sure', True); was = json.dumps(r.pop('was', None) or [r['title'].lower(), r['ingredients'], r['steps']]); raw = r.pop('raw', ''); at = r.pop('lines', None)
            if s.want:
                if s.want == hashlib.md5(was.encode('utf-8', 'replace')).hexdigest() and not s.hit: s.hit = {'text': raw or text, 'lines': None if raw else at, 'title': r['title'], 'more': len(got) - 1}
                continue
            clear(r); dated = bool(date and not r.get('made'))
            if dated: r['made'] = date
            s.typed(r, inner or p); s.add(was, {x: r[x] for x in ('author', 'made') if r.get(x)}, type='recipe', title=r['title'], path=p, recipe=r, sure=sure, dated=dated, **({'inner': inner} if inner else {}), **k)
    def typed(s, r, p):
        """The type of dish, when its name or its folder says so."""
        if not r.get('category'): r['category'], r['sub'] = W.kind(r['title'], ([''] + p.replace('\\', '/').split('/'))[-2])
    def one(s, p, ext, clue):
        try:
            if os.environ.get('RECIPEBOX_TEST_CRASH_ONE', '?') in p: os._exit(3)
            if ext == '.zip': return s.zip(p, clue)
            with open(far(p), 'rb') as f:
                b = f.read(4096); st = os.fstat(f.fileno()); known = ext in PROGRAM or ext in DOCS or ext in U.MORE
                if not known and not U.wordy(b) or not ext and st.st_size > 5_000_000 and b[:5] != b'From ': return
                b += f.read()
            s.words(p, os.path.basename(p), ext, clue, b, made(st), known=known)
        except Exception: s.bad()
    def words(s, p, name, ext, clue, b, date='', inner='', known=True, deep=0):
        if ext == '.exp' and b'\0' in b[:4000]: return      # programmers have .exp files too
        ext = U.really(name, b)
        if ext in U.OLE and b[:4] != b'\xd0\xcf\x11\xe0': return
        stem = os.path.splitext(name)[0]
        if ext in ('.paprikarecipe', '.zip') and b[:2] == b'PK': return s.zip(p, clue, b, inner, deep + 1) if deep < 3 else None
        if ext in U.PACKS:
            if deep > 3: return
            for n, d in U.inside(name, b):
                if s.stop or s.hit: return
                try: s.words(p, n, os.path.splitext(n)[1].lower(), clue or any(c in n.lower() for c in CLUE), d, date, f'{inner}|{n}' if inner else n, deep=deep + 1)
                except Exception: s.bad()
            if ext not in ('.eml', '.emlx', '.msg', '.oft'): return
        if ext in PICS or ext in TIFF:
            if ext in TIFF and not R.pictures(name, b) or len(b) < R.SMALL or s.want: return
            if clue or likely('', name) or ext in TIFF: s.add(p + ('|' + inner if inner else ''), type='picture', title=W.named(stem) or 'Picture', path=p, pics=R.pictures(name, b), date=date, quiet=not clue, **({'inner': inner} if inner else {}))
            return
        try: ready = U.recipes(name, b)
        except Exception: ready = []
        if ready and (ext not in ('.html', '.htm', '.mht', '.mhtml') or len(ready) == 1):
            if ext in ('.html', '.htm') and R.may_be(b, ext, clue):      # a saved page that Recipe Box read before keeps its place in the list
                old = P.parse_any(R.read(name, b), stem, clue, True)
                if len(old) == 1: ready[0]['was'] = old[0]['was']
            s.keepers(ready, p, '', date, inner); return
        if ext in ('.json', '.xml') or not R.may_be(b, ext if known or ext in DOCS or ext in U.MORE else '', clue): return
        try: text = R.read(name, b)
        except Exception:
            if not (ext in HOLDS and R.pictures(name, b)): raise
            text = ''
        got = P.parse_any(text, stem, clue, True)
        if ext in MAIL and len(got) == 1:                  # the name of the dish stands in the letter more often than in its subject
            t = next((l.strip() for l in text.split('\n')[1:] if l.strip()), ''); w = re.findall(r"[^\W\d_][\w'’]*", t)
            if 0 < len(w) < 8 and len(t) < 50 and t[-1] not in '.,!?:;' and sum(x[0].isupper() for x in w) * 2 >= len(w) and not re.match(r'\d', t) and not P.HEAD_ING.match(t) and not W.bare(t): got[0]['title'] = P.nice(t)
        if not got:
            try: more = U.again(name, b, text)
            except Exception: more = ''
            if more: got = P.parse_any(more, stem, clue, True); text = more if got else text
        if not known: got = [r for r in got if r.get('sure')]      # no ending that says it is a document, so only when there is no doubt
        blind = ext in HOLDS and R.blind(text) and len(text) < 20_000
        if ext == '.pdf' and blind: got = []
        # a document without a recipe in its words can have one in its pictures. Elsewhere on the computer it only counts when there is next to nothing else in it.
        n = R.pictures(name, b) if ext in HOLDS and (got and ext != '.rtf' or not got and (clue or blind)) else 0
        if got: s.keepers(got, p, P.lined(text), date, inner, **({'pics': n} if n else {}), **({'reread': True} if n and ext == '.pdf' and len(got) == 1 and R.mess(text) > .02 else {}))
        elif n and not s.want and (ext != '.pdf' or blind): s.add(p + ('|' + inner if inner else ''), twin=hashlib.md5(b).hexdigest(), type='picture', title=W.named(stem) or 'Scan', path=p, pics=n, date=date, quiet=not clue, **({'inner': inner} if inner else {}))
    def zip(s, p, clue, b=None, way='', deep=0):
        with zipfile.ZipFile(io.BytesIO(b) if b else far(p)) as z:
            books = {}; size = 0
            for i in z.infolist():
                if s.stop: return
                f = i.filename.replace('\\', '/'); d, _, n = f.rpartition('/'); ext = os.path.splitext(n)[1].lower()
                try: date = day(datetime(*i.date_time).timestamp())
                except (ValueError, OverflowError, OSError): date = ''
                if O.is_part(n): books.setdefault(d, {})[n.lower().rpartition('.')[0]] = i; continue
                near = clue or any(c in f.lower() for c in CLUE); to = f'{way}|{i.filename}' if way else i.filename
                if ext in PICS and (near or likely(d, n)) and R.SMALL <= i.file_size <= 15_000_000 and not i.flag_bits & 1 and not s.want: s.add(p + '|' + to, type='picture', title=W.named(os.path.splitext(n)[0]) or 'Picture', path=p, pics=1, date=date, inner=to, quiet=not near)
                known = ext in PROGRAM or ext in DOCS or ext in U.MORE or ext == '.zip'
                if not known and (ext or not n) or i.file_size > (100_000_000 if ext == '.zip' else 15_000_000) or i.flag_bits & 1: continue
                size += i.file_size
                if size > 300_000_000: break
                try:
                    d = z.read(i)
                    if known or U.wordy(d[:4096]): s.words(p, n, ext, near, d, date, to, known, deep)
                except Exception: s.bad()
            for b in books.values():
                if 'ingred' in b: s.cookbook(p, {k: z.read(i) for k, i in b.items()})

    # ---- working with one thing that was found
    @staticmethod
    def file(f):
        """The name of the document and what is in it."""
        try:
            if not f.get('inner'):
                with open(far(f['path']), 'rb') as h: return os.path.basename(f['path']), h.read()
            if not U.zipped(f['path']) or '|' in f['inner']:
                with open(far(f['path']), 'rb') as h: return U.part(os.path.basename(f['path']), h.read(), f['inner'])
            with zipfile.ZipFile(far(f['path'])) as z: return f['inner'].rsplit('/', 1)[-1], z.read(f['inner'])
        except (OSError, KeyError, ValueError, zipfile.BadZipFile): raise ValueError('The original file is not there any more. If it was on a flash drive, plug that in.') from None
    def picture(s, f, k): return R.picture(*s.file(f), k)
    def page(s, f):
        """The file the way it looks in its own program. Text gets a plain page."""
        h = G.page(*s.file(f)) if not O.is_part(os.path.basename(f['path'])) else None
        if h and (f['type'] != 'recipe' or f.get('pics')): return h
        if h:                                              # a page that needs its program to show anything is no use here
            k = lambda x: ''.join(c for c in x.lower() if c.isalnum()); t = k(R.html.unescape(re.sub(r'<[^>]*>', '', h.split('<body', 1)[-1])))
            if any(k(i['item']) in t for i in f['recipe']['ingredients'] if i['item']) or not f['recipe']['ingredients']: return h
        o = s.original(f); return G.plain(P.as_text(f['recipe']) if '<RcpE' in o['text'] and f.get('recipe') else o['text'], *((o['from'], o['to']) if '<RcpE' not in o['text'] else ()))
    def original(s, f):
        """What the file says, and which lines of it belong to this recipe."""
        out = {'text': f.get('text') or '', 'from': 0, 'to': 0, 'more': 0, 'pics': f.get('pics', 0)}
        if out['text'] or f['type'] != 'recipe': s.file(f); out['to'] = out['text'].count('\n') + 1; return out
        p = f['path']; t = Scan.saved([]); t.stop = False; t.want = f['hash']; name = f.get('inner') or p; ext = os.path.splitext(name)[1].lower()
        if O.is_part(os.path.basename(p)):
            d = os.path.dirname(p); s.file(f); t.book(p, d, {x.lower().rpartition('.')[0]: x for x in os.listdir(far(d)) if O.is_part(x)})
        elif f.get('inner') or ext != '.zip': n, b = s.file(f); t.words(p, n, ext, any(c in (p + name).lower() for c in CLUE), b, '', f.get('inner', ''), deep=9 if ext not in U.PACKS | {'.zip'} else 0)
        else: s.file(f); t.zip(p, True)
        if not t.hit: raise ValueError('The original file was changed after Recipe Box read it. Press Show the original file to see it.')
        h = t.hit; L = h['text'].split('\n'); a, b = h['lines'] or (0, len(L)); out.update(text=h['text'], more=h['more'])
        if not h['lines'] and h['more']:                   # a file of an old program with many recipes
            k = lambda x: ''.join(c for c in x.lower() if c.isalnum()); a = next((i for i, l in enumerate(L) if k(h['title']) and k(h['title']) in k(l)), None)
            if a is not None: b = next((i for i, l in enumerate(L[a + 1:], a + 1) if P.MMF.match(l) or 'exported from' in l.lower()), len(L))
            else: a = 0
        while a < b - 1 and not L[a].strip(): a += 1
        while b > a + 1 and not L[b - 1].strip(): b -= 1
        out.update({'from': a, 'to': b}); return out
    def learn(s, f, text, title='', post=None):
        """The words in its pictures were read. Makes a recipe of them, or keeps the one that is there when that is better."""
        amounts = lambda r: sum(bool(i['item'] and i['amount']) for i in r['ingredients']); worth = lambda r: 2 * sum(bool(i['item']) for i in r['ingredients']) + min(len(r['steps']), 6) if r else -1
        name = os.path.splitext((f.get('inner') or f['path']).replace('\\', '/').rsplit('/', 1)[-1])[0]; named = W.named(name); again = f['type'] == 'recipe'
        if f.get('read'): return f
        got = P.parse_any(text, '', True)
        if len(got) > 1 and any(not r['steps'] or not r['title'][:1].isupper() or amounts(r) < 3 or not re.search(r'[a-z]{3}|[A-Z]{3}', r['title']) for r in got): got = P.parse_any(text, '', True, one=True)      # one page in columns is easily taken for two recipes
        if post and post.get('ingredients') and len(got) < 2 and (not got or amounts(post) > amounts(got[0]) + 1 or post.get('steps') and not got[0]['steps']):
            m = W.take(text.split('\n'))[1]; m['title'] = ''; m['notes'] = []; got = [W.fill({**P.blank(), **{k: v for k, v in post.items() if k in P.blank()}, 'servings': str(post.get('servings') or '').split('\n')[0]}, m)]; W.front(got[0], text.split('\n'))
        got = [r for r in got if worth(r) > 2]; f['read'] = True
        if post and len(got) == 1: got[0]['servings'] = got[0]['servings'] or str(post.get('servings') or '').split('\n')[0]
        if again:
            if len(got) == 1 and R.mess(text) < R.mess(P.as_text(f['recipe'])) and amounts(got[0]) >= .5 * amounts(f['recipe']): r = got[0]; r['title'] = f['recipe']['title']; r['author'] = r['author'] or f['recipe']['author']
            else: return f
            got = [r]
        good = [r for r in got if amounts(r) > 1 and r['steps'] or amounts(r) > 3]
        if f.get('quiet'):
            if not good: return f
            f['quiet'] = False
        f['text'] = text.strip(); f['poor'] = not got; f['sure'] = bool(good); got = got or [P.blank('')]
        for n, r in enumerate(got):
            r.pop('sure', None)
            if len(got) == 1 and not again: r['title'] = named or (r['title'] if r['title'] != 'Untitled recipe' else '') or P.nice(title) or 'Untitled recipe'
            r['steps'] = [x for x in r['steps'] if P.norm_(x) != P.norm_(r['title']) and not (W.LOVE.match(x) and len(x) < 30)]
            date = f.get('date', '') if not again else f['recipe'].get('made', ''); dated = bool(date and not r['made'])
            if dated: r['made'] = date
            s.typed(r, f.get('inner') or f['path']); r['unsure'] = ['This was read from a picture. Handwriting is not read. Compare every amount with the original picture.'] + [u for u in (post or {}).get('unsure') or [] if r is not got[0]][:5]
            if not n:
                f.update(recipe=r, title=r['title'], dated=dated); ids, maybe = s.same(r, f['path']) if s.same and f['status'] == 'new' else ([], None)
                if ids or maybe: f['maybe'] = ids[0] if ids else maybe      # words in a picture are never read well enough to be certain
            else: s.add(f"{f['hash']}#{n}", type='picture', title=r['title'], path=f['path'], pics=f['pics'], recipe=r, dated=dated, read=True, poor=False, sure=True, text=f['text'], quiet=False, **({'inner': f['inner']} if f.get('inner') else {}))
        return f
