"""Pulls plain text out of old and new document files. Read-only."""
import re, zipfile, html, os, io
import xml.etree.ElementTree as ET

def decode(b):
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'): return b.decode('utf-16', 'replace')
    try: return b.decode('utf-8-sig')
    except UnicodeDecodeError: return b.decode('cp1252', 'replace')

def docx(p):
    W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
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
    src = io.BytesIO(b)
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
_COOK = [w.encode() for w in 'preheat bake mix stir combine add pour simmer boil whisk chop fold blend cook refrigerate sprinkle beat knead drain saut grease serve roll spread melt cool chill heat place remove cover cut'.split()]
_SURE = (b'recipe', b'mmmmm', b'mastercook', b'meal-master', b'mealmaster', b'<rcpe')
_UNIT = re.compile(rb'(?m)^[^a-z0-9&\n]*(?:an? (?:pinch|dash|handful)\b|(?:(?:[0-9]|&#?[a-z0-9]+;|to\b)[^a-z0-9&\n]*)*(?:fl\.? ?|fluid )?(?:' + b'|'.join(sorted({a.lower().encode() for a in __import__('rparser').LOOK} | {b'dl', b'cl', b'oz'}, key=len, reverse=True)) + rb')\b)')      # an amount and a measure, where a line begins
_BLOCK = re.compile(rb'<(?:(?:br|p|div|li|tr|h1|h2|h3|ul|ol)\b|/(?:p|h1|h2|h3|ul|ol)\b)[^>]*>')
def may_be(b, ext, clue=False):
    if ext not in ('.txt', '.md', '.csv', '.htm', '.html', '.mht') or b[:2] in (b'\xff\xfe', b'\xfe\xff', b'PK') or b[:5] == b'{\\rtf': return True
    b = b.lower(); n = 0
    if any(w in b for w in _SURE): return True
    for w in _COOK:
        n += w in b
        if n > 1: break
    else: return False
    if clue: return True
    if ext[1] in 'hm' and ext != '.md': b = re.sub(rb'<[^>]*>', b' ', _BLOCK.sub(b'\n', re.sub(rb'\s+', b' ', b)))
    else: b = b.replace(b'\r', b'\n')
    m = _UNIT.search(b); return bool(m and _UNIT.search(b, m.end()))
