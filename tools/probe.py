"""Only for looking into it. Removed before this goes to main."""
import re, sys, html, urllib.request, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor
OWN = 'Mozilla/5.0 (compatible; RecipeBox/1.25; +https://github.com/TristanG115/recipe-box)'
def get(u, ua=OWN):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': ua, 'Accept': 'text/html,application/xhtml+xml', 'Accept-Language': 'en-US,en;q=0.9'}), timeout=20) as f: return f.status, f.geturl(), f.read(6_000_000).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e: return e.code, e.geturl(), ''
    except Exception as e: return 0, repr(e)[:80], ''
clean = lambda h: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<(script|style).*?</\1>', ' ', h)))).strip()
def ig(i):
    out = []
    for kind in ('p', 'reel'):
        s, e, h = get(f'https://www.instagram.com/{kind}/{i}/embed/captioned/'); m = re.search(r'(?s)class="Caption".*?</div>\s*<', h); j = re.search(r'\\?"caption\\?":.{0,200}', h)
        out.append(f'{kind} {s} {len(h)} CAP {clean(m[0])[:200] if m else ""} J {j[0][:150] if j else ""} T {clean(h)[:160]}')
    return i, out
def fb(u):
    s, e, h = get(u); a = f'PAGE {s} {e[:110]} {len(h)} ' + (re.findall(r'<title[^>]*>([^<]{0,60})', h) or [''])[0]
    out = [a]
    for x in dict.fromkeys((u, e.split('?')[0] if 'login' not in e else u)):
        s, _, h = get('https://www.facebook.com/plugins/post.php?show_text=true&href=' + urllib.parse.quote(x, safe='')); out.append(f'PLUGIN {s} {len(h)} {clean(h)[:260]}')
    return u, out
I = 'C8KkPRVpqsI CylackPOyT1 CzyRwvcJ4c0 C6MBC9rLlzv'.split()
F = ['https://www.facebook.com/share/p/' + x for x in '14u6eZF93tD 19tSyz3tMT 1QG9qY9RGR 14sr6jKYGv 1HNq3JgHWC 16LYSEgT7j 1BYPTFUTD5 12J8FCGTmG9 17E6xevmdP 1GdtbEhqkf'.split()] + ['https://www.facebook.com/groups/subtleasiancooking/permalink/3457106367638143', 'https://www.facebook.com/groups/iLoveCostco/permalink/1121185428239972']
with ThreadPoolExecutor(4) as p:
    for k, o in [*p.map(ig, I), *p.map(fb, F)]:
        for x in o: print('LOOK', k[-24:], x, flush=True)
for u in ('https://www.facebook.com/share/p/17oXNu4FBZ',):
    t = get(u)[2]
    for b in dict.fromkeys(re.findall(r'bit\.ly(?:\\?/)[A-Za-z0-9]+', t)): b = 'https://' + b.replace('\\', ''); s, e, h = get(b); print('LOOK', b, s, e[:150], len(h), clean(h)[:120])
