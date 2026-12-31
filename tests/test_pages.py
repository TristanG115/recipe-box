"""The original file, drawn as a page the way it looks in its own program. All recipes are made up."""
import io, re, struct, urllib.request, zipfile
import pytest
import picture_files as F, pages as G, who as W, rparser as P
from test_pictures import on, put
NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
def word(body, styles='', numbers=''):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        z.writestr('word/document.xml', f'<w:document {NS}><w:body>{body}</w:body></w:document>')
        if styles: z.writestr('word/styles.xml', f'<w:styles {NS}>{styles}</w:styles>')
        if numbers: z.writestr('word/numbering.xml', f'<w:numbering {NS}>{numbers}</w:numbering>')
    return b.getvalue()
def para(t, props='', run=''): return f'<w:p><w:pPr>{props}</w:pPr><w:r><w:rPr>{run}</w:rPr><w:t xml:space="preserve">{t}</w:t></w:r></w:p>'
def line(h, t):
    """The piece of the page that holds these words, with its paragraph."""
    m = re.search(r'<(p|h\d|td|li)\b[^>]*>(?:(?!</\1>).)*' + re.escape(t) + r'.*?</\1>', h, re.S); assert m, h; return m[0]

def test_a_word_file_looks_like_a_page():
    h = G.page('a.docx', word(para('Plum &amp; Pear Cake', '<w:pStyle w:val="Big"/>') + para('2 cups flour', '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>') + para('Mix it.', '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="2"/></w:numPr>') + para('Bake it.', '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="2"/></w:numPr>') + para('Red', '', '<w:b/><w:i/><w:color w:val="CC0000"/><w:sz w:val="40"/>') + '<w:tbl><w:tr><w:tc>' + para('left') + '</w:tc><w:tc>' + para('right') + '</w:tc></w:tr></w:tbl>',
        '<w:style w:type="paragraph" w:styleId="Base"><w:pPr><w:jc w:val="center"/></w:pPr><w:rPr><w:b/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Big"><w:basedOn w:val="Base"/><w:rPr><w:sz w:val="56"/></w:rPr></w:style>',
        '<w:abstractNum w:abstractNumId="5"><w:lvl w:ilvl="0"><w:numFmt w:val="bullet"/></w:lvl></w:abstractNum><w:abstractNum w:abstractNumId="6"><w:lvl w:ilvl="0"><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="5"/></w:num><w:num w:numId="2"><w:abstractNumId w:val="6"/></w:num>'))
    t = line(h, 'Plum &amp; Pear Cake'); assert 'text-align:center' in t and 'font-weight:bold' in t and 'font-size:28pt' in t
    assert '•' in line(h, '2 cups flour') and '1.' in line(h, 'Mix it.') and '2.' in line(h, 'Bake it.')
    t = line(h, 'Red'); assert all(x in t for x in ('font-weight:bold', 'font-style:italic', 'color:#CC0000', 'font-size:20pt')); assert re.search(r'<td[^>]*>.*left.*</td>\s*<td[^>]*>.*right', h, re.S)
def test_its_pictures_stand_where_they_were():
    a, b = F.png(60, 40, 200), F.png(50, 30, 90); h = G.page('a.docx', F.docx([a, b], ['Corn'])); import base64
    assert h.index('Corn') < h.index(base64.b64encode(a).decode()[:200]) and base64.b64encode(b).decode() in h
def test_other_kinds_of_documents():
    r = G.page('a.rtf', b'{\\rtf1\\ansi{\\fonttbl{\\f0 Arial;}}\\qc\\b\\fs48 Plum Cake\\b0\\fs24\\par\\pard 1\\\'bd cups {\\i brown} sugar\\par}'); t = line(r, 'Plum Cake'); assert 'text-align:center' in t and 'font-weight:bold' in t and 'font-size:24pt' in t and 'Arial;' not in r and '1½ cups' in r and 'font-style:italic' in line(r, 'brown') and 'font-weight:bold' not in line(r, 'brown')
    b = io.BytesIO(); O = 'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"'
    with zipfile.ZipFile(b, 'w') as z: z.writestr('content.xml', f'<office:document-content {O}><style:style style:name="P1"><style:paragraph-properties fo:text-align="center"/><style:text-properties fo:font-weight="bold" fo:font-size="20pt"/></style:style><office:body><office:text><text:p text:style-name="P1">Plum Cake</text:p><text:list><text:list-item><text:p>2 cups<text:s/>flour</text:p></text:list-item></text:list></office:text></office:body></office:document-content>')
    h = G.page('a.odt', b.getvalue()); assert 'font-weight:bold' in line(h, 'Plum Cake') and 'text-align:center' in line(h, 'Plum Cake') and '•' in line(h, '2 cups flour')
    b = io.BytesIO(); X = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    with zipfile.ZipFile(b, 'w') as z: z.writestr('xl/worksheets/sheet1.xml', f'<worksheet {X}><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>2</t></is></c><c r="C1" t="inlineStr"><is><t>flour</t></is></c></row></sheetData></worksheet>')
    assert re.search(r'<td>2</td><td></td><td>flour</td>', G.page('a.xlsx', b.getvalue()))
    assert '<p>1 cup sugar' in G.page('a.htm', b'<html><body><p>1 cup sugar</p></body></html>') and G.page('a.txt', b'hello') is None and G.page('a.docx', b'broken') is None and G.page('a.doc', b'\xd0\xcf\x11\xe0broken') is None
    h = G.plain('Old Stew\n1 cup <b>rice</b>\nBake.\nNext one', 0, 3); assert '1 cup &lt;b&gt;rice' in h and re.search(r'class="plain away"[^>]*>[^<]*Next one', h)

def ole(streams):
    """The way old Word files are put together: a small disk of its own, with 512 bytes in a block."""
    S = []; at = {}
    for k, b in streams.items(): b = b.ljust(max(4096, -(-len(b) // 512) * 512), b'\0'); at[k] = (len(S), len(b)); S += [b[i:i + 512] for i in range(0, len(b), 512)]
    fat = [];
    for k, (a, n) in at.items(): fat += list(range(a + 1, a + n // 512)) + [0xFFFFFFFE]
    d = len(S); e = lambda name, kind, start, size: (name.encode('utf-16-le').ljust(64, b'\0') + struct.pack('<HBB', len(name) * 2 + 2, kind, 1) + struct.pack('<iii', -1, -1, -1)).ljust(116, b'\0') + struct.pack('<IQ', start, size)
    S.append(b''.join([e('Root Entry', 5, 0xFFFFFFFE, 0)] + [e(k, 2, *v) for k, v in at.items()]).ljust(512, b'\0')); fat += [0xFFFFFFFE, 0xFFFFFFFD]; S.append(struct.pack('<128I', *(fat + [0xFFFFFFFF] * (128 - len(fat)))))
    return (b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1' + bytes(16) + struct.pack('<HHHHH', 62, 3, 0xFFFE, 9, 6) + bytes(10) + struct.pack('<IIIIIIII', 1, d, 0, 4096, 0xFFFFFFFE, 0, 0xFFFFFFFE, 0) + struct.pack('<109I', d + 1, *[0xFFFFFFFF] * 108)).ljust(512, b'\0') + b''.join(S)
def old_word(text, bold=(0, 0), center=(0, 0)):
    t = text.encode('cp1252'); T0 = 1024; w = bytearray(4096); w[0:2] = b'\xec\xa5'; struct.pack_into('<H', w, 2, 0xC1); struct.pack_into('<H', w, 10, 1 << 9); struct.pack_into('<I', w, 0x4C, len(t)); w[T0:T0 + len(t)] = t; end = T0 + len(t)
    def leaf(page, cuts, props, wide):
        """One block that says which letters look how."""
        B = bytearray(512); n = len(cuts) - 1; B[511] = n; struct.pack_into(f'<{n + 1}I', B, 0, *cuts); at = 480
        for k, p in enumerate(props):
            if p: at -= 32; B[at:at + len(p)] = p; B[(n + 1) * 4 + k * wide] = at // 2
        w[page * 512:page * 512 + 512] = B
    b0, b1 = (T0 + x for x in bold); c0, c1 = (T0 + x for x in center); leaf(5, [T0, b0, b1, end] if b0 > T0 else [b0, b1, end], ([b''] if b0 > T0 else []) + [b'\x07\x35\x08\x01\x43\x4a\x30\x00', b''], 1); leaf(6, [c0, c1, end], [b'\x03\x00\x00\x03\x24\x01', b''], 13)
    clx = b'\x02' + struct.pack('<I', 16) + struct.pack('<II', 0, len(t)) + struct.pack('<HIH', 0, 0x40000000 | T0 * 2, 0); bte = lambda p: struct.pack('<III', T0, end, p); table = clx + bte(5) + bte(6)
    struct.pack_into('<II', w, 0x1A2, 0, len(clx)); struct.pack_into('<II', w, 0xFA, len(clx), 12); struct.pack_into('<II', w, 0x102, len(clx) + 12, 12); return ole({'WordDocument': bytes(w), '1Table': table})
def test_an_old_word_file():
    """Only the words that belong to it, not what else is stored in the file."""
    h = G.page('a.doc', old_word('Plum Cake\r1½ cups flour\rSee \x13 HYPERLINK "x" \x14this page\x15 too.\r', (0, 9), (0, 10))); t = line(h, 'Plum Cake'); assert 'font-weight:bold' in t and 'font-size:24pt' in t and 'text-align:center' in t
    t = line(h, '1½ cups flour'); assert 'bold' not in t and 'center' not in t; assert 'See this page too.' in re.sub('<[^>]+>', '', h) and 'HYPERLINK' not in h

BAD = b'''<html><head><base href="http://evil.example/"><meta http-equiv="refresh" content="0;url=http://evil.example/"><script>top.gone=1</script><link rel="stylesheet" href="http://evil.example/a.css"></head><body onload="top.gone=1"><h1>Plum Cake</h1><img src="http://evil.example/p.png" onerror="top.gone=1"><iframe src="http://evil.example/"></iframe><p>2 cups flour<br>1 cup sugar<br>1 tsp salt</p><form action="http://evil.example/"><input name="q"></form><p>Mix it all and bake it.</p></body></html>'''
def test_a_web_page_can_do_nothing():
    h = G.page('a.html', BAD); assert not re.search(r'(?i)<(?:script|meta http|base|link|iframe|form)\b|\son\w+=', h) and 'Plum Cake' in h and '1 cup sugar' in h
def test_the_page_is_sent_with_a_lock_on_it(on, tmp_path, monkeypatch):
    """Even when something slips through: no scripts, and nothing is fetched from the internet."""
    import threading; from http.server import ThreadingHTTPServer
    put(tmp_path / 'Recipes', 'Plum Cake.html', BAD); put(tmp_path / 'Recipes', 'Stew.txt', b'Beef Stew\n2 cups water\n1 pound beef\n1 tsp salt\n\nCook it all for an hour.\n'); on(); s = ThreadingHTTPServer(('127.0.0.1', 0), on.app.H); threading.Thread(target=s.serve_forever, daemon=True).start(); monkeypatch.setattr(on.app, 'PORT', s.server_port)
    try:
        for f in on.app.job.found:
            r = urllib.request.urlopen(f'http://127.0.0.1:{s.server_port}/found/{f["id"]}/page'); c = r.headers['Content-Security-Policy']; assert "default-src 'none'" in c and 'sandbox allow-same-origin' in c and 'allow-scripts' not in c and 'img-src data:' in c and ('Plum Cake' if 'Plum' in f['path'] else '2 cups water') in r.read().decode()
    finally: s.shutdown()

@pytest.mark.parametrize('title,folder,kind', [('Plum Cake', '', ('Dessert', 'Cake')), ('Chicken Noodle Soup', '', ('Soup', '')), ("Shepherd's Pie", '', ('Main dish', 'Beef')), ('Apple Pie', '', ('Dessert', 'Pie')), ('Chocolate Chip Cookies', '', ('Dessert', 'Cookies')), ('Beer Bread', '', ('Bread', 'Quick bread')), ('Easy Bean Salad', '', ('Salad', '')), ('Taco Dip', '', ('Appetizer', 'Dip')), ('Pot Roast', '', ('Main dish', 'Beef')), ('Broiled Tilapia', '', ('Main dish', 'Fish and seafood')), ('Dry Rub', '', ('Sauce', 'Seasoning')), ('Green Bean Casserole', '', ('Side dish', 'Vegetables')), ('Zorp', '', ('', '')), ('Zorp', 'Desserts', ('Dessert', '')), ('Zorp', 'Soups and stews', ('Soup', '')), ('Holiday plans', 'Recipes', ('', ''))])
def test_the_type_of_dish(title, folder, kind): assert W.kind(title, folder) == kind
def test_every_section_is_filled_in(on, tmp_path):
    put(tmp_path / 'Recipes', 'Plum Cake.txt', b"Plum Cake\nFrom: Marian Holt\nServes 8\nPrep time: 20 minutes\n\nMy sister and I had this every summer at the lake, and everyone wanted more of it.\n\nIngredients\n2 cups flour\n1 cup sugar\n3 plums\n\nDirections\nMix it all well.\nBake at 350 for 40 minutes.\n\nNote: It keeps for three days.\n"); f, = on().found; r = f['recipe']
    assert (r['title'], r['author'], r['servings'], r['category'], r['sub'], r['made']) == ('Plum Cake', 'Marian Holt', '8', 'Dessert', 'Cake', 'March 4, 2009') and '20 minutes' in r['time'] and r['intro'].startswith('My sister and I') and 'sister' not in ' '.join(r['steps']) + r['notes'] and 'three days' in r['notes'] and ' '.join(r['steps']) == 'Mix it all well. Bake at 350 for 40 minutes.'
def test_a_direction_above_the_list_stays_a_direction():
    r, = P.parse_any('Joes\nCook the meat in a skillet until it is brown all over.\n2 lb beef\n1 cup onion\n1 tsp salt\n\nDrain it. Stir in the onion and cook it for an hour.\n', 'Joes', True); assert not r['intro'] and 'skillet' in r['steps'][0]
def test_a_story_above_a_list_with_dashes():
    r, = P.parse_any("Plum Pudding\n\nIt is that time of year again, and this is the one that everyone asks me for.\n\n-2 cups heavy cream\n-1 cup sugar\n-3/4 cup cornmeal\n-1 tablespoon salt\n-6 eggs\n\nMix the cream and the eggs until smooth. Fold in the rest.\nBake at 325 until set.\n", 'Plum Pudding', True); assert r['intro'].startswith('It is that time') and r['steps'][0].startswith('Mix the cream') and len(r['ingredients']) == 5
