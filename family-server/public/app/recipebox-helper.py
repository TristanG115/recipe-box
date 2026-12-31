#!/usr/bin/env python3
"""Recipe Box helper. Opens the posts that people save links to, for everyone on a family server.

For the person who runs the server. The people who use Recipe Box have nothing to set up.
Some apps, such as Instagram, do not show their posts to a server like the one Recipe Box runs on. This program runs on another
computer that is always on, asks the server "is there a link for me?", opens it, and sends the page back.

  python3 recipebox-helper.py test                                       can this computer read posts at all? Tries one of each app
  python3 recipebox-helper.py test https://www.instagram.com/reel/...    or a post of your own
  python3 recipebox-helper.py install https://your-server                set it up, once (Linux with systemd; it asks for sudo)
  python3 recipebox-helper.py run https://your-server                    or just run it in this window
  python3 recipebox-helper.py remove                                     take it off again

It only opens links to the apps listed below, never anything on your own network. It does not sign in anywhere, it is slow on
purpose, and if an app says no, it stops asking for a while. It opens no ports. It needs Python 3.8 and nothing else.
"""
import base64, gzip, html, json, os, re, secrets, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
VERSION = '3'
APPS = ('instagram.com', 'threads.net', 'threads.com', 'facebook.com', 'fb.watch', 'tiktok.com', 'pinterest.com', 'pin.it', 'youtube.com', 'youtu.be', 'lemon8-app.com')
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0 Safari/537.36'
def names(url):
    """Facebook, Instagram and Threads show a post to a program that says what it is, and turn away one that calls itself a browser."""
    if re.match(r'(?i)https?://(?:[a-z0-9-]+\.)*(?:instagram\.com|threads\.(?:net|com)|facebook\.com|fb\.watch)[/?#]', url): return {'User-Agent': 'Mozilla/5.0 (compatible; RecipeBox/1.9; +https://github.com/TristanG115/recipe-box)', 'Accept': 'text/html,application/xhtml+xml', 'Accept-Language': 'en-US,en;q=0.9', 'Accept-Encoding': 'gzip'}, {'User-Agent': 'RecipeBox/1.24', 'Accept': '*/*'}
    return ({'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml', 'Accept-Language': 'en-US,en;q=0.9', 'Accept-Encoding': 'gzip'},)
PLACE = os.environ.get('STATE_DIRECTORY') or os.path.expanduser('~/.recipebox-helper'); UNIT = '/etc/systemd/system/recipebox-helper.service'; PROGRAM = '/opt/recipebox-helper/recipebox-helper.py'
TEST = os.environ.get('RECIPEBOX_TEST_APP', '')                # a stand-in for the apps, only used by the tests

def allowed(url):
    u = urllib.parse.urlsplit(url)
    if TEST and u.netloc == TEST: return True
    h = (u.hostname or '').lower(); return u.scheme == 'https' and u.port in (None, 443) and not u.username and any(h == a or h.endswith('.' + a) for a in APPS)
class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(s, q, f, code, msg, h, new):
        if not allowed(new): raise urllib.error.URLError('sent somewhere else')
        return super().redirect_request(q, f, code, msg, h, new)
def slim(url, t):
    """Only what holds the words of the post."""
    if not re.search(r'(^|\.)(instagram|threads)\.', urllib.parse.urlsplit(url).hostname or '') and not TEST: return t[:3_000_000]
    return '<html><head>' + ''.join(re.findall(r'(?is)<title.*?</title>|<meta\b[^>]*>|<script[^>]*ld\+json[^>]*>.*?</script>', t) + [x for x in re.findall(r'(?s)<script[^>]*application/json[^>]*>.*?</script>', t) if 'child_comment_count' in x])[:900_000] + '</head></html>'
def fetch(url):
    if not allowed(url): return {'why': 'That is not a link this helper opens.'}
    for h in names(url):
        r = once(url, h)
        if not r.get('no'): break
    return r
def once(url, h):
    go = re.sub(r'^https://www\.instagram\.com', 'http://' + TEST, url) if TEST else url
    q = urllib.request.Request(go, headers=h)
    try:
        with urllib.request.build_opener(Stay).open(q, timeout=25) as f: b = f.read(8_000_000); end = f.geturl(); b = gzip.decompress(b) if f.headers.get('Content-Encoding') == 'gzip' else b
    except urllib.error.HTTPError as e: return {'why': 'That post was not found. It may be private or deleted.' if e.code in (404, 410) else 'The app did not show that post.', 'no': e.code not in (404, 410)}
    except (OSError, EOFError): return {'why': 'The page could not be opened.'}
    t = b.decode('utf-8', 'replace'); end = url if TEST and '/login' not in end else end
    if re.search(r'/(?:accounts/)?login|/checkpoint', end) or (re.search(r'instagram|threads', end) or TEST) and not re.search(r'(?i)<meta[^>]+og:(?:description|title)', t): return {'why': 'The app only shows that post to people who are signed in, so it could not be read.', 'no': True}
    p = base64.b64encode(gzip.compress(slim(end, t).encode())).decode(); return {'url': end, 'page': p} if len(p) < 1_400_000 else {'why': 'That page is too big.'}

def call(host, path, body=None, key='', wait=60):
    q = urllib.request.Request(host + path, json.dumps(body).encode() if body is not None else None, {'Content-Type': 'application/json', 'User-Agent': 'RecipeBoxHelper/' + VERSION, **({'Authorization': 'Bearer ' + key} if key else {})})
    with urllib.request.urlopen(q, timeout=wait) as f: return json.load(f)
def said(e):
    try: return json.load(e).get('error') or str(e)
    except ValueError: return str(e)
def new(host):
    m = re.match(r'(https://[a-z0-9.-]+|http://127\.0\.0\.1:\d+)', host.strip(), re.I)
    if not m: sys.exit('The address of your family server should start with https://')
    return {'host': m[1], 'key': secrets.token_urlsafe(32)}
def tell(c): print(f'''
One step left, so your server knows this helper. In Cloudflare, open your Worker, then Settings, then Variables and Secrets.
Add this, choose the type Secret, and press Deploy:

  Name:   HELPER_KEY
  Value:  {c['key']}

It starts by itself a minute later. Keep the value to yourself.''', flush=True)
def keep(c, place):
    """Written beside the old settings and then put in their place, so nobody ever reads half of them. Only the owner can read the file."""
    os.makedirs(place, mode=0o700, exist_ok=True); n, new = tempfile.mkstemp('.new', 'settings-', place)
    try:
        with os.fdopen(n, 'w') as f:
            json.dump(c, f); f.flush(); os.fsync(f.fileno())
            if hasattr(os, 'geteuid') and os.geteuid() == 0: o = os.stat(place); os.fchown(f.fileno(), o.st_uid, o.st_gid)      # root sets it up, but the service has its own user, who owns the folder
        for left in range(40, -1, -1):
            try: os.replace(new, os.path.join(place, 'settings.json')); break
            except PermissionError:                             # Windows says no while someone else has the old file open
                if os.name != 'nt' or not left: raise
                time.sleep(.05)
    except BaseException: os.remove(new); raise
def work(c):
    last, noes, rest, known = 0, 0, 0, None
    while True:
        try: job = call(c['host'], '/v2/helper/next', {'resting': time.time() < rest}, c['key'])
        except urllib.error.HTTPError as e:
            if e.code == 401:
                if known is not False: print('The server does not know this helper yet. Add HELPER_KEY in Cloudflare.', flush=True)
                known = False; time.sleep(1 if TEST else 30); continue
            print('The server said:', said(e), flush=True); time.sleep(60); continue
        except (OSError, ValueError): time.sleep(20); continue
        if not known: known = True; print('Connected. Waiting for links.', flush=True)
        if not job.get('id'):
            time.sleep(1); continue
        time.sleep(max(0, 0 if TEST else last + 6 - time.time())); last = time.time(); r = fetch(str(job.get('url') or '')); noes = noes + 1 if r.pop('no', False) else 0 if 'page' in r else noes
        if noes >= 3: rest = time.time() + 1800; noes = 0; print('It said no three times, so this waits for half an hour.', flush=True)
        print('Read a post.' if 'page' in r else 'Could not read a post: ' + r['why'], flush=True)
        for _ in range(3):
            try: call(c['host'], '/v2/helper/done', {'id': job['id'], **r}, c['key']); break
            except (OSError, ValueError): time.sleep(5)

def as_root():
    if not hasattr(os, 'geteuid'): sys.exit('That is for Linux. Here, use "run" instead of "install".')
    if os.geteuid():
        try: os.execvp('sudo', ['sudo', sys.executable, os.path.abspath(__file__), *sys.argv[1:]])
        except OSError: sys.exit('Run this as an administrator (root).')

SERVICE = f"""[Unit]
Description=Recipe Box helper: opens the posts people save links to
After=network-online.target
Wants=network-online.target
[Service]
ExecStart=/usr/bin/env python3 {PROGRAM} run
DynamicUser=yes
StateDirectory=recipebox-helper
Restart=on-failure
RestartSec=60
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectControlGroups=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
MemoryMax=300M
[Install]
WantedBy=multi-user.target
"""
def install(host):
    as_root()
    if not os.path.isdir('/run/systemd/system'): sys.exit('This computer does not use systemd. Use "run" instead of "install", and start it the way you start other programs here.')
    c = new(host); again = False; os.makedirs(os.path.dirname(PROGRAM), exist_ok=True)
    for p in ('/var/lib/private/recipebox-helper', '/var/lib/recipebox-helper'):      # a newer one keeps the key the server already knows
        try:
            with open(os.path.join(p, 'settings.json')) as f: old = json.load(f)
            if old.get('host') == c['host'] and old.get('key'): c = old; again = True; break
        except (OSError, ValueError): pass
    with open(os.path.abspath(__file__), encoding='utf-8') as f: me = f.read()
    with open(PROGRAM, 'w', encoding='utf-8') as f: f.write(me)
    os.chmod(PROGRAM, 0o755); keep(c, '/var/lib/private/recipebox-helper' if os.path.isdir('/var/lib/private/recipebox-helper') else '/var/lib/recipebox-helper')
    with open(UNIT, 'w') as f: f.write(SERVICE)
    for a in (['daemon-reload'], ['enable', 'recipebox-helper'], ['restart', 'recipebox-helper']): subprocess.run(['systemctl', *a], check=True)
    time.sleep(3); ok = subprocess.run(['systemctl', 'is-active', '--quiet', 'recipebox-helper']).returncode == 0
    if not ok: sys.exit('It was set up, but it is not running. See why with: journalctl -u recipebox-helper -n 30')
    print('It is running, and starts by itself with this computer.')
    if again: print('It has the same key as before. If your server knows that key already, there is nothing left to do.')
    tell(c)
TRY = ('https://www.instagram.com/reel/DTA203ZEcq4/', 'https://www.facebook.com/share/r/1EEqnqoyUT/', 'https://www.threads.com/@lindseyvonn/post/DC18Mg8vVY3',
    'https://www.youtube.com/watch?v=6iFTwmZGKIw', 'https://www.tiktok.com/@allrecipes/video/7625383623671155982', 'https://www.pinterest.com/pin/470555861091278302/')
def test_all():
    for u in TRY:
        r = fetch(u); t = gzip.decompress(base64.b64decode(r['page'])).decode() if 'page' in r else ''; m = re.search(r'"(?:shortDescription":|attributedDescription":\{"content":)"((?:[^"\\]|\\.)+)' if 'youtube' in u else r'(?s)"itemStruct".*?"desc":"((?:[^"\\]|\\.)+)' if 'tiktok' in u else r'"(?:closeup_unified_description|closeupUnifiedDescription)":"((?:[^"\\]|\\.)+)' if 'pinterest' in u else r'(?i)og:description"[^>]*?content="([^"]+)', t)
        print(('Yes  ' if m else 'No   ') + re.sub(r'^(www\.)|\.com$', '', urllib.parse.urlsplit(u).hostname).capitalize().ljust(11) + (html.unescape(m[1])[:70].replace('\n', ' ') if m else r.get('why') or 'It opened, but without the words of the post.'), flush=True)
def test(url):
    r = fetch(url)
    if 'page' not in r: sys.exit('No. ' + r['why'])
    t = gzip.decompress(base64.b64decode(r['page'])).decode(); m = re.search(r'(?i)<meta[^>]+og:description[^>]*?content="([^"]*)', t)
    print('Yes, this computer can read it.\n\n' + html.unescape(m[1] if m else '')[:600])
def remove():
    as_root()
    subprocess.run(['systemctl', 'disable', '--now', 'recipebox-helper'])
    for p in (UNIT, PROGRAM, '/var/lib/private/recipebox-helper/settings.json', '/var/lib/recipebox-helper/settings.json'):
        try: os.remove(p)
        except OSError: pass
    subprocess.run(['systemctl', 'daemon-reload']); print('It is gone.')
def main(a):
    if a[:1] == ['install'] and len(a) == 2: return install(a[1])
    if a == ['test']: return test_all()
    if a[:1] == ['test'] and len(a) == 2: return test(a[1])
    if a == ['remove']: return remove()
    if a[:1] == ['run'] and len(a) in (1, 2):
        if len(a) == 2: c = new(a[1]); keep(c, PLACE); tell(c)
        try:
            with open(os.path.join(PLACE, 'settings.json')) as f: c = json.load(f)
        except OSError: sys.exit('It is not set up yet. Use install first.')
        return work(c)
    print(__doc__)
if __name__ == '__main__':
    try: main(sys.argv[1:])
    except KeyboardInterrupt: pass
