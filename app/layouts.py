"""People write recipes in many ways. This puts the odd ones in the usual order, one ingredient on a line, so the reader knows them. Never changes a file."""
import re
import rparser as P

_W = {'a': '1', 'an': '1', 'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10', 'eleven': '11', 'twelve': '12', 'dozen': '12', 'half': '1/2', 'quarter': '1/4'}
_NW = '|'.join(sorted((w for w in _W if w not in ('a', 'an', 'half', 'quarter', 'dozen')), key=len, reverse=True))
_NUMBER = re.compile(rf"(?i)^(?:(?P<n>{_NW}|an?)(?:\s+and\s+(?:an?|one)[\s-](?P<h>half|quarter))?|(?P<f>(?:one[\s-])?half|(?:an?|one)[\s-]quarter|three[\s-]quarters?|(?:one|two)[\s-]thirds?)(?:\s+of)?(?:\s+an?)?|(?P<d>(?:an?|one|half a)\s+dozen))\s+(?=[a-z])")
_UNITS = '|'.join(sorted((re.escape(u) for u in P.LOOK if len(u) > 2), key=len, reverse=True)) + r'|oz|lb|tb|pt|qt|ml|kg|g|c|t'
_AMT = rf'(?:{P.NUM}(?:\s*(?:-|–|to)\s*{P.NUM})?)'
_MEASURE = re.compile(rf'(?i)(?<![\w./$])(?:{_AMT}\s*|(?:half\s+)?(?:an?|{_NW})\s+(?:half\s+)?(?!cans?\b|heads?\b|box|each\b|dash|jars?\b|slices?\b|sticks?\b))(?:{_UNITS})\b\.?')
VERBS = re.compile(P.VERBS.pattern.replace('preheat|', 'preheat|shake|strain|garnish|toss|wash|peel|slice|whip|layer|roast|fry|grill|rub|soak|marinate|microwave|mash|puree|toast|warm|wrap|dissolve|sift|cream|shape|muddle|put|serve over|simmer|take|leave|shred|brown|crisp|press|freeze|broil|steam|poach|braise|season|squeeze|spoon|dredge|scald|', 1), re.I)

# ---- other languages: the headings, the measures, and the little word for "of"
_ING = r"ingr[eé]dients?|zutaten|ingredientes|ingredienti|ingredi[eë]nten|ingredienser"
_DIR = r"zubereitung|anleitung|pr[eé]paration|r[eé]alisation|preparaci[oó]n|elaboraci[oó]n|modo de prepar(?:o|ar|aci[oó]n)|preparo|preparazione|procedimento|bereiding|bereidingswijze|g[oö]r s[aå] h[aä]r|fremgangsm[aå]de|fremgangsm[aå]te|tillagning"
_FOREIGN = [(re.compile(rf'(?i)^({_AMT})\s*(?:{a})(?![a-zà-ÿ])\.?\s+(?:(?:de|di|du|des|von|af|av)\s+|d[\'’])?'), u) for u, a in (
    ('teaspoon', r'tl|teel(?:ö|oe)ffel|c(?:uill?(?:[eè]res?)?)?\.?\s*[aà]\s*(?:caf[eé]|th[eé]|c)\.?|cc|cucharaditas?|cdtas?|cucchiain[oi]|theelepels?|tsk|tesked(?:ar)?|colher(?:es)?\s+(?:de\s+)?\(?ch[aá]\)?'),
    ('tablespoon', r'el|essl(?:ö|oe)ffel|c(?:uill?(?:[eè]res?)?)?\.?\s*[aà]\s*(?:soupe|s)\.?|cs|cucharadas?|cdas?|cucchiai?o?|eetlepels?|msk|spsk|matsked(?:ar)?|colher(?:es)?\s+(?:de\s+)?\(?sopa\)?'),
    ('cup', r'tassen?|tasses?|tazas?|tazz[ae]|x[ií]caras?|kopp(?:ar)?|kopjes?'), ('pinch', r'prisen?|pinc[eé]es?|pizcas?|pizzic(?:o|hi)|snuf(?:je)?|krm|nypa|pitadas?'), ('clove', r'zehen?|gousses?|dientes?|spicchi?o?|teentjes?|dentes?'),
    ('package', r'p(?:ä|ae)ckchen|pck|packung(?:en)?|paquets?|paquetes?|pacchett[oi]'), ('envelope', r'sachets?|sobres?|bustin[ae]'), ('can', r'dosen?|bo[iî]tes?|latas?|scatol[ae]'), ('slice', r'scheiben?|tranches?|rebanadas?|fett[ae]'), ('bunch', r'bund|bottes?|manojos?|mazz[oi]'),
    ('gram', r'g|gr|gramm|grammes?|gramos?|grammi'), ('kilogram', r'kg|kilos?'), ('milliliter', r'ml'), ('dl', r'dl'), ('cl', r'cl'), ('liter', r'l|litres?|litros?|litri'))]
def _foreign(L, sure=False):
    head = sure or any(re.match(rf'(?i)^\W*(?:{_DIR}|zutaten|ingredientes|ingredienti|ingredi[eë]nten|ingredienser|ingr[eé]dients)\W*(?:$|:)', l) and not P.HEAD_ING.match(l) and not P.HEAD_DIR.match(l) for l in L)
    if not head: return L
    out = []
    for l in L:
        s = re.sub(r'^[-–•*]\s*', '', l)
        for p, u in _FOREIGN:
            m = p.match(s)
            if m: l = f'{m[1]} {u} {s[m.end():]}'; break
        else:
            m = re.match(rf"({_AMT})\s+(?:de\s+|di\s+|d['’])(.+)$", s); l = f'{m[1]} {m[2]}' if m else s if re.match(r'\d', s) else l
        out.append(l)
    return out

# ---- headings in other words, and what stands behind a heading on the same line
_NEED = r"(?:what|things|stuff)(?:\s+you)?(?:['’]ll|\s+will)?\s+need|you(?:['’]ll|\s+will)?\s+need|you\s+(?:will\s+)?need|what goes in(?: it)?|shopping for it"
_DO = r"what (?:you|to) do|here['’]?s how(?: to make it| you do it)?|how (?:you|i) (?:do|make) it|how it['’]?s (?:done|made)|putting it together|let['’]?s (?:cook|bake)|making it"
_HI = re.compile(rf'(?i)^\W*(?:{_ING}|{_NEED})\b\s*[:\-–—.]*\s*$'); _HD = re.compile(rf'(?i)^\W*(?:{_DIR}|{_DO})\b\W*$')
_IN = re.compile(rf'(?i)^\W*(?:{_ING}|{_NEED})\s*(?::|\s[-–—]\s)\s*(\S.*)$'); _DN = re.compile(rf'(?i)^\W*(?:directions?|instructions?|method|preparation|procedure|{_DIR}|{_DO})\s*(?::|\s[-–—]\s)\s*(\S.*)$')
_COLS = re.compile(r'(?i)^\W*(?:(?:amounts?|qty|quantity|measures?|units?|ingredients?|items?|size)\b\W*){2,}$')
_NAME = re.compile(r'(?i)^\W*(?:recipe\s*(?:name|title|for)?|title|name of (?:the )?(?:recipe|dish)|dish)\s*:\s*(\S.{1,70})$')

def items(s):
    """'8 oz noodles, 2 tbsp butter and salt' as separate ingredients. A comma that only says how it is cut stays."""
    s = re.sub(r'\s+', ' ', s).strip(' .'); cut = lambda p: [x.strip(' ,;.') for x in re.split(p, s) if x.strip(' ,;.')]
    if ';' in s or '|' in s: return cut(r'[;|]')
    L = [x for x in cut(r',(?![^(]*\))')]; num = sum(bool(_START(x)) for x in L)
    if num * 2 > len(L) or num > 2: L = cut(r'(?:,\s*(?:and\s+)?|\s+(?:and|plus|&)\s+|\s*\+\s*)(?=(?:about\s+)?(?:\d|[½¼¾⅓⅔⅛]|(?:an?|one|two|three|half)\s))(?![^(]*\))')
    if L: L = L[:-1] + ([x for x in re.split(r'(?i)\s+and\s+', L[-1])] if len(L) > 1 and not _START(L[-1]) else [L[-1]])
    return [re.sub(r'(?i)^(?:and|plus)\s+', '', x) for x in L]
def _START(s): return re.match(rf'(?i)(?:\d|[½¼¾⅓⅔⅛]|(?:an?|half|{_NW})\s)', s)

def number(s):
    """'One and a half teaspoons salt' -> '1 1/2 teaspoons salt'. Only where a measure or a short thing follows."""
    m = _NUMBER.match(s)
    if not m: return s
    rest = re.sub(r'(?i)^of\s+', '', s[m.end():])
    if re.match(r'(?i)(?:hours?|minutes?|seconds?|days?|weeks?|months?|years?|nights?|inch(?:es)?|at a time|more|side|by one|layers?|times?|degrees)\b', rest) or re.search(r'[.!?]\s', rest) and not re.search(r'(?i)\b[a-z]{1,4}\.\s', rest): return s      # directions that go on in this line
    if m['d']: n = '6' if m['d'].lower().startswith('half') else '12'
    elif m['f']: f = m['f'].lower().replace('-', ' '); n = '3/4' if 'three' in f else '2/3' if 'two' in f else '1/3' if 'third' in f else '1/4' if 'quarter' in f else '1/2'
    else: n = _W[m['n'].lower()] + (' ' + _W[m['h'].lower()] if m['h'] else '')
    w = re.split(r'\s+', rest)[0]; known = P.unit_of(w) or re.match(r'(?i)(?:small|large|medium|heaping|level|big|scant|full)\b', w)
    if not known and (m['f'] or m['n'] and m['n'].lower() in ('a', 'an')) and not (m['f'] and len(s) < 40): return s
    return f'{n} {rest}' if known or len(s) < 40 and not s.endswith(('.', '!', '?', ':', ',')) and not VERBS.search(rest) else s

_BEHIND = re.compile(rf'(?i)^(?P<i>[^\W\d][^\d:=]{{1,44}}?)(?:\s*\.{{2,}}\s*|\s*[:=]\s+|\s+[-–—]+\s*|\s*[-–—]+\s+|\s{{2,}}|\t+|,\s+|\s*(?P<p>\()|\s+(?=\d+(?:[ /]\d+)*\s*(?:(?:{_UNITS}|small|medium|large|whole)\b\.?)?\s*$))(?P<a>{_AMT})\s*(?P<u>(?:(?:{_UNITS})\b\.?|[a-z]{{3,9}})?)(?(p)\))$')
_HEADS = re.compile(rf'(?im)^\W*(?:{_ING}|{_NEED}|{_DIR})\b')
def near(t):
    """A quick look: are there enough amounts, or a heading, for how long the text is? Manuals of programs say 'add 2 lines' now and then."""
    return len(t) < 2500 or bool(_HEADS.search(t[:60_000])) or len(t) < 60_000 and len(_MEASURE.findall(t)) >= 2 + len(t) / 700
def even(lines):
    """The same lines, in the layout that the reader knows. Whatever looks usual stays as it is."""
    L = [P.fracs(l.rstrip()) for l in lines]; full = [l for l in L if l.strip()]
    if not full: return lines
    if sum(l.lstrip()[:1] in ('>', '|') for l in full) * 2 > len(full): L = [re.sub(r'^\s*(?:[>|]\s?)+', '', l) for l in L]      # a mail that was sent on
    mail = sum(bool(re.match(r'(?i)^\s*(?:to|cc|sent|subject|date|from|reply-to|x-[a-z-]+):', l)) for l in full[:9]) > 1; keep = []
    for k, l in enumerate(L):
        m = re.match(r'(?i)^\s*(to|cc|sent|subject|reply-to|date|from|x-[a-z-]+):\s*(.*)$', l)
        if m and m[1].lower() == 'subject':
            nxt = next((x.strip() for x in L[k + 1:] if x.strip()), ''); l = m[2] if P.is_ingredient(nxt) or P.HEAD_ING.match(nxt) else ''
        elif m and (m[1].lower() not in ('date', 'from', 'to') or mail and (m[1].lower() != 'from' or '@' in l)): l = ''
        keep.append(l)
    L = keep
    dos = not any('»' in l for l in L); out = []
    for l in L:
        if dos and re.search(r'(?<![^\W\d])[«¬](?=\s*[A-Za-z])', l): l = re.sub(r'(?<![^\W\d])(\d?)\s*([«¬])(?=\s*[A-Za-z])', lambda m: (m[1] + ' ' if m[1] else '') + ('1/2' if m[2] == '«' else '1/4'), l)      # the ½ and ¼ of an old computer
        l = re.sub(r'^\s*(?:\[\s?[xX✓]?\s?\]|\(\s?\)|[○◦☐□☑✓✔❑❏❍■▪●‣►➢➤§¤]|o(?=\s+(?:\d|an?\s)))\s*(?=\S)', '', l)
        l = re.sub(r'(?<![\d/.])(\d{1,2})\s*(?:-|–|&|\+|and)\s*(?=[1-7]/[2-8]\b)', r'\1 ', l) if re.match(r'^\W*\d', l) else l      # 2-1/2 cups
        l = re.sub(r'^(\W*\d[\d /.]*)#\s*(?=[A-Za-z])', r'\1 lb ', l)      # 1# beef
        if re.match(r'^\s*[-=_*~]{3,}\s*$', l): l = ''
        out.append(l)
    k = next((k for k, l in enumerate(out) if l.strip()), None); m = re.match(r'(?i)^\s*(\S.{2,50}?)\s*(?:-{1,3}|[–—(,])\s*((?:serves|makes|yields?)\s*:?\s+\d[^()]{0,24})\)?\s*$', out[k]) if k is not None else None
    if m: out[k:k + 1] = [m[1], m[2]]
    L = _foreign([l if '\t' in l or re.search(r'\S\s{3,}\S', l) else l.strip() for l in out]); S = [l.strip() for l in L]
    # a heading with its text on the same line, and headings in other words
    out = []; named = False; first = next((k for k, s in enumerate(S) if s), 0)
    for k, l in enumerate(L):
        s = S[k]; m = _IN.match(s)
        if _COLS.match(s): out.append('Ingredients'); continue
        if m and not re.match(r'(?i)^\W*(?:to|for)\b', m[1]):
            more = items(m[1]); j = k
            if len(more) > 1 or P.is_ingredient(m[1]): out += ['Ingredients', *more, '']; continue
        if _HI.match(s) and not P.HEAD_ING.match(s): out.append('Ingredients'); continue
        if _HD.match(s) and not P.HEAD_DIR.match(s): out.append('Directions'); continue
        m = _DN.match(s)
        if m and len(m[1]) > 8: out += ['', 'Directions', m[1]]; continue
        m = _NAME.match(s) if not named and k < first + 6 else None
        if m: out.append(m[1]); named = True; continue
        out.append(l)
    L = []; other = any(re.match(rf'(?i)^\W*(?:zutaten|ingredientes|ingredienti|ingredi[eë]nten|ingredienser)\b', s) for s in S); out = _foreign(out, True) if other else out
    for l in out:                                          # several on one line: 2 cups flour, 1 cup sugar
        I = items(l) if re.search(r'[,;|]', l) and not l.rstrip().endswith('.') and _START(l.strip()) else []
        L += I if len(I) > 1 and all(_START(x) and P.is_ingredient(number(x)) for x in I) and any(P.parse_line(number(x))['unit'] for x in I) else [l]
    # two ingredients beside each other
    pair = []
    for k, l in enumerate(L):
        m = re.match(r'^\s*(\S.*?\S)(?:\s{4,}|\s*\t\s*)(\S.*)$', l)
        if m and P.is_ingredient(m[1]) and P.is_ingredient(m[2].strip()) and P.parse_line(m[1])['item'] != '': pair.append((k, m[1].strip(), m[2].strip()))
    if len(pair) > 1:
        a, b = pair[0][0], pair[-1][0]; right = [r for _, _, r in pair]; left = {k: x for k, x, _ in pair}
        L = L[:a] + [left.get(k, L[k]) for k in range(a, b + 1)] + right + L[b + 1:]
    # the amount behind the name
    back = [(k, m) for k, l in enumerate(L) if (m := _BEHIND.match(l.strip())) and not (m['u'] and not P.unit_of(m['u']) and re.match(r'(?i)(?:minutes?|mins?|hours?|hrs?|degrees|days?|weeks?|miles?|feet|inch(?:es)?|percent|people|servings?|persons?|calories)$', m['u'])) and not re.search(r'\d\.\d\d\b', m['a']) and not re.match(r'(?i)\W*(?:serves|servings?|yields?|makes|time|total|page|phone|(?:prep|cook|bak|oven)\w*(?:\s+(?:time|temp\w*))?\W*$|calories|fat|protein|carb\w*|sodium|fiber|sugars|cholesterol|step|part|chapter|date)\b', m['i'])]
    if len(back) > 2 and sum(bool(P.unit_of(m['u'] or '-')) for _, m in back) > 1 and len({m['i'].lower() for _, m in back}) == len(back):
        for k, m in back: L[k] = ' '.join(x for x in (m['a'], m['u'], m['i'].strip(' .-–—:')) if x)
    # numbers in front of the ingredients
    num = [(k, m) for k, l in enumerate(L) if (m := re.match(r'^\s*(\d{1,2})[.)]\s+(\S.*)$', l))]; listed = False; inside = set()
    for k, l in enumerate(L):
        if P.HEAD_ING.match(l): listed = True
        elif P.HEAD_DIR.match(l): listed = False
        elif listed: inside.add(k)
    strip = [(k, m) for k, m in num if k in inside or P.is_ingredient(m[2]) and P.parse_line(m[2])['unit']]
    if len(strip) > 1:
        for k, m in strip: L[k] = m[2]
    # numbers as words
    end = next((k for k, l in enumerate(L) if P.HEAD_DIR.match(l)), len(L)); word = [(k, number(l.strip())) for k, l in enumerate(L) if not (k > end and k not in inside) and _NUMBER.match(l.strip()) and len(l) < 110]; word = [(k, s) for k, s in word if s != L[k].strip()]
    if len(word) + sum(P.is_ingredient(l.strip()) for l in L) > 2:
        for k, s in word: L[k] = s
    if sum(P.is_ingredient(re.sub(r'^\s*[-–•*]\s*', '', l)) for l in L) < 2 and not any(P.HEAD_ING.match(l) for l in L): L = told(L)
    return among(L)

_BARE = re.compile(r"(?i)^(?:(?:juice|(?:grated )?(?:rind|zest|peel)|yolks?|whites?)\b.{0,12}\bof \S.{0,30}|(?:an? )?(?:pinch|dash|handful|splash|knob|bit|little|few|drizzle|some)\s+\S.{0,30}|[^\W\d][^\d:.!?]{1,28})$")
def eaten(s):
    import who
    return any((w in who.FOOD or w.rstrip('s') in who.FOOD or w in _MORE) and w not in _TOOLS for w in re.findall(r'[a-z]+', s.lower()))
_TOOLS = set('bowl box can cans cold cool cover cup cups cut dozen dry freezer fresh frozen jar pan pot package stick sticks slice small large hot mix'.split()); _MORE = set('tea water vinegar dill cucumber cucumbers cream nutmeg turnip turnips oil salt sugar spices herbs'.split())
def among(L):
    """Salt and pepper, or the juice of a lemon, between or right under the other ingredients. They have no amount in front, but they belong to the list."""
    import who
    if any(P.HEAD_ING.match(l) or P.HEAD_DIR.match(l) or who._ING.match(l) or who._DIR.match(l) for l in L): return L
    yes = [P.is_ingredient(re.sub(r'^\s*[-–•*]\s*', '', l.strip())) for l in L]; a = 0
    while a < len(L):
        if not L[a].strip(): a += 1; continue
        b = a
        while b < len(L) and L[b].strip(): b += 1
        if not any(yes) and b - a > 2 and b < len(L):      # no amounts anywhere: a few things to eat, one on a line, and then what to do with them
            I = [l.strip() for l in L[a:b]]; more = ' '.join(l.strip() for l in L[b:])
            if all(len(x) < 36 and _BARE.match(x) and not VERBS.match(x) for x in I) and sum(map(eaten, I)) * 3 > len(I) * 2 and len(set(x.lower() for x in VERBS.findall(more))) > 1 and any(VERBS.match(x) for x in re.split(r'(?<=[.!])\s+', more)): return L[:a] + ['Ingredients'] + L[a:b] + ['', 'Directions'] + L[b:]
        if sum(yes[a:b]) > 1 or sum(yes[a:b]) and b - a > 2 and sum(map(eaten, L[a:b])) > 2:
            loose = lambda s: _BARE.match(s) and len(s.split()) < 7 and not VERBS.match(s) and not re.search(r'(?i)\b(?:for|from|by|love|serves?|together|until|then|use|put)\b', s) and not (s.isupper() and not L[a].isupper())
            f = next(k for k in range(a, b) if yes[k]); s = f
            while s > a and re.match(r'(?i)^(?:juice|(?:grated )?(?:rind|zest))\b', L[s - 1].strip()): s -= 1
            e = s
            while e < b and (yes[e] or loose(L[e].strip())): e += 1
            if any(not y for y in yes[s:e]) and sum(yes[s:e]) == sum(yes): return L[:s] + ['Ingredients'] + L[s:e] + ['', 'Directions'] + L[e:]
            return L
        a = b
    return L

def told(L):
    """A recipe told in one piece: 'Take 2 cups flour, 1 cup sugar and 2 eggs. Mix it well.' The list is taken out of the sentence that has it."""
    para = [[]]
    for l in L:
        if l.strip(): para[-1].append(l.strip())
        elif para[-1]: para.append([])
    out = []; found = False
    for p in para:
        t = ' '.join(p); hit = None
        if len(_MEASURE.findall(t)) > 1 and len(set(x.lower() for x in VERBS.findall(t))) > 1 and any(VERBS.match(x) for x in re.split(r'(?<=[a-z\d)][.!:])\s+', t)):      # a story about dinner tells nobody what to do
            for s in re.split(r'(?<=[a-z)][.!:])\s+(?=[A-Z])', t):
                w = re.sub(r'(?i)^.{0,60}?(?:\b(?:take|use|you need|need|get)\s+(?=(?:an?|one|two|three|half|\d))|\b(?=(?:about\s+)?\d))', '', s, count=1); I = [number(x) for x in items(re.sub(r'\s+with\s+(?=\d)', ', ', w)) if _START(x)]
                if len(I) > 2 and len(_MEASURE.findall(s)) > 1: hit = (s, I); break
        if hit and not found:
            s, I = hit; found = True; head = p[0] if len(p) > 1 and len(p[0]) < 50 and not p[0].endswith('.') and not _MEASURE.search(p[0]) else ''; t = t[len(head):].strip() if head else t; s = s[len(head):].strip() if head and s.startswith(head) else s
            m = re.match(r'^(?:(?i:(?:how )?to make|for)\s+)?([^\W\d][^.!?\d:]{2,40})[.:]\s+(?=[A-Z]|take |use |mix )', t) if not head and not any(x.strip() for x in out) else None
            if m and len(m[1].split()) < 7 and not VERBS.match(m[1]): head = m[1][:1].upper() + m[1][1:]; t = t[m.end():]
            tail = t.replace(s, '', 1).strip() if re.match(r'(?i)^\W*(?:take|use|you need|get|have ready)\b', s) or not VERBS.search(re.split(r'\d', s)[0]) else t
            out += ([head, ''] if head else []) + ['Ingredients', *I, '', 'Directions', *(y for x in re.split(r'(?<=[a-z\d)][.!])\s+(?=[A-Z])', tail) for y in (x, '')), '']
        else: out += p + ['']
    return out if found else L

_NOT = re.compile(r'(?i)\b(?:hydrochloric|sulfuric|nitric|zinc|cement|gravel|concrete|mortar|grout|plaster|paints?|(?:paint )?thinner|primer|varnish|lacquer|epoxy|screws?|nails|bolts?|batteries|motor oil|gasoline|diesel|antifreeze|fertili[sz]er|pesticide|beakers?|test tubes?|tablets?|capsules?|needles?|yarn|wool|fabric|plywood|lumber|sandpaper|solder|(?:dry|wet|dog|cat|pet) food|(?:dish |laundry )?detergent|dish soap|bleach|ammonia|borax)\b'); _NOTDISH = re.compile(r'(?i)\b(?:clean(?:er|ing)?|polish|brass|detergent|experiment|shampoo|volcano|science|slime|play ?dough|bubbles)\b')
def food(r):
    """Not paint, concrete or an experiment."""
    return not _NOTDISH.search(r['title']) and not any(_NOT.search(i['item']) for i in r['ingredients'])
def score(t):
    """Like rparser.score, for a text whose layout was put right. It also counts what is done with drinks and salads, and headings in other languages."""
    L = [l.strip() for l in t.split('\n') if l.strip()]; k = sum(1 for l in L if P.is_ingredient(l)); u = sum(1 for l in L if P.is_ingredient(l) and P.parse_line(l)['unit']); v = len(set(x.lower() for x in VERBS.findall(t[:60000]))); a = next((n for n, l in enumerate(L) if P.HEAD_ING.match(l)), None); b = next((n for n, l in enumerate(L) if P.HEAD_DIR.match(l)), None)
    if not L: return 0
    if a is not None and b is not None and k > 2 and u: return 6 + min(k, 6)
    if a is not None and v > 1:
        end = b if b is not None and b > a else next((n for n in range(a + 1, len(L)) if L[n].endswith('.') or VERBS.match(L[n])), len(L)); I = L[a + 1:end]
        if len(I) > 2 and sum(len(x) < 60 for x in I) == len(I) and (k or b is not None or v > 2) and end < len(L): return 4 + (v > 2 or k > 1)
    if u < 2 and v > 1 and len(L) < 40 and (u and k > 1 and sum(eaten(l) for l in L if P.is_ingredient(l)) > 1 or a is not None and b is not None and a < b and b - a > 3 and sum(map(eaten, L[a + 1:b])) > 2): return 4      # likely, but someone should look
    return min(u, 8) + min(v, 5) if u > 1 and v > 1 and k / len(L) > .1 else 0
def title(L):
    """What a letter calls the recipe: 'here is the recipe for the rhubarb pie you asked for'."""
    m = re.search(r"(?i)\brecipe (?:for|of)\s+(?:(?:the|my|our|your|her|his|that|those|some|an?|making)\s+)?([a-z'’-]+(?:\s+[a-z'’-]+){0,4}?)(?=\s+(?:you|that|which|we|i|he|she|from|as|and i|so|for|is|was)\b|[.,!?:;\n]|$)", '\n'.join(L)); t = m[1].strip() if m else ''
    return ' '.join(w[:1].upper() + w[1:] if n == 0 or w not in ('and', 'with', 'of', 'the', 'in') else w for n, w in enumerate(t.split())) if len(t) > 3 else ''
HELLO = re.compile(r'(?i)^\W*(?:dear|hi|hello|hey|good (?:morning|evening|afternoon)|to whom)\b.{0,40}$')
