"""Fetches a web page. app/web/reader.js then takes just the recipe out of it, on Windows and on phones alike."""
import os, re, gzip, zlib, urllib.request, urllib.error
import readers as R
from version import VERSION

HELP = ' You can still copy the words from the page and use "paste a whole recipe" instead.'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0 Safari/537.36'

def names(url):
    """How to introduce this program, best first. Facebook, Instagram and Threads show a post to a program that says what it is, and turn away one that calls itself a browser.
    Most websites are the other way round, but some of those open for the plain name as well."""
    own = {'User-Agent': f'Mozilla/5.0 (compatible; RecipeBox/{VERSION}; +https://github.com/TristanG115/recipe-box)', 'Accept': 'text/html,application/xhtml+xml,application/json;q=0.8', 'Accept-Language': 'en-US,en;q=0.9', 'Accept-Encoding': 'gzip, deflate'}
    short = {'User-Agent': 'RecipeBox/' + VERSION, 'Accept': '*/*', 'Accept-Encoding': 'gzip, deflate'}
    if re.match(r'(?i)https?://(?:[a-z0-9-]+\.)*(?:instagram\.com|wikimedia\.org|threads\.(?:net|com)|facebook\.com|fb\.watch)[/?#]', url): return own, short
    return {**own, 'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml'}, own, short

def fetch(url):
    url = url.strip()
    if not re.match(r'(?i)^https?://', url): url = 'https://' + url
    if not re.match(r'(?i)^https?://[^/\s]+\.[^/\s]+', url) or ' ' in url: raise ValueError('That does not look like a web address. Copy it from the top of the browser and try again.')
    ways = names(url)
    for n, h in enumerate(ways):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=25) as f:
                b = f.read(8_000_000); enc = f.headers.get('Content-Encoding', ''); cs = f.headers.get_content_charset(); end = f.geturl()
            if len(ways) < 3 and n + 1 < len(ways) and re.search(r'/(?:accounts/)?login\b', end): continue
            url = end; break
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 406) and n + 1 < len(ways): continue
            raise ValueError(('That page was not found. Check the address.' if e.code in (404, 410) else 'That website would not let Recipe Box read the page.') + HELP)
        except (urllib.error.URLError, OSError): raise ValueError('That page could not be opened. Check the address and the internet connection.')
    if enc == 'gzip': b = gzip.decompress(b)
    elif enc == 'deflate': b = zlib.decompress(b, -15 if b[:1] != b'\x78' else 15)
    try: return url, b.decode(cs) if cs else R.decode(b)
    except (LookupError, UnicodeDecodeError): return url, R.decode(b)

PICTURE = 15_000_000
def picture(url):
    """A photo that is on the page of a recipe, or in a free collection. The window makes it small before anything is kept."""
    h = re.match(r'(?i)https?://([^/\s:@]+)(?::(?:80|443))?/', url); mine = os.environ.get('RECIPEBOX_TEST_HOST')
    if not (mine and url.startswith(f'http://{mine}/')) and (not h or not re.search(r'\.[a-z][a-z0-9-]*$', h[1].lower()) or re.search(r'(?:^|\.)(?:localhost|local|internal|intranet|lan|home|corp)$', h[1].lower())): raise ValueError('That photo could not be opened.')
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={**names(url)[0], 'Accept': 'image/webp,image/jpeg,image/png,image/*;q=0.5', 'Accept-Encoding': 'identity'}), timeout=20) as f:
            if not re.match(r'(?i)image/(?!svg)', f.headers.get('Content-Type') or ''): raise ValueError('That photo could not be opened.')
            b = f.read(PICTURE + 1)
    except (urllib.error.URLError, OSError, UnicodeError): raise ValueError('That photo could not be opened.')
    if len(b) > PICTURE: raise ValueError('That photo is too large.')
    return b

VIDEO = 40_000_000
def video(url):
    """The video of a post, only from the places where Facebook and Instagram keep them. The window takes out what is said, and nothing is kept."""
    if not re.match(r'https://[a-z0-9.-]+\.(?:fbcdn\.net|cdninstagram\.com)/', url): raise ValueError('The video could not be opened.')
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=names('https://www.facebook.com/')[0]), timeout=60) as f:
            if not re.match(r'(?i)(?:video|audio)/', f.headers.get('Content-Type') or ''): raise ValueError('The video could not be opened.')
            b = f.read(VIDEO + 1)
    except (urllib.error.URLError, OSError): raise ValueError('The video could not be opened.')
    if len(b) > VIDEO: raise ValueError('That video is too large.')
    return b
