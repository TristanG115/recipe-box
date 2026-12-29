"""Tries app/web/reader.js on more than a thousand real recipe pages, from over 600 websites in about 20 languages.
The pages and their right answers come from the recipe-scrapers project (MIT license). They are downloaded when this runs, never kept here.

    git clone --depth 1 https://github.com/hhursev/recipe-scrapers pages
    python tools/check_reader.py pages [--show 20] [--floor 97]
"""
import collections, difflib, glob, json, os, re, sys, unicodedata
from playwright.sync_api import sync_playwright
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'web')
words = lambda s: re.findall(r'[^\W_]+', unicodedata.normalize('NFKC', re.sub(r'<[^>]+>', ' ', str(s)).replace('⁄', '/')).lower())
flat = lambda s: ''.join(words(s))
def lines(x):                                             # every line of the right answer
    return [l for l in (x or []) if flat(l)]
def compare(got, want):
    """How much of the right words are there, and how much of what is there belongs."""
    a, b = collections.Counter(got), collections.Counter(want); same = sum((a & b).values())
    return same / max(1, sum(b.values())), same / max(1, sum(a.values()))
def text(i): return ' '.join(x for x in (i['amount'], i['unit'], i['item']) if x)
digits = lambda s: re.sub(r'\D', '', unicodedata.normalize('NFKC', re.sub(r'([½¼¾⅓⅔⅛⅜⅝⅞⅙⅚⅕⅖⅗⅘⅒])', r' \1', s)))
def split_right(line, i):
    """Nothing may be lost or made up when a line is split: the item is the end of the line, and the numbers before it are all in the amount."""
    l, item, amount = flat(line), flat(i['item']), i['amount']
    if not amount: return item == l and not re.match(r'\d+([.,/]\d+)? ?(g|ml|kg|cups?|tbsp|tsp|oz|EL|TL|msk|dl) \w', line)
    if l.endswith(item): head = l[:len(l) - len(item)]
    elif l.startswith(item): head = l[len(item):]            # the amount comes last, as in Japanese
    else: return False
    return digits(head) == digits(amount) and (not i['unit'] or len(head) > len(digits(head)))
def judge(d, r):
    """Judged by letters, not words, so that '200g' and '200 g' are the same."""
    chars = lambda L: ''.join(flat(x) for x in L); wi, gi = lines(d.get('ingredients')), r['lines']
    ws, gs = lines(d.get('instructions_list')), r['steps']; m = lambda a, b: difflib.SequenceMatcher(None, a, b, autojunk=False)
    def both(g, w):
        x = compare(words(' '.join(g)), words(' '.join(w)))
        if min(x) < .97:
            a, b = chars(g), chars(w)
            if a and b and len(a) * len(b) < 6e7: s = sum(z.size for z in m(a, b).get_matching_blocks() if z.size > 2); x = (max(x[0], s / len(b)), max(x[1], s / len(a)))
        return x
    # a title inside the list, such as "For the sauce", belongs to the recipe, and the right answers often leave it out
    title = lambda l: len(l) < 60 and not re.search(r'\d', l) and (l.rstrip().endswith(':') or l.isupper() or re.match(r'(for|for the|pour|für|voor|para|per|till|til|for å|a|dla|na|για)\b', l, re.I))
    known = chars(wi); body = [l for l in gi if not (title(l) and flat(l) not in known)]; known = chars(ws); said = [l for l in gs if not (title(l) and flat(l) not in known)]
    said = [l.split(': ', 1)[1] if ': ' in l[:92] and flat(l) not in known and flat(l.split(': ', 1)[1])[:60] in known else l for l in said]
    I, S = both(body, wi) if wi else (1, 1), both(said, ws) if ws else (1, 1)
    return I, S, len(gi), len(wi), [(l, i) for l, i in zip(gi, r['ingredients']) if not split_right(l, i)]
def main(folder, show=0, floor=0):
    total, wrong = [0], []; files = sorted(glob.glob(os.path.join(folder, 'tests', 'test_data', '**', '*.testhtml'), recursive=True)); out, sites, langs = [], collections.defaultdict(list), collections.defaultdict(lambda: [0, 0])
    with sync_playwright() as p:
        b = p.chromium.launch(channel=os.environ.get('BROWSER') or None); g = b.new_page(); g.set_content('<p>')
        for f in ('text.js', 'reader.js'): g.add_script_tag(path=os.path.join(ROOT, f))
        for f in files:
            if not os.path.exists(f[:-9] + '.json'): continue
            d = json.load(open(f[:-9] + '.json', encoding='utf-8')); d['ingredients'] = d.get('ingredients') or []; html = open(f, encoding='utf-8', errors='replace').read()
            if not d['ingredients']: continue              # not a recipe page
            x = g.evaluate("([h,u])=>{try{const r=Reader.read(h,u);return{...r,lines:r.lines}}catch(e){return{error:e.message}}}", [html, d.get('canonical_url') or ''])
            if x.get('error'): ok, why = False, x['error'][:60]; J = None
            else:
                J = judge(d, x); (i, s, n, w, am) = J; ok = min(i) >= .95 and min(s) >= .95; total[0] += n; wrong.extend((f, *a) for a in am)
                why = f'ingredients {i[0]:.2f}/{i[1]:.2f} ({n} of {w}), directions {s[0]:.2f}/{s[1]:.2f}'
            out.append((ok, os.path.relpath(f, folder), why, d, x)); sites[d.get('host') or os.path.dirname(f)].append(ok); l = (d.get('language') or '?')[:2].lower(); langs[l][0] += ok; langs[l][1] += 1
        b.close()
    good = sum(o[0] for o in out); s = sum(all(v) for v in sites.values())
    for o in [o for o in out if not o[0]][:show]: print('MISS', o[1], '|', o[2])
    print(f'{good} of {len(out)} pages right ({100 * good / len(out):.1f}%), {s} of {len(sites)} websites right on every page tried')
    print(f'{total[0] - len(wrong)} of {total[0]} ingredient lines split into amount, measure and item correctly ({100 - 100 * len(wrong) / total[0]:.2f}%)')
    for f, l, i in wrong[:show]: print('SPLIT', l[:90], '->', [i['amount'], i['unit'], i['item'][:50]])
    print('By language:', ', '.join(f'{k} {v[0]}/{v[1]}' for k, v in sorted(langs.items(), key=lambda x: -x[1][1])))
    if 100 * good / len(out) < floor: sys.exit('Fewer pages than there should be')
    return out
if __name__ == '__main__':
    a = sys.argv; opt = lambda n, d: float(a[a.index(n) + 1]) if n in a else d
    main(a[1], int(opt('--show', 0)), opt('--floor', 0))
