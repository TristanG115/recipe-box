"""Draws an original file as a page, close to how it looks in its own program. Read-only.
The page is only looked at: no script in it runs, and nothing is fetched from the internet (see LOCK)."""
import base64, bisect, html, io, os, re, struct, zipfile
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
import readers as R

LOCK = "default-src 'none'; img-src data:; style-src 'unsafe-inline'; form-action 'none'; base-uri 'none'; sandbox allow-same-origin"
LOOK = ('html{background:#fff}body{margin:0;padding:30px 34px 44px;color:#000;background:#fff;font:11pt/1.35 Calibri,Carlito,Arial,sans-serif;overflow-wrap:anywhere;cursor:default}p{margin:0;min-height:1.2em;white-space:pre-wrap}img{max-width:100%;height:auto}table{border-collapse:collapse;max-width:100%}td,th{vertical-align:top;padding:2px 8px}.b{display:inline-block;min-width:1.4em}'
    '.lines td{border:1px solid #bbb}.plain{font-family:Consolas,"Courier New",monospace;font-size:11.5pt;white-space:pre-wrap;margin:0}.away{opacity:.4}::highlight(missed){background-color:#fbd9d3}::highlight(lit){background-color:#ffd95e}')
esc = lambda s: html.escape(s, quote=False)
def whole(body): return f'<!doctype html><html><head><meta charset="utf-8"><title>The original file</title><style>{LOOK}</style></head><body>{body}</body></html>'
def css(d): return ';'.join(f'{k}:{v}' for k, v in d.items() if v)
def span(t, d): return f'<span style="{css(d)}">{esc(t)}</span>' if css(d) and t.strip() else esc(t)
def img(kind, b, wide=0): return f'<img alt="" src="data:{kind};base64,{base64.b64encode(b).decode()}"{f" style=width:{wide:.0f}px" if wide else ""}>' if len(b) < 25_000_000 else ''
def plain(text, a=0, b=None):
    """Text without a look of its own. Lines a to b belong to the recipe. The others are pale."""
    L = text.split('\n'); b = len(L) if b is None else b; part = lambda x, c: f'<div class="{c}">{esc(chr(10).join(x))}</div>' if x else ''
    return whole(part(L[:a], 'plain away') + part(L[a:b], 'plain') + part(L[b:], 'plain away'))

# ---- Word
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'; REL = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
ALIGN = {'center': 'center', 'right': 'right', 'end': 'right', 'both': 'justify'}
def _on(e): return e.get(W + 'val') not in ('0', 'false', 'off', 'none')
def _run(p):
    d = {}
    for e in p if p is not None else ():
        k = e.tag.replace(W, ''); v = e.get(W + 'val') or ''
        if k == 'b': d['font-weight'] = 'bold' if _on(e) else 'normal'
        elif k == 'i': d['font-style'] = 'italic' if _on(e) else 'normal'
        elif k == 'u': d['text-decoration'] = 'underline' if _on(e) else ''
        elif k in ('strike', 'dstrike') and _on(e): d['text-decoration'] = 'line-through'
        elif k == 'color' and re.fullmatch('[0-9A-Fa-f]{6}', v): d['color'] = '#' + v
        elif k == 'sz' and v.isdigit(): d['font-size'] = f'{int(v) / 2:g}pt'
        elif k == 'highlight' and v.isalpha() and v != 'none': d['background'] = v
        elif k == 'vertAlign' and v in ('superscript', 'subscript'): d['vertical-align'] = v[:5] if v[2] == 'p' else 'sub'; d['font-size'] = '70%'
        elif k == 'caps' and _on(e): d['text-transform'] = 'uppercase'
        elif k == 'rFonts' and re.fullmatch(r'[\w .-]{2,40}', e.get(W + 'ascii') or ''): d['font-family'] = "'" + e.get(W + 'ascii') + "',Calibri,Arial,sans-serif"
    return d
def _par(p):
    d = {}; n = None
    for e in p if p is not None else ():
        k = e.tag.replace(W, ''); v = e.get(W + 'val') or ''; tw = lambda a: int(e.get(W + a)) / 20 if re.fullmatch(r'-?\d+', e.get(W + a) or '') else None
        if k == 'jc': d['text-align'] = ALIGN.get(v, 'left')
        elif k == 'spacing':
            for a, c in (('before', 'margin-top'), ('after', 'margin-bottom')):
                if tw(a) is not None: d[c] = f'{min(tw(a), 60):g}pt'
        elif k == 'ind' and (tw('left') or tw('start')): d['margin-left'] = f"{max(0, min(tw('left') or tw('start'), 200)):g}pt"
        elif k == 'numPr': g = lambda a: next((x.get(W + 'val') for x in p.iter(W + a)), None); n = (g('numId'), g('ilvl') or '0')
    return d, n
def _docx(b):
    z = zipfile.ZipFile(io.BytesIO(b)); names = set(z.namelist())
    if sum(z.getinfo(n).file_size for n in names if n.endswith('.xml')) > 40_000_000: raise ValueError
    root = lambda n: ET.fromstring(z.read(n)) if n in names else ET.Element('x'); val = lambda e, k: next((x.get(W + 'val') for x in e if x.tag == W + k), None)
    styles = {}; first = {}; base = ({}, None, {})
    for s in root('word/styles.xml'):
        if s.tag == W + 'docDefaults': base = (*_par(s.find(f'{W}pPrDefault/{W}pPr')), _run(s.find(f'{W}rPrDefault/{W}rPr')))
        if s.tag == W + 'style':
            i = s.get(W + 'styleId'); styles[i] = (val(s, 'basedOn'), *_par(s.find(W + 'pPr')), _run(s.find(W + 'rPr')))
            if s.get(W + 'default') in ('1', 'true'): first[s.get(W + 'type')] = i
    def style(i, deep=0):
        if i not in styles or deep > 12: return base if deep < 99 else ({}, None, {})
        up, p, n, r = styles[i]; q = style(up, deep + 1) if up else base; return {**q[0], **p}, n or q[1], {**q[2], **r}
    lists = {}; kinds = {}; count = {}
    for a in root('word/numbering.xml'):
        if a.tag == W + 'abstractNum': kinds[a.get(W + 'abstractNumId')] = {l.get(W + 'ilvl'): (val(l, 'numFmt') or 'decimal', val(l, 'lvlText') or '%1.') for l in a.iter(W + 'lvl')}
        elif a.tag == W + 'num': lists[a.get(W + 'numId')] = val(a, 'abstractNumId')
    def mark(n):
        if not n or n[0] in (None, '0') or lists.get(n[0]) not in kinds: return ''
        a = lists[n[0]]; f, t = kinds[a].get(n[1], ('bullet', '')); k = (a, n[1]); lv = int(n[1])
        for x in [x for x in count if x[0] == a and int(x[1]) > lv]: del count[x]
        if f == 'bullet': return '•'
        if f == 'none': return ''
        count[k] = count.get(k, 0) + 1; say = lambda c: chr(96 + (c - 1) % 26 + 1) if f == 'lowerLetter' else chr(64 + (c - 1) % 26 + 1) if f == 'upperLetter' else str(c)
        return re.sub(r'%(\d)', lambda m: say(count.get((a, str(int(m[1]) - 1)), 1)), t)
    rels = {r.get('Id'): 'word/' + (r.get('Target') or '').lstrip('/').removeprefix('word/') for r in root('word/_rels/document.xml.rels')}
    def picture(e, wide=0):
        n = rels.get(e.get(REL + 'embed') or e.get(REL + 'id')); k = R.KIND.get(os.path.splitext(n or '')[1].lower())
        return img(k, z.read(n), wide) if k and n in names and z.getinfo(n).file_size < 40_000_000 else ''
    def inline(e, d, out):
        """Goes through what stands in one paragraph, in order."""
        for c in e:
            t = c.tag.rsplit('}', 1)[-1]
            if t == 'r':
                rp = c.find(W + 'rPr'); s = rp.find(W + 'rStyle') if rp is not None else None; k = style(s.get(W + 'val')) if s is not None and s.get(W + 'val') in styles else ({}, None, {}); q = {**d, **{x: y for x, y in k[2].items() if base[2].get(x) != y}, **_run(rp)}
                if rp is None or not any(x.tag == W + 'vanish' and _on(x) for x in rp): inline(c, q, out)
            elif t == 't' and c.tag.startswith(W): out.append(span(c.text or '', d))
            elif t == 'tab' and c.tag.startswith(W): out.append('\t')
            elif t in ('br', 'cr') and c.tag.startswith(W): out.append('<br>')
            elif t == 'noBreakHyphen': out.append('-')
            elif t in ('drawing', 'pict', 'object'):
                w = next((int(x.get('cx') or 0) / 9525 for x in c.iter() if x.tag.endswith('}extent')), 0)
                for x in c.iter():
                    if x.tag.endswith('}blip') or x.tag.endswith('}imagedata'): out.append(picture(x, w))
                    elif x.tag == W + 'txbxContent': out.append(blocks(x).replace('<p', '<span class="box"><p', 1) + '</span>' if len(x) else '')
            elif t == 'AlternateContent': inline(c[0] if len(c) else c, d, out)
            elif t in ('hyperlink', 'ins', 'smartTag', 'sdt', 'sdtContent', 'fldSimple', 'Choice', 'customXml'): inline(c, d, out)
    def blocks(e):
        out = []
        for c in e:
            if c.tag == W + 'p':
                pp = c.find(W + 'pPr'); s = val(pp, 'pStyle') if pp is not None else None; sp, sn, sr = style(s if s in styles else first.get('paragraph')); p, n = _par(pp); m = mark(n or sn); d = {**sp, **p}; T = []
                if m: d['margin-left'] = d.get('margin-left') or '18pt'
                inline(c, {}, T); out.append(f'<p style="{esc(css({**d, **sr})).replace(chr(34), "")}">' + (f'<span class="b">{esc(m)}</span>' if m else '') + ''.join(T) + '</p>')
            elif c.tag == W + 'tbl': out.append('<table>' + ''.join('<tr>' + ''.join(f'<td>{blocks(x)}</td>' for x in r if x.tag == W + 'tc') + '</tr>' for r in c if r.tag == W + 'tr') + '</table>')
            elif c.tag in (W + 'sdt', W + 'sdtContent', W + 'customXml', W + 'ins'): out.append(blocks(c))
        return ''.join(out)
    with z: return blocks(root('word/document.xml').find(W + 'body'))

# ---- old Word files (97 to 2003)
def _ole(b):
    """The parts in it. These files are laid out like a small disk."""
    u = lambda at: struct.unpack_from('<I', b, at)[0]; ss = 1 << struct.unpack_from('<H', b, 30)[0]; sec = lambda n: b[(n + 1) * ss:(n + 2) * ss]; ints = lambda x: struct.unpack(f'<{len(x) // 4}I', x)
    if ss not in (512, 4096): raise ValueError
    D = list(ints(b[76:512])); n = u(68); k = 0
    while n < 0xFFFFFFF0 and k < 999: x = ints(sec(n)); D += x[:-1]; n = x[-1]; k += 1
    fat = [y for x in D if x < 0xFFFFFFF0 for y in ints(sec(x))]
    def chain(n, T, get):
        out = []
        while n < len(T) and len(out) <= len(T): out.append(get(n)); n = T[n]
        return b''.join(out)
    files = {}; root = b''; small = u(56); mini = ints(chain(u(60), fat, sec)); d = chain(u(48), fat, sec)
    for i in range(0, len(d) - 127, 128):
        e = d[i:i + 128]; n = struct.unpack_from('<H', e, 64)[0]; name = e[:max(0, n - 2)].decode('utf-16-le', 'replace'); name += '#' * sum(k.rstrip('#') == name for k in files); a, size = struct.unpack_from('<II', e, 116)
        if e[66] == 5: root = chain(a, fat, sec)
        elif e[66] == 2: files[name] = (chain(a, mini, lambda n: root[n * 64:n * 64 + 64]) if size < small else chain(a, fat, sec))[:size]
    return files
def _props(p):
    """The parts of a look that matter here. Every one is a number and a value."""
    i = 0; out = {}
    while i + 2 < len(p):
        k = struct.unpack_from('<H', p, i)[0]; i += 2; n = (1, 1, 2, 4, 2, 2, 0, 3)[k >> 13]
        if not n: n = p[i] + 1 if k != 0xD608 else struct.unpack_from('<H', p, i)[0] + 1
        v = int.from_bytes(p[i:i + min(n, 4)], 'little'); i += n
        if k == 0x0835: out['font-weight'] = 'bold' if v & 1 else ''
        elif k == 0x0836: out['font-style'] = 'italic' if v & 1 else ''
        elif k == 0x2A3E: out['text-decoration'] = 'underline' if v else ''
        elif k == 0x4A43: out['font-size'] = f'{v / 2:g}pt'
        elif k in (0x2403, 0x2461): out['text-align'] = ('', 'center', 'right', 'justify')[v] if v < 4 else ''
        elif k == 0x2416: out['cell'] = v
        elif k == 0x2417: out['row'] = v
    return out
def _doc(b):
    F = _ole(b); w = F['WordDocument']; u = lambda at: struct.unpack_from('<I', w, at)[0]; flags = struct.unpack_from('<H', w, 10)[0]; T = F['1Table' if flags & 0x200 else '0Table']
    if struct.unpack_from('<H', w, 2)[0] < 0xC1 or flags & 0x100: raise ValueError      # an older layout, or locked with a password
    def looks(at, wide):
        a, n = u(at), u(at + 4); k = (n - 4) // 8; out = []
        for pg in struct.unpack_from(f'<{k}I', T, a + 4 * (k + 1)):
            B = w[(pg & 0x3FFFFF) * 512:][:512]; c = B[511]; cut = struct.unpack_from(f'<{c + 1}I', B)
            for i in range(c):
                o = B[4 * (c + 1) + i * wide] * 2; p = b''
                if o and wide == 1: p = B[o + 1:o + 1 + B[o]]
                elif o: n = B[o]; p = B[o + 3:o + 2 * n] if n else B[o + 4:o + 2 + 2 * B[o + 1]]
                out.append((cut[i], cut[i + 1], _props(p)))
        out.sort(key=lambda x: x[0]); K = [x[0] for x in out]
        def at_(fc): i = bisect.bisect_right(K, fc) - 1; return out[i][2] if i >= 0 and fc < out[i][1] else {}
        return at_
    char, para = looks(0xFA, 1), looks(0x102, 13); x = T[u(0x1A2):u(0x1A2) + u(0x1A6)]; i = 0
    while x[i] == 1: i += 3 + struct.unpack_from('<H', x, i + 1)[0]
    x = x[i + 5:i + 5 + struct.unpack_from('<I', x, i + 1)[0]]; n = (len(x) - 4) // 12; cp = struct.unpack_from(f'<{n + 1}I', x); left = u(0x4C); pics = [k for k in R._carved(b)]
    out = []; line = []; cells = []; rows = []; run = ['', {}]; field = []; seen = 0
    def close():
        if run[0]: line.append(span(run[0], {k: v for k, v in run[1].items() if k not in ('cell', 'row', 'text-align')}))
        run[0] = ''
    def table():
        if rows: out.append('<table>' + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows) + '</table>'); rows.clear()
    for k in range(n):
        fc = struct.unpack_from('<I', x, 4 * (n + 1) + 8 * k + 2)[0]; one = bool(fc & 0x40000000); a = (fc & 0x3FFFFFFF) // (2 if one else 1); size = min(cp[k + 1], left) - cp[k]
        if size <= 0: break
        t = w[a:a + size].decode('cp1252', 'replace') if one else w[a:a + 2 * size].decode('utf-16-le', 'replace')
        for j, c in enumerate(t):
            at = a + j * (1 if one else 2)
            if c == '\x13': field.append(1); continue
            if c == '\x14' and field: field[-1] = 0; continue
            if c == '\x15': field and field.pop(); continue
            if any(field): continue
            if c in '\r\x07\x0c':
                close(); p = para(at); s = ''.join(line); line.clear(); h = f'<p style="{css({"text-align": p.get("text-align")})}">{s}</p>'
                if c == '\x07' and p.get('row'): rows.append(cells[:]); cells.clear()
                elif c == '\x07': cells.append(h)
                else: table(); out.append(h)
            elif c == '\x0b': close(); line.append('<br>')
            elif c == '\x01':
                close()
                if seen < len(pics): line.append(img(pics[seen][0], pics[seen][1]()))
                seen += 1
            elif c == '\t' or c >= ' ':
                d = char(at)
                if d != run[1]: close(); run[1] = d
                run[0] += {'\x1e': '-', '\xad': ''}.get(c, c)
    close(); table()
    if line: out.append(f"<p>{''.join(line)}</p>")
    if not re.search(r'\w{2}', re.sub('<[^>]*>', '', ''.join(out))) and not pics: raise ValueError
    return ''.join(out + [img(k, g()) for k, g in pics[seen:]])

# ---- others
def _rtf(b):
    s = b.decode('latin-1'); out = []; line = []; stack = []; st = {'d': {}, 'skip': False, 'uc': 1}; al = ''; eat = 0; pic = None; high = ''
    tok = re.compile(r"\\([a-z]{1,32})(-?\d+)? ?|\\'([0-9a-fA-F]{2})|\\([^a-z])|([{}])|[\r\n]+|([^\\{}\r\n]+)", re.I); skip = {'fonttbl', 'colortbl', 'stylesheet', 'info', 'header', 'footer', 'generator', 'themedata', 'listtable', 'object', 'nonshppict', 'fldinst', 'listtext', 'pntext'}
    SET = {'b': ('font-weight', 'bold'), 'i': ('font-style', 'italic'), 'ul': ('text-decoration', 'underline'), 'strike': ('text-decoration', 'line-through')}
    def end(): out.append(f'<p style="{css({"text-align": al})}">{"".join(line)}</p>'); line.clear()
    def say(t):
        nonlocal eat, high
        if eat: n = min(eat, len(t)); t = t[n:]; eat -= n
        if t: line.append(span(high + t, st['d'])); high = ''
    for m in tok.finditer(s):
        w, n, hx, sym, br, t = m.groups()
        if br == '{': stack.append((dict(st['d']), st['skip'], st['uc'], pic)); continue
        if br == '}':
            if stack:
                was = pic; st['d'], st['skip'], st['uc'], pic = stack.pop()
                if was and not pic and was[0]:
                    try: line.append(img(was[0], bytes.fromhex(re.sub(r'\s', '', ''.join(was[1])))))
                    except ValueError: pass
            continue
        if pic is not None:
            if w in ('pngblip', 'jpegblip'): pic[0] = 'image/png' if w[0] == 'p' else 'image/jpeg'
            elif t: pic[1].append(t)
            continue
        if sym == '*' or w in skip: st['skip'] = sym != '*' or not re.match(r'\\\*\\shppict', s[m.start():m.start() + 12]); continue
        if st['skip']: continue
        if w == 'pict': pic = ['', []]
        elif w in ('par', 'row', 'sect', 'page'): end()
        elif w == 'line': line.append('<br>')
        elif w in ('tab', 'cell'): line.append('\t')
        elif w == 'bullet': say('•')
        elif w in ('lquote', 'rquote', 'ldblquote', 'rdblquote', 'endash', 'emdash'): say(dict(lquote='‘', rquote='’', ldblquote='“', rdblquote='”', endash='–', emdash='—')[w])
        elif w in SET: st['d'][SET[w][0]] = '' if n == '0' else SET[w][1]
        elif w == 'ulnone': st['d']['text-decoration'] = ''
        elif w == 'fs' and n: st['d']['font-size'] = f'{int(n) / 2:g}pt'
        elif w == 'plain': st['d'] = {}
        elif w in ('qc', 'qr', 'qj', 'ql'): al = {'c': 'center', 'r': 'right', 'j': 'justify', 'l': ''}[w[1]]
        elif w == 'pard': al = ''
        elif w == 'uc' and n: st['uc'] = int(n)
        elif w == 'u' and n: say(chr(int(n) % 65536).encode('utf-16-le', 'surrogatepass').decode('utf-16-le', 'replace')); eat = st['uc']
        elif hx: say(bytes([int(hx, 16)]).decode('cp1252', 'replace'))
        elif sym and sym in '\\{}': say(sym)
        elif sym == '~': say('\u00a0')
        elif t: say(t)
    if line: end()
    return ''.join(out)
def _odt(b):
    z = zipfile.ZipFile(io.BytesIO(b)); S = {}; name = lambda t: t.rsplit('}', 1)[-1]; attr = lambda e, k: next((v for a, v in e.attrib.items() if name(a) == k), '')
    for f in ('styles.xml', 'content.xml'):
        if f in z.namelist():
            for s in ET.fromstring(z.read(f)).iter():
                if name(s.tag) == 'style': S[attr(s, 'name')] = (attr(s, 'parent-style-name'), {k: v for e in s for a, v in e.attrib.items() if (k := name(a)) in ('text-align', 'font-weight', 'font-style', 'font-size', 'color') and re.fullmatch(r'#?[\w.%-]+', v)})
    def look(i, deep=0): return {**(look(S[i][0], deep + 1) if S[i][0] else {}), **S[i][1]} if i in S and deep < 12 else {}
    def go(e, bullet=''):
        k = name(e.tag); inner = esc(e.text or '') + ''.join(go(c, '•' if k == 'list-item' and not n else '') + esc(c.tail or '') for n, c in enumerate(e)) if k not in ('p', 'h', 'span', 'frame') else ''
        text = lambda: esc(e.text or '') + ''.join(go(c) + esc(c.tail or '') for c in e); st = css(look(attr(e, 'style-name')))
        if k in ('p', 'h'): return f'<p style="{st}{";margin-left:18pt" if bullet else ""}">' + (f'<span class="b">{bullet}</span>' if bullet else '') + text() + '</p>'
        if k == 'span': return f'<span style="{st}">{text()}</span>'
        if k == 's': return ' ' * min(int(attr(e, 'c') or 1), 99)
        if k in ('tab', 'line-break'): return '\t' if k == 'tab' else '<br>'
        if k == 'image':
            f = attr(e, 'href'); t = R.KIND.get(os.path.splitext(f)[1].lower()); return img(t, z.read(f)) if t and f in z.namelist() else ''
        if k in ('annotation', 'tracked-changes', 'sequence-decls', 'forms'): return ''
        return {'table': '<table>%s</table>', 'table-row': '<tr>%s</tr>', 'table-cell': '<td>%s</td>'}.get(k, '%s') % (inner or ''.join(go(c) for c in e if k == 'frame'))
    with z: return go(next(e for e in ET.fromstring(z.read('content.xml')).iter() if name(e.tag) == 'body'))
def _xlsx(b):
    N = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'; out = []
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        sh = [''.join(t.text or '' for t in x.iter(N + 't')) for x in ET.fromstring(z.read('xl/sharedStrings.xml')).iter(N + 'si')] if 'xl/sharedStrings.xml' in z.namelist() else []
        for n in sorted(x for x in z.namelist() if x.startswith('xl/worksheets/sheet')):
            rows = []
            for r in ET.fromstring(z.read(n)).iter(N + 'row'):
                row = {}
                for c in r.iter(N + 'c'):
                    k = 0
                    for x in re.match('[A-Z]*', c.get('r') or '')[0]: k = k * 26 + ord(x) - 64
                    v = c.find(N + 'v'); t = ''.join(x.text or '' for x in c.iter(N + 't')); row[(k or len(row) + 1) - 1] = sh[int(v.text)] if c.get('t') == 's' and v is not None else t or (v.text if v is not None else '')
                if any(row.values()): rows.append(''.join(f'<td>{esc(row.get(i) or "")}</td>' for i in range(min(max(row) + 1, 60))))
            if rows: out.append('<table class="lines">' + ''.join(f'<tr>{r}</tr>' for r in rows[:3000]) + '</table><p></p>')
    return ''.join(out)
class _Clean(HTMLParser):
    """Keeps how a web page looks, and nothing that does something."""
    KEEP = set('a abbr address article aside b big blockquote br caption center code col colgroup dd del div dl dt em figcaption figure font footer h1 h2 h3 h4 h5 h6 header hr i img ins li main mark nav ol p pre q s section small span strike strong style sub sup table tbody td tfoot th thead tr tt u ul'.split()); DROP = {'script', 'noscript', 'iframe', 'object', 'select', 'textarea', 'button', 'title', 'svg', 'video', 'audio', 'template', 'canvas', 'map'}
    ATTR = {'align', 'valign', 'width', 'height', 'border', 'cellpadding', 'cellspacing', 'colspan', 'rowspan', 'color', 'size', 'face', 'bgcolor', 'style', 'class', 'id', 'start', 'type'}
    def __init__(s, pics): super().__init__(convert_charrefs=True); s.out = []; s.off = 0; s.pics = pics; s.style = False
    def handle_starttag(s, t, at):
        if t in s.DROP: s.off += 1
        elif t in s.KEEP and not s.off:
            d = {k: v or '' for k, v in at if k in s.ATTR}; src = dict(at).get('src') or ''; s.style = t == 'style'
            if t == 'img':
                src = src if re.match(r'data:image/(?:png|jpeg|gif|webp|bmp);', src) else s.pics.get(src, '')
                if not src: return
                d['src'] = src
            if t != 'style' or not d.pop('type', ''): pass
            s.out.append(f'<{t}' + ''.join(f' {k}="{html.escape(v)}"' for k, v in d.items()) + '>')
    def handle_startendtag(s, t, at):
        if t not in s.DROP: s.handle_starttag(t, at)
    def handle_endtag(s, t):
        if t in s.DROP: s.off = max(0, s.off - 1)
        elif t in s.KEEP and not s.off: s.out.append(f'</{t}>'); s.style = False
    def handle_data(s, d):
        if not s.off: s.out.append(re.sub(r'(?i)@import[^;]*;?|</', '', d) if s.style else esc(d))
def _web(t, pics={}): c = _Clean(pics); c.feed(t); c.close(); return ''.join(c.out)
def _mail(b):
    import email, email.policy
    m = email.message_from_bytes(b, policy=email.policy.default); P = list(m.walk()); pics = {}
    for p in P:
        if p.get_content_maintype() == 'image':
            u = f'data:{p.get_content_type()};base64,{base64.b64encode(p.get_payload(decode=True) or b"").decode()}'
            for k in (p['Content-Location'], 'cid:' + (p['Content-ID'] or '').strip('<> ')): pics[str(k)] = u
    h = next((p for p in P if p.get_content_type() == 'text/html'), None); head = f"<h2>{esc(str(m['subject'] or ''))}</h2>" if m['subject'] else ''
    return head + (_web(h.get_content(), pics) if h else '<div class="plain">' + esc(m.get_body(('plain',)).get_content()) + '</div>')

def page(name, b):
    """The whole page, or None for a file that has no look of its own, or one that cannot be drawn."""
    import unpack
    e = unpack.really(name, b); e = {'.dotx': '.docx', '.dotm': '.docx', '.ott': '.odt', '.sxw': '.odt', '.mhtml': '.mht', '.xhtml': '.html', '.shtml': '.html', '.xht': '.html', '.xlsm': '.xlsx', '.xltx': '.xlsx'}.get(e, e); how = _rtf if b[:5] == b'{\\rtf' else {'.docx': _docx, '.docm': _docx, '.odt': _odt, '.xlsx': _xlsx, '.eml': _mail, '.mht': _mail, '.htm': 0, '.html': 0, '.doc': _doc, '.dot': _doc}.get(e)
    if how == 0: how = lambda b: _web(R.decode(b))
    try: h = how(b) if how else ''
    except Exception: return None
    was = None
    while h != was: was = h; h = re.sub(r'(<span style="([^"]*)">[^<]*)</span><span style="\2">', r'\1', h)      # words that look the same, in one piece
    return whole(h) if h else None
