"""Pulls plain text out of old and new document files. Read-only."""
import re, zipfile, html, os, io, struct, threading, zlib
import xml.etree.ElementTree as ET

def decode(b):
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'): return b.decode('utf-16', 'replace')
    if len(b) > 80 and b[1:400:2].count(0) > len(b[1:400:2]) * .8 and b[:400:2].count(0) < 9: return b.decode('utf-16-le', 'replace')      # two bytes for a letter, and nothing that says so
    try: return b.decode('utf-8-sig')
    except UnicodeDecodeError: return b.decode('cp1252', 'replace')

WORD = W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def docx(p):
    with zipfile.ZipFile(p) as z:
        if z.getinfo('word/document.xml').file_size > 30_000_000: return ''
        root = ET.fromstring(z.read('word/document.xml'))
    out = []
    for para in root.iter(W + 'p'):
        s = ''
        for e in para.iter():
            if e.tag == W + 't': s += e.text or ''
            elif e.tag == W + 'tab': s += ' '
            elif e.tag == W + 'br': s += '\n'
        out.append(s)
    return '\n'.join(out)

def odt(p):
    with zipfile.ZipFile(p) as z: x = z.read('content.xml').decode('utf-8', 'replace')
    x = re.sub(r'<text:(?:tab|s)\b[^>]*/>', ' ', re.sub(r'<text:line-break/>|</text:(?:p|h)>', '\n', x))
    return html.unescape(re.sub(r'<[^>]+>', '', x))

def xlsx(p):
    N = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'; out = []
    with zipfile.ZipFile(p) as z:
        names = z.namelist(); sh = []
        if 'xl/sharedStrings.xml' in names:
            sh = [''.join(t.text or '' for t in si.iter(N + 't')) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).iter(N + 'si')]
        for n in sorted(x for x in names if x.startswith('xl/worksheets/sheet')):
            for row in ET.fromstring(z.read(n)).iter(N + 'row'):
                cells = []
                for c in row.iter(N + 'c'):
                    v = c.find(N + 'v'); t = ''.join(x.text or '' for x in c.iter(N + 't'))
                    cells.append(sh[int(v.text)] if c.get('t') == 's' and v is not None else t or (v.text if v is not None else ''))
                out.append(' '.join(x for x in cells if x))
            out.append('')
    return '\n'.join(out)

def rtf(b):
    s = b.decode('latin-1'); out = []; stack = []; skip = False; i = 0
    tok = re.compile(r"\\([a-z]{1,32})(-?\d+)? ?|\\'([0-9a-fA-F]{2})|\\([^a-z])|([{}])|[\r\n]+|([^\\{}\r\n]+)", re.I)
    dest = {'fonttbl','colortbl','stylesheet','info','pict','header','footer','generator','themedata','listtable','object'}
    for m in tok.finditer(s):
        w, n, hx, sym, br, t = m.groups()
        if br == '{': stack.append(skip)
        elif br == '}': skip = stack.pop() if stack else False
        elif sym == '*': skip = True
        elif w in dest: skip = True
        elif skip: continue
        elif w in ('par', 'line', 'row', 'sect'): out.append('\n')
        elif w in ('tab', 'cell'): out.append(' ')
        elif w == 'u' and n: out.append(chr(int(n) % 65536))
        elif hx: out.append(bytes([int(hx, 16)]).decode('cp1252', 'replace'))
        elif sym and sym in '\\{}': out.append(sym)
        elif t: out.append(t)
    return ''.join(out)

_LINE = re.compile(r'(?i)<(?:(?:br|p|div|li|tr|h1|h2|h3|ul|ol)\b|/(?:p|h1|h2|h3|ul|ol)\b)[^>]*>')
def htm(b):
    t = re.sub(r'(?is)<(script|style)\b.*?(?:</\1\s*>|\Z)|<!--.*?(?:-->|\Z)', '', decode(b))
    t = re.sub(r'(?i)<t[dh]\b[^>]*>', ' ', _LINE.sub('\n', re.sub(r'\s+', ' ', t)))
    return re.sub(r'[^\S\n]+', ' ', html.unescape(re.sub(r'<[a-zA-Z/!?][^>]*>', '', t)))

def binary(b):
    """Old Word, Works and WordPerfect: keep the readable runs."""
    a = re.findall(rb'[\x09\x0a\x0d\x20-\x7e\x91-\x97\xbc-\xbe]{12,}', b)
    one = '\n'.join(x.decode('cp1252', 'replace') for x in a)
    u = re.findall(rb'(?:[\x09\x0a\x0d\x20-\x7e\xbc-\xbe]\x00){12,}', b)
    two = '\n'.join(x.decode('utf-16-le', 'replace') for x in u)
    return (two if len(two) > len(one) else one).replace('\r', '\n')

def wpd(b):
    if b[:4] != b'\xffWPC': return binary(b)
    b = b[int.from_bytes(b[4:8], 'little'):]
    b = b.replace(b'\x80', b' ').replace(b'\xcc', b'\n').replace(b'\xd0', b'\n').replace(b'\xcf', b' ')
    return '\n'.join(x.decode('latin-1') for x in re.findall(rb'[\x0a\x20-\x7e]{2,}', b))

def pdf(p):
    from pypdf import PdfReader
    r = PdfReader(p)
    return '\n\n'.join((pg.extract_text() or '') for pg in r.pages[:40])

def read(p, b=None):
    """The words in a file. b: what is in it, when it was read already or comes out of a zip file."""
    ext = os.path.splitext(p)[1].lower()
    if b is None:
        with open(p, 'rb') as f: b = f.read(60_000_000)
    import unpack
    got = unpack.words(p, b) if ext in unpack.MORE or unpack.really(p, b) != ext else None
    if got is not None: return got
    ext = unpack.really(p, b); src = io.BytesIO(b)
    if ext in ('.docx', '.docm'): return docx(src)
    if ext == '.odt': return odt(src)
    if ext == '.xlsx': return xlsx(src)
    if ext == '.eml':
        import email, email.policy
        m = email.message_from_bytes(b, policy=email.policy.default)
        b = m.get_body(('plain', 'html')); t = b.get_content() if b else ''
        return (m['subject'] or '') + '\n\n' + (htm(t.encode()) if b and b.get_content_subtype() == 'html' else t)
    if ext == '.pdf': return pdf(src)
    if b[:5] == b'{\\rtf': return rtf(b)
    if ext in ('.htm', '.html', '.mht'): return decode(b) if b'Created by The Recipe Processor' in b[:2000] else htm(b)
    if ext == '.mz2' or (ext in ('.mx2',) and b[:2] == b'PK'):
        with zipfile.ZipFile(src) as z:
            return '\n'.join(decode(z.read(n)) for n in z.namelist() if n.lower().endswith(('.mx2', '.xml')))
    if ext in ('.doc', '.dot', '.wps', '.wri'): return binary(b)
    if ext in ('.wpd', '.wp', '.wp5'): return wpd(b)
    return decode(b)

# Most files on a computer have nothing to do with food. Taking a web page apart takes 30 times as long as this look at the bytes.
# It only says no when rparser would find nothing either: that needs two cooking words, and two amounts with a measure.
_COOK = [w.encode() for w in 'preheat bake mix stir combine add pour simmer boil whisk chop fold blend cook refrigerate sprinkle beat knead drain saut grease serve roll spread melt cool chill heat place remove cover cut layer slice toss shake strain garnish whip peel fry roast grill soak wash shred brown broil steam freeze oven microwave skillet'.split() + ['slow cooker', 'crock']]
_SURE = (b'recipe', b'mmmmm', b'mastercook', b'meal-master', b'mealmaster', b'<rcpe')
_UNIT = re.compile(rb'(?m)^[^a-z0-9&\n]*(?:an? (?:pinch|dash|handful)\b|(?:(?:[0-9]|&#?[a-z0-9]+;|to\b)[^a-z0-9&\n]*)*(?:fl\.? ?|fluid )?(?:' + b'|'.join(sorted({a.lower().encode() for a in __import__('rparser').LOOK} | {b'dl', b'cl', b'oz'}, key=len, reverse=True)) + rb')\b)')      # an amount and a measure, where a line begins
_BLOCK = re.compile(rb'<(?:(?:br|p|div|li|tr|h1|h2|h3|ul|ol)\b|/(?:p|h1|h2|h3|ul|ol)\b)[^>]*>')
_ODD = (b'zutaten', b'ingredien', b'ingr\xc3\xa9dient', b'ingr\xe9dient', b'ingr&eacute;dient', b'ingredi\xc3\xabn', b'what you need')
_NEED = re.compile(rb'(?m)^\W*you(?:.{1,3}ll| will)? need\b.{0,3}$')
_ANY = re.compile(rb'(?:[0-9]|\xbd|\xbc|\xbe|&frac..;|\b(?:one|two|three|four|half|an?)\b)[ \t.(-]{0,3}(?:an? )?(?:cups?|c\.|tablespoons?|teaspoons?|tb?sps?|tbs?|ounces?|oz|pounds?|lbs?|pinch|pints?|pt|quarts?|qts?|grams?|g|kg|ml|dl|cloves?|sticks?|pkgs?|packages?|envelopes?|cans?(?= (?:of )?[a-z]+(?:\n|,|$)))\b')
_MEAS = (b'cup', b'spoon', b'tsp', b'tbs', b'ounce', b' oz', b'pound', b' lb', b'pint', b'quart', b'gram', b'0 g', b'0g', b'kg', b' ml', b'0ml', b' dl', b' c. ', b'clove', b'stick', b'pkg', b'package', b'envelope')
def may_be(b, ext, clue=False):
    if ext not in ('.txt', '.md', '.csv', '.htm', '.html', '') or b[:2] in (b'\xff\xfe', b'\xfe\xff', b'PK') or b[:5] == b'{\\rtf' or b[:200].count(0) > 60: return True
    b = b.lower(); n = 0
    if any(w in b for w in _SURE + _ODD) or len(b) < 20_000 and _NEED.search(b): return True
    for w in _COOK:
        n += w in b
        if n > (len(b) > 3000): break
    else: return False
    if clue or len(b) < 3000: return True
    if ext[1:2] in ('h', 'm') and ext != '.md': b = re.sub(rb'<[^>]*>', b' ', _BLOCK.sub(b'\n', re.sub(rb'\s+', b' ', b)))
    else: b = b.replace(b'\r', b'\n')
    m = _UNIT.search(b)
    if m and _UNIT.search(b, m.end()): return True
    if not any(w in b for w in _MEAS): return False
    k = 0
    for m in _ANY.finditer(b[:400_000]):                             # the amounts stand somewhere else on the line, or are written as words
        k += 1
        if k > 1: return True
    return False

# ---- pictures in documents. Many people keep a screenshot or a scan of a recipe in a Word file or a PDF. ----
SMALL = 10_000                                             # a logo or a line, not a page someone wants to read
KIND = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif', '.bmp': 'image/bmp', '.webp': 'image/webp'}
_pdf = threading.Lock()                                    # the part that draws a PDF can only do one thing at a time
def _zipped(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        size = {i.filename: i.file_size for i in z.infolist() if re.match(r'(?:word/media|xl/media|ppt/media|Pictures|OEBPS/images)/', i.filename) and os.path.splitext(i.filename)[1].lower() in KIND and SMALL <= i.file_size < 40_000_000}
        got = []
        try:                                               # in the order in which they stand on the page
            to = {m[1]: 'word/' + m[2] for x in re.findall(r'<Relationship\b[^>]*>', z.read('word/_rels/document.xml.rels').decode('utf-8', 'replace')) if (m := re.search(r'\bId="([^"]+)".*\bTarget="([^"]+)"', x) or (n := re.search(r'\bTarget="([^"]+)".*\bId="([^"]+)"', x)) and (None, n[2], n[1]))}
            got = [to[i] for i in re.findall(r'\br:(?:embed|id)="([^"]+)"', z.read('word/document.xml').decode('utf-8', 'replace')) if to.get(i) in size]
        except KeyError: pass
        got = list(dict.fromkeys(got + sorted(size, key=lambda n: [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', n)]))); return [(KIND[os.path.splitext(n)[1].lower()], (lambda n=n: _member(b, n))) for n in got]
def _member(b, n):
    with zipfile.ZipFile(io.BytesIO(b)) as z: return z.read(n)
def _carved(b):
    """Old Word files keep a picture in one piece."""
    out = []
    for m in re.finditer(rb'\x89PNG\r\n\x1a\n|\xff\xd8\xff', b):
        if out and m.start() < out[-1][1]: continue
        if b[m.start()] == 0x89: e = b.find(b'IEND\xaeB`\x82', m.start()); e = e + 8 if e > 0 else -1
        else:                                              # a small copy inside a photo ends first, so the end counts that comes before the next picture
            n = re.compile(rb'\x89PNG\r\n\x1a\n|(?<=\xff\xd9)[\x00-\xff]{0,600}?\xff\xd8\xff').search(b, m.start() + 3); e = b.rfind(b'\xff\xd9', m.start(), n.start() + 2 if n else len(b)); e = e + 2 if e > 0 else -1
        if e - m.start() >= SMALL: out.append((m.start(), e, 'image/png' if b[m.start()] == 0x89 else 'image/jpeg'))
    return [(k, (lambda a=a, e=e: b[a:e])) for a, e, k in out]
def _hexed(b):
    return [(k, (lambda x=x: x)) for t, h in re.findall(rb'\\(pngblip|jpegblip)\b[^{}]*?[ \r\n]((?:[0-9a-fA-F]{2}|[\r\n ])+)', b) for k, x in [('image/png' if t[0] == 112 else 'image/jpeg', bytes.fromhex(h.decode()))] if len(x) >= SMALL]
def _drawn(b, k, dots=200):
    """A page of a PDF as a picture."""
    import pypdfium2
    with _pdf:
        d = pypdfium2.PdfDocument(b)
        try:
            p = d[k]; w, h = p.get_size(); m = p.render(scale=min(dots / 72, 3400 / max(w, h, 1)), rev_byteorder=True, prefer_bgrx=False); w, h, step, n = m.width, m.height, m.stride, m.n_channels; px = bytes(m.buffer); m.close(); p.close()
        finally: d.close()
    rows = b''.join(b'\0' + px[y * step:y * step + w * n] for y in range(h)); c = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d))
    return b'\x89PNG\r\n\x1a\n' + c(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, {1: 0, 3: 2, 4: 6}[n], 0, 0, 0)) + c(b'IDAT', zlib.compress(rows, 1)) + c(b'IEND', b'')
def _all(name, b):
    import unpack
    ext = unpack.really(name, b)
    if ext in ('.jfif', '.jpe'): ext = '.jpg'
    if ext in KIND: return [(KIND[ext], lambda: b)]
    if ext in ('.tif', '.tiff'): b = unpack.tiff_pdf(b); ext = '.pdf'
    if ext == '.pages': q = unpack._quick(b, 'preview.pdf'); p = unpack._quick(b, 'preview.jpg'); b = q or p or b''; ext = '.pdf' if q else '.jpg'; return _all('x.pdf', q) if q else [('image/jpeg', lambda: p)] if p else []
    if ext == '.pdf':
        import pypdfium2
        with _pdf:
            d = pypdfium2.PdfDocument(b); n = len(d); d.close()
        return [('image/png', (lambda k=k: _drawn(b, k))) for k in range(min(n, 12))]
    if b[:5] == b'{\\rtf': return _hexed(b)
    if b[:2] == b'PK': return _zipped(b)
    return _carved(b) if ext in ('.doc', '.dot', '.wps') else []
def pictures(name, b):
    """How many pictures there are to look at."""
    try: return len(_all(name, b))
    except Exception: return 0
def picture(name, b, k):
    L = _all(name, b)
    if not 0 <= k < len(L): raise ValueError('That picture is not there.')
    return L[k][0], L[k][1]()
def blind(text):
    """Nothing to read: no letters, or signs that stand for letters nobody can look up."""
    t = re.sub(r'\s', '', text); a = sum(c.isalpha() for c in t); return a < 40 or a < len(t) * .4
def mess(text):
    """Which part of the words a scanner got wrong, such as gar/it' or 2tablespoons. 0 is none."""
    W = re.findall(r'\S+', text); return sum(bool(re.search(r"[a-z][A-Z]|[a-z][!|«»\\{}\[\]]\w|[a-z]\d[a-z]|\d[a-z]{4,}|[a-z]/[a-z]{1,3}'|',[A-Z]|\w['’](?!(?:s|t|d|m|ll|re|ve|n)\b)[A-Za-z]{2}", w) and '://' not in w) for w in W) / (len(W) or 1)
