"""Keeps each note on this computer and sends it to a private Discord channel once a link is set up."""
import os, re, json, time, base64, uuid, platform, threading, urllib.request
from version import VERSION
LINK = re.compile(os.environ.get('RECIPEBOX_FEEDBACK_TEST') or r'https://(?:\w+\.)?discord(?:app)?\.com/api/webhooks/\d+/[\w-]+')
_lock = threading.Lock()

def valid(u): return bool(LINK.fullmatch(u))

def keep(folder, text, image, screen):
    d = os.path.join(folder, time.strftime('%Y-%m-%d %H.%M.%S')); n = 2
    while os.path.exists(d): d = re.sub(r'( \(\d+\))?$', f' ({n})', d, count=1); n += 1
    os.makedirs(d)
    with open(os.path.join(d, 'note.txt'), 'w', encoding='utf-8') as f:
        f.write(f'{text}\n\nScreen: {screen}\nVersion: {VERSION}\nComputer: {platform.platform()}\n')
    if image:
        with open(os.path.join(d, 'picture.png'), 'wb') as f: f.write(base64.b64decode(image.split(',')[-1]))
    open(os.path.join(d, 'not sent yet'), 'w').close()
    return d

def _post(link, d):
    with open(os.path.join(d, 'note.txt'), encoding='utf-8') as f: note = f.read()
    files = [('note.txt', note.encode())] if len(note) > 1850 else []; pic = os.path.join(d, 'picture.png')
    if os.path.exists(pic):
        with open(pic, 'rb') as f: files.append(('picture.png', f.read()))
    b = uuid.uuid4().hex; out = []
    def part(h, v): out.append(f'--{b}\r\n{h}\r\n\r\n'.encode() + v + b'\r\n')
    part('Content-Disposition: form-data; name="payload_json"\r\nContent-Type: application/json', json.dumps(
        {'content': '**Recipe Box feedback** ' + os.path.basename(d) + '\n' + note[:1850], 'allowed_mentions': {'parse': []}}).encode())
    for i, (n, v) in enumerate(files): part(f'Content-Disposition: form-data; name="files[{i}]"; filename="{n}"\r\nContent-Type: application/octet-stream', v)
    q = urllib.request.Request(link, b''.join(out) + f'--{b}--\r\n'.encode(), {'Content-Type': 'multipart/form-data; boundary=' + b, 'User-Agent': 'RecipeBox/' + VERSION})
    with urllib.request.urlopen(q, timeout=30): pass

def send_waiting(folder, link):
    """Returns how many notes are still waiting."""
    with _lock:
        left = 0
        for n in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            flag = os.path.join(folder, n, 'not sent yet')
            if not os.path.exists(flag): continue
            try:
                if not link: raise OSError
                _post(link, os.path.join(folder, n)); os.remove(flag)
            except OSError: left += 1
        return left
