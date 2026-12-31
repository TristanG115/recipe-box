"""Puts the web version together in family-server/public/app, from the same files the Windows app uses. Run it after changing anything in app/web."""
import hashlib, json, os, re, shutil, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); WEB = os.path.join(ROOT, 'app', 'web'); sys.path.insert(0, os.path.join(ROOT, 'app'))
from version import VERSION
import updater
SCRIPTS = ['text.js', 'reader.js', 'post.js', 'online.js', 'art.js', 'page.js', 'app.js', 'kitchen.js', 'pictures.js', 'nutrition.js', 'family.js', 'more.js', 'sizes.js', 'follow.js', 'people.js', 'share.js', 'book.js', 'theme.js', 'kit.js', 'home.js', 'links.js', 'compare.js', 'photo.js', 'translate.js', 'save.js']
READER = ('tesseract.min.js', 'worker.min.js', 'tesseract-core-simd-lstm.wasm.js', 'eng.traineddata.gz')      # reads the words in a screenshot, on the phone itself. Only fetched when someone uses it.
SERVER_VERSION = f"// Written by tools/web.py. The updater and the app compare it.\nexport const VERSION = '{VERSION}';\n"
def build():
    out = {}
    def add(name, p):
        with open(p, 'rb') as f: out[name] = f.read().replace(b'\r\n', b'\n') if not p.endswith(('.woff2', '.png', '.gz')) else f.read()
    for f in SCRIPTS + ['app.css', 'types.json', 'nutrients.json']: add(f, os.path.join(WEB, f))
    for f in ('qrcode.js',) + READER: add('vendor/' + f, os.path.join(WEB, 'vendor', f))
    add('recipebox-helper.py', os.path.join(ROOT, 'family-server', 'home', 'recipebox-helper.py')); add('server-update.txt', os.path.join(WEB, 'server-update.txt')); add('foods.txt', os.path.join(ROOT, 'app', 'foods.txt'))
    out['news.json'] = json.dumps(updater.news()[:12], ensure_ascii=False).encode()
    for f in sorted(os.listdir(os.path.join(WEB, 'fonts'))): add('fonts/' + f, os.path.join(WEB, 'fonts', f))
    for n in ('180', '512'): add(f'icon-{n}.png', os.path.join(WEB, f'icon-{n}.png'))
    out['index.html'] = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Recipe Box</title><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex"><meta name="referrer" content="no-referrer"><meta name="theme-color" content="#3e5c22">'
        '<meta name="apple-mobile-web-app-title" content="Recipe Box"><link rel="apple-touch-icon" sizes="180x180" href="/app/icon-180.png"><link rel="icon" href="icon-180.png"><link rel="manifest" href="app.webmanifest"><link rel="stylesheet" href="app.css"><style id="pagerule"></style></head><body>'
        '<div id="app"></div><div id="toast" role="status" aria-live="polite"></div><div id="cook" hidden></div><div id="tour" hidden></div><dialog id="dlg"></dialog><div id="print"></div>\n' + ''.join(f'<script src="{s}"></script>' for s in SCRIPTS) + '</body></html>\n').encode()
    out['app.webmanifest'] = json.dumps({'name': 'Recipe Box', 'short_name': 'Recipe Box', 'id': '/app/', 'start_url': '/app/', 'scope': '/app/', 'display': 'standalone', 'share_target': {'action': '/app/', 'method': 'GET', 'params': {'title': 'title', 'text': 'text', 'url': 'link'}}, 'background_color': '#dde5da', 'theme_color': '#3e5c22', 'icons': [{'src': 'icon-180.png', 'sizes': '180x180', 'type': 'image/png'}, {'src': 'icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'}]}, indent=1).encode()
    files = sorted(f for f in out if f != 'index.html' and f.rsplit('/', 1)[-1] not in READER and not f.endswith('.py')); sig = hashlib.sha256(b''.join(out[f] for f in sorted(out))).hexdigest()[:12]
    out['sw.js'] = ('// Keeps the app itself in the browser, so it opens without a signal. Recipes are kept by online.js, never here.\n'
        f"const NAME='recipe-box-{VERSION}-{sig}',FILES={json.dumps(['./'] + files)};\n"
        "addEventListener('install',e=>e.waitUntil(caches.open(NAME).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:'reload'})))).then(()=>skipWaiting())));\n"
        "addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith('recipe-box-')&&n!==NAME).map(n=>caches.delete(n)))).then(()=>clients.claim())));\n"
        "addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin||!u.pathname.startsWith('/app/'))return;e.respondWith(caches.open(NAME).then(c=>c.match(e.request.mode==='navigate'?'./':e.request,{ignoreSearch:true})).then(r=>r||fetch(e.request)))});\n"
        "// a kitchen timer finished while the app was closed. Pressing the message stops it on the server too.\n"
        "const stop=id=>fetch('/v2/timers/stop',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id})}).catch(()=>{});\n"
        "addEventListener('push',e=>{let d={};try{d=e.data.json()}catch{}e.waitUntil(registration.showNotification(d.title||'Time is up',{body:d.body||'',tag:d.id||'timer',renotify:true,requireInteraction:true,vibrate:[400,150,400,150,400],icon:'icon-180.png',data:d}))});\n"
        "addEventListener('notificationclick',e=>{const id=e.notification.data?.id;e.notification.close();e.waitUntil(Promise.all([id&&stop(id),clients.matchAll({type:'window',includeUncontrolled:true}).then(L=>L[0]?L[0].focus():clients.openWindow('./'))]))});\n"
        "addEventListener('notificationclose',e=>{const id=e.notification.data?.id;if(id)e.waitUntil(stop(id))});\n").encode()
    # an iPhone also looks for the picture for its home screen at the top of the address
    return {'app/' + k: v for k, v in out.items()} | {n: out['icon-180.png'] for n in ('apple-touch-icon.png', 'apple-touch-icon-precomposed.png')} | {'_headers': b"""/app/*
  Content-Security-Policy: default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; manifest-src 'self'; worker-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'
  X-Content-Type-Options: nosniff
  Referrer-Policy: no-referrer
  Cross-Origin-Opener-Policy: same-origin
/app/sw.js
  Cache-Control: no-cache
"""}
if __name__ == '__main__':
    d = os.path.join(ROOT, 'family-server', 'public'); shutil.rmtree(d, ignore_errors=True); F = build()
    for k, v in F.items():
        p = os.path.join(d, k); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'wb') as f: f.write(v)
    with open(os.path.join(ROOT, 'family-server', 'src', 'version.js'), 'w', encoding='utf-8', newline='\n') as f: f.write(SERVER_VERSION)
    print(len(F), 'files,', sum(map(len, F.values())) // 1024, 'KB')
