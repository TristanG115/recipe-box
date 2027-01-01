"""The web version: that it matches the Windows app, and that a phone can really use it."""
import json, os, sys, time, pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
import web, rparser as P, calories as C, family as Y
pw = pytest.importorskip('playwright.sync_api')
from test_family import host, bare, two, phone, CODE, invite, change, PC, WR, FILES
ROOT = os.path.join(os.path.dirname(__file__), '..')

def test_it_is_up_to_date():
    d = os.path.join(ROOT, 'family-server', 'public')
    for k, v in web.build().items():
        with open(os.path.join(d, k), 'rb') as f: g = f.read()
        assert (g if k.endswith(('.png', '.woff2', '.gz')) else g.replace(b'\r\n', b'\n')) == v, f'{k} is old. Run python tools/web.py'

@pytest.fixture(scope='module')
def browser():
    with pw.sync_playwright() as w:
        b = w.chromium.launch(channel='msedge' if sys.platform == 'win32' else 'chrome'); yield b; b.close()

def until(g, js, tries=60):
    """wait_for_function does not work here: the rules of this page forbid it, except when the answer is yes at once"""
    for _ in range(tries):
        try:
            if g.evaluate(js): return
        except pw.Error as e:                              # the page is just being opened again
            if 'context was destroyed' not in str(e) and 'navigation' not in str(e): raise
        g.wait_for_timeout(200)
    raise AssertionError(js + ' | ' + g.evaluate("JSON.stringify({view,set,dlg:document.querySelector('#dlg').open,toast:document.querySelector('#toast').innerText})"))
LINES = ['1 1/2 cups brown sugar, packed', '½ tsp. salt', '2 large eggs', '1 (15 oz) can tomatoes', '3 L tablespoons butter', '2-3 cloves garlic', '1½ c flour', 'a pinch of nutmeg', '9.5 in glass pan', 'Salt to taste', '2 lbs beef, cubed', '1 fl oz vanilla', '4 T oil', '4 t yeast', '1/2 cup water/rum', '3 stalks celery', '1 stick butter', '8 oz cream cheese', '1 package yeast', '2 to 3 cups milk', '• 1 cup oats', '- 2 bananas', '1.5 kg potatoes', '1 bunch parsley', '6 small apples', '1 cup zorkfruit', '10 slices bread', '415F oven', '1 cup of sugar', '⅔ cup honey', '1 head lettuce', '2 cups all-purpose flour, sifted', '12 oz. pasta', '1/3 c. oil', '2 C sugar', '350 F oven', '3 dl cream', '5 cl rum', 'Frosting:']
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
def test_feedback_without_a_family(browser, host):
    """Someone who uses the web version by themselves can write as well."""
    from test_family import heard
    c = browser.new_context(viewport={'width': 390, 'height': 844}); g = c.new_page(); g.goto(host + '/app/'); until(g, 'typeof webApi==="function"&&typeof set==="object"&&!!set.version')
    assert g.evaluate("webApi('feedback',{text:'By myself',info:'Version: 9',kind:'idea',no:'AB23CD',reply:'',details:'Report AB23CD'})") == {'sent': True}
    m = json.loads([x for x in heard if x[1] == '/mail'][-1][3]); assert m['subject'] == 'Recipe Box idea AB23CD, Someone: By myself' and m['attachments'][0]['filename'] == 'details-AB23CD.txt'; c.close()

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_a_phone(browser, two, host):
    a, b, fa, fb = two; a.write('pie0001', 'Pie “à la mode”', 'Bake the flour.', servings='8 slices', category='Dessert'); a.sync()
    link = f"{host}/app/#device={fa.ask('/v2/devices', {})['code']}"; ctx = browser.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) AppleWebKit/605.1.15 Version/26.0 Mobile/15E148 Safari/604.1'); g = ctx.new_page(); errors = []
    g.on('pageerror', lambda e: errors.append(str(e))); g.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'Failed to load' not in m.text else None); g.set_default_timeout(10000)
    g.goto(link); g.click('#i1'); g.wait_for_selector('.r:has-text("Pie")'); assert '#' not in g.url and 'Add to Home Screen' in g.inner_text('#up'); wide = lambda: g.evaluate('document.documentElement.scrollWidth') <= 391; assert wide()
    # the version number that ties a score to a recipe has to be the same on both
    assert g.evaluate("webApi('family').then(f=>webApi.ver(f.recipes[0]))") == Y.body_mark(a.r['pie0001'])
    g.click('.r .n'); g.click('#re'); g.wait_for_selector('#ings'); assert wide(); g.fill('#steps textarea', 'Bake the flour for an hour.'); g.click('#se'); g.wait_for_selector('.r')
    until(g, "webApi('family').then(f=>!f.busy&&!f.waiting&&f.recipes[0].steps[0].includes('hour'))"); a.sync(); assert a.r['pie0001']['steps'] == ['Bake the flour for an hour.']
    # feedback, with what went wrong and a picture
    from test_family import heard
    g.evaluate("trouble('Could not open https://a.example/x?secret=1')"); g.click('#tabs >> text=More'); g.click('.fbk >> visible=true'); g.fill('#ft2', 'The words are small'); g.set_input_files('#fp3', files=[{'name': 'a.png', 'mimeType': 'image/png', 'buffer': g.screenshot()}]); g.wait_for_selector('text=Added'); assert 'iPhone' in g.locator('#dlg pre').text_content() and wide(); g.click('#fg'); g.wait_for_selector('#toast:has-text("Sent")')
    m = json.loads([x for x in heard if x[1] == '/mail'][-1][3]); assert 'The words are small' in m['text'] and 'Device: iPhone' in m['text'] and 'https://a.example/x' in m['text'] and 'secret' not in m['text'] and m['attachments']; g.click('#tabs >> text=Recipes'); g.wait_for_selector('.r')
    # a second reading by the server, which makes up an ingredient, and then what is said in the video
    g.goto(H + '/app/?link=https%3A%2F%2Fwww.instagram.com%2Fp%2Fxyz789%2F') if 'H' in dir() else g.evaluate("webView('https://www.instagram.com/p/xyz789/')"); g.wait_for_selector('#wu')
    if not g.locator('#wt').count(): g.click('#wg')
    g.wait_for_selector('#wt', timeout=30000); assert g.locator('#wv').count() == 1; g.fill('#wt', 'Garlic Pasta 8 oz pasta 2 cloves garlic 1 tsp salt 1 tbsp oil Boil the pasta. Toss with the garlic. #pasta'); g.click('#wp'); g.wait_for_selector('#vid'); assert g.evaluate("cur.title+'|'+cur.ingredients.map(i=>i.item).join()+'|'+cur.web") == 'Garlic Pasta|pasta,garlic,salt,oil|https://www.instagram.com/p/xyz789/' and wide()
    g.click('#vid'); assert wide(); g.fill('#vt', 'okay so first we boil eight ounces of pasta and then add three cloves of garlic and two tablespoons of butter and we toss it all together and serve it'); g.click('#vg'); g.wait_for_selector('text=the video says 3 clove'); assert g.locator('text=2 tablespoons butter').count() >= 1 and not g.locator('#vid').count() and wide()
    g.fill('.title', 'Zesty Pasta'); g.click('#se'); g.wait_for_selector('.r:has-text("Zesty Pasta")'); g.evaluate("webApi('recipes').then(L=>webApi('delete',{id:L.find(r=>r.title==='Zesty Pasta').id})).then(home)"); g.wait_for_selector('.r:has-text("Zesty Pasta")', state='detached')
    # follow along
    g.click('.r .n'); g.click('#rf'); g.click('.ctabs >> text=Directions'); g.click('.st .ck'); assert g.locator('.st.off').count() == 1; g.click('#cx'); g.wait_for_selector('#rf >> text=Keep cooking')
    g.click('#rm'); g.evaluate('homeQuiet().then(freshList)'); assert g.locator('#menu').count() == 1; g.keyboard.press('Escape'); g.click('#ri'); g.click('[data-s5="5"]'); g.click('#s5k'); until(g, "document.querySelector('.fx')?.innerText.includes('★\\u00a05')"); g.click('#rb'); g.wait_for_selector('.r .st5'); g.evaluate("webApi('family/sync')"); until(g, "webApi('family').then(f=>!f.busy)"); a.sync(); assert a.k[0]['stars'] == 5 and a.k[0]['mine'] and a.k[0]['ver'] == Y.body_mark(a.r['pie0001'])
    # paste a new one with no signal, open the app again, and send it later
    until(g, "navigator.serviceWorker.controller!==null"); ctx.set_offline(True); g.click('#add'); g.click('[data-way=new]'); g.click('#paste'); g.fill('#tx', TEXTS[0]); g.click('#ok'); until(g, "document.querySelector('.title')?.value==='Beef Stew'"); g.wait_for_timeout(800); g.reload(); g.wait_for_selector('.r:has-text("Beef Stew")'); assert g.locator('.r').count() == 2
    ctx.set_offline(False); g.evaluate("webApi('family/sync')"); until(g, "webApi('family').then(f=>!f.busy&&!f.waiting&&f.recipes.length===2)"); b.sync(); assert {r['data']['title'] for r in fb.box['recipes'].values()} == {'Pie “à la mode”', 'Beef Stew'}
    # a recipe from a website, the shopping list, and a timer
    g.click('#add'); g.click('[data-way=web]'); g.fill('#wu', f"Look at this! http://{FILES['outside']}/recipe"); g.click('#wg'); until(g, "document.querySelector('.title')?.value==='Apfelkuchen'"); assert g.input_value('.ing [data-c=item]') == 'Mehl' and wide(); g.click('#se'); g.wait_for_selector('.r:has-text("Apfelkuchen")')
    g.click('.r:has-text("Apfelkuchen") .n'); g.click('#rs'); g.evaluate('window.went=[];toApp=u=>went.push(u);set.reminders=true'); g.click('#kd2'); assert g.evaluate('decodeURIComponent(went[0])').startswith('shortcuts://run-shortcut?name=Recipe Box Groceries') and 'Mehl (200 g)' in g.evaluate('decodeURIComponent(went[0])') and not g.locator('#tabs i').count(); g.click('#rs'); g.click('#kd1'); g.click('#rb'); g.wait_for_selector('#tabs i:has-text("3")'); g.click('#tabs >> text=Shopping'); g.fill('#kn1', '1 l Milch'); g.click('#ka1'); until(g, "document.querySelectorAll('.buyl .check').length===4"); assert wide() and g.evaluate('shopText()').split('\n')[0] == 'Mehl (200 g)'
    assert g.locator('#kr1').count() == 1; g.click('#kc1'); g.click('#tabs >> text=Recipes'); g.click('.r:has-text("Apfelkuchen") .n'); g.click('#rf'); g.click('#cg'); g.click('.tb'); g.wait_for_selector('.cb + .tmz .tm:has-text("44:5")'); assert wide(); g.evaluate('timers[0].end=Date.now()+200'); g.wait_for_selector('#ring >> text=Apfelkuchen, step 2'); g.click('#rs1'); until(g, "!document.querySelector('#ring')&&!timers.length"); g.click('#cx')
    # something sent with the Share button, and a post whose words have to be pasted
    from urllib.parse import quote; g.goto(f"{host}/app/?link={quote('http://' + FILES['outside'] + '/recipe')}"); until(g, "document.querySelector('.title')?.value==='Apfelkuchen'"); assert '?' not in g.url; g.click('#se'); g.wait_for_selector('#add')
    g.click('#add'); g.click('[data-way=web]'); g.fill('#wu', f"http://{FILES['outside']}/blocked?v=7"); g.click('#wg'); g.wait_for_selector('#wt')
    # that link is not one the app may tell about by itself, so there is a button. One press tells the maker of the app, with the whole link, and only once
    before = len([x for x in heard if x[1] == '/mail']); g.click('[data-report]'); g.wait_for_selector('text=Reported. Thank you!'); m = [x for x in heard if x[1] == '/mail']; assert len(m) == before + 1 and g.locator('[data-report]').is_disabled() and wide()
    m = json.loads(m[-1][3]); assert 'A link did not work: http://' in m['text'] and '/blocked?v=7' in m['text'] and m['attachments']
    # one from an ordinary website is told by itself, without the parts that say who shared it, and not when that is turned off
    assert g.evaluate("bareLink('https://ann:pw@www.food.example/r/1?id=4&utm_source=x&igsh=ME&access_token=S#top')") == 'https://www.food.example/r/1?id=4' and g.evaluate("[bareLink('http://192.168.1.4/x'),bareLink('http://nas.local/x'),bareLink('javascript:1')]") == ['', '', '']
    with g.expect_request(lambda q: q.url.endswith('/missed')) as sent: g.evaluate("missed('https://www.food.example/r/1?igsh=ME',Object.assign(Error('No recipe was found.'),{words:'hello'}))")
    q = json.loads(sent.value.post_data); assert q['link'] == 'https://www.food.example/r/1' and q['why'] == 'No recipe was found.' and q['words'] == 'hello' and not {'who', 'family', 'me', 'name'} & set(q)
    assert g.evaluate("const e=Error('No recipe was found.'),u='https://www.food.example/r/1',a=canTell(u,e),b=canTell(u,Error('You are offline.'));set.missed=false;const c=canTell(u,e);set.missed=true;[a,b,c]") == [True, False, False]
    g.fill('#wt', 'So good! Ingredients: 2 cups oats 1/2 cup honey 1 tsp salt Instructions: 1. Mix it all. 2. Bake 20 minutes. #yum'); g.click('#wp'); g.wait_for_selector('#ings'); assert g.locator('.ing').count() == 3 and g.locator('.step').count() == 2 and 'blocked' in g.evaluate('cur.web'); g.fill('.title', 'Oat bars'); g.click('#se'); g.wait_for_selector('.r:has-text("Oat bars")'); assert wide()
    # a copy of everything goes out, and comes back in without doubles
    n = g.evaluate("webApi('export').then(async x=>{const b=await asB64(x.blob);window.saved=b;return(await webApi('import',{data:b})).added})"); assert n == 0; import base64, app; app.start(); got = app.bring_in(base64.b64decode(g.evaluate('saved')), 'x.zip'); assert got['added'] >= 3
    # an installed iPhone app starts with nothing but the cookie
    g.evaluate("new Promise(ok=>{const q=indexedDB.open('recipe-box');q.onsuccess=()=>{const t=q.result.transaction('kv','readwrite');t.objectStore('kv').clear();t.oncomplete=ok}})"); g.goto(host + '/app/'); g.wait_for_selector('.r:has-text("Pie")')
    g.click('#tabs >> text=More'); g.wait_for_selector('.gl'); assert wide() and not g.locator('#mv1').is_visible(); g.click('#tabs >> text=Family'); g.wait_for_selector('.fams'); assert wide()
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
    ctx = browser.new_context(service_workers='block'); g = ctx.new_page(); g.route('**/more.js', lambda r: (time.sleep(1.5), r.continue_())); g.goto(host + '/app/'); g.wait_for_selector('#i4', timeout=8000); ctx.close()

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_new_versions_arrive_by_themselves(browser, two, host):
    a, b, fa, fb = two; a.write('pie0001', 'Pie', 'Bake it.'); a.sync(); ctx = browser.new_context(viewport={'width': 390, 'height': 844}); g = ctx.new_page(); g.goto(f"{host}/app/#device={fa.ask('/v2/devices', {})['code']}"); g.click('#i1'); g.wait_for_selector('.r'); until(g, 'navigator.serviceWorker.controller!==null'); g.reload(); g.wait_for_selector('.r')
    d = FILES[host] / 'public' / 'app'; js, sw = (d / 'art.js').read_text(encoding='utf-8'), (d / 'sw.js').read_text(encoding='utf-8')
    try:
        g.click('.r .n'); g.click('#rf'); g.click('#cg'); g.click('[data-t=d0]'); assert 'All done' in g.inner_text('#cf')
        (d / 'art.js').write_text(js + '\nwindow.NEWER=1;\n', encoding='utf-8'); (d / 'sw.js').write_text(sw.replace("NAME='recipe-box-", "NAME='recipe-box-next-"), encoding='utf-8'); g.wait_for_timeout(1500)
        g.evaluate('lookForNew()'); until(g, 'newer'); g.wait_for_timeout(500); assert g.locator('.cb .off').count() == 1 and not g.evaluate('window.NEWER')      # not in the middle of a recipe
        g.click('#cx'); g.click('#rb'); until(g, 'window.NEWER===1'); g.wait_for_selector('#cc'); g.click('#cc'); assert g.locator('.cb .off').count() == 1                   # and it still knows the place
        g.click('#cx'); g.wait_for_selector('#sg [data-k]:has-text("Bakers")')
    finally: ctx.close(); change(host, {d / 'art.js': js, d / 'sw.js': sw})

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_cookbooks_styles_and_timers_travel(browser, two, host):
    a, b, fa, fb = two; a.write('pie0001', 'Pie', 'Bake 45 minutes.'); a.t = {'book/book0001': {'id': 'book0001', 'title': 'From the computer', 'style': 'scrap', 'parts': {}, 'fams': [fa.id], 'local': True, 'mode': 'all', 'ids': [], 'sent': {}, 'next': 1}}; b.t = {'theme/mytheme01': {'id': 'mytheme01', 'name': 'Bobs', 'base': 'garden', 'items': [], 'c': {}, 'f': {}}}; a.sync(); b.sync(); b.st['items']['theme/mytheme01']['share'] = [fb.id]; b.sync()
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}); ctx.grant_permissions(['notifications'], origin=host); g = ctx.new_page(); g.goto(f"{host}/app/#device={fa.ask('/v2/devices', {})['code']}"); g.click('#i1'); g.wait_for_selector('.r'); until(g, "webApi('books').then(b=>b.length===1&&b[0].title==='From the computer')")
    g.click('#tabs >> text=More'); g.click('.gl [data-go=book]'); g.wait_for_selector('.r:has-text("From the computer")'); g.click('#tabs >> text=Recipes'); until(g, "themes.some(t=>t.name==='Bobs'&&t.from==='Bakers')"); assert 'Bobs, from Bob' in g.evaluate("STYLES.mytheme01.name")
    g.evaluate("webApi('book',{book:{...({id:'book0001',title:'Changed on the phone'})}}).then(()=>webApi('family/sync'))"); until(g, "webApi('family').then(f=>!f.busy)"); g.wait_for_timeout(300); a.sync(); assert a.t['book/book0001']['title'] == 'Changed on the phone'
    # the phone's own service is not reachable from a test, so the subscription is a stand-in; the rest is real
    sub = {'endpoint': f"http://{FILES['outside']}/push/three", 'keys': {'p256dh': 'BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4', 'auth': 'BTBZMqHH6r4Tts7J_aSIgg'}}
    g.evaluate("s=>{wakeMe=async()=>s;set.ring='push'}", sub); g.evaluate("startTimer(4,'Pie')"); g.wait_for_timeout(1000); g.goto('about:blank'); g.wait_for_timeout(6000); from test_family import heard; assert any(x[1] == '/push/three' for x in heard)
    ctx.close()

IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) AppleWebKit/605.1.15 Version/26.0 Mobile/15E148 Safari/604.1'
@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_family_on_a_phone(browser, two, host):
    a, b, fa, fb = two; a.write('pie0001', 'Pie', 'Bake it.'); a.sync(); new = lambda: browser.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, user_agent=IPHONE)
    def on(f): c = new(); g = c.new_page(); g.set_default_timeout(10000); g.goto(f"{host}/app/#device={f.ask('/v2/devices', {})['code']}"); g.click('#i1'); g.wait_for_selector('.r'); return c, g
    c, g = on(fa); wide = lambda g: g.evaluate('document.documentElement.scrollWidth') <= 391; g.click('#tabs >> text=Family'); g.wait_for_selector('.pp:has-text("Ann")'); assert 'Bakers' in g.inner_text('.fams') and g.locator('.pp:has-text("Bob")').count() == 1 and wide(g)
    g.click('[data-do=share]'); g.click('[data-k=you]'); g.wait_for_selector('.qr svg'); link = __import__('re').search(r'https?://\S+/join/\S+', g.input_value('#il'))[0]; assert g.evaluate('l=>qrPath(l).d', link) == g.get_attribute('.qr path', 'd') and wide(g)
    # someone scans it with a phone: the first button is the one that works there
    k = new(); n = k.new_page(); n.set_default_timeout(10000); n.goto(link); assert '/app/#invite=' in n.url; n.wait_for_selector('#ih:has-text("Join Bakers")'); n.fill('#mn', 'Cat'); n.click('#i2'); n.wait_for_selector('#sg [data-k]:has-text("Bakers")'); n.wait_for_selector('.r'); k.close(); assert 'Cat' in {p['name'] for p in fa.ask('/v2/people')['people']}
    w = browser.new_page(); w.goto(invite(fa)); assert w.locator('a').first.get_attribute('href').startswith('recipebox://'); w.close()
    # only the link of a post, kept on the phone, reaches the computer
    g.click('#ix'); g.evaluate("webView('https://www.instagram.com/p/onlylink/')"); g.click('#wg'); g.click('#wl', timeout=30000); g.click('#se'); g.evaluate("webApi('family/sync')"); until(g, "webApi('family').then(f=>!f.busy&&!f.waiting&&f.recipes.length===2)"); a.sync(); assert 'https://www.instagram.com/p/onlylink/' in {r['data']['web'] for r in fa.box['recipes'].values()}; c.close()
    c, g = on(fb); g.click('#tabs >> text=Family'); g.wait_for_selector('.pp:has-text("Ann")'); assert not g.locator('[data-do=share]').count() and 'In charge' in g.inner_text('.pp:has-text("Ann")'); c.close()

@pytest.fixture
def iphone(browser, two, host):
    a, b, fa, fb = two; a.write('pie0001', 'Toasted Oat Chocolate Chip Pumpkin Loaf', 'Bake it for 30 minutes.'); a.sync()
    c = browser.new_context(viewport={'width': 393, 'height': 852}, has_touch=True, is_mobile=True, user_agent=IPHONE, permissions=['clipboard-read', 'clipboard-write']); g = c.new_page(); g.set_default_timeout(10000)
    g.goto(f"{host}/app/#device={fa.ask('/v2/devices', {})['code']}"); g.click('#i1'); g.wait_for_selector('.r'); yield g; c.close()

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_nothing_is_cut_off_on_a_phone(iphone):
    g = iphone; I = [{'amount': '1 1/2', 'unit': 'tablespoon', 'item': x} for x in ('all-purpose flour', 'semi-sweet chocolate chips (as many as you like, really)')]
    g.evaluate("I=>{use({...fresh(),title:'Toasted Oat Chocolate Chip Pumpkin Loaf',ingredients:I,steps:['Bake it.'],unsure:['This came from a post, so look it over.']});write()}", I)
    cut = g.evaluate("[...document.querySelectorAll('.title,.ing input,.ing textarea')].filter(e=>e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+4).map(e=>e.value)"); assert not cut, cut
    assert g.evaluate("document.querySelector('.ing [data-c=item]').offsetWidth") > 240 and g.evaluate("document.querySelector('.note .row span').offsetWidth") > 240 and g.evaluate('document.documentElement.scrollWidth') <= 394
    g.fill('.title', 'Loaf'); g.press('.title', 'Enter'); assert g.input_value('.title') == 'Loaf'; g.press('.ing [data-c=item] >> nth=0', 'Enter'); assert g.locator('.ing').count() == 3

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_a_timer_needs_no_setup_on_an_iphone(iphone):
    # the address is only written down. On Linux, Chrome would really open it, with a question of its own on top of the page.
    g = iphone; g.evaluate("window.went=[];toApp=u=>went.push(u);0"); g.evaluate("startTimer(300,'Loaf, step 1')"); g.wait_for_selector('.tm:has-text("Loaf, step 1")'); assert not g.locator('#dlg[open]').count(); g.click('[data-tx]')
    # someone who chose the iPhone's own timer, but whose Shortcut is not there
    g.evaluate("keepOpt({ring:'clock',clockReady:true}).then(()=>startTimer(300,'Loaf, step 2'))"); g.wait_for_selector('.tm:has-text("Loaf, step 2")'); g.evaluate("document.dispatchEvent(new Event('visibilitychange',{bubbles:true}))")
    g.wait_for_selector('#dlg >> text=Did the iPhone’s timer start?'); g.click('#dlg >> text=No, ring here'); until(g, "timers[0].way!=='clock'&&set.ring!=='clock'"); assert g.locator('.tm').count() == 1; g.click('[data-tx]')
    assert g.evaluate('went') == ['shortcuts://run-shortcut?name=Recipe%20Box%20Timer&input=text&text=300']
    # and when it did start, it does not ask again
    g.evaluate("keepOpt({ring:'clock',clockReady:true}).then(()=>startTimer(300,'Loaf, step 3'))"); g.wait_for_selector('.tm:has-text("Loaf, step 3")'); back = "document.dispatchEvent(new Event('visibilitychange',{bubbles:true}))"; g.evaluate(back); g.click('#dlg >> text=Yes, it started')
    until(g, 'set.clockSure'); g.click('[data-tx]'); g.evaluate("startTimer(300,'Loaf, step 4')"); g.wait_for_selector('.tm:has-text("Loaf, step 4")'); g.evaluate(back); g.wait_for_timeout(300); assert not g.locator('#dlg[open]').count()

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_the_link_someone_copied(iphone):
    g = iphone; g.evaluate("u=>navigator.clipboard.writeText(u)", f"http://{FILES['outside']}/recipe"); g.click('#add'); assert g.locator('#dlg [data-way]').first.get_attribute('data-way') == 'copied'
    g.click('[data-way=copied]'); until(g, "document.querySelector('.title')?.value==='Apfelkuchen'"); g.click('#se'); g.wait_for_selector('#add')
    g.evaluate("navigator.clipboard.writeText('milk')"); g.click('#add'); g.click('[data-way=copied]'); g.wait_for_selector('#toast:has-text("not a link")'); assert g.locator('#wu').count() == 1

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_the_picture_for_the_home_screen(host, two):
    import urllib.request as u
    for p in ('/app/icon-180.png', '/apple-touch-icon.png', '/apple-touch-icon-precomposed.png'):
        with u.urlopen(host + p) as r: assert r.headers['Content-Type'] == 'image/png' and len(r.read()) > 1000
    with u.urlopen(invite(two[2])) as r: assert 'rel="apple-touch-icon" href="/app/icon-180.png"' in r.read().decode()

SHOT = """<body style="margin:0;width:390px;height:844px;font:15px/1.35 -apple-system,Arial;background:%s;color:%s"><div style="padding:14px 24px;font-weight:700">12:05</div><div style="padding:6px 14px;font-weight:700;text-align:center">Comments</div><div style="padding:10px 14px"><b>cozykitchen</b> 3w<br>%s</div><div style="padding:10px 14px">Reply<br>View all 212 comments</div></body>"""
@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
@pytest.mark.parametrize('dark', [False, True])
def test_a_recipe_from_screenshots(iphone, browser, dark):
    """Instagram does not show its posts to a server. The words in two screenshots are read on the phone, and nothing is sent."""
    g = iphone; p = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3).new_page(); shots = []
    for n, t in enumerate(('Crispy Garlic Chicken<br><br>Ingredients:<br>2 lbs chicken thighs<br>1/2 cup soy sauce<br>3 tbsp honey<br>1 tsp salt<br>4 cloves garlic, minced', '4 cloves garlic, minced<br><br>Directions:<br>1. Mix the soy sauce, honey and garlic in a large bowl until it is smooth.<br>2. Bake the chicken at 400 degrees for 35 minutes.')):
        p.set_content(SHOT % ((('#000', '#fff') if dark else ('#fff', '#000')) + (t,))); shots.append({'name': f'{n}.png', 'mimeType': 'image/png', 'buffer': p.screenshot()})
    p.context.close(); sent = []; g.on('request', lambda q: sent.append(q) if q.method == 'POST' else None)
    g.evaluate("webView('https://www.instagram.com/reel/none123/')"); g.click('#wg') if not g.locator('#ws').count() else None; g.wait_for_selector('#ws', timeout=30000); sent.clear()
    with g.expect_file_chooser() as c: g.click('#ws')
    c.value.set_files(shots); g.wait_for_selector('.title', timeout=90000); r = g.evaluate('cur'); print(json.dumps(r, ensure_ascii=False)[:1500])
    assert r['title'] == 'Crispy Garlic Chicken' and [i['item'] for i in r['ingredients'] if i['amount']] == ['chicken thighs', 'soy sauce', 'honey', 'salt', 'garlic, minced'] and len(r['steps']) == 2 and 'until it is smooth' in r['steps'][0]
    assert r['web'].startswith('https://www.instagram.com/reel/none123') and not [q.url for q in sent if len(q.post_data or '') > 3000]

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_someone_new_on_a_phone(iphone, browser, two, host):
    """Alone at first, then into a family by scanning, and the same person again on a second phone."""
    a, b, fa, fb = two; new = lambda: browser.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, user_agent=IPHONE)
    c = new(); g = c.new_page(); g.set_default_timeout(15000); bad = []; g.on('pageerror', lambda e: bad.append(str(e))); fits = lambda: g.evaluate('document.documentElement.scrollWidth') <= 391
    g.goto(host + '/app/'); g.click('#i4'); assert 'name' in g.inner_text('#ie1'); g.fill('#mn', 'Bo'); assert fits(); g.click('#i4'); g.wait_for_selector('#tabs'); mine = g.evaluate('set.pid')
    g.click('[data-way=new]'); g.fill('.title', 'My Own Soup'); g.fill('#steps textarea', 'Boil it.'); g.click('#se'); g.wait_for_selector('.r:has-text("My Own Soup")'); g.reload(); g.wait_for_selector('.r:has-text("My Own Soup")')
    r = g.evaluate("webApi('recipes')")[0]; assert (r['wrote'], r['wid']) == ('Bo', mine) and not g.locator('.tag.fam').count()
    g.click('#tabs >> text=Family'); assert 'kept on this iPhone' in g.inner_text('main') and fits()
    # the invitation, with a name that is taken
    link = invite(fa); g.goto('about:blank'); g.goto(link); g.wait_for_selector('#fl1, #ih'); assert '/app/' in g.url and Y.call(host, '/v2/look', {'code': link.rsplit('/', 1)[1]})['family'] == 'Bakers'       # looking uses nothing up
    g.click('#jg') if g.locator('#jg').count() else None; g.fill('#mn', 'ANN'); g.locator('#i2, #fg1, #dlg .go').first.click(); g.wait_for_selector('#sn2'); assert 'already in this family' in g.inner_text('body'); g.click('#sn2'); g.fill('#mn', 'Bo'); g.locator('#i2, #dlg .go').first.click()
    until(g, "webApi('family').then(f=>f.on&&!f.busy&&!f.waiting)"); a.sync(); got = {x['data']['title']: x['data'] for x in fa.box['recipes'].values()}; assert got['My Own Soup']['wid'] == mine and got['My Own Soup']['wrote'] == 'Bo'      # what was written before came along
    assert {p['name']: p['person'] for p in fa.ask('/v2/people')['people']}['Bo'] == mine
    # a new name reaches everyone, and the number stays
    g.evaluate("webApi('settings',{me:'Bob'}).then(()=>0,e=>window.no=e.message)"); assert 'already called' in g.evaluate('window.no')
    g.evaluate("webApi('settings',{me:'Bonnie'})"); people = {p['name']: p['person'] for p in fa.ask('/v2/people')['people']}; assert people['Bonnie'] == mine and 'Bo' not in people
    # a second phone of the same person. The first one has to say yes.
    c2 = new(); n = c2.new_page(); n.set_default_timeout(15000); n.goto(invite(fa)); n.wait_for_selector('#ih:has-text("Join Bakers")'); n.fill('#mn', 'bonnie'); n.click('#i2'); n.click('#sn1'); n.wait_for_selector('progress'); assert not n.locator('.r').count()
    g.evaluate("webApi('family/sync')"); until(g, "webApi('family').then(f=>f.families[0].asks.length===1)"); g.evaluate('syncNow().then(()=>home())'); g.click('[data-y="1"]'); n.wait_for_selector('.r:has-text("My Own Soup")', timeout=20000); assert n.evaluate('set.pid') == mine and len(fa.ask('/v2/people')['people']) == 3
    # a no keeps the next one out
    c3 = new(); n = c3.new_page(); n.set_default_timeout(15000); n.goto(invite(fa)); n.fill('#mn', 'Bonnie'); n.click('#i2'); n.click('#sn1'); n.wait_for_selector('progress'); g.evaluate("webApi('family/sync')"); until(g, "webApi('family').then(f=>f.families[0].asks.length===1)"); g.evaluate('syncNow().then(()=>home())'); g.click('[data-y="0"]'); n.wait_for_selector('text=The answer was no', timeout=20000); assert not n.locator('.r').count()
    for x in (c, c2, c3): x.close()
    assert not bad, bad

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_letters_that_look_alike(iphone):
    got = iphone.evaluate("t=>shotWords([t.split('\\n').map((text,i)=>({text,confidence:90,bbox:{x0:0,x1:10,y0:i,y1:i+1}}))]).split('\\n')", '3 thsp honey\n1 t5p salt\n8 0z pasta\n2 Ibs beef\nl cup rice\nI/2 cup milk\nReply\nView all 212 comments\n12:05')
    assert got == ['3 tbsp honey', '1 tsp salt', '8 oz pasta', '2 lbs beef', '1 cup rice', '1/2 cup milk']

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_the_phone_list_shows_what_was_asked_for(iphone, two):
    """Who made it, how much it makes, how long it takes and the calories, unless someone turned that off. Looking never changes a recipe."""
    a, b, fa, fb = two; g = iphone; a.write('soup0001', 'Butter Soup', 'Melt it.', servings='4', time='20 minutes', author='Rose', ingredients=[{'amount': '1', 'unit': 'cup', 'item': 'butter'}, {'amount': '2', 'unit': 'cup', 'item': 'milk'}]); a.sync(); before = fa.box['recipes']['soup0001']['rev']
    g.evaluate("keepOpt({listWho:true,listMakes:true,listTime:true,listCal:true}).then(syncNow).then(()=>home())"); row = '.r:has-text("Butter Soup")'; until(g, f"document.querySelector('.hm1')&&[...document.querySelectorAll('.r')].some(e=>e.innerText.includes('Butter Soup')&&e.innerText.includes('calories'))"); t = g.inner_text(row)
    assert 'By Rose' in t and 'Serves 4' in t and '20 minutes' in t and 'calories per serving' in t and g.evaluate('document.documentElement.scrollWidth') <= 394
    g.click(row + ' .n'); until(g, "document.querySelector('.fx')?.innerText.includes('calories')"); g.wait_for_timeout(1500); g.click('#rb')
    g.evaluate("webApi('family/sync')"); until(g, "webApi('family').then(f=>!f.busy&&!f.waiting)"); a.sync(); assert fa.box['recipes']['soup0001']['rev'] == before
    g.evaluate("keepOpt({listWho:false,listCal:false}).then(()=>home())"); g.wait_for_selector(row); g.wait_for_timeout(600); t = g.inner_text(row); assert 'Rose' not in t and 'calories' not in t and 'Serves 4' in t

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_the_computer_shows_how_to_get_it_on_a_phone(browser, bare, tmp_path):
    """Someone with recipes, but no family. Two presses and a scan, and the computer says when the phone is in."""
    import socket, subprocess, threading, urllib.request; from http.server import BaseHTTPRequestHandler, HTTPServer; pic = os.environ.get('RECIPEBOX_TEST_PICTURES')
    class Where(BaseHTTPRequestHandler):
        def log_message(s, *x): pass
        def do_GET(s): t = json.dumps({'to': bare}).encode(); s.send_response(200); s.send_header('Content-Length', str(len(t))); s.end_headers(); s.wfile.write(t)
    w = HTTPServer(('127.0.0.1', 0), Where); threading.Thread(target=w.serve_forever, daemon=True).start(); s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close(); url = f'http://127.0.0.1:{port}/'
    P = subprocess.Popen([sys.executable, os.path.join(ROOT, 'app', 'app.py')], env={**os.environ, 'RECIPEBOX_DATA': str(tmp_path / 'pc'), 'RECIPEBOX_NOWINDOW': '1', 'RECIPEBOX_PORT': str(port), 'RECIPEBOX_CLOUDS': str(tmp_path), 'RECIPEBOX_UPDATE_API': 'http://127.0.0.1:1/', 'RECIPEBOX_FEEDBACK_AT': f'http://127.0.0.1:{w.server_port}/'})
    api = lambda p, q={}: json.load(urllib.request.urlopen(urllib.request.Request(url + 'api/' + p, json.dumps(q).encode(), {'Content-Type': 'application/json'})))
    def shot(g, n):
        if pic: g.wait_for_timeout(400); g.screenshot(path=os.path.join(pic, n + '.png'))
    try:
        for _ in range(60):
            try: urllib.request.urlopen(url + 'hello', timeout=1); break
            except OSError: time.sleep(.3)
        api('settings', {'toured': True}); api('save', {'title': 'Apple Pie', 'servings': '8 slices', 'ingredients': [{'amount': '6', 'unit': 'cup', 'item': 'apples'}], 'steps': ['Bake 50 minutes.']}); c = browser.new_context(viewport={'width': 1280, 'height': 800}, device_scale_factor=2 if pic else 1); g = c.new_page(); g.set_default_timeout(12000); bad = []; g.on('pageerror', lambda e: bad.append(str(e)))
        # no server has room: it says what is needed, and does not make anything
        g.goto(url); g.click('#phg'); g.wait_for_selector('#pc'); assert 'not in a family yet' in g.inner_text('#dlg') and not g.locator('#pg').count(); shot(g, 'no-room'); g.click('#px')
        o = PC(tmp_path, 'Owner').join(f'{bare}/start/{CODE}', 'Mine'); o.ask('/v2/admin/open', {'most': 5}, more={'X-Admin-Session': o.ask('/v2/admin/login', {'code': phone(int(time.time() // 30))})['session']})
        shot(g, 'note'); g.click('[data-go=help]'); g.click('[data-sg=phone]'); shot(g, 'settings'); g.click('#ph1'); g.wait_for_selector('#pg'); shot(g, 'first'); g.click('#pg'); assert 'Type your name' in g.inner_text('#de'); g.fill('#mn', 'Helen'); g.click('#pg'); g.wait_for_selector('.qr.scan svg')
        assert g.locator('[data-p=iphone]:visible').count() == 1 and not g.locator('[data-p=android]:visible').count(); shot(g, 'iphone'); link = g.input_value('#il'); assert g.evaluate('l=>qrPath(l).d', link) == g.get_attribute('.qr path', 'd'); assert [f['name'] for f in api('family')['families']] == ['Helen’s recipes']
        g.click('#pk [data-v=android]'); assert g.locator('[data-p=android]:visible').count() == 2 and not g.locator('[data-p=iphone]:visible').count(); shot(g, 'android'); g.click('#pk [data-v=iphone]')
        k = browser.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, user_agent=IPHONE, device_scale_factor=2 if pic else 1); n = k.new_page(); n.set_default_timeout(12000); n.on('pageerror', lambda e: bad.append(str(e))); n.goto(link); shot(n, 'phone-1'); n.click('#i1'); n.wait_for_selector('.r:has-text("Apple Pie")', timeout=30000); assert 'Add to Home Screen' in n.inner_text('#up') and n.evaluate('document.documentElement.scrollWidth') <= 391; shot(n, 'phone-2')
        g.wait_for_selector('#pst.ok:has-text("iPhone is connected")'); assert g.locator('[data-off]').count() == 1; shot(g, 'connected'); g.click('#px'); g.click('[data-go=home]'); g.wait_for_selector('.r'); g.wait_for_timeout(400); assert not g.locator('#phn').count() and api('settings')['tipOff'] is True
        # the next time it goes straight to the square
        g.click('[data-go=help]'); g.click('[data-sg=phone]'); g.click('#ph1'); g.wait_for_selector('.qr.scan svg'); g.set_viewport_size({'width': 700, 'height': 800}); assert g.evaluate("$('#dlg').scrollWidth<=$('#dlg').clientWidth"); shot(g, 'narrow')
        k.close(); c.close(); assert not bad, bad
    finally: P.kill(); w.shutdown()

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_a_code_connects_the_computer(iphone, browser, two, host, tmp_path):
    """The phone shows a code. The app on the computer takes it, and is the same person there. Then the other way round, and for someone new."""
    import socket, subprocess, threading, urllib.request; from http.server import BaseHTTPRequestHandler, HTTPServer; g = iphone; a, b, fa, fb = two
    class Where(BaseHTTPRequestHandler):
        def log_message(s, *x): pass
        def do_GET(s): t = json.dumps({'to': host}).encode(); s.send_response(200); s.send_header('Content-Length', str(len(t))); s.end_headers(); s.wfile.write(t)
    w = HTTPServer(('127.0.0.1', 0), Where); threading.Thread(target=w.serve_forever, daemon=True).start(); s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close(); url = f'http://127.0.0.1:{port}/'
    P = subprocess.Popen([sys.executable, os.path.join(ROOT, 'app', 'app.py')], env={**os.environ, 'RECIPEBOX_DATA': str(tmp_path / 'pc'), 'RECIPEBOX_NOWINDOW': '1', 'RECIPEBOX_PORT': str(port), 'RECIPEBOX_CLOUDS': str(tmp_path), 'RECIPEBOX_UPDATE_API': 'http://127.0.0.1:1/', 'RECIPEBOX_FEEDBACK_AT': f'http://127.0.0.1:{w.server_port}/'})
    api = lambda p, q={}: json.load(urllib.request.urlopen(urllib.request.Request(url + 'api/' + p, json.dumps(q).encode(), {'Content-Type': 'application/json'})))
    try:
        for _ in range(60):
            try: urllib.request.urlopen(url + 'hello', timeout=1); break
            except OSError: time.sleep(.3)
        api('settings', {'toured': True}); c = browser.new_context(viewport={'width': 1300, 'height': 850}); p = c.new_page(); p.set_default_timeout(12000); bad = []; p.on('pageerror', lambda e: bad.append(str(e)))
        assert g.evaluate('lasting(Date.now()+864e5)') == 'for the next 24 hours'
        g.click('#tabs >> text=Family'); g.click('[data-do=share]'); g.click('[data-k=me]'); g.click('#cd2'); g.wait_for_selector('.code'); code = g.inner_text('.code'); assert __import__('re').fullmatch(r'\w{4}-\w{4}', code) and g.evaluate('document.documentElement.scrollWidth') <= 394 and 'for the next hour' in g.inner_text('#dlg'); g.click('#px')
        p.goto(url); p.click('text=I was invited, or I already use'); p.fill('#fl1', 'ZZZZ-ZZZZ'); p.wait_for_selector('#jh:has-text("run out")'); p.fill('#fl1', code.lower().replace('-', ' ')); p.wait_for_selector('#jh:has-text("as Ann")'); assert not p.locator('#mn').is_visible() and p.inner_text('#jn') == 'Connect'
        p.click('#jn'); p.wait_for_selector('.r:has-text("Pumpkin Loaf")'); st = api('settings'); assert st['me'] == 'Ann' and st['pid'] == fa.ask('/v2/me')['person'] and len(fa.ask('/v2/people')['people']) == 2
        # what is written there arrives as hers
        api('save', {'title': 'From the den', 'ingredients': [], 'steps': ['Stir.']}); api('family/sync'); g.evaluate("webApi('family/sync')"); until(g, "webApi('family').then(f=>f.recipes.some(r=>r.title==='From the den')||(f.busy||webApi('family/sync'),false))"); assert g.evaluate("webApi('family').then(f=>f.recipes.find(r=>r.title==='From the den').wrote)") == 'Ann'
        # somebody new, with a code from the computer, on a phone
        v = api('family/do', {'family': api('family')['families'][0]['id'], 'do': 'code'})['code']; k = browser.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, user_agent=IPHONE); n = k.new_page(); n.set_default_timeout(12000); n.goto(host + '/app/'); n.click('#i6'); n.fill('#pl1', 'hello'); n.click('#i3'); n.wait_for_selector('#ie1:has-text("does not look like")')
        n.fill('#pl1', v); n.click('#i3'); n.wait_for_selector('#ih:has-text("Join Bakers")'); n.fill('#mn', 'Gus'); n.click('#i2'); n.wait_for_selector('.r:has-text("From the den")'); assert 'Gus' in {x['name'] for x in fa.ask('/v2/people')['people']}
        k.close(); c.close(); assert not bad, bad
    finally: P.kill(); w.shutdown()

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_nutrition_of_a_recipe(iphone, two):
    a, b, fa, fb = two; g = iphone; a.write('soup0002', 'Milk Soup', 'Warm it.', servings='2', ingredients=[{'amount': '1', 'unit': 'cup', 'item': 'butter'}, {'amount': '2', 'unit': 'cup', 'item': 'milk'}, {'amount': '1', 'unit': 'teaspoon', 'item': 'salt'}, {'amount': '1', 'unit': 'cup', 'item': 'blorp'}]); a.sync()
    wide = lambda: g.evaluate('document.documentElement.scrollWidth') <= 394; g.evaluate('syncNow().then(()=>home())'); g.click('.r:has-text("Milk Soup") .n'); g.wait_for_selector('.fx:has-text("calories per serving")'); assert wide()
    # 227 g butter, 488 g milk and 6 g salt, for two
    x = g.evaluate('nutSoon(cur)'); assert abs(x['sum']['203'] - (227 * .0085 + 488 * .0315)) < .1 and abs(x['sum']['320'] - 227 * 6.84 - 488 * .46) < 3 and abs(x['sum']['307'] - 292 / 48 * 387.58 - 227 * 6.43 - 488 * .43) < 5 and x['n'] == 2 and x['left'] == ['1 cup blorp']
    g.click('#rm'); g.click('#menu >> text=Nutrition'); g.wait_for_selector('.nut >> text=Vitamin A'); t = g.inner_text('#dlg'); assert 'Calcium' in t and 'Not counted: 1 cup blorp' in t and wide(); g.click('#nt0 [data-w=""]'); assert g.inner_text('.nut') != t
    g.click('#ntx'); a.write('soup0003', 'Zork Soup', 'Warm it.', servings='2', ingredients=[{'amount': '1', 'unit': 'cup', 'item': 'butter'}, {'amount': '1', 'unit': 'cup', 'item': 'zorkfruit'}]); a.sync(); g.evaluate('syncNow().then(()=>home())')
    # one that does not come with the app is asked for through the family's server
    g.click('.r:has-text("Zork Soup") .n'); g.wait_for_selector('.fx:has-text("per serving")'); z = g.evaluate('nutSoon(cur)'); assert not z['left'] and z['known'] == 2 and not z['wait'] and z['sum']['203'] > 227 * .0085 + .5, z

def test_common_foods_come_with_the_app():
    """Every food name in nutrients.txt is one the calorie list knows, and has the main numbers."""
    import json
    with open(os.path.join(ROOT, 'app', 'web', 'nutrients.json'), encoding='utf-8') as f: d = json.load(f)
    with open(os.path.join(ROOT, 'app', 'foods.txt'), encoding='utf-8') as f: known = {n.strip() for l in f if '|' in l and l[0] != '#' for n in l.split('|')[0].split(',')}
    with open(os.path.join(ROOT, 'tools', 'nutrients.txt'), encoding='utf-8') as f: listed = {n for l in f if '|' in l and l[0] != '#' for n in l.split('|')[0].strip().split(', ')}
    assert listed == set(d['foods']) <= known and all(len(v) == len(d['keys']) and None not in v[:3] for v in d['foods'].values()) and d['keys'][:3] == ['203', '205', '204']

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_my_own_recipes_all_or_one_family(iphone, two):
    """A family must not bury what someone wrote themselves. What was chosen stays chosen."""
    a, b, fa, fb = two; g = iphone; b.write('stew0009', 'Bobs Stew', 'Simmer.'); b.sync(); g.evaluate("webApi('save',{title:'My Own Toast',ingredients:[],steps:['Toast.']}).then(()=>keepOpt({show:'both'})).then(syncNow).then(()=>home())"); has = lambda t, yes: until(g, f"[...document.querySelectorAll('.r')].some(e=>e.innerText.includes('{t}'))==={'true' if yes else 'false'}")
    has('Bobs Stew', True); has('My Own Toast', True); assert g.locator('#sg button').all_inner_texts() == ['All', 'My own', 'Bakers'] and g.evaluate('document.documentElement.scrollWidth') <= 394
    g.click('#sg >> text=My own'); has('Bobs Stew', False); has('My Own Toast', True); g.click('#tabs >> text=Shopping'); g.click('#tabs >> text=Recipes'); g.wait_for_selector('.r'); has('Bobs Stew', False); assert g.inner_text('#sg [aria-pressed=true]') == 'My own'
    g.click('#sg >> text=Bakers'); has('Bobs Stew', True); g.evaluate("keepOpt({show:'local'}).then(()=>home())"); g.wait_for_selector('#sg [data-k=mine][aria-pressed=true]'); has('Bobs Stew', False)                     # the older name of the same choice

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_a_short_list_or_the_full_details(iphone, two):
    a, b, fa, fb = two; g = iphone; b.write('stew0010', 'Long Stew', 'Simmer.', servings='4', time='1 hour 30 minutes', author='Rose'); b.sync(); g.evaluate("keepOpt({listWho:false,show:'both'}).then(syncNow).then(()=>home())"); row = '.r:has-text("Long Stew")'; g.wait_for_selector(row); t = g.inner_text(row)
    assert 'Serves 4' in t and '1 hr 30 min' in t and 'Rose' not in t; g.click(row + ' .n'); g.wait_for_selector('.abt'); assert 'By Rose' in g.inner_text('.abt') and 'Bakers' in g.inner_text('.abt')                # the recipe itself always tells it all
    g.click('#rb'); g.click('#tabs >> text=More'); g.click('.gl >> text=Screen'); g.check('[data-opt=listWho]'); g.click('#mb'); g.wait_for_selector('.szc'); g.click('#tabs >> text=Recipes'); until(g, "[...document.querySelectorAll('.r')].some(e=>e.innerText.includes('Long Stew')&&e.innerText.includes('By Rose'))"); g.evaluate('keepOpt({listWho:false}).then(()=>home())')

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_look_for_a_new_version(iphone, host):
    g = iphone; until(g, 'navigator.serviceWorker.controller!==null'); g.reload(); g.wait_for_selector('.r'); d = FILES[host] / 'public' / 'app'; js, sw = (d / 'art.js').read_text(encoding='utf-8'), (d / 'sw.js').read_text(encoding='utf-8')
    def press(): g.click('#tabs >> text=More'); g.click('.gl >> text=Help'); g.click('#hu2')
    press(); g.wait_for_selector('#hus:has-text("You are up to date")')
    g.evaluate("reg.update=()=>Promise.reject(TypeError());0"); g.click('#hu2'); g.wait_for_selector('#hus:has-text("Check the internet connection")'); g.evaluate('delete reg.update')      # what a browser says without a signal
    try:
        change(host, {d / 'art.js': js + '\nwindow.NEWER=1;\n', d / 'sw.js': sw.replace("NAME='recipe-box-", "NAME='recipe-box-next-")})
        g.click('#hu2'); until(g, 'window.NEWER===1'); g.wait_for_selector('#toast:has-text("up to date now")'); press(); g.wait_for_selector('#hus:has-text("You are up to date")')
    finally: change(host, {d / 'art.js': js, d / 'sw.js': sw})

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_settings_in_groups_and_everything_in_reach(iphone, two):
    a, b, fa, fb = two; g = iphone; low = lambda s: (lambda x: x['y'] + x['height'] <= 844)(g.locator(s).bounding_box())
    for k in ('Screen', 'Timers and lists', 'Adding recipes', 'Backups', 'Help'):
        g.click('#tabs >> text=More'); g.wait_for_selector('.szc'); g.click(f'.gl >> text={k}'); g.wait_for_selector(f'header.sub:has-text("{k}")'); assert g.evaluate('document.documentElement.scrollWidth') <= 394, k; g.go_back(); g.wait_for_selector('.szc')
    g.click('#add'); g.wait_for_selector('.ways.low'); g.wait_for_timeout(500); assert g.locator('#dlg [data-way]:visible').count() >= 4 and low('#dlg >> text=Cancel'); g.click('#dlg >> text=Cancel')
    # a time in a step starts a timer by itself, and any other timer is always in the bar below
    a.write('bake0011', 'Timed Loaf', 'Bake 50 minutes.', ingredients=[]); a.sync(); g.evaluate("keepOpt({show:'both'}).then(syncNow).then(()=>home())"); g.click('.r:has-text("Timed Loaf") .n'); g.click('#rf'); g.click('.ctabs >> text=Directions') if g.locator('.ctabs').count() else None
    assert low('.cf #ctm'); g.click('.tb:has-text("50 minutes")'); until(g, "timers.length===1&&timers[0].end-Date.now()>49*60000"); g.evaluate('timers.length=0'); g.click('#cx')

@pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
def test_sharing_the_app_and_a_phone_first(browser, bare, tmp_path):
    """The square for others lets nobody in. Someone who began alone on a phone opens the same recipes on a new computer, which asks for it."""
    import socket, subprocess, threading, urllib.request; from http.server import BaseHTTPRequestHandler, HTTPServer; pic = os.environ.get('RECIPEBOX_TEST_PICTURES')
    class Where(BaseHTTPRequestHandler):
        def log_message(s, *x): pass
        def do_GET(s): t = json.dumps({'to': bare}).encode(); s.send_response(200); s.send_header('Content-Length', str(len(t))); s.end_headers(); s.wfile.write(t)
    w = HTTPServer(('127.0.0.1', 0), Where); threading.Thread(target=w.serve_forever, daemon=True).start(); s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close(); url = f'http://127.0.0.1:{port}/'
    P = subprocess.Popen([sys.executable, os.path.join(ROOT, 'app', 'app.py')], env={**os.environ, 'RECIPEBOX_DATA': str(tmp_path / 'pc'), 'RECIPEBOX_NOWINDOW': '1', 'RECIPEBOX_PORT': str(port), 'RECIPEBOX_CLOUDS': str(tmp_path), 'RECIPEBOX_UPDATE_API': 'http://127.0.0.1:1/', 'RECIPEBOX_FEEDBACK_AT': f'http://127.0.0.1:{w.server_port}/'})
    api = lambda p, q={}: json.load(urllib.request.urlopen(urllib.request.Request(url + 'api/' + p, json.dumps(q).encode(), {'Content-Type': 'application/json'})))
    new = lambda: browser.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True, user_agent=IPHONE, device_scale_factor=2 if pic else 1); bad = []
    def page(c): g = c.new_page(); g.set_default_timeout(12000); g.on('pageerror', lambda e: bad.append(str(e))); return g
    def shot(g, n):
        if pic: g.wait_for_timeout(400); g.screenshot(path=os.path.join(pic, n + '.png'))
    try:
        c1, c2 = new(), new(); g, n = page(c1), page(c2); g.goto(bare + '/app/'); g.fill('#mn', 'Rosa'); g.click('#i4'); g.wait_for_selector('#tabs'); g.evaluate("webApi('save',{title:'Plum Cake',ingredients:[],steps:['Bake.'],to:[]})")
        # no room on the server: it says so, and makes nothing
        g.click('#tabs >> text=More'); shot(g, 'more'); g.click('#pc1'); g.wait_for_selector('#pj'); assert 'not taking new families' in g.inner_text('#dlg'); g.click('#px')
        o = PC(tmp_path, 'Owner').join(f'{bare}/start/{CODE}', 'Mine'); o.ask('/v2/admin/open', {'most': 5}, more={'X-Admin-Session': o.ask('/v2/admin/login', {'code': phone(int(time.time() // 30))})['session']})
        # the square is the plain address of the app
        g.click('#tel1'); g.wait_for_selector('.qr svg'); link = bare + '/app/'; assert g.evaluate('l=>qrPath(l).d', link) == g.get_attribute('.qr path', 'd') and g.input_value('#tl').endswith(link) and g.evaluate('document.documentElement.scrollWidth') <= 391; shot(g, 'share'); g.click('#tx')
        n.goto(link); n.fill('#mn', 'Sam'); assert '${' not in n.inner_text('main') and 'Add to Home Screen' in n.inner_text('main'); shot(n, 'first'); n.click('#i4'); n.wait_for_selector('#tabs'); assert n.evaluate("webApi('family').then(f=>f.families.length+f.recipes.length)") == 0
        n.click('#tabs >> text=Family'); n.click('#fc'); n.click('[data-k=open]'); n.fill('#fn1', 'The Lees'); n.click('#cg'); until(n, "webApi('family').then(f=>f.families.map(x=>x.name).join()==='The Lees')"); assert len(o.ask('/v2/people')['people']) == 1
        # the phone makes a private place, and shows a code
        g.click('#pc1'); g.click('#pg'); g.wait_for_selector('.code'); shot(g, 'code'); code = g.inner_text('.code'); assert 'for the next hour' in g.inner_text('#dlg'); assert g.evaluate('document.documentElement.scrollWidth') <= 391
        # closing the question is not an answer
        c = browser.new_context(viewport={'width': 1280, 'height': 800}, device_scale_factor=2 if pic else 1); p = page(c); p.goto(url); p.wait_for_selector('#ap1'); shot(p, 'ask'); p.keyboard.press('Escape'); p.click('#tk'); p.wait_for_selector('#tour', state='hidden'); p.reload(); p.click('#ap1')
        p.fill('#cf1', 'hello'); p.click('#cf2'); p.wait_for_selector('#de:has-text("8 letters")'); p.fill('#cf1', 'ZZZZ-ZZZZ'); p.click('#cf2'); p.wait_for_selector('#de:has-text("not right")'); p.fill('#cf1', code); shot(p, 'type'); p.click('#cf2'); p.wait_for_selector('.r:has-text("Plum Cake")', timeout=30000); shot(p, 'in')
        st = api('settings'); assert st['me'] == 'Rosa' and st['pid'] == g.evaluate('set.pid') and st['toured'] and st['onPhone'] is True; g.wait_for_selector('#pst.ok:has-text("is connected")')
        p.reload(); p.wait_for_selector('.r'); p.wait_for_timeout(600); assert not p.locator('#dlg[open]').count() and p.locator('#tour').is_hidden()
        for x in (c, c1, c2): x.close()
        assert not bad, bad
    finally: P.kill(); w.shutdown()
