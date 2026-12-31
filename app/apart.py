"""Runs a search for old recipes in a process of its own. Whatever happens there, a crash or a file that sends it round in circles, Recipe Box itself keeps running,
and the search goes on: first once more and slowly, one folder at a time, and then without the folder or the file where it stopped."""
import hashlib, os, queue, re, threading, time
import scan as S

SILENT = 40                                                # half seconds without a sign of life. One check that never ends keeps everything else in that process waiting
FIRST = 120                                                # the same for the start, when a virus scanner may want to look first
SAME = 600                                                 # signs of life in which nothing moved, about 3 minutes. A drive that does not answer looks like this
MOST = 20                                                  # this many places can be left out before the search is given up
STATE = 'files listed todo step where busy crew closed kinds drives'.split()

def search(to, halt, roots, own, skip, past, slow):
    """What the other process does: an ordinary search that only tells what it finds."""
    import multiprocessing as M
    M.current_process()._config['daemon'] = False          # it goes when Recipe Box goes, but it may have helpers
    S._begin(halt); s = S.Scan.saved([]); s.keep = None; one = threading.Lock(); over = threading.Event()
    def tell(*m):
        with one: to.send(m)
    def now():
        with s.lock: return {**{k: getattr(s, k) for k in STATE}, 'closed': list(s.closed), 'kinds': {k: list(v) for k, v in s.kinds.items()}, 'drives': {k: list(v) for k, v in s.drives.items()}, 'unreadable': s.unreadable}
    def at(path, what):
        tell('at', path, what); bad, _, how = os.environ.get('RECIPEBOX_TEST_APART', '').partition('=')
        if bad and what == 'names' and os.path.basename(path) == bad:
            if how == 'crash': os._exit(3)
            re.match(r'(?:a|a)+$', 'a' * 60 + 'b')         # never ends, and nothing else in this process can run
    def beat():
        while not over.wait(.3): tell('state', now()); s.stop = s.stop or halt.is_set()
    s.part = 0.; s.stop = False; s.running = True; s.roots = roots; s.own = {os.path.normcase(os.path.abspath(o)) for o in own}; s.skip = skip; s.past = past; s.slow = slow
    s.add = lambda h, late=None, twin=None, **k: tell('add', h, late, twin, k); s.at = at; s.did = lambda p: tell('did', p)
    tell('hello'); threading.Thread(target=beat, daemon=True).start(); s.run(); over.set(); tell('state', now()); tell('end'); to.close()

class Apart(S.Scan):
    """The same as Scan for everyone who asks it something."""
    def __init__(s, roots, own, *a, note=None, **k): s.note = note; s.mine = list(own); super().__init__(roots, own, *a, **k)
    def run(s):
        s.told = set(); s.last = '', ''; s.shaky = False; got = 'no'
        try:
            while not s.stop:
                s.last = '', ''; got = s.once()
                if got in ('end', 'no') or s.stop: break
                if s.note: s.note(f'The search for old recipes {got} while it was {dict(open="opening a folder", names="looking at the names in a folder", read="reading a file").get(s.last[1], "working")}{" slowly" if s.slow else ""}. Recipe Box went on without it.')
                if s.slow:                                 # one thing at a time, so it was this one
                    if not s.last[0] or len(s.skip) >= MOST: s.shaky = True; break
                    s.skip[s.last[0]] = s.last[1]
                s.slow = True
        except Exception as e: s.shaky = True; s.note and s.note(f'The search for old recipes ended early: {type(e).__name__}: {e}')
        if got == 'no' and not s.stop: return super().run()      # this computer does not allow another process
        try: s.keep and not (s.stop and not s.found) and s.keep(s.found)
        finally:
            try: s.done and s.done(s.again)
            finally: s.running = False
    def once(s):
        """One try. How it went: end, no when it could not start, or what went wrong."""
        import multiprocessing as M
        c = M.get_context('spawn'); a, b = c.Pipe(False); halt = c.Event(); p = c.Process(target=search, args=(b, halt, s.roots, s.mine, dict(s.skip), set(s.past), s.slow), daemon=True)
        try: p.start()
        except Exception: a.close(); b.close(); return 'no'
        b.close(); Q = queue.Queue(); before = set(s.told); hello = False; quiet = same = 0; was = None; asked = 0
        def hear():                                        # a message that stops halfway only holds up this thread
            try:
                while True: Q.put(a.recv())
            except Exception: Q.put(None)
        threading.Thread(target=hear, daemon=True).start()
        try:
            while True:
                if s.stop and not asked: halt.set(); asked = time.monotonic()
                if asked and time.monotonic() - asked > 3: return 'end'
                try: m = Q.get(timeout=.1 if asked else .5)
                except queue.Empty:
                    quiet += not asked
                    if quiet >= (SILENT if hello else FIRST): return 'stood still' if hello else 'no'
                    continue
                quiet = 0
                if m is None: return 'end' if asked else 'crashed' if hello else 'no'
                if m[0] == 'hello': hello = True
                elif m[0] == 'end': return 'end'
                elif m[0] == 'at': s.last = m[1:]
                elif m[0] == 'did': s.past.add(m[1])
                elif m[0] == 'state': s.take(m[1]); x = (s.listed, s.files, s.where, s.step); same = 0 if x != was else same + 1; was = x
                elif m[0] == 'add' and not s.stop:
                    k = hashlib.md5(m[1].encode('utf-8', 'replace')).hexdigest(), m[4]['path'], m[4].get('inner'); s.told.add(k)
                    if k in before: continue               # an earlier try told this already
                    try: s.add(m[1], m[2], m[3], **m[4])
                    except Exception: s.bad()
                if same >= SAME: return 'did not get any further'
        finally:
            halt.set()
            if p.is_alive(): p.join(1)
            if p.is_alive(): p.kill(); p.join(5)
    def take(s, x):
        with s.lock:
            for k in STATE: setattr(s, k, x[k])
            s.unreadable = max(s.unreadable, x['unreadable'])
    def state(s, since=0): return {**super().state(since), 'slow': s.slow, 'shaky': s.shaky, 'skipped': [{'path': p, 'file': w == 'read'} for p, w in list(s.skip.items())]}
