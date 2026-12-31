"""A post that only opens from a home: the phone sends the link, a helper at home reads it, and the recipe fills itself in."""
import html, json, os, re, subprocess, sys, threading, time, urllib.request, urllib.error, pytest, family as Y
from http.server import BaseHTTPRequestHandler, HTTPServer
from test_family import HELPER as KEY, host, two, invite, PC, WR, FILES
from test_web import browser, iphone, until, ROOT
pytestmark = pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
HELPER = os.path.join(ROOT, 'family-server', 'home', 'recipebox-helper.py')
POST = '''121K likes, 1,057 comments - mersbakes on January 2, 2026: "Cinnamon Toast Crunch banana bread 🍌

Ingredients:
3 ripe bananas
1/2 cup melted butter
3/4 cup brown sugar
1 egg
1 1/2 cups all-purpose flour
1 tsp baking soda
2 cups Cinnamon Toast Crunch

Directions:
1. Mash the bananas and mix in the butter, sugar and egg.
2. Stir in the flour and baking soda, then fold in the cereal.
3. Bake at 350 for 55 minutes.

#bananabread #baking".'''
class App(BaseHTTPRequestHandler):
    asked = []
    def log_message(s, *a): pass
    def do_GET(s):
        App.asked.append(s.path); assert 'RecipeBox/' in s.headers['User-Agent'] and 'Chrome' not in s.headers['User-Agent']            # Instagram asks a browser to sign in
        if 'private' in s.path: s.send_response(302); s.send_header('Location', '/accounts/login/'); s.end_headers(); return
        if 'away' in s.path: s.send_response(302); s.send_header('Location', 'http://192.168.1.1/admin'); s.end_headers(); return
        t = '<html><head><title>Login</title></head></html>' if 'login' in s.path else f'<html><head><title>x</title><meta property="og:title" content="Mers on Instagram"><meta property="og:description" content="{html.escape(POST)}"></head><body>{"<p>junk</p>" * 90000}</body></html>'
        b = t.encode(); s.send_response(200); s.send_header('Content-Type', 'text/html'); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
@pytest.fixture
def helper(two, host, tmp_path):
    w = HTTPServer(('127.0.0.1', 0), App); threading.Thread(target=w.serve_forever, daemon=True).start(); App.asked.clear(); fa = two[2]; P = []
    def start(key=KEY):
        d = tmp_path / 'state'; d.mkdir(exist_ok=True); (d / 'settings.json').write_text(json.dumps({'host': host, 'key': key}))
        P.append(subprocess.Popen([sys.executable, HELPER, 'run'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, 'STATE_DIRECTORY': str(d), 'RECIPEBOX_TEST_APP': f'127.0.0.1:{w.server_port}'})); return P[-1]
    yield start
    for p in P: p.kill()
    w.shutdown()
def ready(fa):
    for _ in range(40):
        if fa.ask('/v2/me')['home']: return
        time.sleep(.25)
    pytest.fail('the helper did not start')

def shut(g):
    """Instagram does not show the server anything, so the link goes to the helper."""
    g.evaluate("window.apiR=api;api=async(p,q)=>{if(p==='web/page'&&/instagram/.test(q.url))throw Error('That page did not open.');return apiR(p,q)};0")

def test_the_recipe_fills_itself_in(iphone, two, host, helper):
    a, b, fa, fb = two; g = iphone; url = 'https://www.instagram.com/reel/DTA203ZEcq4/?igsh=abc'
    assert not fa.ask('/v2/me')['home']
    with pytest.raises(ValueError): fa.ask('/v2/home', {'url': url})                                           # no helper yet
    shut(g); helper(); ready(fa); g.evaluate('syncNow().then(()=>home())'); until(g, "homeAwake()")
    g.evaluate('u=>navigator.clipboard.writeText(u)', url); g.click('#add'); g.click('[data-way=copied]'); g.wait_for_selector('.r:has-text("Recipe from Instagram")')
    g.wait_for_selector('.r:has-text("Banana Bread")', timeout=25000); assert not g.locator('.r:has-text("Recipe from Instagram")').count()
    g.click('.r:has-text("Banana Bread") .n'); t = g.inner_text('.read'); assert '3 ripe bananas' in t and '1 1/2 cups' in t and 'Bake at 350' in t and 'likes' not in t and g.get_attribute('.src a', 'href').startswith('https://www.instagram.com/reel/DTA203ZEcq4')
    r = next(x for x in g.evaluate("Promise.all([webApi('recipes'),webApi('family')]).then(([a,b])=>[...a,...b.recipes])") if 'banana' in x['title'].lower()); assert r['wrote'] == 'Ann' and len(r['ingredients']) == 7 and len(r['steps']) == 3
    until(g, "webApi('home/list').then(x=>!x.errands.length)"); g.evaluate("webApi('family/sync')"); until(g, "webApi('family').then(f=>!f.busy&&!f.waiting)"); a.sync(); assert any('banana' in x['data']['title'].lower() for x in fa.box['recipes'].values())
    # a post that wants a login. The link stays, and it says why. Something on the own network is never opened.
    for path, why in (('private1', 'signed in'), ('away22', 'could not be opened')):
        g.evaluate(f"sendHome('https://www.instagram.com/reel/{path}/')"); until(g, f"[...document.querySelectorAll('.r')].some(e=>e.innerText.includes('Only the link')&&e.innerText.includes('{why}'))", 150)
    # looked at just before the link of a second post was written down: that is not a recipe someone deleted
    g.evaluate("window.api0=api;api=async(p,q)=>{if(p==='save')await new Promise(k=>setTimeout(k,4000));return api0(p,q)};window.gone=[];window.api1=api;api=(p,q)=>{if(p==='home/clear')gone.push(q.id);return api1(p,q)};window.job=sendHome('https://www.instagram.com/reel/second9/');0")
    for _ in range(12): g.wait_for_timeout(250); g.evaluate("homework()"); assert g.evaluate('gone') == []
    g.evaluate("job.then(()=>{api=api0;0})"); until(g, "[...document.querySelectorAll('.r')].filter(e=>e.innerText.includes('banana bread')).length===2", 150)
    assert not any('admin' in p for p in App.asked)

def test_the_share_button_and_who_may_do_what(iphone, two, host, helper):
    a, b, fa, fb = two; g = iphone; call = lambda k, link: json.load(urllib.request.urlopen(urllib.request.Request(f'{host}/v2/share?k={k}', json.dumps({'link': link}).encode(), {'Content-Type': 'application/json'})))
    with pytest.raises(ValueError): fa.ask('/v2/helpers', {})                                                   # nobody sets one up from the app
    k = fa.ask('/v2/share/new', {})['key']
    p = helper(); ready(fa); g.evaluate('syncNow()')
    # the ready-made shortcut comes without an address, and the page hands out one that works
    g.evaluate("webApi('family/sync')"); g.wait_for_function("webApi('family').then(f=>f.families.some(x=>x.home))"); g.evaluate('home()'); g.wait_for_function('!!homeFam()'); g.evaluate('shareDialog()'); g.wait_for_selector('#sa1'); at = g.input_value('#sa1'); assert at.startswith(host + '/v2/share?k=') and g.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert re.fullmatch(r'https://www\.icloud\.com/shortcuts/[0-9a-f]{32}', g.get_attribute('#dlg a:has-text("Get the shortcut")', 'href')); g.screenshot(path=os.environ['SHOT']) if os.environ.get('SHOT') else None; g.click('#kx1')
    with pytest.raises(urllib.error.HTTPError) as no: call(at.split('k=')[1], 'nothing to save here')
    assert no.value.code != 401
    for bad in ('http://192.168.1.1/', 'https://example.com/', 'https://instagram.com.evil.example/', 'https://user@www.instagram.com/x', 'file:///etc/passwd'):
        with pytest.raises(urllib.error.HTTPError): call(k, bad)
    with pytest.raises(urllib.error.HTTPError): call('wrong-key-that-is-long-enough', 'https://www.instagram.com/reel/x1/')
    assert 'Saved' in call(k, 'Look at this! https://www.instagram.com/reel/shared1/ so good')['said']; call(k, 'https://www.instagram.com/reel/shared1/')
    with pytest.raises(ValueError): Y.call(host, '/v2/me', key=k)                                               # that key opens nothing else
    assert fb.ask('/v2/home')['errands'] == [] and len(fa.ask('/v2/home')['errands']) == 1
    for _ in range(60):
        if fa.ask('/v2/home')['errands'][0]['state'] == 'done': break
        time.sleep(.3)
    with pytest.raises(ValueError): fb.ask('/v2/home/' + fa.ask('/v2/home')['errands'][0]['id'])
    g.evaluate('home()'); g.evaluate('homework()'); g.wait_for_selector('.r:has-text("Banana Bread")', timeout=15000)     # it is there when the app opens
    # deleted before it was ready: it does not come back

def test_only_the_key_of_the_server_makes_a_helper(two, host, helper, tmp_path):
    fa, fb = two[2:]
    for k in ('', 'wrong' * 10, fa.env.conf(fa.id)['key']):
        for p in ('next', 'done', 'join'):
            with pytest.raises(ValueError): Y.call(host, '/v2/helper/' + p, {'id': 'x'}, key=k)
    for p in ('/v2/recipes?after=0', '/v2/me', '/v2/home', '/v2/people'):                                       # and that key opens nothing else
        with pytest.raises(ValueError): Y.call(host, p, key=KEY)
    bad = helper('not-the-key-of-this-server-at-all'); time.sleep(2); assert bad.poll() is None; bad.kill(); assert 'Add HELPER_KEY' in bad.stdout.read()
    helper(); ready(fb)                                                                                        # everyone has it
    fa.ask('/v2/home', {'url': 'https://www.instagram.com/reel/again1/'}); fb.ask('/v2/home', {'url': 'https://www.instagram.com/reel/again2/'})
    for f, n in ((fa, 'again1'), (fb, 'again2')):
        for _ in range(60):
            e = [x for x in f.ask('/v2/home')['errands'] if n in x['url']]; assert len(e) == 1 and 'again' + ('2' if n[-1] == '1' else '1') not in json.dumps(f.ask('/v2/home'))
            if e[0]['state'] == 'done': break
            time.sleep(.3)
        else: pytest.fail('it was not read')

def test_a_link_waits_until_the_server_can_be_reached(iphone, two, host, helper):
    """Without a signal, or while the helper is off, the link is saved, it says so, and the recipe comes later."""
    fa = two[2]; g = iphone; shot = lambda n: os.environ.get('SHOTS') and (g.wait_for_timeout(300), g.screenshot(path=f"{os.environ['SHOTS']}/{n}.png")); rows = lambda t: g.locator(f'.r:has-text("{t}")').count()
    shut(g); helper(); ready(fa); g.evaluate('syncNow().then(()=>home())'); until(g, 'homeAwake()'); g.evaluate('webView()'); g.wait_for_selector('.lst.on >> text=Connected'); shot('link-on')
    g.context.set_offline(True); g.wait_for_selector('.lst.away >> text=No contact with the server'); shot('link-away'); g.fill('#wu', 'https://www.instagram.com/reel/train1/'); g.click('#wg')
    g.wait_for_selector('.r:has-text("Recipe from Instagram"):has-text("Waiting for the server")'); assert 'link is saved' in g.inner_text('#toast'); shot('link-waits')
    g.evaluate(f"webGet('http://{FILES['outside']}/recipe')"); until(g, "Object.keys(later()).length===2")                      # an ordinary website too
    g.evaluate('sendLater()'); assert g.evaluate('Object.keys(later()).length') == 2
    g.context.set_offline(False); until(g, "[...document.querySelectorAll('.r')].some(e=>/banana bread/i.test(e.innerText))&&[...document.querySelectorAll('.r')].some(e=>e.innerText.includes('Apfelkuchen'))", 150)
    assert not rows('Recipe from') and g.evaluate('Object.keys(later()).length') == 0
    # the server got the link, but its answer was lost on the way: there is still one recipe
    g.evaluate("window.api0=api;api=async(p,q)=>{const d=await api0(p,q);if(p==='home/new')throw Error('You are offline.');return d};sendHome('https://www.instagram.com/reel/twice1/').then(()=>{api=api0;return sendLater()})")
    until(g, "homework().then(()=>webApi('home/list')).then(x=>!x.errands.length&&!Object.keys(later()).length)", 150); g.evaluate('home()')
    n = g.evaluate("Promise.all([webApi('recipes'),webApi('family')]).then(([a,b])=>new Set([...a,...b.recipes].filter(r=>(r.web||'').includes('twice1')).map(r=>r.id)).size)"); assert n == 1; until(g, "![...document.querySelectorAll('.r')].some(e=>e.innerText.includes('Recipe from'))", 100)
    # the helper is off, and the server is not
    g.evaluate("api=async(p,q)=>{const d=await api0(p,q);if(p==='home/new'||p==='home/list'){d.on=false;d.errands=d.errands?.map(e=>({...e,state:'new'}))}return d};webView()"); g.wait_for_selector('.lst.off >> text=Posts have to wait'); shot('link-off')
    g.fill('#wu', 'https://www.instagram.com/reel/later1/'); g.click('#wg'); g.wait_for_selector('.r:has-text("Recipe from Instagram"):has-text("Waiting for the server")')
    g.evaluate('api=api0;0'); until(g, "homework().then(()=>![...document.querySelectorAll('.r')].some(e=>e.innerText.includes('Recipe from Instagram')))", 150)

def test_a_computer_hands_over_what_it_cannot_read(browser, iphone, two, host, helper, tmp_path):
    """The computer tries first. When that fails, the link is kept, and the helper at home fills it in. Once, also with a phone of the same person open."""
    a, b, fa, fb = two; helper(); ready(fa); at = 'http://127.0.0.1:8794'
    p = subprocess.Popen([sys.executable, os.path.join(ROOT, 'app', 'app.py')], env={**os.environ, 'RECIPEBOX_DATA': str(tmp_path / 'desk'), 'RECIPEBOX_NOWINDOW': '1', 'RECIPEBOX_PORT': '8794', 'RECIPEBOX_UPDATE_API': 'http://127.0.0.1:9/', 'RECIPEBOX_FOOD_API': 'http://127.0.0.1:9/', 'RECIPEBOX_CLOUDS': str(tmp_path)})
    try:
        call = lambda x, q={}: json.load(urllib.request.urlopen(urllib.request.Request(f'{at}/api/{x}', json.dumps(q).encode(), {'Content-Type': 'application/json'})))
        for _ in range(60):
            try: call('settings', {'toured': True, 'me': 'Ann'}); break
            except OSError: time.sleep(.25)
        call('family/link', {'code': fa.ask('/v2/devices', {'easy': True})['code'], 'host': host, 'all': True})
        g = browser.new_page(); g.goto(at); g.wait_for_selector('#add'); g.evaluate('syncNow()'); until(g, 'homeAwake()')
        g.evaluate("window.api0=api;api=async(p,q)=>{if(p==='web/page')throw Error('That page did not open.');return api0(p,q)};webView('https://www.instagram.com/reel/desk1/');0"); g.click('#wg')
        g.wait_for_selector('.r:has-text("Recipe from Instagram")')                                               # kept at once, and the link works while waiting
        until(iphone, 'homework().then(()=>true)')
        until(g, "[...document.querySelectorAll('.r')].some(e=>e.innerText.includes('banana bread'))", 200)
        until(iphone, "syncNow().then(()=>webApi('family')).then(f=>f.recipes.some(r=>r.title.includes('banana bread')))", 100)
        n = iphone.evaluate("Promise.all([webApi('recipes'),webApi('family')]).then(([a,b])=>[...new Set([...a,...b.recipes].filter(r=>(r.web||'').includes('desk1')).map(r=>r.id))].length)"); assert n == 1
        r = next(x for x in call('recipes') + call('family')['recipes'] if 'desk1' in x['web']); assert len(r['ingredients']) == 7 and len(r['steps']) == 3 and not call('home/list')['errands']; g.close()
    finally: p.kill()

def test_who_a_recipe_is_from_and_coffee_on_the_main_pages(iphone, two, host):
    a, b, fa, fb = two; g = iphone; fb.ask('/v2/recipes/olderone0001', {'base': 0, 'data': {'title': 'Older Bread', 'web': 'https://www.example.com/bread', 'ingredients': [{'amount': '1', 'unit': 'cup', 'item': 'flour'}], 'steps': ['Bake.']}}, 'PUT')
    g.evaluate('keepOpt({listWho:true}).then(syncNow).then(()=>home())'); until(g, "[...document.querySelectorAll('.r')].some(e=>e.innerText.includes('Older Bread')&&e.innerText.includes('From example.com, Added by Bob'))")
    g.wait_for_timeout(400); assert g.locator('.r .who').first.is_visible()
    for tab in ('Shopping', 'Family', 'More', 'Recipes'):
        g.click(f'#tabs >> text={tab}'); c = g.locator('header .cof'); c.wait_for(); x = c.bounding_box(); assert c.count() == 1 and x['x'] + x['width'] <= 390 and x['x'] > 150 and x['y'] < 80 and c.get_attribute('href') == 'https://ko-fi.com/tristang115', tab          # Tristan wants it on every main page: ask before moving it
        assert g.locator('main .cof').count() == (1 if tab == 'More' else 0), tab
        t = g.locator('header .t').bounding_box(); assert g.evaluate("(()=>{const t=document.querySelector('header .t');return t.scrollWidth<=t.clientWidth+1})()"), tab
        if os.environ.get('SHOTS'): g.wait_for_timeout(400); g.screenshot(path=f"{os.environ['SHOTS']}/{tab}.png")
    g.click('.r:has-text("Older Bread") .n'); g.wait_for_selector('#rf'); assert not g.locator('.cof').count(); g.click('#rb'); g.wait_for_selector('.r')
    g.click('#tabs >> text=More'); g.click('[data-go=book]'); g.wait_for_selector('#bn1'); g.wait_for_timeout(200); assert not g.locator('.cof').count()
