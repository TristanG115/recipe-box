"""Directions that are one long block become clear steps. No word is changed, only where a step ends. The web version has the same in text.js."""
import re
LONG = 320                                                 # letters. Shorter ones are easy enough to follow
_STOP = re.compile(r'[.!?]+["\'”’)\]]*\s+'); _NEVER = set('mr mrs ms dr st no approx vs e.g i.e eg ie incl'.split()); _UNIT = set('tsp tsps tbsp tbsps tbs tb oz lb lbs pkg pkgs pkt min mins hr hrs sec deg pt qt gal c t f sq in ft med lg sm temp ea doz env'.split())
_WAIT = re.compile(r'(?i)\b(?:hours?|hrs?|minutes?|mins?|days?|weeks?|overnight|until|till)\b')
_STAGE = re.compile(r'(?i)^(?:meanwhile|drain|remove|in an?|for the|when|once|after|transfer|roll|shape|dissolve|melt|sprinkle|spread|to (?!taste)|on the|the next|next|finally|lastly|serve)\b')
_HEAT = re.compile(r'(?i)^(?:bake|roast|grill|broil|(?:pre)?heat (?:the )?oven)\b')
_STICK = re.compile(r"(?i)^(?:it|they|this|these|that|do not|don['’]t|be (?:careful|sure)|continue|repeat|also|or|but|and|then|you|if|note|make sure|mixture|should|cool by)\b")
_NOTE = re.compile(r'(?i)^(?:(notes?|n\.?b\.?|tips?|hints?|p\.?s\.?)|(?:notes?|tips?|hints?) (?:from|by|on|about) [^:.]{1,40}|variations?|to store|storage)\s*:\s*'); _NUMBERED = re.compile(r'(?i)\bsteps?\s+(?:\d|one|two|three|four)')
_up = lambda c: c.upper() == c != c.lower()

def _cut(t, small):
    out = []; a = 0
    for m in _STOP.finditer(t):
        n = t[m.end():m.end() + 2]
        if not n: continue
        w = re.search(r'(\S*)$', t[a:m.start()])[1].lower().lstrip('(').replace('°', ''); w = re.sub(r'^[\d/.-]+', '', w); s = t[a:m.start()]
        if t[m.start()] == '.' and (w in _NEVER or w in _UNIT and not (_up(n[0]) and n[1:].isalpha() and n[1:].islower())) or s.count('(') > s.count(')') + m[0].count(')'): continue
        if _up(n[0]) and (n[0] in 'AI' or n[1:].isalpha() or n[1:] in ("'", '’')) or n[0].isdigit() or n[0] in '"“(' or small and n[0].isalpha(): out.append(t[a:m.end()].strip()); a = m.end()
    out.append(t[a:].strip()); return [x for x in out if x]
def sentences(t):
    L = _cut(t, False); return L if len(L) > 3 else max(_cut(t, True), L, key=len)      # some people never use a capital

def split(t):
    """The steps in one block. The best places to end one are after waiting, and before something new begins."""
    if len(t) <= LONG: return [t]
    L = sentences(t); n = len(L)
    if not 3 < n < 300: return [t]
    best = [0] + [10 ** 9] * n; at = [0] * (n + 1)
    for b in range(1, n + 1):
        size = -1
        for a in range(b - 1, max(-1, b - 13), -1):
            size += len(L[a]) + 1; c = best[a] + 10 + (12 if size < 50 else 0 if size <= 190 else (size - 190) // 5)
            if a: c += 40 if _STICK.search(L[a]) else (-8 if _WAIT.search(L[a - 1]) else 0) - (20 if _HEAT.search(L[a]) else 8 if _STAGE.search(L[a]) else 0)
            if c < best[b]: best[b] = c; at[b] = a
    out = []; b = n
    while b: out.insert(0, ' '.join(L[at[b]:b])); b = at[b]
    return out
def apart(steps):
    """All directions of a recipe. When they speak of step 3, the numbers have to stay what they are."""
    return list(steps) if any(_NUMBERED.search(s) for s in steps) else [x for s in steps for x in split(re.sub(r'\s+', ' ', s).strip())]
def clear(r):
    """The directions of a recipe that was just read. A note at the end goes to the notes."""
    S = list(r['steps']); more = []
    while len(S) > 1 and _NOTE.match(S[-1]): m = _NOTE.match(S[-1]); s = S.pop(); more.insert(0, s[m.end():] if m[1] else s)
    r['steps'] = apart(S); r['notes'] = '\n'.join(x for x in (r.get('notes') or '', *more) if x); return r
