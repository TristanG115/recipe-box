"""The web version: that it matches the Windows app, and that a phone can really use it."""
import json, os, sys, time, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
import web, rparser as P, calories as C, family as Y
pw = pytest.importorskip('playwright.sync_api')
from test_family import host, two, invite, PC, WR, FILES
ROOT = os.path.join(os.path.dirname(__file__), '..')

def test_it_is_up_to_date():
    d = os.path.join(ROOT, 'family-server', 'public')
    for k, v in web.build().items():
        with open(os.path.join(d, k), 'rb') as f: g = f.read()
        assert (g if k.endswith(('.png', '.woff2')) else g.replace(b'\r\n', b'\n')) == v, f'{k} is old. Run python tools/web.py'

@pytest.fixture(scope='module')
def browser():
    with pw.sync_playwright() as w:
        b = w.chromium.launch(channel='msedge' if sys.platform == 'win32' else 'chrome'); yield b; b.close()

def until(g, js):
    for _ in range(60):
        if g.evaluate(js): return
        g.wait_for_timeout(200)
    raise AssertionError(js)
LINES = ['1 1/2 cups brown sugar, packed', '½ tsp. salt', '2 large eggs', '1 (15 oz) can tomatoes', '3 L tablespoons butter', '2-3 cloves garlic', '1½ c flour', 'a pinch of nutmeg', '9.5 in glass pan', 'Salt to taste', '2 lbs beef, cubed', '1 fl oz vanilla', '4 T oil', '4 t yeast', '1/2 cup water/rum', '3 stalks celery', '1 stick butter', '8 oz cream cheese', '1 package yeast', '2 to 3 cups milk', '• 1 cup oats', '- 2 bananas', '1.5 kg potatoes', '1 bunch parsley', '6 small apples', '1 cup zorkfruit', '10 slices bread', '415F oven', '1 cup of sugar', '⅔ cup honey', '1 head lettuce', '2 cups all-purpose flour, sifted', '12 oz. pasta']
TEXTS = ['Beef Stew\n\nServes 6\n\n2 lbs beef, cubed\n1/2 cup flour\n1 tsp salt\n4 cups broth\n\nCoat the beef in flour and brown it.\n\nAdd broth and simmer 2 hours.\n', 'APPLE PIE\nCategory: Pies\nIngredients:\n6 cups apples (peeled and\nsliced)\n3/4 cup sugar\nbutter\nDirections:\n1. Mix apples and sugar.\n2. Bake at 350F\nfor 50 minutes.\nNotes: Good cold.\nVery good.\n', 'My grandmother always made this for the holidays.\nFudge\n2 cups sugar\n1 cup milk\n\nBoil sugar and milk.\n\nPer serving: 120 Calories\n5 g fat\n', '1 cup rice\nBoil the rice.', 'Yield: 24 cookies\n\nJust words here that go on for a while and end.\n']
def test_same_answers_as_windows(browser):
    g = browser.new_page()
    with open(os.path.join(ROOT, 'app', 'web', 'text.js'), encoding='utf-8') as f: g.add_script_tag(content=f.read() + ';window.Txt=Txt')
    with open(os.path.join(ROOT, 'app', 'foods.txt'), encoding='utf-8') as f: g.evaluate('t=>Txt.foods(t)', f.read())
    with open(os.path.join(ROOT, 'app', 'web', 'types.json'), encoding='utf-8') as f: types = json.load(f)
    for l in LINES: assert g.evaluate('l=>Txt.line(l)', l) == P.parse_line(l), l
    for t in TEXTS: assert g.evaluate('([t,T])=>Txt.sortType(Txt.text(t),T)', [t, types]) == P.sort_type(P.parse_text(t)), t
    I = [P.parse_line(l) for l in LINES]
    for s in ('24 cookies', 'Serves 6', '2 dozen rolls', '8 to 10 people', '', '1 9-inch pie', '3 1/2 cups', '2 loaves'):
        for L in (I, I[:3], I[5:9], []): r = {'servings': s, 'ingredients': L, 'cal': {'1 cup zorkfruit': 90}}; assert g.evaluate('r=>Txt.estimate(r)', r) == json.loads(json.dumps(C.estimate(r))), s
    g.close()

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_a_phone(browser, two, host):
    a, b, fa, fb = two; a.write('pie0001', 'Pie “à la mode”', 'Bake the flour.', servings='8 slices', category='Dessert'); a.sync()
    link = f"{host}/app/#device={fa.ask('/v2/devices', {})['code']}"; ctx = browser.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) AppleWebKit/605.1.15 Version/26.0 Mobile/15E148 Safari/604.1'); g = ctx.new_page(); errors = []
    g.on('pageerror', lambda e: errors.append(str(e))); g.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'Failed to load' not in m.text else None); g.set_default_timeout(10000)
    g.goto(link); g.click('#i1'); g.wait_for_selector('.r:has-text("Pie")'); assert '#' not in g.url and 'Add to Home Screen' in g.inner_text('#up'); wide = lambda: g.evaluate('document.documentElement.scrollWidth') <= 391; assert wide()
    # the version number that ties a score to a recipe has to be the same on both
    assert g.evaluate("webApi('family').then(f=>webApi.ver(f.recipes[0]))") == Y.body_mark(a.r['pie0001'])
    g.click('.r .n'); g.click('#ce'); g.wait_for_selector('#ings'); assert wide(); g.fill('#steps textarea', 'Bake the flour for an hour.'); g.click('#se'); g.wait_for_selector('.r')
    until(g, "webApi('family').then(f=>!f.busy&&!f.waiting&&f.recipes[0].steps[0].includes('hour'))"); a.sync(); assert a.r['pie0001']['steps'] == ['Bake the flour for an hour.']
    # follow along
    g.click('.r >> text=More'); g.click('#menu >> text=Follow along'); g.click('.ctabs >> text=Directions'); g.click('.st'); assert g.locator('.st.off').count() == 1; g.click('#cx'); g.wait_for_selector('#add')
    g.click('.r >> text=More'); g.click('#menu >> text=I made this'); g.click('[data-s5="5"]'); g.click('#s5k'); g.wait_for_selector('.r .st5'); g.evaluate("webApi('family/sync')"); until(g, "webApi('family').then(f=>!f.busy)"); a.sync(); assert a.k[0]['stars'] == 5 and a.k[0]['mine'] and a.k[0]['ver'] == Y.body_mark(a.r['pie0001'])
    # paste a new one with no signal, open the app again, and send it later
    g.wait_for_function("navigator.serviceWorker.controller!==null"); ctx.set_offline(True); g.click('#add'); g.click('[data-way=new]'); g.click('#paste'); g.fill('#tx', TEXTS[0]); g.click('#ok'); g.wait_for_function("document.querySelector('.title')?.value==='Beef Stew'"); g.wait_for_timeout(800); g.reload(); g.wait_for_selector('.r:has-text("Beef Stew")'); assert g.locator('.r').count() == 2
    ctx.set_offline(False); g.evaluate("webApi('family/sync')"); until(g, "webApi('family').then(f=>!f.busy&&!f.waiting&&f.recipes.length===2)"); b.sync(); assert {r['data']['title'] for r in fb.box['recipes'].values()} == {'Pie “à la mode”', 'Beef Stew'}
    # an installed iPhone app starts with nothing but the cookie
    g.evaluate("new Promise(ok=>{const q=indexedDB.open('recipe-box');q.onsuccess=()=>{const t=q.result.transaction('kv','readwrite');t.objectStore('kv').clear();t.oncomplete=ok}})"); g.goto(host + '/app/'); g.wait_for_selector('.r:has-text("Pie")')
    g.click('[data-go=help]'); g.wait_for_selector('.famc'); assert wide() and not g.locator('#mv1').is_visible() and not g.locator('[data-do=phone]').count()
    fa.ask('/v2/devices/remove', {'group': g.evaluate("1") and fa.ask('/v2/devices')['devices'][0]['grp']}); g.evaluate("webApi('family/sync')"); until(g, "webApi('family').then(f=>!f.busy&&f.families[0].error.includes('not in this family'))")
    ctx.close(); assert not [e for e in errors if 'offline' not in e.lower() and 'ERR_INTERNET' not in e], errors

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_join_from_a_browser(browser, two, host):
    a, b, fa, fb = two; ctx = browser.new_context(viewport={'width': 1300, 'height': 850}); g = ctx.new_page(); g.goto(invite(fa)); g.click('text=Use it in the browser'); g.fill('#mn', 'Cat'); g.click('#i2'); g.wait_for_selector('#add')
    assert 'Cat' in {p['name'] for p in fa.ask('/v2/people')['people']}; g.click('[data-go=book]'); g.wait_for_selector('#bn1'); ctx.close()
    r = browser.new_page(); x = r.goto(host + '/app/'); assert "default-src 'none'" in x.headers['content-security-policy']; r.close()

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_slow_connection(browser, host):
    """The last script arrives long after the first answer. The page still has to start."""
    ctx = browser.new_context(service_workers='block'); g = ctx.new_page(); g.route('**/more.js', lambda r: (time.sleep(1.5), r.continue_())); g.goto(host + '/app/'); g.wait_for_selector('#i3', timeout=8000); ctx.close()

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_new_versions_arrive_by_themselves(browser, two, host):
    a, b, fa, fb = two; a.write('pie0001', 'Pie', 'Bake it.'); a.sync(); ctx = browser.new_context(viewport={'width': 390, 'height': 844}); g = ctx.new_page(); g.goto(f"{host}/app/#device={fa.ask('/v2/devices', {})['code']}"); g.click('#i1'); g.wait_for_selector('.r'); g.wait_for_function('navigator.serviceWorker.controller!==null'); g.reload(); g.wait_for_selector('.r')
    d = FILES[host] / 'public' / 'app'; js, sw = (d / 'art.js').read_text(encoding='utf-8'), (d / 'sw.js').read_text(encoding='utf-8')
    try:
        g.click('.r .n'); g.click('.ctabs >> text=Directions'); g.click('[data-t=d0]'); assert 'All done' in g.inner_text('#cf')
        (d / 'art.js').write_text(js + '\nwindow.NEWER=1;\n', encoding='utf-8'); (d / 'sw.js').write_text(sw.replace("NAME='recipe-box-", "NAME='recipe-box-next-"), encoding='utf-8'); g.wait_for_timeout(1500)
        g.evaluate('lookForNew()'); until(g, 'newer'); g.wait_for_timeout(500); assert g.locator('.cb .off').count() == 1 and not g.evaluate('window.NEWER')      # not in the middle of a recipe
        g.click('#cx'); g.wait_for_function('window.NEWER===1'); g.wait_for_selector('#cc'); g.click('#cc'); assert g.locator('.cb .off').count() == 1                   # and it still knows the place
        assert g.locator('.tag.fam').first.inner_text() == 'Bakers'
    finally: (d / 'art.js').write_text(js, encoding='utf-8'); (d / 'sw.js').write_text(sw, encoding='utf-8'); ctx.close()
