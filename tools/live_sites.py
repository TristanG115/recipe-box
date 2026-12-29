"""Pastes real links into the reader, the way someone would: fetch the page as it is today, read it, and compare with the right answer.
Uses the page addresses from the recipe-scrapers project, one for each website, other languages first. Needs the internet, so it runs on GitHub, not on every change.

    python tools/live_sites.py pages 160
Pages change and some websites refuse computers in data centers, so those are counted apart and are not mistakes of the reader."""
import collections, concurrent.futures, glob, json, os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'), os.path.dirname(os.path.abspath(__file__))]
import webimport as W, check_reader as C
from playwright.sync_api import sync_playwright
def diff(d, x):
    """The first few lines that do not belong, and the first few that are missing."""
    if x.get('error'): return ''
    o = ''
    for a, b in ((x['lines'], d['ingredients']), (x['steps'], d.get('instructions_list') or [])):
        A, B = ''.join(map(C.flat, a)), ''.join(map(C.flat, b)); e = [t[:60] for t in a if C.flat(t) not in B][:3]; m = [t[:60] for t in b if C.flat(t) not in A][:3]
        if e or m: o += f'\n      extra {e} missing {m}'
    return o
def main(folder, most):
    pick = {}
    for f in sorted(glob.glob(os.path.join(folder, 'tests', 'test_data', '**', '*.json'), recursive=True)):
        d = json.load(open(f, encoding='utf-8'))
        if isinstance(d, dict) and d.get('ingredients') and str(d.get('canonical_url')).startswith('http') and d.get('host') not in pick: pick[d['host']] = d
    other = [d for d in pick.values() if str(d.get('language') or 'en')[:2].lower() != 'en']; en = [d for d in pick.values() if d not in other]; L = other + en[::max(1, len(en) // max(1, most - len(other)))]; L = L[:most]
    def get(d):
        try: return d, W.fetch(d['canonical_url']), ''
        except Exception as e: return d, None, str(e)[:60]
    with concurrent.futures.ThreadPoolExecutor(12) as pool: got = list(pool.map(get, L))
    n = collections.Counter(); langs = collections.Counter(); bad = []
    with sync_playwright() as p:
        g = p.chromium.launch(channel=os.environ.get('BROWSER') or None).new_page(); g.set_content('<p>')
        for f in ('text.js', 'reader.js'): g.add_script_tag(path=os.path.join(C.ROOT, f))
        for d, page, why in got:
            if not page: n['refused or gone'] += 1; continue
            x = g.evaluate("([h,u])=>{try{const r=Reader.read(h,u);return{...r,lines:r.lines}}catch(e){return{error:e.message}}}", [page[1], page[0]]); lang = (d.get('language') or '?')[:2].lower()
            if x.get('error'):
                k = 'nothing found'; J = None; d = {**d, 'host': f"{d['host']} -> {page[0][:90]} ({len(page[1])} letters, title {(page[1].split('<title', 1) + [''])[1][:60]!r})"}
            else: J = C.judge(d, x); k = 'right' if min(J[0]) >= .95 and min(J[1]) >= .95 else 'close, or the page has changed' if min(J[0]) >= .75 and min(J[1]) >= .75 else 'wrong, and it said to check' if x.get('unsure') else 'wrong'
            n[k] += 1; langs[lang] += k in ('right', 'close, or the page has changed')
            if k not in ('right',): bad.append(f"{k}: {d['host']} {[] if not J else [round(v, 2) for v in (*J[0], *J[1])]}" + (diff(d, x) if k.startswith(('wrong', 'nothing')) else ''))
    print('\n'.join(sorted(bad))); print(dict(n)); print('Languages read:', dict(langs)); opened = len(got) - n['refused or gone']; print(f"RESULT {len(got)} links, {opened} opened, {n['right']} right, {n['close, or the page has changed']} close")
if __name__ == '__main__': main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 160)
