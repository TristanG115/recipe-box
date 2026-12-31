"""Fetches a web page. app/web/reader.js then takes just the recipe out of it, on Windows and on phones alike."""
import re, gzip, zlib, urllib.request, urllib.error
import readers as R
from version import VERSION

HELP = ' You can still copy the words from the page and use "paste a whole recipe" instead.'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0 Safari/537.36'

def says(url):
    """Instagram and Threads show a post to a program that says what it is, and ask one that calls itself a browser to sign in."""
    if re.match(r'(?i)https?://(?:[a-z0-9-]+\.)*(?:instagram\.com|threads\.(?:net|com))[/?#]', url): return {'User-Agent': 'RecipeBox/' + VERSION, 'Accept': '*/*'}
    return {'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml', 'Accept-Language': 'en-US,en;q=0.9', 'Accept-Encoding': 'gzip, deflate'}

def fetch(url):
    url = url.strip()
    if not re.match(r'(?i)^https?://', url): url = 'https://' + url
    if not re.match(r'(?i)^https?://[^/\s]+\.[^/\s]+', url) or ' ' in url: raise ValueError('That does not look like a web address. Copy it from the top of the browser and try again.')
    q = urllib.request.Request(url, headers=says(url))
    try:
        with urllib.request.urlopen(q, timeout=25) as f:
            b = f.read(8_000_000); enc = f.headers.get('Content-Encoding', ''); cs = f.headers.get_content_charset(); url = f.geturl()
    except urllib.error.HTTPError as e:
        raise ValueError(('That page was not found. Check the address.' if e.code in (404, 410) else 'That website would not let Recipe Box read the page.') + HELP)
    except (urllib.error.URLError, OSError): raise ValueError('That page could not be opened. Check the address and the internet connection.')
    if enc == 'gzip': b = gzip.decompress(b)
    elif enc == 'deflate': b = zlib.decompress(b, -15 if b[:1] != b'\x78' else 15)
    try: return url, b.decode(cs) if cs else R.decode(b)
    except (LookupError, UnicodeDecodeError): return url, R.decode(b)
