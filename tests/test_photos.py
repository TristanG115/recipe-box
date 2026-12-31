"""Photos: picked from the page a recipe came from or from a free collection, cut to size, added to the times it was made, and the original beside an old recipe. All made up."""
import base64, functools, json, os, subprocess, sys, threading, time, urllib.request, pytest
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
pw = pytest.importorskip('playwright.sync_api')
import webimport as W
HERE = os.path.dirname(os.path.abspath(__file__)); PORT = 8767; URL = f'http://127.0.0.1:{PORT}/'
# a plate of something, drawn: enough detail that it does not become tiny by itself
PLATE = """([w,h,a,b,bits])=>{const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d'),R=(s=>()=>(s=s*48271%2147483647)/2147483647)(77+a.length*w+bits);const g=x.createLinearGradient(0,0,w,h);g.addColorStop(0,'#c9a27a');g.addColorStop(1,'#8d6746');x.fillStyle=g;x.fillRect(0,0,w,h);for(let i=0;i<h;i+=h/9){x.fillStyle=`rgba(60,35,15,${.05+R()*.12})`;x.fillRect(0,i,w,h/60)}const m=Math.min(w,h);x.translate(w/2,h/2);x.shadowColor='rgba(30,15,5,.5)';x.shadowBlur=m/14;x.shadowOffsetY=m/40;x.fillStyle='#f6f2ea';x.beginPath();x.arc(0,0,m*.44,0,7);x.fill();x.shadowColor='transparent';x.fillStyle='#e6dfd2';x.beginPath();x.arc(0,0,m*.35,0,7);x.fill();x.fillStyle=a;x.beginPath();x.arc(0,0,m*.33,0,7);x.fill();for(let i=0;i<bits;i++){const t=R()*7,r=Math.sqrt(R())*m*.31,s=m*(.012+R()*.035);x.save();x.translate(Math.cos(t)*r,Math.sin(t)*r);x.rotate(R()*7);x.fillStyle=R()<.5?a:R()<.7?b:'#fff4d8';x.globalAlpha=.55+R()*.45;x.shadowColor='rgba(40,15,0,.4)';x.shadowBlur=s/2;x.beginPath();x.ellipse(0,0,s,s*(.5+R()*.4),0,0,7);x.fill();x.restore()}return c.toDataURL('image/jpeg',.93).split(',')[1]}"""
PAGE = """<!doctype html><html><head><title>Tomato Bean Stew</title><meta property="og:image" content="/pics/main-1200x800.jpg"><script type="application/ld+json">{"@context":"https://schema.org","@type":"Recipe","name":"Tomato Bean Stew","image":["/pics/main.jpg"],"recipeYield":"6 servings","recipeIngredient":["2 cups white beans","1 cup tomatoes, chopped","3 cups broth","1 tsp salt"],"recipeInstructions":[{"@type":"HowToStep","text":"Simmer the beans in the broth.","image":"/pics/step.jpg"},{"@type":"HowToStep","text":"Stir in the tomatoes and salt."}]}</script></head>
<body><nav><img src="/pics/menu.jpg"></nav><article><img src="/pics/logo.jpg"><img src="/pics/bowl.jpg"><img src="/pics/tiny.jpg"><img src="/pics/gone.jpg"></article><footer><img src="/pics/foot.jpg"></footer></body></html>"""

def shot(b, *a): return base64.b64decode(b.evaluate(PLATE, list(a)))
@pytest.fixture(scope='module')
def g(tmp_path_factory):
    d = tmp_path_factory.mktemp('photos'); old = d / 'old'; (old / 'recipes').mkdir(parents=True); web = d / 'web'; (web / 'pics').mkdir(parents=True); (web / 'stew.html').write_text(PAGE)
    class Q(SimpleHTTPRequestHandler):
        def log_message(s, *a): pass
    h = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=str(web))); threading.Thread(target=h.serve_forever, daemon=True).start(); site = f'127.0.0.1:{h.server_port}'
    env = {**os.environ, 'RECIPEBOX_DATA': str(d / 'data'), 'RECIPEBOX_NOWINDOW': '1', 'RECIPEBOX_PORT': str(PORT), 'RECIPEBOX_ROOTS': str(old), 'RECIPEBOX_CLOUDS': str(d), 'RECIPEBOX_UPDATE_API': 'http://127.0.0.1:1/', 'RECIPEBOX_FOOD_API': 'http://127.0.0.1:1/', 'RECIPEBOX_TEST_HOST': site}
    errors = []; p = None
    with pw.sync_playwright() as w:
        b = w.chromium.launch(channel='msedge' if sys.platform == 'win32' else 'chrome'); g = b.new_page(viewport={'width': 1440, 'height': 900}); g.set_default_timeout(15000)
        for n, x in {'main': (2400, 1600, '#b5391d', '#4f7a2a', 260), 'step': (1200, 1600, '#c76a2c', '#7a2f14', 200), 'bowl': (1600, 1200, '#a8321b', '#e2c27a', 220), 'menu': (800, 600, '#345', '#567', 20), 'logo': (800, 600, '#345', '#567', 20), 'foot': (800, 600, '#345', '#567', 20), 'tiny': (120, 90, '#345', '#567', 5)}.items(): (web / 'pics' / f'{n}.jpg').write_bytes(shot(g, *x))
        (web / 'pics' / 'pie.jpg').write_bytes(shot(g, 1280, 960, '#d79a45', '#8c4a17', 260))
        g.set_content('<body style="margin:0;background:#fbf6e6;color:#26324f"><div style="padding:44px"><h1 style="font:700 46px Georgia;margin:0 0 14px">Plum Cake</h1><p style="font:27px/1.7 Georgia;white-space:pre-line">2 cups flour\n1 cup sugar\n3 plums, sliced\n1 tsp salt\nMix it all well in a large bowl.\nBake at 350 degrees for 40 minutes.</p></div>'); (old / 'recipes' / 'plum cake.jpg').write_bytes(g.screenshot(type='jpeg', quality=92))
        p = subprocess.Popen([sys.executable, os.path.join(HERE, '..', 'app', 'app.py')], env=env)
        for _ in range(60):
            try: urllib.request.urlopen(URL + 'hello', timeout=1); break
            except OSError: time.sleep(.5)
        g.on('pageerror', lambda e: errors.append(str(e))); g.goto(URL); g.wait_for_selector('#ls'); g.evaluate("keepOpt({me:'Ann',toured:1})"); g.keyboard.press('Escape'); g.site = f'http://{site}'; g.old = old; g.data = d / 'data'
        if g.locator('#tour:not([hidden])').count(): g.evaluate("document.querySelector('#tour').hidden=true")
        yield g
        b.close()
    p.kill(); h.shutdown(); assert not errors, errors
def api(path, b={}): return json.load(urllib.request.urlopen(urllib.request.Request(URL + 'api/' + path, json.dumps(b).encode(), {'Content-Type': 'application/json'})))
def rec(t): return next(r for r in api('recipes') if r['title'] == t)
def size(g, i): return g.evaluate("async i=>{const m=await loadPic(picUrl(i));return[m.width,m.height,(await(await fetch(picUrl(i))).blob()).size]}", i)
def home(g): g.evaluate("document.querySelector('#dlg').close();home()"); g.wait_for_selector('#ls')
def saved(g): g.wait_for_function("!dirty&&!saving"); g.wait_for_timeout(100)      # a slow computer is still writing after dirty is cleared

def test_photos_from_the_page_of_a_link(g):
    g.evaluate("webView()"); g.evaluate("u=>webGet(u)", g.site + '/stew.html'); g.wait_for_function("(L=>L.length===3&&L.every(b=>!b.hidden))([...document.querySelectorAll('#pkg1 button')])")
    L = g.locator('#pkg1 button:visible'); assert [x.rsplit('/', 1)[-1] for x in L.evaluate_all('L=>L.map(b=>b.dataset.u)')] == ['main.jpg', 'bowl.jpg', 'step.jpg'] and g.is_disabled('#pky')
    L.nth(1).click(); L.nth(0).click(); assert g.inner_text('#pky') == 'Use 2 photos'; g.click('#pky'); g.wait_for_selector('#dlg', state='hidden'); saved(g)
    r = rec('Tomato Bean Stew'); assert len(r['pics']) == 2 and all(p['print'] for p in r['pics']); w, h, n = size(g, r['pics'][1]['id']); assert (w, h) == (1200, 800) and n <= 150_000
    home(g); assert g.locator('.r:has-text("Tomato Bean Stew") img.th').get_attribute('src').endswith(r['pics'][0]['id']) or r['pics'][0]['id'] in g.locator('.r:has-text("Tomato Bean Stew") img.th').get_attribute('src')
def test_no_photo_is_fine_too(g):
    g.evaluate("webView()"); g.evaluate("u=>webGet(u)", g.site + '/stew.html?2'); g.wait_for_selector('#pkg1 button:not([hidden])'); g.click('#pkn'); assert g.evaluate('cur.pics.length') == 0; g.evaluate("cur.title='Second Stew';touch()"); saved(g); home(g)

def test_cutting_a_photo_to_size(g):
    r = rec('Tomato Bean Stew'); was = r['pics'][0]['id']; g.locator('.r:has-text("Tomato Bean Stew") .n').click(); g.click('#re'); g.click('#pix [data-n="0"] [data-fit]'); g.wait_for_selector('#cut')
    look = lambda: g.evaluate("document.querySelector('#cut').toDataURL()"); a = look(); g.fill('#cz', '2'); b = look(); g.locator('#cut').hover(); g.mouse.down(); g.mouse.move(500, 200, steps=4); g.mouse.up(); c = look(); g.fill('#cl', '30'); d = look(); g.click('#ct'); e = look(); assert len({a, b, c, d, e}) == 5
    g.click('#cs'); g.wait_for_selector('#dlg', state='hidden'); saved(g); r = rec('Tomato Bean Stew'); w, h, n = size(g, r['pics'][0]['id']); assert r['pics'][0]['id'] != was and abs(w / h - 4 / 3) < .01 and n <= 150_000 and len(r['pics']) == 2
    g.click('#toast button'); saved(g); assert rec('Tomato Bean Stew')['pics'][0]['id'] == was
    g.click('#pix [data-n="1"] [data-top]'); saved(g); assert rec('Tomato Bean Stew')['pics'][1]['id'] == was; home(g)

def test_photos_of_similar_dishes(g):
    """Only when asked, only the name of the dish goes out, and only photos that anyone may use come back."""
    asked = []; info = lambda t, lic, w=3000, mime='image/jpeg': {'title': t, 'index': len(t), 'imageinfo': [{'thumburl': g.site + '/pics/pie.jpg?' + t.replace(' ', ''), 'width': w, 'height': 2250, 'mime': mime, 'descriptionurl': 'https://commons.wikimedia.org/wiki/' + t.replace(' ', '_'), 'extmetadata': {'LicenseShortName': {'value': lic}, 'Artist': {'value': '<a href="x">Jo <b>Baker</b></a>'}}}]}
    def commons(route):
        q = route.request.post_data_json
        if 'commons.wikimedia.org' not in q['url']: return route.continue_()
        asked.append(q['url'])
        if len(asked) < 3: return route.fulfill(json={'url': q['url'], 'html': '{"error":{"code":"cirrussearch-too-busy-error"}}'})      # as it really answers at times
        route.fulfill(json={'url': q['url'], 'html': json.dumps({'query': {'pages': [info('File:Pie.jpg', 'CC BY-SA 4.0'), info('File:Shut pie.jpg', 'Fair use'), info('File:Pie factory sign.jpg', 'CC0'), info('File:Other pie.jpg', 'CC BY-NC 2.0'), info('File:My good pie.jpg', 'CC0')]}})})
    g.route('**/api/web/page', commons); g.evaluate("async()=>{const r=await api('save',{...BLANK(),title:'Grandma’s Best Apple Pie',ingredients:[{amount:'3',unit:'',item:'apples'}],steps:['Bake.'],notes:'private words'});await home()}")
    g.locator('.r:has-text("Apple Pie") .n').click(); g.click('[data-addpic]'); g.wait_for_selector('#pkq'); assert g.input_value('#pkq') == 'Apple Pie' and not asked
    g.click('#pkf'); g.wait_for_function("(L=>L.length===2&&L.every(b=>!b.hidden))([...document.querySelectorAll('#pkg2 button')])"); L = g.locator('#pkg2 button:visible'); assert L.count() == 2 and 'Jo Baker, CC BY-SA 4.0' in L.nth(0).get_attribute('title')
    assert asked and len(asked) == 3 and all('Apple%20Pie' in u for u in asked[:2]) and 'gaiprefix=Apple%20pie' in asked[2] and not any('randma' in u or 'private' in u for u in asked)
    L.nth(0).click(); g.click('#pky'); g.wait_for_selector('#dlg', state='hidden'); saved(g); p, = rec('Grandma’s Best Apple Pie')['pics']; assert not p['print'] and p['by'] == 'Jo Baker, CC BY-SA 4.0, from Wikimedia Commons' and p['web'].startswith('https://commons.wikimedia.org/wiki/File:Pie')
    assert 'Jo Baker' in g.inner_text('.phby'); g.unroute('**/api/web/page'); home(g)

def test_photos_of_when_it_was_made(g):
    g.locator('.r:has-text("Apple Pie") .n').click(); f = [{'name': f'{n}.jpg', 'mimeType': 'image/jpeg', 'buffer': shot(g, 3000, 2000, c, '#8c4a17', 260)} for n, c in enumerate(('#d79a45', '#c8883a'))]
    g.click('#ri'); g.set_input_files('#s5f', f); g.wait_for_function("document.querySelectorAll('#s5g img').length===2"); g.click('[data-s5="5"]'); g.fill('#s5n', 'Came out golden'); g.click('#s5k'); g.wait_for_selector('.mades .mpx img')
    c = next(c for c in api('cooks') if c['note'] == 'Came out golden'); assert len(c['pics']) == 2 and size(g, c['pics'][0])[2] <= 130_000 and g.locator('.mades .mpx img').count() == 2 and 'Came out golden' in g.inner_text('.mades')
    g.locator('.mades [data-ed1]').first.click(); g.click('#s5g .x >> nth=0'); g.click('#s5k'); g.wait_for_function("document.querySelectorAll('.mades .mpx img').length===1")
    g.click('.mades [data-bp]'); g.click('#pxr'); saved(g); r = rec('Grandma’s Best Apple Pie'); assert r['pics'][0]['id'] == c['pics'][1] and len(r['pics']) == 2; home(g)

def find(g): g.evaluate("async o=>{await api('scan/start',{roots:[o]});results()}", str(g.old)); g.wait_for_selector('#ag')
def test_an_old_recipe_that_is_a_picture(g):
    find(g); g.click('.fr [data-a=preview]'); g.wait_for_selector('#pa:not([disabled])', timeout=90000); g.click('#pa'); g.wait_for_selector('#pvw', state='hidden'); r = api('recipes'); r = next(x for x in r if x.get('orig', {}).get('pics')); pic = r['orig']['pics'][0]
    assert r['title'].lower() == 'plum cake' and [p['id'] for p in r['pics']] == [pic]; home(g); assert g.locator('.r:has-text("lum") .om').count() == 1 and not g.locator('.r:has-text("Second Stew") .om').count()
    g.locator('.r:has-text("lum") .n').click(); g.click('[data-orig]'); g.wait_for_selector('.origv img'); assert g.evaluate("document.querySelector('.origv img').src.includes('/originals/')") and 'plum cake.jpg' in g.inner_text('#dlg'); g.click('#og2')
    g.click('#re'); g.click('#pix [data-fit]'); g.fill('#cz', '1.6'); g.click('#cs'); g.wait_for_selector('#dlg', state='hidden'); saved(g); x = next(y for y in api('recipes') if y['id'] == r['id']); assert x['pics'][0]['id'] != pic and x['orig']['pics'] == [pic]; home(g)
def test_looking_again_says_which_ones_got_their_original(g):
    r = next(x for x in api('recipes') if x.get('orig', {}).get('pics')); D = g.data / 'App data'; (D / 'originals' / 'list.json').write_text('{}')
    f = next(p for p in (D / 'recipes').glob('*.json') if json.loads(p.read_text('utf-8'))['id'] == r['id']); x = json.loads(f.read_text('utf-8')); del x['orig']; f.write_text(json.dumps(x), 'utf-8')
    find(g); g.wait_for_selector('#ogn'); assert 'now has its original' in g.inner_text('#ogn') and not g.locator('.fr').count(); g.click('#ogw'); g.wait_for_selector('.origv img'); g.click('#og2')
    g.evaluate("ORIGNEW.fresh.push({id:'gone01',title:'Another'});origNote(document.querySelector('#ps'))"); assert '2 recipes you already have now include their originals' in g.inner_text('#ogn'); g.click('#ogw'); g.click('#dlg [data-n="0"]'); g.wait_for_selector('.origv img'); g.click('#og2'); g.wait_for_selector('.ogl'); g.click('#ogc')
    home(g); g.wait_for_selector('#ogn'); g.wait_for_function("all.find(r=>r.id==='%s').orig?.pics?.length===1" % r['id']); x = next(y for y in api('recipes') if y['id'] == r['id']); assert len(x['orig']['pics']) == 1 and x['pics'] == r['pics']
    g.click('#ogk'); g.wait_for_selector('#ogn', state='detached'); home(g); assert not g.locator('#ogn').count()
def test_asking_when_it_may_be_the_same(g):
    api('save', {'title': 'Bean Stew', 'ingredients': [{'amount': a, 'unit': 'cup', 'item': i} for a, i in (('2', 'beans'), ('3', 'broth'), ('1', 'peas'))], 'steps': ['Simmer.'], 'notes': 'mine'}); (g.old / 'bean stew.txt').write_text('Bean Stew\n\nIngredients\n2 cups beans\n3 cups broth\n4 cups peas\n\nDirections\nSimmer the beans in the broth. Add the peas.\n'); home(g)
    find(g); g.wait_for_selector('.mb'); assert 'You may already have this one: Bean Stew' in g.inner_text('.fr'); g.click('[data-a=same]'); g.wait_for_selector('.fr', state='detached'); r = rec('Bean Stew'); assert r['notes'] == 'mine' and '4 cups peas' in r['orig']['text'] and r['ingredients'][2]['amount'] == '1'
    g.click('#toast button'); g.wait_for_selector('.fr'); assert not rec('Bean Stew').get('orig'); home(g)

def test_addresses_that_are_never_opened(monkeypatch):
    monkeypatch.delenv('RECIPEBOX_TEST_HOST', raising=False)
    for u in ('http://127.0.0.1/a.jpg', 'http://localhost/a.jpg', 'http://192.168.1.1/a.jpg', 'http://router.lan/a.jpg', 'file:///etc/passwd', 'ftp://a.example/a.jpg', 'http://a@127.0.0.1/a.jpg', 'https://a.example:22/a.jpg'):
        with pytest.raises(ValueError): W.picture(u)
