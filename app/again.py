"""Recognizes a recipe that is already here when the same old file is looked through again, also when a newer Recipe Box reads it a little differently."""
import os, re, difflib, unicodedata

def plain(t): return re.sub(r'[\W_]+', ' ', ''.join(c for c in unicodedata.normalize('NFKD', str(t or '')) if not unicodedata.combining(c)).lower()).strip()
def parts(r): return {x for i in r.get('ingredients') or [] if isinstance(i, dict) and i.get('item') for x in [plain(f"{i.get('amount') or ''} {i.get('unit') or ''} {i['item']}")] if x}
def place(p): return os.path.normcase(os.path.normpath(p)) if p else ''
def alike(a, b):
    a, b = ([w for x in r.get('steps') or [] for w in plain(x).split()] for r in (a, b))
    return a == b or difflib.SequenceMatcher(None, a, b, False).ratio() >= .95

class Known:
    """have: for each recipe its id, every version of it that is known, the file it came from, and whether it is on this computer."""
    def __init__(s, have):
        s.all = [(id, v, parts(v), place(src), own) for id, versions, src, own in have for v in versions]; s.title = {}; s.item = {}
        for n, (id, v, p, *_) in enumerate(s.all):
            s.title.setdefault(plain(v.get('title')), set()).add(n)
            for x in p: s.item.setdefault(x, set()).add(n)
    def find(s, r, path=''):
        """(ids that are certainly this recipe, the id of one that may be it). Only one of the two."""
        A = parts(r); t = plain(r.get('title')); same = s.title.get(t, set()); near = {}
        if not A: return [], None
        for x in A:
            for n in s.item.get(x, ()): near[n] = near.get(n, 0) + 1
        certain, best = [], (0, None)
        for n, hits in near.items():
            id, v, B, src, own = s.all[n]; share = hits / max(len(A), len(B)); named = n in same and t != 'untitled recipe'
            if own and named and (A == B and alike(r, v) or path and src == place(path) and share >= .8): certain.append(id)
            elif share >= .6 and named or share >= .9 and len(A) > 3: best = max(best, (share + named, id))
        return (list(dict.fromkeys(certain)), None) if certain else ([], best[1])
