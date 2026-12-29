"""Checks GitHub for a newer version and runs its installer. Recipes are stored elsewhere and are not touched."""
import os, sys, re, json, hashlib, subprocess, tempfile, threading, time, urllib.request
from version import VERSION
REPO = 'TristanG115/recipe-box'
API = os.environ.get('RECIPEBOX_UPDATE_API', f'https://api.github.com/repos/{REPO}/releases/latest')
ASSET = 'RecipeBoxSetup.exe'
state = {'checked': 0, 'version': '', 'notes': '', 'url': '', 'sha': '', 'error': ''}
num = lambda v: tuple(int(x) for x in re.findall(r'\d+', v)[:3])

def check(force=False):
    if force or time.time() - state['checked'] > 6 * 3600:
        state.update(checked=time.time(), version='', error='')
        try:
            q = urllib.request.Request(API, headers={'User-Agent': 'RecipeBox/' + VERSION, 'Accept': 'application/vnd.github+json'})
            with urllib.request.urlopen(q, timeout=12) as f: d = json.load(f)
            a = next((a for a in d.get('assets', []) if a['name'] == ASSET), None)
            if a and num(d['tag_name']) > num(VERSION):
                state.update(version=d['tag_name'].lstrip('v'), notes=(d.get('body') or '')[:1500], url=a['browser_download_url'], sha=(a.get('digest') or '').replace('sha256:', ''))
        except (OSError, ValueError, KeyError): state['error'] = 'Could not check for a new version. Check the internet connection.'
    return {'current': VERSION, 'newer': state['version'], 'notes': state['notes'], 'error': state['error']}

def news(since=None):
    """What changed, newest first, from CHANGELOG.md."""
    here = os.path.dirname(os.path.abspath(__file__)); p = next((x for x in (os.path.join(here, 'CHANGELOG.md'), os.path.join(here, '..', 'CHANGELOG.md')) if os.path.exists(x)), None)
    out = []
    if p:
        with open(p, encoding='utf-8') as f:
            for l in f:
                m = re.match(r'## (\d+\.\d+\.\d+)(?: - (.+))?', l)
                if m: out.append({'version': m[1], 'date': (m[2] or '').strip(), 'items': []})
                elif l.startswith('- ') and out: out[-1]['items'].append(l[2:].strip())
    return [v for v in out if num(v['version']) <= num(VERSION) and (since is None or num(v['version']) > num(since))]

def install():
    if not state['version']: raise ValueError('There is no newer version.')
    if not (state['url'].startswith(f'https://github.com/{REPO}/') or 'RECIPEBOX_UPDATE_API' in os.environ): raise ValueError('The update came from an unexpected place, so it was not installed.')
    q = urllib.request.Request(state['url'], headers={'User-Agent': 'RecipeBox/' + VERSION})
    try:
        with urllib.request.urlopen(q, timeout=60) as f: b = f.read()
    except OSError: raise ValueError('The download did not finish. Try again in a little while.')
    if not state['sha'] or hashlib.sha256(b).hexdigest() != state['sha']: raise ValueError('The download was damaged, so it was not installed. Try again.')
    if not (sys.platform == 'win32' and getattr(sys, 'frozen', False)): raise ValueError('This copy runs from source. Use git pull to update it.')
    p = os.path.join(tempfile.mkdtemp(prefix='recipebox-'), ASSET)
    with open(p, 'wb') as f: f.write(b)
    subprocess.Popen([p, '/SILENT', '/SUPPRESSMSGBOXES', '/NORESTART'], creationflags=0x8 | 0x200, close_fds=True)   # detached
    threading.Timer(1.0, lambda: os._exit(0)).start()
    return {'version': state['version']}
