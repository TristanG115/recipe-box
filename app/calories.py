"""Estimates calories from the ingredient list. First from foods.txt, then, if allowed, from the
USDA's public food database for anything it does not know. An estimate, never a medical figure."""
import os, re, json, time, urllib.request, urllib.parse, urllib.error
import rparser as P
API = os.environ.get('RECIPEBOX_FOOD_API', 'https://api.nal.usda.gov/fdc/v1/foods/search')
CUP = {'teaspoon': 1/48, 'tablespoon': 1/16, 'fluid ounce': 1/8, 'cup': 1, 'pint': 2, 'quart': 4, 'gallon': 16, 'milliliter': 1/236.6, 'liter': 4.227, 'pinch': 1/768, 'dash': 1/384, 'dl': 1/2.366, 'cl': 1/23.66}
GRAM = {'gram': 1, 'kilogram': 1000, 'ounce': 28.35, 'pound': 453.6}
WORDS = set('a an of the and with cold hot warm cool large small medium extra fresh dried ground chopped minced diced sliced melted softened packed sifted peeled grated shredded finely coarsely roughly thinly unsalted salted boneless skinless virgin plain whole ripe frozen beaten cooked uncooked cubed crushed toasted room temperature lean low fat reduced sodium canned drained rinsed your favorite good quality about optional heaping level more divided'.split())
def one(w):
    w = w.lower()
    if w in ('molasses', 'hummus', 'asparagus', 'swiss', 'couscous', 'greens', 'herbs', 'cloves', 'leaves', 'tomatoes'): return 'tomato' if w == 'tomatoes' else w
    if w.endswith('ies') and len(w) > 4: return w[:-3] + 'y'
    if re.search(r'(ch|sh|ss|x|to)es$', w): return w[:-2]
    return w[:-1] if w.endswith('s') and not w.endswith('ss') and len(w) > 3 else w
def split(s): return [one(w) for w in re.findall(r"[a-zA-Zé'-]+", s)]

FOODS = {}
def load():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'foods.txt'), encoding='utf-8') as f:
        for l in f:
            if l.strip() and l[0] != '#':
                p = [x.strip() for x in l.split('|')] + [''] * 4; v = [float(x) if x else 0 for x in p[1:5]]; names = [n.strip() for n in p[0].split(',')]
                for n in names: FOODS[tuple(split(n))] = {'name': n, 'base': names[0], 'kcal': v[0], 'cup': v[1], 'one': v[2], 'can': v[3]}
load()

def match(name):
    """The longest known name that ends the phrase: 'peanut butter' before 'butter'."""
    w = split(name); best = None
    for drop in (False, True):
        t = [x for x in w if x not in WORDS] if drop else w
        for i in range(len(t)):
            for j in range(len(t), i, -1):
                f = FOODS.get(tuple(t[i:j]))
                if f and (best is None or (j == len(t), j - i) > best[0]): best = ((j == len(t), j - i), f)
        if best and best[0][0]: return best[1], True
    return (best[1], False) if best else (None, False)

def number(a):
    v = []
    for x in re.split(r'\s*(?:-|–|to)\s*', P.fracs(a or '').strip()):
        m = re.fullmatch(r'(?:(\d+)\s+)?(\d+)/(\d+)', x)
        if m and int(m[3]): v.append(int(m[1] or 0) + int(m[2]) / int(m[3]))
        elif re.fullmatch(r'\d*\.?\d+', x): v.append(float(x))
        else: return None
    return sum(v) / len(v) if v else None

class Finder:
    def __init__(s, path, key='', allowed=True):
        s.path, s.key, s.allowed, s.left = path, key or 'DEMO_KEY', allowed, 8
        try:
            with open(path, encoding='utf-8') as f: s.seen = json.load(f)
        except (OSError, ValueError): s.seen = {}
    def find(s, name):
        k = ' '.join(x for x in split(name) if x not in WORDS)[:80]
        if not k: return None
        if k in s.seen and (s.seen[k].get('kcal') is not None or time.time() - s.seen[k].get('t', 0) < 30 * 86400): return s.seen[k] if s.seen[k].get('kcal') is not None else None
        if not s.allowed or s.left <= 0 or time.time() < s.seen.get('*wait', {}).get('t', 0): return None
        s.left -= 1
        q = API + '?' + urllib.parse.urlencode({'api_key': s.key, 'query': k, 'pageSize': 10, 'dataType': 'Survey (FNDDS),SR Legacy,Foundation'})
        try:
            with urllib.request.urlopen(urllib.request.Request(q, headers={'User-Agent': 'RecipeBox'}), timeout=8) as f: d = json.load(f)
        except urllib.error.HTTPError as e:
            if e.code in (403, 429): s.seen['*wait'] = {'t': time.time() + 3600}; s.save()
            return None
        except (OSError, ValueError): return None
        got = {'kcal': None, 't': time.time()}
        for f in d.get('foods', []):
            t = set(split(f.get('description', ''))); e = next((n.get('value') for n in f.get('foodNutrients', []) if n.get('nutrientName') == 'Energy' and str(n.get('unitName', '')).upper() == 'KCAL'), None)
            if e is None or not set(k.split()) <= t: continue
            cup = each = 0
            for m in f.get('foodMeasures', []):
                x = str(m.get('disseminationText', '')).lower(); g = m.get('gramWeight') or 0
                if not cup and re.match(r'1 cup\b', x): cup = g
                elif not each and re.match(r'1 (medium|small|large|whole|piece|slice|item|\w+)$', x) and 'cup' not in x: each = g
            got = {'name': str(f['description'])[:80], 'kcal': float(e), 'cup': cup, 'one': each, 'can': 0, 't': time.time()}; break
        s.seen[k] = got; s.save(); return got if got['kcal'] is not None else None
    def save(s):
        with open(s.path, 'w', encoding='utf-8') as f: json.dump(s.seen, f)

def label(i): return ' '.join(x for x in (i.get('amount', '').strip(), i.get('unit', '').strip(), i.get('item', '').strip()) if x).lower()
def ingredient(i, finder, fixed):
    """kcal is its calories. g and foods are its weight and what it is, for nutrition: known even when someone typed the calories."""
    k = label(i); r = worked_out(i, k, finder)
    return {**r, 'kcal': fixed[k], 'food': '', 'sure': True, 'why': '', 'by': 'you'} if k in fixed else r
def worked_out(i, k, finder):
    row = {'key': k, 'kcal': None, 'food': '', 'sure': True, 'why': '', 'by': '', 'g': None, 'foods': []}
    item = i.get('item', ''); size = re.search(r'(\d+(?:\.\d+)?)\s*-?\s*(ounces?|oz|pounds?|lbs?|grams?|g)\b\.?', item + ' ' + i.get('unit', ''))
    name = re.sub(r'\d+(?::\d+)?', ' ', re.sub(r'\(.*?\)|\(.*$', ' ', item).split(',')[0])
    foods = []; sure = True; web = False
    for part in re.split(r'\s*/\s*|\s+or\s+', name):           # "water/rum": count it as half of each
        if not part.strip(): continue
        f, exact = match(part)
        if not f or not exact:
            g = finder.find(part) if finder else None
            if g: f, web = {**g, 'q': ' '.join(x for x in split(part) if x not in WORDS)[:80]}, True      # asked for by our own word, not by the USDA's title
        if f: foods.append(f); sure = sure and (exact or web)
        else: sure = False
    if not foods: return {**row, 'sure': False, 'why': 'Not a food I know'}
    if len(foods) > 1: sure = False
    f = {x: sum(g[x] for g in foods) / len(foods) for x in ('kcal', 'cup', 'one', 'can')}; row.update(food=' and '.join(dict.fromkeys(g['name'] for g in foods)), by='USDA' if web else 'list', foods=[{'q': g.get('q') or g['name'], 'base': g.get('base') or g.get('q') or g['name'], 'kcal': g['kcal']} for g in foods])
    sure0 = sure; n = number(i.get('amount', '')); u = i.get('unit', '').strip().lower(); g = None
    if n is None and f['kcal'] == 0: return {**row, 'kcal': 0, 'sure': sure}
    if n is None: return {**row, 'kcal': 0 if f['cup'] and f['cup'] < 60 else None, 'sure': False, 'why': 'No amount'}
    if u in GRAM: g = n * GRAM[u]
    elif u in CUP:
        if f['cup']: g = n * CUP[u] * f['cup']
        elif f['one']: g = None
        elif web: g, sure = n * CUP[u] * 150, False
    elif size: g = n * float(size[1]) * GRAM[P.unit_of(size[2])]
    elif u in ('can', 'package', 'jar', 'box', 'envelope'): g = n * f['can'] if f['can'] else None
    elif u == 'stick': g = n * 113
    elif u == 'clove' and 'garlic' in item.lower(): g = n * 3
    elif u == 'stalk' and f['one']: g = n * f['one']
    elif u == 'bunch' and f['cup']: g = n * f['cup'] * 1.5
    elif u in ('', 'each', 'slice', 'head') and f['one']:
        s = item.lower(); big = 1 if 'egg' in s else 1.25 if re.search(r'\blarge\b', s) else .7 if re.search(r'\bsmall\b', s) else 1; g = n * f['one'] * big
    if g is not None: row['g'] = int(g * 100 + .5) / 100
    if f['kcal'] == 0: return {**row, 'kcal': 0, 'sure': bool(sure0)}
    if g is None: return {**row, 'sure': False, 'why': 'I could not tell how much that weighs'}
    return {**row, 'kcal': round(g * f['kcal'] / 100), 'sure': sure}

def estimate(r, finder=None):
    rows = [ingredient(i, finder, r.get('cal') or {}) for i in r.get('ingredients') or [] if (i.get('item') or '').strip() and not (str(i['item']).rstrip().endswith(':') and not i.get('amount'))]          # not headings such as Frosting:
    total = sum(x['kcal'] or 0 for x in rows); s = str(r.get('servings') or ''); m = re.search(r'\d[\d/.]*(?:\s+\d+/\d+)?(?:\s*(?:-|–|to)\s*\d+)?', P.fracs(s)); n = number(m[0].strip()) if m else None
    unit = re.sub(r'(?i)^(servings?|people|persons?)\b.*', '', P.fracs(s)[m.end():].strip(' .,')) if m else ''
    unit = re.sub(r'(?i)^(dozen)\s+', '', unit) if not re.match(r'(?i)dozen\b', unit) else unit
    if n and re.match(r'(?i)dozen\b', unit): n *= 12; unit = re.sub(r'(?i)^dozen\s*', '', unit)
    if re.match(r'(?i)(inch|in\b|"|x\b|cups?\b|quarts?\b|pints?\b|pounds?\b)', unit): n = None
    w = unit.split()
    if w: w[-1] = {'loaves': 'loaf', 'cookies': 'cookie', 'brownies': 'brownie', 'pies': 'pie', 'smoothies': 'smoothie'}.get(w[-1].lower(), one(w[-1]))
    known = [x for x in rows if x['kcal'] is not None]
    return {'rows': rows, 'total': total, 'n': n or 0, 'each': round(total / n) if n else 0, 'unit': ' '.join(w)[:40] or 'serving', 'missing': len(rows) - len(known), 'sure': bool(rows) and all(x['sure'] for x in rows), 'any': bool(known)}
