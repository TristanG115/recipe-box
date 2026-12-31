"""Turns text (typed, scanned, or exported by old recipe programs) into recipes."""
import re, html, os, json
import xml.etree.ElementTree as ET

UNITS = {
 'teaspoon':'teaspoon teaspoons tsp tsps ts t','tablespoon':'tablespoon tablespoons tbsp tbsps tbs tb tbl T',
 'cup':'cup cups c','fluid ounce':'floz fl.oz','ounce':'ounce ounces oz','pound':'pound pounds lb lbs',
 'pint':'pint pints pt','quart':'quart quarts qt qts','gallon':'gallon gallons gal','gram':'gram grams g gm',
 'kilogram':'kilogram kilograms kg','milliliter':'milliliter milliliters ml','liter':'liter liters l',
 'pinch':'pinch pinches pn','dash':'dash dashes ds','each':'each ea','clove':'clove cloves','can':'can cans cn',
 'package':'package packages pkg pkgs pk','stick':'stick sticks','slice':'slice slices sl','jar':'jar jars',
 'bunch':'bunch bunches bn','head':'head heads','stalk':'stalk stalks','envelope':'envelope envelopes','box':'box boxes'}
LOOK = {a: u for u, al in UNITS.items() for a in al.split()}
FR = {'½':'1/2','⅓':'1/3','⅔':'2/3','¼':'1/4','¾':'3/4','⅛':'1/8','⅜':'3/8','⅝':'5/8','⅞':'7/8','⅙':'1/6','⅚':'5/6','⅕':'1/5'}
NUM = r'(?:\d+\s+\d+/\d+|\d+/\d+|\d*\.\d+|\d+)'
AMT = re.compile(rf'^({NUM}(?:\s*(?:-|–|to)\s*{NUM})?)(?=\s|[A-Za-z(]|$)\s*')
VERBS = re.compile(r'\b(preheat|bake|mix|stir|combine|add|pour|simmer|boil|whisk|chop|fold|blend|cook|refrigerate|sprinkle|beat|knead|drain|saute|sauté|grease|serve|roll|spread|melt|cool|chill|heat|place|remove|cover|cut)\b', re.I)
NUTR = re.compile(r'^\s*per serving\b', re.I)
HEAD_ING = re.compile(r'^\W*ingredients?\W*$', re.I)
HEAD_DIR = re.compile(r'^\W*(directions?|instructions?|method|preparation|steps?|procedure)\W*$', re.I)
HEAD_NOTE = re.compile(r'^\W*notes?\b\W*(.*)$', re.I)

_FR = re.compile('[' + ''.join(FR) + ']')
def fracs(s):
    if _FR.search(s):
        for k, v in FR.items(): s = re.sub(rf'(\d)\s*{k}', rf'\1 {v}', s).replace(k, v)
    return s.replace('⁄', '/')

def unit_of(w):
    w = w.rstrip('.,')
    return LOOK.get(w) or LOOK.get(w.lower())

def plural(unit, amount):
    if not unit: return ''
    n = (amount or '').split('-')[-1].split(' ')
    big = len(n) > 1 or ('/' not in n[0] and re.match(r'[\d.]+$', n[0]) and float(n[0]) > 1)
    if not big or unit in ('each', 'dl', 'cl'): return unit
    return unit + ('es' if unit.endswith(('ch', 'sh', 'x')) else '' if unit.endswith('s') else 's')

def parse_line(line):
    """'1 1/2 cups brown sugar' -> amount, unit, item"""
    s = re.sub(r'\s+', ' ', fracs(line)).strip()
    s = re.sub(r'^[•·*▢□☐]\s*', '', s)
    s = re.sub(r'^[-–]\s+', '', s)
    j = re.match(r'^(\d+)\s*[^\w\s/(½¼¾-]{1,3}\s+([A-Za-z]{3,})\b', s)   # pencil mark beside a number
    if j and unit_of(j[2]): s = j[1] + ' ' + s[j.start(2):]
    m = AMT.match(s)
    if not m:
        m2 = re.match(r'(?i)^an?\s+(pinch|dash|handful)\s+(?:of\s+)?(.+)', s)
        if m2: return {'amount': '1', 'unit': m2[1].lower(), 'item': m2[2]}
        return {'amount': '', 'unit': '', 'item': s}
    amt, rest = m[1], s[m.end():]
    # a size such as "9.5 in glass pan" or "415F" is not an amount
    if re.match(r'(?i)^(in\b|inch|°|minutes?\b|mins?\b|hours?\b|degrees)', rest) or re.match(r'(?i)^[FC]\b', rest) and amt.isdigit() and int(amt) >= 50:      # "2 C sugar" is cups, "350 F" is an oven
        return {'amount': '', 'unit': '', 'item': s}
    unit = ''
    if re.match(r'(?i)^fl\.? ?oz\.?\s|^fluid ounces?\s', rest):
        unit = 'fluid ounce'; rest = re.sub(r'(?i)^(fl\.? ?oz\.?|fluid ounces?)\s+', '', rest)
    elif re.match(r'(?i)^[dc]l\.?\s', rest): unit = rest[:2].lower(); rest = re.sub(r'^..\.?\s+', '', rest)
    else:
        w = rest.split(' ', 1)
        u = unit_of(w[0]) if w[0] else None
        if u and len(w) > 1: unit, rest = u, w[1]
    # a stray letter in front of a real unit is a misread pencil mark ("3 L tablespoons")
    w = rest.split(' ', 1)
    if unit and s[m.end():m.end()+2].strip().isalpha() and len(s[m.end():].split(' ')[0]) == 1 and len(w) > 1 and len(w[0]) > 2 and unit_of(w[0]):
        unit, rest = unit_of(w[0]), w[1]
    rest = re.sub(r'(?i)^of\s+', '', rest)
    return {'amount': re.sub(r'\s*(–|-|to)\s*', '-', amt) if re.search(r'\d\s*(–|-|to)\s*\d', amt) else amt,
            'unit': unit, 'item': rest.strip()}

_START = re.compile(r'(?i)[\W_]*(?:\d|an? |[' + ''.join(FR) + '])')      # every ingredient with an amount starts like this, and most lines of a long text do not
def is_ingredient(line):
    if not _START.match(line): return False
    p = parse_line(line)
    if not p['amount'] or not p['item']: return False
    if re.match(r'^\s*\d+[.)]\s', line): return False
    if p['unit']: return len(line) < 110
    return len(line) < 60 and not VERBS.match(p['item']) and not line.rstrip().endswith('.')

_types = None
def _key(s): return re.sub(r'(ies|y)$', 'y', re.sub(r'([^s])s$', r'\1', re.sub(r'[^a-z ]', '', s.lower().strip())))
def sort_type(r):
    """'Pies' becomes Dessert, Pie. Names it does not know are left as they are."""
    global _types
    if _types is None:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web', 'types.json'), encoding='utf-8') as f: _types = json.load(f)
    c = (r.get('category') or '').strip()
    if not c or r.get('sub'): return r
    k = _key(c); also = {_key(a): b for a, b in _types['also'].items()}
    if k in also: c = also[k]; k = _key(c)
    for t, subs in _types['types'].items():
        if _key(t) == k: r['category'] = t; return r
    for t in ['Dessert'] + list(_types['types']):
        for s in _types['types'][t]:
            if _key(s) == k: r['category'], r['sub'] = t, s; return r
    r['category'] = c[:1].upper() + c[1:]; return r

def blank(title='Untitled recipe'):
    return {'title': title, 'servings': '', 'time': '', 'intro': '', 'category': '', 'sub': '', 'author': '', 'made': '', 'updated': '', 'editors': [], 'ingredients': [], 'steps': [], 'notes': '', 'nutrition': '', 'calories': ''}

def nice(t):
    t = re.sub(r'\s+', ' ', t).strip(' *-_=#:\t')
    return re.sub(r"[^\W\d_]+(?:['’][^\W\d_]+)?", lambda m: m[0].capitalize(), t) if len(t) > 3 and t.isupper() else t

def split_steps(lines):
    steps, cur = [], []
    def flush():
        if cur: steps.append(re.sub(r'\s+', ' ', ' '.join(cur)).strip()); cur.clear()
    for l in lines:
        s = l.strip()
        if not s: flush(); continue
        m = re.match(r'^(?:step\s*)?\d{1,2}[.):]\s+(.*)', s, re.I)
        if m: flush(); s = m[1]
        elif re.match(r'^[•▢□]\s*', s): flush(); s = s[1:].strip()
        cur.append(s)
    flush()
    out = []
    for s in steps:
        if out and not re.search(r'[.!?:;)]$', out[-1]) and re.match(r'[a-z0-9]', s): out[-1] += ' ' + s
        else: out.append(s)
    return [s for s in out if len(re.sub(r'\W', '', s)) > 3]

def parse_text(text, title=''):
    """Free-form text or OCR output."""
    text = text.replace('\r\n', '\n').replace('\r', '\n').replace('\x0c', '\n\n')
    r = blank(nice(title) if title else '')
    lines = [fracs(l.rstrip()) for l in text.split('\n')]
    ing, dirs, notes, nut, early = [], [], [], [], []
    mode = None; seen_ing = False; prev_ing = False
    norm = lambda s: re.sub(r'\W', '', s).lower()
    for l in lines:
        s = l.strip()
        if not s:
            if mode == 'nut' and nut: mode = 'dir'
            dirs.append(''); prev_ing = prev_ing and _open(ing); continue
        if title and norm(s) == norm(title): dirs.append(''); continue
        if NUTR.match(s): mode = 'nut'; nut.append(s); continue
        if mode == 'nut': nut.append(s); continue
        if HEAD_ING.match(s): mode = 'ing'; seen_ing = True; continue
        if HEAD_DIR.match(s): mode = 'dir'; prev_ing = False; continue
        m = HEAD_NOTE.match(s)
        if m and (re.match(r'(?i)^\W*notes?\s*[:\-]', s) or not m[1]): mode = 'note'; notes.append(m[1]); continue
        m = re.match(r'(?i)^(?:serves|servings?|serving size|yield|makes)\b\s*:?\s*(.{1,40})$', s)
        if m and re.search(r'\d', s): r['servings'] = m[1].strip() if re.search('[1-9½⅓⅔¼¾]', m[1]) else ''; continue      # an old program wrote 0 when nobody said
        m = re.match(r'(?i)^(?:categor(?:y|ies))\s*:\s*(.+)$', s)
        if m: r['category'] = m[1].strip(); continue
        if mode == 'note': notes.append(s); continue
        if prev_ing and _open(ing): ing[-1] += ' ' + s; continue
        if is_ingredient(s): ing.append(s); seen_ing = True; prev_ing = True; continue
        if mode == 'ing':
            if len(s) < 60 and not VERBS.match(s): ing.append(s); prev_ing = True; continue
            mode = 'dir'
        prev_ing = False
        (dirs if seen_ing else early).append(s if seen_ing else l)
    if not r['title']:
        c = [e.strip() for e in early if e.strip() and len(e.strip()) < 70 and not e.strip().endswith('.')]
        if c: r['title'] = nice(c[0]); early = [e for e in early if e.strip() != c[0]]
    early = [e for e in early if len(e.strip()) > 25]
    r['ingredients'] = [parse_line(i) for i in ing]
    r['steps'] = split_steps(early + [''] + dirs)
    r['notes'] = '\n'.join(n for n in notes if n).strip()
    r['nutrition'] = re.sub(r'\s+', ' ', ' '.join(nut)).strip()
    r['title'] = r['title'] or 'Untitled recipe'
    return r

def _open(ing): return bool(ing) and ing[-1].count('(') > ing[-1].count(')')

def score(text):
    """How much does this look like a recipe? 5 or more counts."""
    lines = [l for l in text.splitlines() if l.strip()][:3000]
    n = sum(1 for l in lines if parse_line(l)['unit'] and is_ingredient(l))
    if n < 2: return 0
    v = len(set(x.lower() for x in VERBS.findall(text[:60000])))
    extra = 2 if re.search(r'(?i)\bingredients\b|per serving|recipe|preheat', text[:60000]) else 0
    dense = n / max(1, len(lines))
    return min(n, 8) + min(v, 5) + extra if (dense > .03 and v >= 2) else 0

def credits(r, lines):
    """The directions of an old program. Some lines in them say who the recipe is from, and those go to their own place."""
    import who
    was = split_steps(lines); L, got = who.take(lines, r['title'] if r['title'] != 'Untitled recipe' else ''); w = r.setdefault('was', [r['title'].lower(), r['ingredients'], []]); w[2] = w[2] + was
    who.fill(r, got); r['steps'] = r['steps'] + split_steps(L)

# ---- old recipe programs ---------------------------------------------------
def parse_mxp(text):
    out = []
    for b in re.split(r'(?im)^.*\*\s*Exported from\s+MasterCook.*$', text)[1:]:
        r = blank(); lines = b.replace('\r', '').split('\n'); i = 0
        while i < len(lines) and not lines[i].strip(): i += 1
        if i >= len(lines): continue
        r['title'] = nice(lines[i]); i += 1
        while i < len(lines) and not re.match(r'^\s*-{4,}\s+-{4,}', lines[i]):
            m = re.match(r'(?i)^\s*serving size\s*:\s*(\d+)', lines[i])
            if m: r['servings'] = m[1]
            m = re.match(r'(?i)^\s*recipe by\s*:\s*(\S.*)', lines[i])
            if m: r['author'] = m[1].strip()
            m = re.match(r'(?i)^\s*categories\s*:\s*(.+)', lines[i])
            if m: r['category'] = re.split(r'\s{2,}', m[1].strip())[0]
            i += 1
        i += 1
        while i < len(lines) and lines[i].strip():
            l = lines[i].expandtabs(8); a, u, it = l[:10].strip(), l[10:24].strip(), l[24:].strip()
            if not a and not u and r['ingredients'] and it and not lines[i][:24].strip() and it[0].islower() and r['ingredients'][-1]['item'].endswith(('--', ',')):
                r['ingredients'][-1]['item'] += ' ' + it
            elif it: r['ingredients'].append({'amount': fracs(a), 'unit': unit_of(u) or u, 'item': re.sub(r'\s*--\s*', ', ', it)})
            i += 1
        body = '\n'.join(lines[i:])
        body = re.split(r'(?m)^\s*(?:- ){5,}-?\s*$', body)
        rest = '\n'.join(body[1:]); credits(r, body[0].split('\n'))
        m = re.search(r'(?is)(per serving.*?)(?:\n\s*\n|$)', rest)
        if m: r['nutrition'] = re.sub(r'\s+', ' ', m[1]).strip()
        m = re.search(r'(?is)NOTES?\s*:\s*(.*?)(?:\n\s*\n|$)', rest)
        if m: r['notes'] = '\n'.join(x for x in (r['notes'], re.sub(r'\s+', ' ', m[1]).strip()) if x)
        out.append(r)
    return out

def parse_mx2(text):
    text = re.sub(r'<!DOCTYPE.*?>', '', re.sub(r'<\?xml.*?\?>', '', text), flags=re.S)
    text = re.sub(r'&(?!#?\w+;)', '&amp;', text)
    text = re.sub(r'&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)(\w+);', lambda m: html.unescape(m[0]), text)
    try: root = ET.fromstring(text.strip().strip('\x00'))
    except ET.ParseError: return []
    out = []
    tx = lambda e: re.sub(r'[ \t]+', ' ', ''.join(e.itertext())).strip() if e is not None else ''
    for e in root.iter('RcpE'):
        r = blank(nice(e.get('name') or '') or 'Untitled recipe'); r['author'] = (e.get('author') or '').strip()
        s = e.find('Serv'); r['servings'] = s.get('qty', '') if s is not None else ''
        c = e.find('.//CatT'); r['category'] = tx(c)
        for g in e.iter('IngR'):
            p = tx(g.find('IPrp')); u = (g.get('unit') or '').strip()
            r['ingredients'].append({'amount': fracs(g.get('qty') or '').strip(), 'unit': unit_of(u) or u if u else '',
                                     'item': (g.get('name') or '').strip() + (', ' + p if p else '')})
        for d in e.iter('DirT'): credits(r, tx(d).split('\n'))
        r['notes'] = '\n'.join(x for x in (tx(e.find('Note')), r['notes']) if x); r['raw'] = as_text(r)
        out.append(r)
    return out

# Meal-Master's way of writing recipes became the common one, and every program put its own name in the first line
MMF = re.compile(r'(?im)^(?:M{5}|-{5})(?:.*Meal-?Master.*$|.*\w.*$(?=\s+Title\s*:))')
def parse_mmf(text):
    out = []
    for b in re.split(MMF, text)[1:]:
        r = blank(); lines = b.replace('\r', '').split('\n'); steps = []; left = []; right = []; started = False
        for l in lines:
            if re.match(r'^(M{5}|-{5})\s*$', l): break
            m = re.match(r'^\s*(Title|Categories|Yield|Servings)\s*:\s*(.*)$', l, re.I)
            if m and not started:
                k = m[1].lower()
                if k == 'title': r['title'] = nice(m[2])
                elif k == 'categories': r['category'] = m[2].split(',')[0].strip()
                else: r['servings'] = m[2].strip()
                continue
            if re.match(r'^(M{5}|-{5})-+.*-+$', l): continue
            got = False
            for seg, col in ((l[:41], left), (l[41:], right)):
                m = re.match(r'^([ \d./-]{7}) ([A-Za-z ]{2}) (.+)$', seg)
                if m and not steps and (m[1].strip() or m[3].startswith('-') or LOOK.get(m[2].strip())):
                    got = True; it = m[3].strip()
                    if not m[1].strip() and it.startswith('-') and col: col[-1]['item'] += ' ' + it.lstrip('- ')
                    else: col.append({'amount': m[1].strip(), 'unit': LOOK.get(m[2].strip(), '') if m[1].strip() or m[2] != 'ea' else '', 'item': it.replace(';', ',')})
            if got: started = True
            elif l.strip() or steps: steps.append(l)
        r['ingredients'] = left + right; credits(r, steps); out.append(r)
    return out

def loose(t):
    return len(t) < 20000 and len(set(x.lower() for x in VERBS.findall(t))) >= 2

def split_recipes(text):
    """One document can hold many recipes. A new one starts at a short title line that sits
    after some directions and just before another block of ingredients."""
    import who
    L = [l.strip() for l in text.replace('\r\n', '\n').replace('\r', '\n').replace('\x0c', '\n\n').split('\n')]
    cuts = []; seen = steps = False; i = 0
    while i < len(L):
        if is_ingredient(fracs(L[i])):
            j = i; n = 0
            while j < len(L) and j < i + 6: n += is_ingredient(fracs(L[j])); j += 1
            if seen and steps and n >= 2:
                k = i - 1; best = None
                while k > 0 and k >= i - 7:
                    s = L[k]
                    if s and (s.endswith(('.', '!')) or len(s) > 60): break
                    if (s and not L[k - 1] and not s.endswith((':', ',')) and not HEAD_ING.match(s) and not HEAD_DIR.match(s)
                        and not re.match(r'(?i)(for the|serves|servings?|yield|makes|note|prep|cook time|categor|from\b)', s) and re.search('[A-Za-z]{3}', s) and not who.credit(s) and not who.bare(s)): best = k
                    k -= 1
                if best is not None: cuts.append(best); steps = False
            seen = True
        elif seen and len(L[i]) > 15 and VERBS.search(L[i]): steps = True
        i += 1
    e = [0] + cuts + [len(L)]
    return ['\n'.join(L[a:b]) for a, b in zip(e, e[1:])]

def as_text(r, more=()):
    """A recipe out of a file that people cannot read themselves, written out."""
    return '\n'.join([r['title'], *more, *([f"Servings: {r['servings']}"] if r['servings'] else []), *([f"From: {r['author']}"] if r['author'] else []), '', *(' '.join(x for x in (i['amount'], i['unit'], i['item']) if x) for i in r['ingredients']), '', *r['steps'], *([r['notes']] if r['notes'] else [])])
def within(L):
    """parse_text, but every line between the headings Ingredients and Directions is an ingredient, also a long one."""
    a = next((k for k, l in enumerate(L) if HEAD_ING.match(l)), None); b = next((k for k, l in enumerate(L) if HEAD_DIR.match(l)), None); held = {}; said = []
    if a is None: return parse_text('\n'.join(L))
    if b is None or b < a: b = next((k for k, l in enumerate(L[a + 1:], a + 1) if l.strip().endswith(':') or VERBS.match(l.strip())), a)
    L = list(L)
    for k in range(a + 1, b):
        s = fracs(L[k].strip()); u = s
        if len(s) >= 60 and s.endswith(('.', '!')) and not re.match(r'[\d(]', s) and not VERBS.match(s): said.append(s); L[k] = ''; continue      # a remark, not something to buy
        if s and len(s) < 320 and not re.match(r'\d+[.)]\s', s) and not NUTR.match(s) and not HEAD_NOTE.match(s) and (not is_ingredient(s) and (len(s) >= 60 and re.match(r'\d', s) or VERBS.match(s) and not s.endswith('.'))): L[k] = f'1 zq{k}zq'; held[f'zq{k}zq'] = u
    r = parse_text('\n'.join(L)); r['ingredients'] = [parse_line(held[i['item']]) if i['item'] in held else i for i in r['ingredients']]; r['notes'] = '\n'.join(x for x in [r['notes']] + said if x); return r
def norm_(s): return re.sub(r'\W', '', s).lower()
def lined(text): return text.replace('\r\n', '\n').replace('\r', '\n').replace('\x0c', '\n\n')
def parse_any(text, name='', clue=False, full=False, one=False):
    """All recipes found in one file's text. full: also what the older reader made of it (was), and where it stands in the file (lines, raw)."""
    import who, layouts as Y
    if re.search(r'(?i)Exported from\s+MasterCook', text): got = parse_mxp(text)
    elif '<RcpE' in text: got = parse_mx2(text)
    elif 'Created by The Recipe Processor' in text and re.search('(?i)<td', text):
        import oldprogram
        got = oldprogram.page(text)
    elif MMF.search(text): got = parse_mmf(text)
    else:
        got = []; parts = split_recipes(text); at = 0; parts = ['\n'.join(parts)] if one else parts; file = who.named(name) if name else ''
        for t in parts:
            a = at; at += t.count('\n') + 1; n = score(t); L = t.split('\n'); near = n >= 5 or clue or Y.near(t); E = Y.even(L) if near and len(t) < 20_000 else L
            if n < 5 and len(t) < 5000:
                T = who.tidy(L); both = any(HEAD_ING.match(l) for l in T) and any(HEAD_DIR.match(l) for l in T); T = '\n'.join(T); k = sum(1 for l in T.split('\n') if is_ingredient(l) and parse_line(l)['unit']); n = max(n, score(T), 4 if k > 3 and k / len([l for l in L if l.strip()]) > .3 and (clue or VERBS.search(T)) or both and k > 1 else 0)
            if n < 5 and near and len(t) < 20_000: n = max(n, Y.score('\n'.join(who.tidy(E))))
            if n < 5 and not (n >= 3 or clue and (n or loose(t))): continue
            old = parse_text(t); swap = name and len(parts) == 1; o = old['title']
            if swap and (o == 'Untitled recipe' or n < 5): o = nice(re.sub(r'[_\-]+', ' ', name))
            C, more = who.take(E); r = within(who.tidy(C))
            if not clue and not Y.food(r): continue
            if Y.HELLO.match(r['title']): r['title'] = Y.title(L) or 'Untitled recipe'; o = r['title'] if n >= 5 else o
            r['title'] = re.sub(r'(?i)^(?:(?:fwd?|re|aw|wg)\s*:\s*)+(?=\S)', '', r['title']); T = r['title']; own = n >= 3 and next((norm_(l) for l in C if l.strip()), 0) == norm_(T)      # the first line of the page
            if swap and file and (T == 'Untitled recipe' or n < 5 and not own or who.bare(T) and not who.bare(file)):
                if who.bare(T) and not more['author']: more['author'] = who.bare(T)
                r['title'], w = who.of_title(file); more['title'] = ''; more['author'] = more['author'] or w
            elif swap and not more['author']: more['author'] = who.of_title(file)[1] if file else ''
            # a short direction above the ingredients is easy to take for a title that was not needed
            top = next((k for k, l in enumerate(C) if is_ingredient(fracs(l.strip()))), 0); said = ' '.join(r['steps']); r['steps'][0:0] = [s for s in (l.strip() for l in C[:top]) if s.endswith('.') and len(s) <= 25 and VERBS.match(s) and s not in said]
            who.fill(r, more); r['steps'] = [s for s in r['steps'] if norm_(s) != norm_(r['title'])]; who.front(r, C); r['sure'] = n >= 5; r['was'] = [o.lower(), old['ingredients'], old['steps']]; r['lines'] = [a, at]; got.append(r)
    got = [sort_type(r) for r in got if r['ingredients'] or r['steps']]
    for r in got:
        if not full:
            for k in ('was', 'lines', 'raw'): r.pop(k, None)
    return got
