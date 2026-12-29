"""Looks through drives for recipes. Only ever reads."""
import os, sys, threading, hashlib, json
import rparser as P, readers as R

PROGRAM = {'.mxp','.mx2','.mz2','.mmf'}                    # recipe exports we can read
LOCKED = {'.mcf':'MasterCook cookbook','.mc2':'MasterCook cookbook'}
DOCS = {'.txt','.md','.csv','.eml','.odt','.xlsx','.docm','.dot','.doc','.docx','.rtf','.wps','.wpd','.wp','.wp5','.wri','.htm','.html','.pdf'}
PICS = {'.jpg','.jpeg','.png','.bmp','.gif','.webp'}
SKIP = {'windows','$recycle.bin','system volume information','programdata','appdata','node_modules','winsxs',
        '$windows.~bt','.git','recovery','perflogs','site-packages','proc','sys','dev'}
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

class Scan:
    def __init__(s, roots, own, known=(), rejected=(), keep=None):
        s.roots = roots; s.own = {os.path.normcase(os.path.abspath(o)) for o in own}; s.stop = False; s.running = True
        s.files = 0; s.unreadable = 0; s.where = ''; s.found = []; s.seen = set(known); s.already = 0; s.no = set(rejected); s.keep = keep
        threading.Thread(target=s.run, daemon=True).start()
    @classmethod
    def saved(c, found):                                   # a list left over from last time
        s = c.__new__(c); s.stop = True; s.running = False; s.files = s.unreadable = s.already = 0; s.where = ''; s.found = found; return s
    def state(s, since=0):
        return {'running': s.running, 'files': s.files, 'unreadable': s.unreadable, 'already': s.already, 'where': s.where,
                'total': len(s.found), 'found': s.found[since:since + 200]}
    def add(s, h, **k):
        h = hashlib.md5(h.encode('utf-8', 'replace')).hexdigest()
        if h in s.seen: s.already += 1; return
        s.seen.add(h); k.update(id=len(s.found), hash=h, status='rejected' if h in s.no else 'new', file=os.path.basename(k['path']) or k['path'], folder=os.path.dirname(k['path'])); s.found.append(k)
    def run(s):
        try:
            for r in s.roots: s.walk(r)
        finally:
            if s.keep and not (s.stop and not s.found): s.keep(s.found)
            s.running = False
    def walk(s, root):
        def bad(e): s.unreadable += 1
        for d, subs, files in os.walk(root, onerror=bad):
            if s.stop: return
            parts = [x.lower() for x in os.path.normpath(d).split(os.sep)]
            subs[:] = [x for x in subs if x.lower() not in SKIP and os.path.normcase(os.path.abspath(os.path.join(d, x))) not in s.own]
            s.where = d; inprog = any(x in PROGDIR for x in parts)
            if parts[-1].startswith('rpw'): s.add(d, type='other', title='The Recipe Processor folder', path=d)
            for f in files:
                if s.stop: return
                ext = os.path.splitext(f)[1].lower(); p = os.path.join(d, f); clue = any(c in p.lower() for c in CLUE)
                if ext in LOCKED:
                    if ext == '.mc2' or 'mastercook' in p.lower() or clue: s.add(p, type='other', title='MasterCook cookbook', path=p)
                    continue                               # .mcf is used by unrelated programs too
                if ext in PICS:
                    if clue and not inprog: s.add(p, type='picture', title=P.nice(os.path.splitext(f)[0].replace('_', ' ')) or f, path=p)
                    continue
                if ext not in PROGRAM and (ext not in DOCS or inprog): continue
                s.files += 1
                try:
                    if os.path.getsize(p) > (60_000_000 if ext in PROGRAM else 15_000_000): continue
                    text = R.read(p); got = P.parse_any(text, os.path.splitext(f)[0], clue)
                except Exception: s.unreadable += 1; continue
                if ext == '.pdf' and clue and len(text.strip()) < 40: s.add(p, type='other', title='Scanned PDF, may be a recipe', path=p)
                for r in got:
                    sure = r.pop('sure', True)
                    s.add(json.dumps([r['title'].lower(), r['ingredients'], r['steps']]), type='recipe', title=r['title'], path=p, recipe=r, sure=sure)
