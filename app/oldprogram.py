"""Reads what The Recipe Processor kept, a recipe program by Jay Lichtenstein from 1990 to about 2010. Read-only.
A cookbook is a folder of files with records of a fixed size that point to each other. Worked out from the files themselves."""
import re, struct
import rparser as P

PARTS = {'names', 'index', 'ingred', 'instr', 'pointers', 'direct'}
def is_part(name): b, _, e = name.lower().rpartition('.'); return b in PARTS and e in ('rp', 'rpw')

def _recipe(title, cat, also, serves, ings, text):
    r = P.blank(P.nice(title) or 'Untitled recipe'); r['category'] = P.nice(cat); r['servings'] = serves if serves.isdigit() and 0 < int(serves) < 1000 else ''
    for a, u, item in ings:
        a = P.fracs(a.replace('\xa0', ' ').strip(' _')); u = u.strip(); item = re.sub(r'\s+', ' ', item).strip()
        if not item: continue
        if u and not re.search(r'\w', u): r['ingredients'].append({'amount': '', 'unit': '', 'item': P.nice(item).rstrip(':') + ':'}); continue      # a row of stars marks a heading
        if u.lower().startswith('as req'): a = u = ''; item += ', as needed'
        u = P.unit_of(u) or u.lower() if u else ''; r['ingredients'].append({'amount': a, 'unit': '' if u == 'each' and not a else u, 'item': item})
    text = re.sub(r'[\x00-\x09\x0b\x0c\x0e-\x1f]', '', re.sub(r'[-=_*]{10,}', '\n\n', text)); m = re.match(r'\s*Recipe Date:\s*([\d/.-]+)\s*', text)
    if m: r['made'] = m[1]; text = text[m.end():]
    lines = text.replace('\r', '').split('\n'); r['raw'] = '\n'.join([title.strip(), *(c.strip() for c in (cat, also) if c.strip()), *([f'Serves: {serves}'] if r['servings'] else []), *([f"Recipe Date: {r['made']}"] if r['made'] else []), '', *(' '.join(x.strip(' _') for x in i if x.strip(' _')) for i in ings), '', *(l.rstrip() for l in lines)]).strip(); P.credits(r, lines)
    r = P.sort_type(r)
    flat = lambda c: P._key(c.replace('-', ' ')); kept = {flat(r['category']), flat(r['sub']), ''}
    more = [P.nice(c.replace('-', ' ')) for c in ('' if r['category'] else cat, also) if flat(c) not in kept]      # the ones that Recipe Box has no type for
    if more: r['notes'] += ('\n' if r['notes'] else '') + f"In the old program this was filed under {' and '.join(more)}."
    return r

def cookbook(files):
    """files: small name of each part, such as 'ingred', and what is in it. Raises ValueError when they do not fit together."""
    try:
        ing = files['ingred']; out = []
        if 'instr' in files:                               # DOS
            names = files['names'].decode('cp437').split('\r\n') if 'names' in files else [''] * 9 ** 5; ins, index = files['instr'], files['index']
            for k in range(len(index) // 230):
                v = struct.unpack_from('<115H', index, k * 230); a, b = v[0], v[49]
                if not a and not b or 3 * k + 2 >= len(names): continue      # deleted
                if a > 48 or b > 65 or max(v[1:1 + a], default=0) * 46 >= len(ing) or max(v[50:50 + b], default=0) * 76 >= len(ins): raise ValueError('sizes')
                I = [ing[i * 46:i * 46 + 46].decode('cp437') for i in v[1:1 + a]]; S = [ins[i * 76:i * 76 + 76] for i in v[50:50 + b]]
                out.append(_recipe(*names[3 * k:3 * k + 2], '', names[3 * k + 2].strip(), [(x[1:7 + 1], x[9:15], x[16:]) for x in I], '\n'.join(s[1:1 + s[0]].decode('cp437') for s in S if s)))
        else:                                              # Windows
            ptr, text = files['pointers'], files['direct']; index = files.get('index') or b''.join(b' ' * 40 + struct.pack('<H', i + 1) + b' ' * 50 + bytes(6) for i in range(len(ptr) // 444))      # without the list of names the recipes are still there
            if len(index) % 98 or len(ptr) % 444: raise ValueError('sizes')
            for k in range(0, len(index), 98):
                x = index[k:k + 98]; no, serves = struct.unpack('<H', x[40:42])[0], struct.unpack('<i', x[94:])[0]
                if 'index' in files and not x[:40].strip() or not 0 < no <= len(ptr) // 444: continue
                v = struct.unpack_from('<111i', ptr, (no - 1) * 444); a, b = v[0], v[49]
                if not a and not b: continue
                if not 0 <= a <= 48 or not 0 <= b <= 61 or max(v[1:1 + a], default=0) * 65 > len(ing) or (max(v[50:50 + b], default=1) - 1) * 100 > len(text) or min(v[1:1 + a] + v[50:50 + b], default=1) < 1: raise ValueError('sizes')
                I = [(ing[(i - 1) * 65:i * 65].decode('cp1252', 'replace').split('\t') + ['', ''])[:3] for i in v[1:1 + a]]; c = lambda i, n: x[i:n].decode('cp1252', 'replace')
                out.append(_recipe(c(0, 40), c(42, 67), c(67, 92), str(serves), I, b''.join(text[(i - 1) * 100:i * 100] for i in v[50:50 + b]).decode('cp1252', 'replace').rstrip()))
    except (KeyError, struct.error, UnicodeDecodeError) as e: raise ValueError(str(e))
    return out

def page(t):
    """Its backup (Recipe_Backup.html) and web pages. All recipes stand in one page, one after the other."""
    import html
    clean = lambda s: html.unescape(re.sub(r'<[^>]*>', '', s)).replace('\xa0', ' ')
    text = lambda s: clean(re.sub(r'(?i)<(?:br|p|/?h\d|/p|hr|title)\b[^>]*>', '\n', re.sub(r'(?s)<!--.*?-->|\s*\n', ' ', s)))
    out = []; B = re.split(r'(?i)INGREDIENTS:\s*(?:</B>)?', t); head = B[0]
    for b in B[1:]:
        table, _, rest = b.partition('</TABLE>') if '</TABLE>' in b else re.split(r'(?i)(</table>)', b, maxsplit=1) + ['', '']
        m = re.search(r'(?i)DIRECTIONS:\s*(?:</B>)?', rest); rest = rest[m.end():] if m else rest
        end = re.search(r'-{60,}', rest); body, nxt = (rest[:end.start()], rest[end.end():]) if end else (rest, '')
        H = [x.strip() for x in text(head).split('\n') if x.strip()]; g = lambda k: next((x.split(':', 1)[1].strip() for x in H if x.lower().startswith(k)), '')
        cut = next((i for i, x in enumerate(H) if x.lower().startswith(('category:', 'sub category:', 'serves:'))), len(H)); title = next((x for x in reversed(H[:cut]) if re.search(r'\w', x)), '')
        rows = [[clean(c).strip() for c in re.split(r'(?i)<TD[^>]*>', r)[1:4]] for r in re.split(r'(?i)<TR[^>]*>', table)[1:]]
        out.append(_recipe(title, g('category:'), g('sub category:'), g('serves:'), [r for r in rows if len(r) == 3], text(body))); head = nxt
    return out
