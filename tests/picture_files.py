"""Makes documents that hold a recipe only as a picture, the way people keep screenshots and scans. Everything in them is made up."""
import io, struct, zipfile, zlib

def png(w=400, h=300, shade=200):
    """A plain grey picture. The noise makes it as big as a real one."""
    import random; r = random.Random(1); rows = b''.join(b'\0' + bytes(min(255, shade + r.randrange(40)) for _ in range(w)) for _ in range(h)); c = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d))
    return b'\x89PNG\r\n\x1a\n' + c(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 0, 0, 0, 0)) + c(b'IDAT', zlib.compress(rows)) + c(b'IEND', b'')
def docx(pics, words=()):
    """The pictures are used in the order given, and named the other way round, because Word does not promise any order."""
    b = io.BytesIO(); n = len(pics); W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    with zipfile.ZipFile(b, 'w') as z:
        z.writestr('word/document.xml', f'<w:document {W}><w:body>' + ''.join(f'<w:p><w:r><w:t>{x}</w:t></w:r></w:p>' for x in words) + ''.join(f'<w:p><w:r><w:drawing><a:blip r:embed="rId{k}"/></w:drawing></w:r></w:p>' for k in range(n)) + '</w:body></w:document>')
        z.writestr('word/_rels/document.xml.rels', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + ''.join(f'<Relationship Id="rId{k}" Type="x/image" Target="media/image{n - k}.png"/>' for k in range(n)) + '</Relationships>')
        for k, p in enumerate(pics): z.writestr(f'word/media/image{n - k}.png', p)
    return b.getvalue()
def pdf(pages):
    """pages: for each one the grey pixels (w, h, bytes) that fill it or a jpeg, or words, or both. Words that lie under a scan cannot be seen."""
    O = ['<</Type/Catalog/Pages 2 0 R>>'.encode(), b'', b'<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>']; kids = []
    def put(x): O.append(x); return len(O)
    st = lambda d, more='': f'<<{more}/Length {len(d)}>>stream\n'.encode() + d + b'\nendstream'
    for pic, words in pages:
        c = b''; x = ''
        if pic: w, h, d = pic; j = d[:2] == b'\xff\xd8'; n = put(st(d if j else zlib.compress(d), f'/Type/XObject/Subtype/Image/Width {w}/Height {h}/ColorSpace/Device{"RGB" if j else "Gray"}/BitsPerComponent 8/Filter/{"DCT" if j else "Flate"}Decode')); c += b'q 612 0 0 792 0 0 cm /I Do Q\n'; x = f'/XObject<</I {n} 0 R>>'
        if words: c += b'BT /F 12 Tf ' + (b'3 Tr ' if pic else b'') + b'14 TL 50 740 Td ' + b' '.join(b'(' + l.encode().replace(b'(', b'\\(').replace(b')', b'\\)') + b") '" for l in words) + b' ET'
        n = put(st(c)); kids.append(put(f'<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents {n} 0 R/Resources<</Font<</F 3 0 R>>{x}>>>>'.encode()))
    O[1] = f'<</Type/Pages/Count {len(kids)}/Kids[{" ".join(f"{k} 0 R" for k in kids)}]>>'.encode(); out = b'%PDF-1.4\n'; at = []
    for k, o in enumerate(O): at.append(len(out)); out += f'{k + 1} 0 obj'.encode() + o + b'\nendobj\n'
    return out + f'xref\n0 {len(O) + 1}\n0000000000 65535 f \n'.encode() + b''.join(f'{a:010} 00000 n \n'.encode() for a in at) + f'trailer<</Size {len(O) + 1}/Root 1 0 R>>\nstartxref\n{len(out)}\n%%EOF'.encode()
def scan(w=850, h=1100): return w, h, bytes([230]) * (w * h)
