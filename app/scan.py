"""Looks through drives for recipes. Only ever reads."""
import os, sys, threading, hashlib, json, time, shutil, zipfile
import rparser as P, readers as R, oldprogram as O

PROGRAM = {'.mxp','.mx2','.mz2','.mmf','.exp'}                   # recipe exports we can read
LOCKED = {'.mcf':'MasterCook cookbook','.mc2':'MasterCook cookbook'}
DOCS = {'.txt','.md','.csv','.eml','.odt','.xlsx','.docm','.dot','.doc','.docx','.rtf','.wps','.wpd','.wp','.wp5','.wri','.htm','.html','.pdf'}
PICS = {'.jpg','.jpeg','.png','.bmp','.gif','.webp'}
SKIP = {'system volume information','node_modules','winsxs','$windows.~bt','.git','recovery','perflogs','site-packages'} | ({'proc','sys','dev'} if sys.platform != 'win32' else set())
PROGDIR = {'program files','program files (x86)'}
CLUE = ('recipe','cookbook','cooking')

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

class Scan:
    """First makes a list of every file, which takes seconds, and then reads the ones that could hold a recipe. So it knows how much is left."""
    def __init__(s, roots, own, known=(), rejected=(), keep=None):
        s.clear(); s.roots = roots; s.own = {os.path.normcase(os.path.abspath(o)) for o in own}; s.stop = False; s.running = True
        s.seen = set(known); s.no = set(rejected); s.keep = keep
        threading.Thread(target=s.run, daemon=True).start()
    def clear(s):
        s.files = s.unreadable = s.already = s.listed = s.todo = 0; s.where = ''; s.found = []; s.closed = []; s.step = 'list'; s.part = 0.; s.lock = threading.RLock(); s.kinds = {}; s.busy = 1; s.drives = {}
    @classmethod
    def saved(c, found):                                   # a list left over from last time
        s = c.__new__(c); s.clear(); s.stop = True; s.running = False; s.found = found; s.part = 1.; return s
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
                    'already': s.already, 'where': s.where, 'total': len(s.found), 'found': s.found[since:since + 200]}
    def add(s, h, **k):
        h = hashlib.md5(h.encode('utf-8', 'replace')).hexdigest()
        with s.lock:
            if h in s.seen: s.already += 1; return
            s.seen.add(h); k.update(id=len(s.found), hash=h, status='rejected' if h in s.no else 'new', file=os.path.basename(k['path']) or k['path'], folder=os.path.dirname(k['path'])); s.found.append(k)
    def bad(s):
        with s.lock: s.unreadable += 1
    def run(s):
        try:
            size = {}
            for r in s.roots:
                try: size[r] = shutil.disk_usage(r).used if os.path.dirname(os.path.abspath(r)) == os.path.abspath(r) else 1e9
                except OSError: size[r] = 1e9
            s.drives = {r: [size[r] / (sum(size.values()) or 1), 0.] for r in s.roots}; todo = []
            s.each([lambda r=r: s.walk(r, todo) for r in s.roots])      # every drive at the same time
            if s.stop: return
            todo.sort(key=lambda t: t[0])                  # the likeliest first, and among those in the order of the folders
            with s.lock:
                for t in todo: k = s.kinds.setdefault(t[2], [0, 0, 0., COST.get(t[2], .01)]); k[1] += 1
                s.todo = len(todo); s.busy = 16      # most of the time goes to waiting until Windows has checked a file for viruses
                s.step = 'read'
            it = iter(todo); turn = threading.Lock()
            def work():
                while not s.stop:
                    with turn: t = next(it, None)
                    if not t: return
                    a = time.perf_counter(); s.where = t[1]; s.one(*t[1:])
                    with s.lock: s.files += 1; k = s.kinds[t[2]]; k[0] += 1; k[2] += time.perf_counter() - a
            s.each([work] * s.busy)
        finally:
            if s.keep and not (s.stop and not s.found): s.keep(s.found)
            s.running = False
    def each(s, jobs):
        T = [threading.Thread(target=j, daemon=True) for j in jobs]
        for t in T: t.start()
        for t in T: t.join()
    def walk(s, root, todo):
        """Goes through all folders. A folder shares its part of the bar among the folders in it."""
        left = [(root, 1., False)]; bar = s.drives[root]
        while left and not s.stop:
            d, part, inprog = left.pop(); subs, files = [], {}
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
            elif name == 'appdata': subs = [x for x in subs if x.lower() == 'local']
            elif name == 'local' and os.path.basename(os.path.dirname(d)).lower() == 'appdata': subs = [x for x in subs if x.lower() == 'virtualstore']; files = {}      # here Windows keeps what an old program thinks it wrote into Program Files
            subs = [x for x in subs if x.lower() not in SKIP and os.path.normcase(os.path.abspath(os.path.join(d, x))) not in s.own]
            for x in subs: left.append((os.path.join(d, x), part / len(subs), inprog or x.lower() in PROGDIR))
            if not subs: bar[1] += part
            s.sort(d, files, inprog, todo)
    def sort(s, d, files, inprog, todo):
        """Which files of a folder are worth reading, and how soon. 0 is first."""
        parts = {f.lower().rpartition('.')[0]: f for f in files if O.is_part(f)}; mine = []
        if 'ingred' in parts:
            p = os.path.join(d, parts['ingred'])
            try: s.cookbook(p, {k: open(far(os.path.join(d, f)), 'rb').read() for k, f in parts.items()})
            except OSError: s.bad()
        elif os.path.basename(d).lower().startswith('rpw') or any(f.lower().endswith('.rpw') for f in files): s.add(d, type='other', title='The Recipe Processor folder', path=d)
        for f, e in files.items():
            ext = os.path.splitext(f)[1].lower()
            if ext not in PROGRAM and ext not in DOCS and ext not in PICS and ext not in LOCKED and ext != '.zip': continue
            p = os.path.join(d, f); l = p.lower(); clue = any(c in l for c in CLUE)
            if ext in LOCKED:
                if ext == '.mc2' or 'mastercook' in l or clue: s.add(p, type='other', title='MasterCook cookbook', path=p)
                continue                                   # .mcf is used by unrelated programs too
            if ext in PICS:
                if clue and not inprog: s.add(p, type='picture', title=P.nice(os.path.splitext(f)[0].replace('_', ' ')) or f, path=p)
                continue
            if inprog and not clue and ext not in PROGRAM: continue
            try: st = e.stat(follow_symlinks=False)
            except OSError: s.bad(); continue
            if st.st_size > (500_000_000 if ext == '.zip' else 60_000_000 if ext in PROGRAM else 15_000_000) or not st.st_size: continue
            away = getattr(st, 'st_file_attributes', 0) & 0x401000      # only in OneDrive, so opening it has to fetch it first
            kind = (6 if away else 0 if ext in PROGRAM else 1 if clue else 5 if ext == '.pdf' else 4 if ext == '.zip' else 3 if ext in COST else 2); mine.append((kind, st.st_size // 200_000, p, ext, clue))
        # a folder with a great many web pages is the handbook of some program, so all but the first ones come last
        n = 0
        for k, z, p, ext, clue in mine: n += k == 3; todo.append(((5.5 + n / 1e6 if k == 3 and n > 20 else k, z), p, ext, clue))
    def cookbook(s, p, files):
        try: got = O.cookbook(files)
        except ValueError: s.add(p, type='other', title=COOKBOOK, path=p); return
        s.keepers(got, p)
    def keepers(s, got, p):
        for r in got:
            sure = r.pop('sure', True); s.add(json.dumps([r['title'].lower(), r['ingredients'], r['steps']]), type='recipe', title=r['title'], path=p, recipe=r, sure=sure)
    def one(s, p, ext, clue):
        try:
            if ext == '.zip': return s.zip(p, clue)
            with open(far(p), 'rb') as f: b = f.read()
            s.words(p, os.path.basename(p), ext, clue, b)
        except Exception: s.bad()
    def words(s, p, name, ext, clue, b):
        if ext == '.exp' and b'\0' in b[:4000] or not R.may_be(b, ext, clue): return      # programmers have .exp files too
        text = R.read(name, b); s.keepers(P.parse_any(text, os.path.splitext(name)[0], clue), p)
        if ext == '.pdf' and clue and len(text.strip()) < 40: s.add(p, type='other', title='Scanned PDF, may be a recipe', path=p)
    def zip(s, p, clue):
        with zipfile.ZipFile(far(p)) as z:
            books = {}; size = 0
            for i in z.infolist():
                if s.stop: return
                f = i.filename.replace('\\', '/'); d, _, n = f.rpartition('/'); ext = os.path.splitext(n)[1].lower()
                if O.is_part(n): books.setdefault(d, {})[n.lower().rpartition('.')[0]] = i; continue
                if ext not in PROGRAM and ext not in DOCS or i.file_size > 15_000_000 or i.flag_bits & 1: continue
                size += i.file_size
                if size > 300_000_000: break
                try: s.words(p, n, ext, clue or any(c in f.lower() for c in CLUE), z.read(i))
                except Exception: s.bad()
            for b in books.values():
                if 'ingred' in b: s.cookbook(p, {k: z.read(i) for k, i in b.items()})
