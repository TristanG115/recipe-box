"""Files that a recipe can hide in, besides the usual ones: other programs, saved mail, packed folders, wrong or missing endings. Read-only, and nothing in them is ever run."""
import bz2, csv, gzip, io, json, os, re, struct, tarfile, zipfile
import xml.etree.ElementTree as ET
import readers as R, rparser as P

TEXT = {'.text', '.asc', '.markdown', '.tsv', '.tab', '.cook', '.crumb', '.recipe', '.rcp', '.prn', '.1st', '.ans', '.me'}
MORE = TEXT | {'.dotx', '.dotm', '.ott', '.sxw', '.stw', '.fodt', '.abw', '.zabw', '.pptx', '.pptm', '.ppsx', '.potx', '.ppt', '.pps', '.pub', '.one', '.xls', '.xlt', '.xlr', '.xlsm', '.xltx', '.ods', '.sxc', '.fods', '.msg', '.oft', '.mbox', '.mbx', '.emlx',
        '.mht', '.mhtml', '.xhtml', '.shtml', '.xht', '.epub', '.xps', '.oxps', '.pages', '.json', '.xml', '.fdx', '.fdxz', '.paprikarecipe', '.paprikarecipes', '.melarecipe', '.melarecipes', '.rkeeper', '.wdb', '.lwp', '.sam', '.wpt', '.wps', '.tif', '.tiff', '.jfif', '.jpe', '.tar', '.tgz', '.gz', '.bz2', '.tbz'}
# what holds no words or belongs to a program. Everything else without a known ending gets a short look.
NEVER = set('''.exe .dll .sys .msi .msp .cab .iso .img .vhd .vhdx .vmdk .vdi .ocx .drv .cpl .scr .com .lnk .url .ini .inf .cfg .conf .reg .cat .mui .pdb .lib .obj .o .a .so .class .jar .war .pyc .pyd .pyo .whl .py .js .mjs .cjs .ts .tsx .jsx .css .scss .less .map .c .h .cc .cpp .hpp .cs .vb .vbs .java .go .rs .rb .php .pl .lua .swift .kt .sh .bat .cmd .ps1 .psm1 .psd1 .sql .r .m
.mp3 .wav .wma .m4a .aac .flac .ogg .mid .midi .mp4 .m4v .avi .mov .wmv .mkv .mpg .mpeg .flv .webm .vob .ifo .srt .psd .ai .eps .svg .ico .cur .ani .icns .ttf .otf .woff .woff2 .eot .fon .raw .xmp .cr3 .crw .nrw .orf .rw2 .pef .srw .sr2 .raf .x3f .3fr .iiq .dcr .kdc .mrw .psb .lrcat .lrdata .lrprev .lrtemplate .dop .pp3 .cos .cop .cot .on1 .aae .gpx .heif .hif .avif .jp2 .jxr .exr .hdr .tga .cube .icc .icm .cr2 .nef .arw .dng .thm .db .db3 .sqlite .sqlite3 .ldb .mdf .ldf .edb .etl .evtx .dmp .log .lock .sum .sig .pem .crt .cer .key .pfx .p12 .nupkg .vsix .crx .apk .ipa .dmg .pkg .deb .rpm
.dwg .dxf .stl .obj .fbx .blend .unity .prefab .meta .asset .pak .uasset .sav .bin .rom .nes .torrent .part .crdownload .tmp .cache .manifest .resx .csproj .sln .vcxproj .yml .yaml .toml .po .mo .pot .qm .hlp .chm .cnt .gid .wim .esd .pm .pod .vim .cts .mts .tcl .tm .el .idl .hxx .cxx .inc .tmpl .ejs .vue .svelte .cshtml .aspx .ascx .asp .jsp .graphql .proto .cmake .mk .am .in .ac .m4 .1 .3 .5 .7 .8 .3pm .snap .patch .diff .golden .expected .out .flow .terminfo .xsd .xsl .xslt .dtd .wsdl .plist .strings .lang .nls .mum .admx .adml .ps1xml .cdxml .mof .sty .cls .dtx .dict .aff .dic .t .pyi .ipynb .dectest .tutor .editorconfig .nsi .iss .spec .rc .def .natvis .props .targets .lng .gitignore .gitattributes .npmignore .swf .fla .als .ptx .qbw .qbb .tax'''.split())
SPARE = {'.bak', '.old', '.orig', '.sav', '.save', '.backup', '.copy', '.tmp', '.wbk', '.asd', '.txt~', '.000', '.001'}

def really(name, b):
    """The ending that the file should have had. People rename files, and some have no ending at all."""
    e = os.path.splitext(name)[1].lower(); h = b[:4096]
    if b'%PDF-' in h[:1024]: return '.pdf'
    if h[:5] == b'{\\rtf': return '.rtf'
    if h[:4] == b'\xffWPC': return '.wpd'
    if h[:3] == b'\xff\xd8\xff': return '.jpg'
    if h[:4] == b'\x89PNG': return '.png'
    if h[:4] in (b'II*\0', b'MM\0*'): return '.tif'
    if h[:2] == b'\x1f\x8b': return e if e in ('.paprikarecipe', '.tgz', '.gz') else '.gz'
    if h[:4] == b'PK\3\4':
        if e in ('.docx', '.docm', '.odt', '.xlsx', '.mz2', '.epub', '.paprikarecipes', '.melarecipes'): return e
        try: N = zipfile.ZipFile(io.BytesIO(b)).namelist()
        except (zipfile.BadZipFile, ValueError, OSError): return e
        for k, x in (('word/document.xml', '.docx'), ('xl/workbook.xml', '.xlsx'), ('ppt/', '.pptx'), ('QuickLook/', '.pages'), ('Index/Document.iwa', '.pages'), ('META-INF/container.xml', '.epub')):
            if any(n.startswith(k) for n in N): return x
        if any(n.lower().endswith('.fpage') for n in N): return '.xps'
        if 'content.xml' in N: return '.ods' if b'spreadsheet' in b[:300] or e in ('.ods', '.sxc') else '.odt'
        return '.epub' if e == '.epub' else '.zip'
    if h[:8] == b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1':
        try: N = set(parts(b))
        except Exception: return e
        return '.doc' if 'WordDocument' in N else '.xls' if N & {'Workbook', 'Book'} else '.ppt' if 'PowerPoint Document' in N else '.msg' if any(n.startswith('__substg1.0_') for n in N) else e if e in ('.pub', '.wps', '.wdb') else '.pub'
    if h[:5] == b'From ' and b'\nFrom: ' in b'\n' + h.replace(b'\r', b''): return '.mbox'
    l = h.lstrip(b'\xef\xbb\xbf \r\n\t').lower()
    if e not in ('.eml', '.mht') and re.match(rb'(?:from|mime-version|return-path|received|message-id|subject|x-[a-z-]+|date): ', l) and b'\nmime-version:' in b'\n' + l: return '.mht' if b'multipart/related' in l and b'saved by' in l or e == '.mhtml' else '.eml'
    if l[:1] == b'<' and e not in ('.mx2', '.xml', '.fdx', '.fodt', '.fods', '.abw', '.mxp') and re.match(rb'(?:<\?xml[^>]*>\s*)?(?:<!--.*?-->\s*)*<(?:!doctype html|html|head|body|meta|title)', l, re.S): return e if e in ('.html', '.htm') else '.html'
    return e
OLE = {'.msg', '.oft', '.pub', '.ppt', '.pps', '.xls', '.xlt', '.xlr'}
CODE = re.compile(r'(?i)[\\/](?:src|lib|libs|bin|share|include|tests?|vendor|dist|build|packages|locales?|node_modules|site-packages|\.[^\\/]+)[\\/]')
def zipped(p): return p.lower().endswith('.zip')
def wordy(h):
    """The first part of a file with an unknown ending: is it something with words in it?"""
    if h[:4] in (b'PK\3\4', b'\xd0\xcf\x11\xe0', b'\xffWPC') or b'%PDF-' in h[:1024] or h[:5] in (b'{\\rtf', b'From '): return True
    if h[:2] in (b'\xff\xfe', b'\xfe\xff') or len(h) > 80 and h[1:80:2].count(0) > 34: return True
    t = h[:2048]; return len(t) > 40 and b'\0' not in t and sum(c < 32 and c not in (9, 10, 12, 13, 26) for c in t) < 3 and t.count(b' ') + t.count(b'\n') > len(t) * .08

# ---- old Office files
def parts(b):
    import pages
    return pages._ole(b)
def runs(b):
    """The longest pieces of text in a file of a program that nobody has any more."""
    two = '\n'.join(m.decode('utf-16-le', 'ignore') for m in re.findall(rb'(?:[\x09\x0a\x0b\x0d\x20-\x7e\xa0-\xff]\x00|[\x10-\x44]\x20){8,}', b))
    one = '\n'.join(m.decode('cp1252', 'replace') for m in re.findall(rb'[\x09\x0a\x0b\x0d\x20-\x7e\x91-\x97\xa0-\xff]{8,}', b))
    good = lambda t: len(re.findall(r'[A-Za-z]{3,}', t)); return re.sub(r'[\r\x0b]', '\n', two if good(two) * 2 >= good(one) else one)
def ppt(b):
    d = parts(b)['PowerPoint Document']; out = []
    def go(a, z):
        while a + 8 <= z:
            v, k, n = struct.unpack_from('<HHI', d, a); a += 8
            if v & 15 == 15: go(a, min(a + n, z))
            elif k in (4000, 4008):
                t = d[a:a + n].decode('utf-16-le' if k == 4000 else 'cp1252', 'replace'); t = re.sub(r'[\r\x0b]', '\n', t)
                if t not in out: out.append(t)
            a += n
    go(0, len(d)); return '\n'.join(out)
def num(v):
    """0.5 in a cell was typed as 1/2."""
    n = int(v); f = round(v - n, 2); k = {.5: '1/2', .25: '1/4', .75: '3/4', .33: '1/3', .67: '2/3', .66: '2/3', .13: '1/8', .12: '1/8'}.get(f)
    return str(n) if not f else f'{n} {k}' if k and n else k or f'{v:g}'
def xls(b):
    """The rows of an old Excel or Works sheet."""
    F = parts(b); d = F.get('Workbook') or F['Book']; at = 0; S = []; rows = {}; sheet = 0; recs = []
    while at + 4 <= len(d):
        k, n = struct.unpack_from('<HH', d, at); recs.append((k, d[at + 4:at + 4 + n])); at += 4 + n
        if not k and not n: break
    for i, (k, x) in enumerate(recs):
        if k == 0x2F: raise ValueError                    # locked with a password
        if k == 0x809: sheet += 1
        elif k == 0xFC:
            B = [x]
            for kk, y in recs[i + 1:]:
                if kk != 0x3C: break
                B.append(y)
            S = _shared(B)
        else:
            put = lambda v: rows.setdefault((sheet, struct.unpack_from('<H', x)[0]), {}).__setitem__(struct.unpack_from('<H', x, 2)[0], v); rk = lambda v: ((v & 0xFFFFFFFC) - (1 << 32 if v & 0x80000000 else 0) >> 2 if v & 2 else struct.unpack('<d', b'\0\0\0\0' + struct.pack('<I', v & 0xFFFFFFFC))[0]) / (100 if v & 1 else 1)
            if k == 0xFD: n = struct.unpack_from('<I', x, 6)[0]; put(S[n] if n < len(S) else '')
            elif k == 0x27E: put(num(rk(struct.unpack_from('<I', x, 6)[0])))
            elif k == 0x203: put(num(struct.unpack_from('<d', x, 6)[0]))
            elif k == 0x204: n = struct.unpack_from('<H', x, 6)[0]; put(x[9:9 + n * 2].decode('utf-16-le', 'replace') if len(x) > 8 and x[8] == 1 and len(x) == 9 + 2 * n else x[9:9 + n].decode('cp1252', 'replace') if len(x) == 9 + n else x[8:8 + n].decode('cp1252', 'replace'))
            elif k == 0xBD:
                r, c = struct.unpack_from('<HH', x)
                for j in range((len(x) - 6) // 6): rows.setdefault((sheet, r), {})[c + j] = num(rk(struct.unpack_from('<I', x, 6 + 6 * j)[0]))
    return [[rows[k].get(c, '') for c in range(max(rows[k]) + 1)] for k in sorted(rows)]
def _shared(B):
    """The list of words. It can be cut anywhere, and then the next part says again how wide the letters are."""
    out = []; p = 0; a = 8; n = struct.unpack_from('<I', B[0], 4)[0]
    def need():
        nonlocal p, a
        while p < len(B) and a >= len(B[p]): p += 1; a = 0
        return p < len(B)
    while len(out) < n and need():
        x = B[p]
        if a + 3 > len(x): break
        c, f = struct.unpack_from('<HB', x, a); a += 3; r = e = 0
        if f & 8: r = struct.unpack_from('<H', x, a)[0]; a += 2
        if f & 4: e = struct.unpack_from('<I', x, a)[0]; a += 4
        w = f & 1; s = ''
        while c > 0 and p < len(B):
            x = B[p]; k = min(c, (len(x) - a) // (2 if w else 1)); s += x[a:a + k * (2 if w else 1)].decode('utf-16-le' if w else 'latin-1', 'replace'); a += k * (2 if w else 1); c -= k
            if c > 0:
                p += 1; a = 1
                if p < len(B) and B[p]: w = B[p][0] & 1
        out.append(s); left = 4 * r + e
        while left > 0 and p < len(B):
            k = min(left, len(B[p]) - a); a += k; left -= k
            if left > 0: p += 1; a = 0
    return out

# ---- newer files, which are zip files with XML in them
_XML = 20_000_000
def _get(z, n): return z.read(n) if z.getinfo(n).file_size < _XML else b''
def _order(n): return [int(x) if x.isdigit() else x for x in re.split(r'(\d+)', n)]
def pptx(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        out = []
        for n in sorted((n for n in z.namelist() if re.match(r'ppt/slides/slide\d+\.xml$', n)), key=_order)[:200]:
            A = '{http://schemas.openxmlformats.org/drawingml/2006/main}'; out += [''.join((t.text or '') if t.tag == A + 't' else '\n' if t.tag == A + 'br' else '' for t in p.iter()) for p in ET.fromstring(_get(z, n)).iter(A + 'p')] + ['']
    return '\n'.join(out)
def ods(b):
    if b[:2] == b'PK':
        with zipfile.ZipFile(io.BytesIO(b)) as z: x = _get(z, 'content.xml').decode('utf-8', 'replace')
    else: x = R.decode(b)
    cell = lambda c: re.sub(r'\s+', ' ', R.html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'</text:p>', ' ', c)))).strip(); out = []
    for r in re.findall(r'(?s)<table:table-row\b[^>]*?(?<!/)>(.*?)</table:table-row>', x)[:20000]: out.append([cell(c or '') for c in re.findall(r'(?s)<table:(?:covered-)?table-cell\b[^>]*?(?:/>|(?<!/)>(.*?)</table:(?:covered-)?table-cell>)', r)][:60])
    return out
def xps(b):
    out = []
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        for n in sorted((n for n in z.namelist() if n.lower().endswith('.fpage')), key=_order)[:40]:
            x = _get(z, n); x = x.decode('utf-16' if x[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8', 'replace'); G = {}
            for g in re.findall(r'<Glyphs\b[^>]*>', x):
                at = lambda k: re.search(rf'\b{k}="([^"]*)"', g); t, X, Y = at('UnicodeString'), at('OriginX'), at('OriginY')
                if t: G.setdefault(round(float(Y[1]) / 4) if Y else 0, []).append((float(X[1]) if X else 0, R.html.unescape(t[1])))
            last = None
            for y in sorted(G):
                if last is not None and y - last > 6: out.append('')
                out.append(' '.join(t for _, t in sorted(G[y]))); last = y
            out.append('')
    return '\n'.join(out)
def _quick(b, end):
    with zipfile.ZipFile(io.BytesIO(b)) as z: return next((z.read(n) for n in z.namelist() if n.lower().endswith(end)), None)

def table(rows):
    """A sheet as text, one row on a line."""
    return '\n'.join(' '.join(str(c).strip() for c in r if str(c).strip()) for r in rows)
def words(name, b):
    """The words in one of these files, or None when readers.py knows it."""
    e = really(name, b)
    if e in ('.dotx', '.dotm', '.docx', '.docm') and b[:2] == b'PK': return R.docx(io.BytesIO(b))
    if e in ('.odt', '.ott', '.sxw', '.stw') and b[:2] == b'PK': return R.odt(io.BytesIO(b))
    if e == '.fodt': return R.html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'<text:(?:tab|s)\b[^>]*/>', ' ', re.sub(r'<text:line-break/>|</text:(?:p|h)>', '\n', R.decode(b)))))
    if e in ('.abw', '.xhtml', '.shtml', '.xht'): return R.htm(b)
    if e in ('.pptx', '.pptm', '.ppsx', '.potx'): return pptx(b)
    if e in ('.ppt', '.pps'): return ppt(b)
    if e in ('.xls', '.xlt', '.xlr') and b[:4] == b'\xd0\xcf\x11\xe0': return table(xls(b))
    if e in ('.xlsm', '.xltx'): return R.xlsx(io.BytesIO(b))
    if e in ('.ods', '.sxc', '.fods'): return table(ods(b))
    if e in ('.pub', '.one', '.wdb', '.lwp', '.sam', '.wpt'): return runs(b)
    if e in ('.xps', '.oxps'): return xps(b)
    if e == '.pages': q = _quick(b, 'preview.pdf'); return R.pdf(io.BytesIO(q)) if q else ''
    if e in ('.mht', '.mhtml'):
        import email, email.policy
        m = email.message_from_bytes(b, policy=email.policy.default); h = next((x for x in m.walk() if x.get_content_type() == 'text/html'), None); return R.htm(h.get_payload(decode=True)) if h else R.htm(b)
    if e in ('.msg', '.oft'):
        F = parts(b); say = lambda k: (F.get(f'__substg1.0_{k}001F') or b'').decode('utf-16-le', 'replace') or (F.get(f'__substg1.0_{k}001E') or b'').decode('cp1252', 'replace'); return say('0037').strip('\0') + '\n\n' + (say('1000').strip('\0') or R.htm(F.get('__substg1.0_10130102') or b''))
    return None

# ---- files with other files in them
PACKS = {'.eml', '.emlx', '.msg', '.oft', '.mbox', '.mbx', '.tar', '.tgz', '.gz', '.bz2', '.tbz', '.paprikarecipes', '.melarecipes', '.fdxz', '.epub'}
MAX = 200_000_000
def inside(name, b):
    """(name, what is in it) for everything in a mail, a mailbox or a packed file. Zip files are gone through by scan.py."""
    e = really(name, b); stem = os.path.splitext(name)[0]
    if e in ('.eml', '.emlx'):
        import email, email.policy
        for m in email.message_from_bytes(b, policy=email.policy.default).walk():
            f = m.get_filename()
            if f and not m.is_multipart(): yield re.sub(r'[\\/|]', '-', f), m.get_payload(decode=True) or b''
    elif e in ('.msg', '.oft'):
        for n, (k, d) in enumerate(sorted((k, d) for k, d in parts(b).items() if k.startswith('__substg1.0_37010102') and d)): x = really('', d); yield f'attachment {n + 1}{x}', d
    elif e in ('.mbox', '.mbx'):
        for n, m in enumerate(re.split(rb'(?m)^From (?=.{3,120}\d\d:\d\d.*$)[^\n]*\n', b)[1:]): yield f'mail {n + 1}.eml', m
    elif e in ('.gz', '.bz2', '.tgz', '.tbz', '.tar', '.fdxz'):
        d = b
        if e != '.tar':
            with (bz2.open if b[:3] == b'BZh' else gzip.open)(io.BytesIO(b)) as f: d = f.read(MAX)
        if e == '.tar' or d[257:262] == b'ustar':
            size = 0
            with tarfile.open(fileobj=io.BytesIO(d)) as t:
                for i in t:
                    size += i.size
                    if size > MAX: return
                    if i.isfile() and i.size < 15_000_000: yield i.name, t.extractfile(i).read()
        else: yield os.path.basename(stem) + ('.fdx' if e == '.fdxz' else ''), d
    elif e == '.epub':                                     # a book, one chapter at a time
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            for n in sorted((n for n in z.namelist() if n.lower().endswith(('.xhtml', '.html', '.htm'))), key=_order)[:2000]: yield n, _get(z, n)
    elif e in ('.paprikarecipes', '.melarecipes') and b[:2] == b'PK':
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            for i in z.infolist()[:20000]:
                if i.file_size < 15_000_000: yield i.filename, z.read(i)
def part(name, b, way):
    """One file out of another one. way: its name, or several names with | between them."""
    if really(name, b) == '.zip' or b[:2] == b'PK' and name.lower().endswith('.zip'):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            n = way if way in z.NameToInfo else way.split('|')[0]; d = z.read(n); rest = way[len(n) + 1:]
    else:
        n, _, rest = way.partition('|'); d = next((d for x, d in inside(name, b) if x == n), None)
        if d is None: raise KeyError(n)
    n = n.replace('\\', '/').rsplit('/', 1)[-1]; return part(n, d, rest) if rest else (n, d)

# ---- recipes with a label on every part: from recipe apps, web pages and spreadsheets
_K = lambda s: re.sub(r'[^a-z]', '', s.rsplit('}', 1)[-1].lower())
def _flat(v):
    """Whatever stands in there, as lines."""
    if v is None or isinstance(v, bool): return []
    if isinstance(v, (int, float)): return [num(v)]
    if isinstance(v, str): return [y for x in re.split(r'\r?\n|<br\s*/?>|</(?:p|li)>', v) if (y := R.html.unescape(re.sub(r'<[^>]+>', ' ', x)).strip())]
    if isinstance(v, list): return [y for x in v for y in _flat(x)]
    if isinstance(v, dict):
        a = lambda *K: next((_flat(v[k]) for k in v if _K(k) in K and v[k] not in (None, '')), [])
        i = a('name', 'item', 'ingredient', 'food', 'text', 'description', 'step', 'instruction', 'content', 'original', 'display', 'itemlistelement', 'steps', 'ingredients')
        q = a('amount', 'quantity', 'qty'); u = a('unit', 'measure', 'units'); return [' '.join(q[:1] + u[:1] + i[:1])] + i[1:] if q and i else i
    return []
def _hours(s):
    m = re.fullmatch(r'P(?:0D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:0?S)?', s.strip())
    if not m: return s
    h, n = int(m[1] or 0), int(m[2] or 0); h += n // 60; n %= 60; return ' '.join(x for x in (f'{h} hour{"s" * (h != 1)}' if h else '', f'{n} minutes' if n else '') if x)
def _made(title, ing, steps, **more):
    r = P.blank(P.nice(' '.join(title)) if title else 'Untitled recipe'); one = lambda k: ', '.join(more.get(k) or [])[:200]
    if len(ing) == 1:
        import layouts
        ing = layouts.items(ing[0])
    r['ingredients'] = [P.parse_line(i) for i in ing if i.strip()]; r['steps'] = [re.sub(r'\s+', ' ', re.sub(r'^\s*(?:step\s*)?\d{1,2}[.)]\s+', '', s)).strip() for s in steps if re.sub(r'\W', '', s)]
    r['servings'] = one('servings'); r['author'] = one('author') if '://' not in one('author') else ''; r['category'] = (more.get('category') or [''])[0]; r['time'] = _hours(one('time')); r['notes'] = '\n'.join(more.get('notes') or [])
    r['raw'] = '\n'.join([r['title'], *([f"Servings: {r['servings']}"] if r['servings'] else []), *([f"From: {r['author']}"] if r['author'] else []), '', 'Ingredients', *(i.strip() for i in ing if i.strip()), '', 'Directions', *r['steps'], *([r['notes']] if r['notes'] else [])]); return r
_PART = {'title': ('name', 'title', 'recipename', 'recipetitle', 'recipe'), 'ing': ('recipeingredient', 'ingredients', 'recipeingredients', 'ingredientlist', 'ingredient', 'inglist'), 'steps': ('recipeinstructions', 'instructions', 'directions', 'steps', 'method', 'preparation', 'recipeprocedures', 'procedure', 'procedures', 'direction', 'cookinginstructions', 'howto'),
         'servings': ('recipeyield', 'yield', 'servings', 'serves', 'portions', 'yields'), 'author': ('author', 'source', 'from', 'contributor', 'submittedby', 'by'), 'category': ('recipecategory', 'category', 'categories', 'course', 'type'), 'time': ('totaltime', 'time', 'cooktime'), 'notes': ('notes', 'note', 'comments', 'comment', 'modifications')}
def _json(v, out, deep=0):
    if deep > 30 or len(out) > 20000: return
    if isinstance(v, list):
        for x in v: _json(x, out, deep + 1)
    elif isinstance(v, dict):
        K = {_K(k): x for k, x in v.items()}; g = {p: next((_flat(K[n]) for n in N if n in K and K[n] not in (None, '', [])), []) for p, N in _PART.items()}
        if g['ing'] and g['steps'] and g['title'] and (len(g['ing']) > 1 or len(g['ing'][0]) > 12) and any(P.parse_line(i)['amount'] or ' ' in i for i in g['ing']): out.append(_made(g.pop('title')[:1], g.pop('ing'), g.pop('steps'), **g)); return
        for x in v.values(): _json(x, out, deep + 1)
def _xml(b):
    if re.search(rb'<!ENTITY', b[:20000]): return []       # nothing good ever came of these
    try: root = ET.fromstring(b)
    except ET.ParseError: return []
    out = []
    def value(e):
        A = {_K(k): v for k, v in e.attrib.items()}; T = {**A, **{_K(c.tag): ' '.join(''.join(c.itertext()).split()) for c in e}}
        q = next((T[k] for k in ('quantity', 'amount', 'qty') if T.get(k)), ''); u = next((T[k] for k in ('unit', 'measure', 'units') if T.get(k)), ''); i = next((T[k] for k in ('ingredient', 'item', 'name', 'food') if T.get(k)), '')
        try: q = num(float(q))
        except ValueError: pass
        return ' '.join(x for x in (q, u, i) if x) if i and (q or u) else ' '.join(''.join(e.itertext()).split())
    leaf = lambda e, words: [x for x in e.iter() if x is not e and any(w in _K(x.tag) for w in words) and not any(any(w in _K(y.tag) for w in words) for y in x.iter() if y is not x)]
    for e in root.iter():
        if not _K(e.tag).endswith('recipe') or not len(e): continue
        A = {_K(k): [v] for k, v in e.attrib.items() if v}; A.update({_K(c.tag): _flat(''.join(c.itertext())) for c in e if ''.join(c.itertext()).strip()}); g = {p: next((A[n] for n in N if n in A), []) for p, N in _PART.items()}
        lines = lambda L: [y for x in L for y in ([value(c) for c in x] if len(x) > 1 and not any(_K(c.tag) in ('quantity', 'amount', 'qty', 'unit', 'item', 'name') for c in x) else [value(x)] if len(x) or x.attrib else _flat(''.join(x.itertext())))]
        ing = [x for x in lines(leaf(e, ('ingredient', 'ingrdt'))) if x]; steps = [x for x in lines(leaf(e, ('direction', 'instruction', 'procedure', 'method', 'step'))) if x]
        d = next((x for x in e.iter() if _K(x.tag) == 'description'), None); title = g['title'] or next((_flat(''.join(x.itertext())) for x in (d if d is not None else e).iter() if _K(x.tag) in ('title', 'name')), [])
        if ing and (steps or len(ing) > 3) and title: g.pop('title'); g.pop('ing'); g.pop('steps'); out.append(_made(title[:1], ing, steps, **g))
    return out
def sheet(rows):
    """A list of recipes, with one recipe in every row and the names of the parts above it."""
    for n, r in enumerate(rows[:5]):
        K = [_K(str(c)) for c in r]; at = {p: next((K.index(w) for w in N if w in K), None) for p, N in _PART.items()}
        if at['title'] is None or at['ing'] is None or at['title'] == at['ing']: continue
        out = []; get = lambda r, p: str(r[at[p]]).strip() if at[p] is not None and at[p] < len(r) else ''
        for r in rows[n + 1:]:
            i = get(r, 'ing')
            if get(r, 'title') and len(i) > 8: out.append(_made([get(r, 'title')], _flat(i) if '\n' in i else [i], P.split_steps(get(r, 'steps').split('\n')), **{p: _flat(get(r, p)) for p in ('servings', 'author', 'category', 'time', 'notes')}))
        if out: return out
    return []
def cook(t):
    """Cooklang: the amounts stand inside the directions."""
    if len(re.findall(r'@[^\s@{][^@{}\n]*\{[^}\n]*\}', t)) < 2: return []
    m = re.match(r'(?s)\s*---\s*\n(.*?)\n---\s*\n', t); head = dict(re.findall(r'(?m)^(?:>>\s*)?([\w ]+?)\s*:\s*(.+?)\s*$', m[1] if m else '\n'.join(re.findall(r'(?m)^>>.*$', t)))); t = re.sub(r'(?m)^(?:>>|--).*$|\[-.*?-\]', '', t[m.end():] if m else t); ing = []
    def one(m): q, _, u = m[2].partition('%'); ing.append(' '.join(x for x in (q.strip(), u.strip(), m[1].strip()) if x)); return m[1]
    t = re.sub(r'@([^\s@{}][^@{}\n]*?)\{([^}\n]*)\}(?:\([^)]*\))?', one, t); t = re.sub(r'@(\w+)', lambda m: ing.append(m[1]) or m[1], t); t = re.sub(r'#([^#{}\n]*?)\{[^}]*\}|#(\w+)', lambda m: m[1] or m[2] or '', t); t = re.sub(r'~([^~{}\n]*)\{([^}%]*)%?([^}]*)\}', r'\2 \3', t)
    L = {k.lower(): v for k, v in head.items()}; return [_made([L.get('title', '')], ing, [' '.join(x.split()) for x in re.split(r'\n\s*\n', t) if x.strip()], servings=[L['servings']] if L.get('servings') else [], author=[L.get('source') or L.get('author')] if L.get('source') or L.get('author') else [])]
def recipes(name, b):
    """The recipes in a file that says itself which part is which. Empty when it is not such a file."""
    e = really(name, b); out = []
    if e == '.paprikarecipe' or b[:2] == b'\x1f\x8b' and name.lower().endswith('.paprikarecipe'):
        with gzip.open(io.BytesIO(b)) as f: b = f.read(MAX); e = '.json'
    if e in ('.json', '.xml') and b'ngredient' not in b and b'ingrdt' not in b: return []
    if e in ('.json', '.melarecipe', '.crumb') or b.lstrip()[:1] in (b'{', b'[') and e in ('.txt', '.paprikarecipe', ''):
        try: _json(json.loads(R.decode(b)), out)
        except (ValueError, RecursionError): return []
    elif e in ('.html', '.htm', '.mht', '.mhtml', '.xhtml') and b'ld+json' in b and b'ecipeIngredient' in b:
        for m in re.findall(r'(?is)<script[^>]*ld\+json[^>]*>(.*?)</script>', R.decode(b)):
            try: _json(json.loads(m.strip().strip(';')), out)
            except (ValueError, RecursionError): pass
    elif e in ('.xml', '.fdx') and b'<RcpE' not in b: out = _xml(b)
    elif e in ('.csv', '.tsv', '.tab'):
        t = R.decode(b); head = t[:3000].lower()
        if 'ingredient' in head:
            try: out = sheet(list(csv.reader(io.StringIO(t), delimiter='\t' if e != '.csv' or t[:2000].count('\t') > t[:2000].count(',') else ';' if t.split('\n')[0].count(';') > t.split('\n')[0].count(',') else ',')))
            except csv.Error: pass
    elif e in ('.xls', '.xlr', '.xlt') and b[:4] == b'\xd0\xcf\x11\xe0': out = sheet(xls(b))
    elif e in ('.ods', '.sxc', '.fods'): out = sheet(ods(b))
    elif e == '.cook': out = cook(R.decode(b))
    return out[:20000]

def again(name, b, text):
    """Another way to read a file that gave no recipe the first time."""
    e = really(name, b)
    if e in ('.docx', '.docm', '.dotx', '.dotm'):          # a table keeps one row on a line
        W = R.WORD
        with zipfile.ZipFile(io.BytesIO(b)) as z: root = ET.fromstring(_get(z, 'word/document.xml')) if z.getinfo('word/document.xml').file_size < _XML else None
        if root is None or next(root.iter(W + 'tbl'), None) is None: return ''
        say = lambda e: ''.join((t.text or '') if t.tag == W + 't' else ' ' if t.tag == W + 'tab' else '\n' if t.tag == W + 'br' else '' for t in e.iter()); out = []
        def go(e):
            for c in e:
                if c.tag == W + 'p': out.append(say(c))
                elif c.tag == W + 'tr':
                    C = [[say(p).strip() for p in t.iter(W + 'p')] for t in c.iter(W + 'tc')]; many = max(map(len, C), default=0) > 2
                    out.extend([l for t in C for l in t + ['']] if many else [' '.join(' '.join(t) for t in C if any(t))])
                else: go(c)
        go(root); return '\n'.join(out)
    if e in ('.doc', '.dot') and b[:4] == b'\xd0\xcf\x11\xe0':
        import pages
        return R.htm(re.sub(r'<img[^>]*>', '', pages._doc(b)).encode())
    if e == '.pdf' and len(text) > 60:                     # the words where they stand on the page, so columns stay apart
        from pypdf import PdfReader
        return '\n\n'.join(p.extract_text(extraction_mode='layout') or '' for p in PdfReader(io.BytesIO(b)).pages[:12])
    return ''

# ---- TIFF, what most old scanners made. No browser shows it, but a PDF can hold the same strips, and those can be drawn.
def tiff_pdf(b):
    E = '<' if b[:2] == b'II' else '>'; u = lambda f, a: struct.unpack_from(E + f, b, a); at = u('I', 4)[0]; O = [b'', b'']; kids = []
    put = lambda d, x='': (O.append(f'<<{x}/Length {len(d)}>>stream\n'.encode() + d + b'\nendstream'), len(O))[1]
    while at and at + 2 < len(b) and len(kids) < 12:
        n = u('H', at)[0]; T = {}
        for k in range(n):
            t, f, c = u('HHI', at + 2 + 12 * k); z = {1: 1, 3: 2, 4: 4, 7: 1}.get(f)
            if z and c < 200000: T[t] = u(f'{c}{ {1: "B", 3: "H", 4: "I", 7: "B"}[f]}', at + 10 + 12 * k if z * c <= 4 else u('I', at + 10 + 12 * k)[0])
        at = u('I', at + 2 + 12 * n)[0]; g = lambda t, d=0: T.get(t, (d,))[0]; w, h, bits, how, ink, s = g(256), g(257), g(258, 1), g(259, 1), g(262), g(277, 1); a, m = T.get(273), T.get(279); step = g(278, h) or h
        if not (w and h and a and m) or g(284, 1) != 1 or bits not in (1, 4, 8) or s not in (1, 3) or ink > 3 or how not in (1, 2, 3, 4, 5, 7, 8, 32773, 32946): continue
        space = '/DeviceRGB' if s == 3 else '/DeviceGray'; X = ''; c = b''
        if ink == 3 and T.get(320): p = T[320]; q = len(p) // 3; space = f'[/Indexed/DeviceRGB {q - 1}<{"".join(f"{p[i + j * q] >> 8:02x}" for i in range(q) for j in range(3))}>]'
        for k, (o, l) in enumerate(zip(a, m)):
            H = min(step, h - k * step); d = b[o:o + l]
            if H <= 0: break
            if how in (2, 3, 4):
                if g(266, 1) == 2: d = d.translate(bytes(int(f'{x:08b}'[::-1], 2) for x in range(256)))
                K = -1 if how == 4 else 1 if how == 3 and g(292) & 1 else 0; x = f'/Filter/CCITTFaxDecode/DecodeParms<</K {K}/Columns {w}/Rows {H}/BlackIs1 {"true" if ink == 1 else "false"}{"/EncodedByteAlign true" if how == 2 else ""}{"/EndOfLine true" if how == 3 else ""}>>'
            else:
                if how == 7 and T.get(347): d = bytes(T[347])[:-2] + d[2:]
                x = {1: '', 5: '/Filter/LZWDecode', 7: '/Filter/DCTDecode', 8: '/Filter/FlateDecode', 32946: '/Filter/FlateDecode', 32773: '/Filter/RunLengthDecode'}[how]
                if g(317, 1) == 2 and how in (5, 8, 32946): x += f'/DecodeParms<</Predictor 2/Colors {s}/BitsPerComponent {bits}/Columns {w}>>'
                if ink == 0: x += '/Decode[1 0]'
            n = put(d, f'/Type/XObject/Subtype/Image/Width {w}/Height {H}/ColorSpace {space}/BitsPerComponent {bits}{x}'); X += f'/I{k} {n} 0 R'; c += f'q {w} 0 0 {H} 0 {h - k * step - H} cm /I{k} Do Q\n'.encode()
        n = put(c); O.append(f'<</Type/Page/Parent 2 0 R/MediaBox[0 0 {w} {h}]/Contents {n} 0 R/Resources<</XObject<<{X}>>>>>>'.encode()); kids.append(len(O))
    if not kids: raise ValueError
    O[0] = b'<</Type/Catalog/Pages 2 0 R>>'; O[1] = f'<</Type/Pages/Count {len(kids)}/Kids[{" ".join(f"{k} 0 R" for k in kids)}]>>'.encode(); out = b'%PDF-1.4\n'; pos = []
    for k, o in enumerate(O): pos.append(len(out)); out += f'{k + 1} 0 obj'.encode() + o + b'\nendobj\n'
    return out + f'xref\n0 {len(O) + 1}\n0000000000 65535 f \n'.encode() + b''.join(f'{p:010} 00000 n \n'.encode() for p in pos) + f'trailer<</Size {len(O) + 1}/Root 1 0 R>>\nstartxref\n{len(out)}\n%%EOF'.encode()
