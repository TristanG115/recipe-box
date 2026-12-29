"""Gets just the recipe from a web page. Most recipe sites carry a hidden, tidy copy for search engines."""
import re, json, html, gzip, zlib, urllib.request, urllib.error
from html.parser import HTMLParser
import rparser as P, readers as R

HELP = ' You can still copy the words from the page and use "paste a whole recipe" instead.'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0 Safari/537.36'

def clean(x):
    x = html.unescape(html.unescape(str(x or '')))
    x = re.sub(r'(?i)<br\s*/?>|</(p|li|div)>', '\n', x)
    return re.sub(r'[ \t\xa0]+', ' ', re.sub(r'<[^>]+>', '', x)).strip()

def fetch(url):
    url = url.strip()
    if not re.match(r'(?i)^https?://', url): url = 'https://' + url
    if not re.match(r'(?i)^https?://[^/\s]+\.[^/\s]+', url) or ' ' in url: raise ValueError('That does not look like a web address. Copy it from the top of the browser and try again.')
    q = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml', 'Accept-Language': 'en-US,en;q=0.9', 'Accept-Encoding': 'gzip, deflate'})
    try:
        with urllib.request.urlopen(q, timeout=25) as f:
            b = f.read(8_000_000); enc = f.headers.get('Content-Encoding', ''); cs = f.headers.get_content_charset(); url = f.geturl()
    except urllib.error.HTTPError as e:
        raise ValueError(('That page was not found. Check the address.' if e.code in (404, 410) else 'That website would not let Recipe Box read the page.') + HELP)
    except (urllib.error.URLError, OSError): raise ValueError('That page could not be opened. Check the address and the internet connection.')
    if enc == 'gzip': b = gzip.decompress(b)
    elif enc == 'deflate': b = zlib.decompress(b, -15 if b[:1] != b'\x78' else 15)
    try: return url, b.decode(cs) if cs else R.decode(b)
    except (LookupError, UnicodeDecodeError): return url, R.decode(b)

def _walk(o):
    if isinstance(o, list):
        for x in o: yield from _walk(x)
    elif isinstance(o, dict):
        t = o.get('@type', ''); t = t if isinstance(t, list) else [t]
        if any(str(x).split('/')[-1] == 'Recipe' for x in t): yield o
        for v in o.values():
            if isinstance(v, (list, dict)): yield from _walk(v)

def _steps(x):
    if isinstance(x, str): return P.split_steps(clean(x).split('\n'))if '\n' not in clean(x) else [s.strip() for s in clean(x).split('\n') if s.strip()]
    if isinstance(x, list): return [s for y in x for s in _steps(y)]
    if isinstance(x, dict):
        if x.get('itemListElement'): return _steps(x['itemListElement'])
        return _steps(x.get('text') or x.get('name') or '')
    return []

NUT = [('calories', ''), ('fatContent', ' Fat'), ('saturatedFatContent', ' Saturated Fat'), ('proteinContent', ' Protein'), ('carbohydrateContent', ' Carbohydrate'),
       ('fiberContent', ' Dietary Fiber'), ('sugarContent', ' Sugar'), ('cholesterolContent', ' Cholesterol'), ('sodiumContent', ' Sodium')]
def _time(x):
    m = re.fullmatch(r'P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:[\d.]+S)?', str(x or '').strip().upper())
    if not m: return ''
    t = int(m[1] or 0) * 1440 + int(m[2] or 0) * 60 + int(m[3] or 0); h, n = divmod(t, 60)
    return ' '.join(v for v in (f"{h} hour{'s' if h > 1 else ''}" if h else '', f"{n} minute{'s' if n > 1 else ''}" if n else '') if v)
def _first(x): return clean(x[0] if isinstance(x, list) and x else x if not isinstance(x, (list, dict)) else '')

def from_data(d):
    r = P.blank(_first(d.get('name')) or 'Untitled recipe')
    y = d.get('recipeYield'); y = y if isinstance(y, list) else [y]
    r['servings'] = max((clean(v) for v in y if v), key=len, default='')
    r['category'] = _first(d.get('recipeCategory')).split(',')[0]; P.sort_type(r)
    r['time'] = _time(d.get('totalTime')) or _time(d.get('cookTime'))
    au = d.get('author'); au = au[0] if isinstance(au, list) and au else au; r['author'] = _first(au.get('name') if isinstance(au, dict) else au)[:80]
    ing = d.get('recipeIngredient') or d.get('ingredients') or []
    if isinstance(ing, str): ing = clean(ing).split('\n')
    r['ingredients'] = [P.parse_line(clean(i)) for i in ing if isinstance(i, str) and clean(i)]
    r['steps'] = _steps(d.get('recipeInstructions'))
    n = d.get('nutrition')
    if isinstance(n, dict):
        p = [re.sub(r'\s*(calories|kcal)\b', ' Calories', clean(n[k]), flags=re.I) + (' Calories' if k == 'calories' and clean(n[k]).replace('.', '').isdigit() else '') + lab for k, lab in NUT if clean(n.get(k))]
        k = re.search(r'\d+', clean(n.get('calories')))
        if k and 0 < int(k[0]) < 5000: r['calories'] = k[0]           # the site's own number beats an estimate
        if p: r['nutrition'] = 'Per Serving: ' + '; '.join(p) + '.'
    return r

class Micro(HTMLParser):
    """Older sites label the parts of the page itself."""
    VOID = {'br', 'img', 'meta', 'link', 'input', 'hr', 'source', 'wbr'}
    def __init__(s): super().__init__(); s.st = []; s.got = {'recipeIngredient': [], 'ingredients': [], 'recipeInstructions': [], 'name': []}
    def handle_starttag(s, t, a):
        if t in s.VOID:
            for x in s.st:
                if t == 'br' and x[1]: x[2].append('\n')
            return
        p = next((x for x in (dict(a).get('itemprop') or '').split() if x in s.got), None); s.st.append((t, p, []))
    def handle_endtag(s, t):
        if not any(x[0] == t for x in s.st): return
        while s.st:
            tag, p, buf = s.st.pop()
            if p: s.got[p].append(clean(''.join(buf)))
            if t in ('p', 'li', 'div'):
                for x in s.st: x[2].append('\n')
            if tag == t: break
    def handle_data(s, d):
        for x in s.st:
            if x[1]: x[2].append(d)

def parse_page(page):
    best = None
    for m in re.finditer(r'(?is)<script[^>]*application/ld\+json[^>]*>(.*?)</script>', page):
        t = re.sub(r'^\s*(<!--|//<!\[CDATA\[)|(-->|//\]\]>)\s*$', '', m[1]).strip()
        try: data = json.loads(t, strict=False)
        except ValueError:
            try: data = json.loads(html.unescape(t), strict=False)
            except ValueError: continue
        for d in _walk(data):
            r = from_data(d)
            if r['ingredients'] and (not best or len(r['steps']) + len(r['ingredients']) > len(best['steps']) + len(best['ingredients'])): best = r
    if best: return best
    if 'itemprop' in page:
        x = Micro(); x.feed(page); g = x.got; ing = g['recipeIngredient'] or g['ingredients']
        if len(ing) > 1:
            return from_data({'name': g['name'], 'recipeIngredient': ing, 'recipeInstructions': g['recipeInstructions']})
    text = R.htm(re.sub(r'(?is)<(nav|header|footer|aside|form|noscript)\b.*?</\1>', '', page).encode())
    parts = [t for t in P.split_recipes(text) if P.score(t) >= 5]
    if parts:
        t = re.search(r'(?is)<h1[^>]*>(.*?)</h1>', page); r = P.parse_text(max(parts, key=P.score), clean(t[1]) if t else '')
        r['unsure'] = ['This page did not label its recipe, so extra words may be mixed in. Remove anything that does not belong.']; return r
    raise ValueError('No recipe was found on that page.' + HELP)

def get(url):
    url, page = fetch(url); r = parse_page(page); r['web'] = url
    if not r['steps']: r.setdefault('unsure', []).append('The website did not include the directions. You may need to add them.')
    return r
