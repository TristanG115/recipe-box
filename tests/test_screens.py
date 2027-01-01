"""Clicks through the real screens in a real browser: Edge on Windows, Chrome elsewhere."""
import json, os, re, subprocess, sys, time, urllib.request, pytest
pw = pytest.importorskip('playwright.sync_api')
HERE = os.path.dirname(os.path.abspath(__file__)); PORT = int(os.environ.get('RECIPEBOX_TEST_PORT') or 8741); URL = f'http://127.0.0.1:{PORT}/'

@pytest.fixture(scope='module')
def page(tmp_path_factory):
    d = tmp_path_factory.mktemp('screens'); old = d / 'old drive'; old.mkdir()
    (old / 'stew.txt').write_text('Beef Stew\n\nServes 6\n\n2 lbs beef, cubed\n1/2 cup flour\n1 tsp salt\n4 cups broth\n\nCoat the beef in flour and brown it.\n\nAdd broth and simmer 2 hours.\n')
    env = {**os.environ, **({'RECIPEBOX_BROWSER': __import__('shutil').which('google-chrome') or ''} if sys.platform != 'win32' else {}), 'RECIPEBOX_DATA': str(d / 'data'), 'RECIPEBOX_NOWINDOW': '1', 'RECIPEBOX_PORT': str(PORT), 'RECIPEBOX_ROOTS': str(old), 'RECIPEBOX_CLOUDS': str(d), 'RECIPEBOX_UPDATE_API': 'http://127.0.0.1:1/', 'RECIPEBOX_FOOD_API': 'http://127.0.0.1:1/'}
    p = subprocess.Popen([sys.executable, os.path.join(HERE, '..', 'app', 'app.py')], env=env)
    for _ in range(60):
        try: urllib.request.urlopen(URL + 'hello', timeout=1); break
        except OSError: time.sleep(.5)
    errors = []
    with pw.sync_playwright() as w:
        b = w.firefox.launch() if os.environ.get('RECIPEBOX_TEST_IN') == 'firefox' else w.chromium.launch(channel='msedge' if sys.platform == 'win32' else 'chrome'); g = b.new_page(viewport={'width': 1440, 'height': 900}); g.set_default_timeout(15000)
        g.on('pageerror', lambda e: errors.append(str(e))); g.goto(URL); g.wait_for_selector('#ap2, .tip'); g.evaluate("$('#ap2')?.click()"); g.wait_for_selector('.tip'); g.evaluate("keepOpt({me:'Ann'})")
        yield g
        g.wait_for_timeout(300); seen = list(errors); b.close()      # Firefox also reports what was still loading when the window closes
    p.kill(); assert not seen, seen
def api(path, b={}):
    try: return json.load(urllib.request.urlopen(urllib.request.Request(URL + 'api/' + path, json.dumps(b).encode(), {'Content-Type': 'application/json'})))
    except urllib.error.HTTPError as e: raise AssertionError(f'{path}: {e.code} {e.read().decode()}') from None      # what the app said, not only the number
def home(g):
    if not g.locator('#ls').count(): g.locator('#se, [data-go=home]').first.click()
    g.wait_for_selector('#ls')
def change(g, title=''):
    """A recipe opens to be read. Change is one button further."""
    g.locator(f'.r:has-text("{title}") .n' if title else '.r .n').first.click(); g.wait_for_selector('.rs'); g.click('#re'); g.wait_for_selector('#ings')
def more(g, item, title=''):
    """What can be done with a recipe, beside the list: three buttons, and the rest under More."""
    n = g.locator(f'.r:has-text("{title}") .n' if title else '.r .n').first; n.click(); g.wait_for_selector('#ls .n[aria-current]'); b = {'Follow along': '#rf', 'I made this': '#ri'}.get(item)
    if b: g.click(b)
    else: g.click('#rm'); g.click(f'#menu >> text={item}')
def look(g, **o): g.evaluate('async o=>{await keepOpt(o);await home()}', o); g.wait_for_selector('#ls')
def group(g, k): g.click('[data-go=help]'); g.click(f'[data-sg={k}]')

def test_tour(page):
    g = page; g.wait_for_selector('.tip'); assert 'Step 1 of' in g.inner_text('.tip'); n = int(re.search(r'of (\d+)', g.inner_text('.tip'))[1])
    for k in range(n):
        g.wait_for_function(f"document.querySelector('.tip')?.innerText.includes('Step {k + 1} of')"); t = g.locator('.tip').bounding_box(); assert t['x'] >= 0 and t['y'] >= 0 and t['x'] + t['width'] <= 1441 and t['y'] + t['height'] <= 901
        if k == 3: g.click('#tb1'); g.wait_for_function("document.querySelector('.tip').innerText.includes('Step 3 of')"); g.click('#tn'); g.wait_for_function("document.querySelector('.tip').innerText.includes('Step 4 of')")
        g.click('#tn')
    g.wait_for_selector('#tour', state='hidden'); assert api('recipes') == []

def test_write_a_recipe(page):
    g = page; g.click('[data-way=new]'); g.fill('.title', 'Sugar Cookies'); assert g.locator('[data-x]:checked').count() == 1          # only calories
    for n, x in enumerate(('2 cups flour', '1 cup sugar', '1 cup butter')):
        if n: g.click('#ai')
        g.fill(f'.ing[data-n="{n}"] [data-c=item]', x); g.locator(f'.ing[data-n="{n}"] [data-c=item]').blur(); g.wait_for_function(f"cur.ingredients[{n}].unit==='cup'")
    g.fill('#steps textarea', 'Mix the flour, sugar and butter. Bake.'); assert g.inner_text('.uses').startswith('Uses')
    g.check('[data-x=servings]'); g.fill('[data-f=servings]', '24 cookies'); g.wait_for_function("document.querySelector('#calb').innerText.includes('calories per cookie')")
    g.check('[data-x=type]'); g.fill('#c1 input', 'deserts'); g.keyboard.press('Tab'); assert g.input_value('#c1 input') == 'Dessert'
    g.check('[data-x=intro]'); g.fill('[data-f=intro]', 'Soften the butter first.'); g.wait_for_function("document.querySelector('#saved').textContent==='Saved'")
    r = api('recipes')[0]; assert (r['title'], r['category'], r['intro'], len(r['ingredients'])) == ('Sugar Cookies', 'Dessert', 'Soften the butter first.', 3) and r['est']['each'] == round((250 * 3.64 + 200 * 3.87 + 227 * 7.17) / 24)

def test_change_calories(page):
    g = page; g.click('#cw1'); g.fill('[data-r1="1"]', '100'); g.click('#cds'); g.wait_for_function("cur.est&&cur.est.rows[1].kcal===100"); g.click('#cw1'); g.fill('#cma', '150'); g.click('#cds'); g.wait_for_function("document.querySelector('#calb').innerText.includes('150 calories')")
    g.click('#cw1'); g.fill('#cma', ''); g.click('#cds'); g.wait_for_function("document.querySelector('#calb').innerText.includes('About')")

@pytest.mark.parametrize('style', ['classic', 'cookbook', 'card', 'large', 'gingham', 'hand'])
def test_every_page_fits(page, style):
    g = page
    if not g.locator('.stage').count(): g.click('#tp')
    g.click(f'[data-s={style}]')
    for z in ('letter', 'half', 'card46', 'card35'):
        g.click(f'[data-z={z}]'); assert 'do not fit' not in g.inner_text('#fit')
        assert g.evaluate("[...document.querySelectorAll('.stage .in')].every(e=>e.scrollHeight<=e.clientHeight+1&&e.scrollWidth<=e.clientWidth+1)")
    t = g.inner_text('.stage'); assert 'Soften the butter first.' in t and 'calories per cookie' in t

def test_double_and_print(page):
    g = page; g.click('[data-z=letter]'); g.check('#nu'); g.click('#mu [data-m="2"]'); assert '4 cups' in g.inner_text('.stage .il') and 'Makes 48 cookies' in g.inner_text('.stage'); g.click('#mu [data-m="1"]')
    g.evaluate('window.print=()=>{window.printed=document.querySelector("#print").innerText}'); g.click('#pr'); g.wait_for_function('window.printed'); assert 'Sugar Cookies' in g.evaluate('window.printed')

def test_history_and_score(page):
    g = page; home(g); more(g, 'I made this'); g.click('[data-s5="3"]'); g.fill('#s5n', 'A bit flat'); g.click('#s5k'); g.wait_for_selector('.r .st5:has-text("3")')
    change(g); g.fill('.ing[data-n="0"] [data-c=amount]', '2 1/4'); g.wait_for_selector('#wy'); g.fill('#wy', 'They spread too much'); g.wait_for_timeout(900)
    assert not g.locator('text=I made this').count(); g.click('#se'); g.wait_for_selector('#ls'); more(g, 'I made this'); g.click('[data-s5="5"]'); g.click('#s5k'); g.wait_for_selector('.r .st5:has-text("5")'); more(g, 'See its history'); g.wait_for_selector('.ent')
    t = g.inner_text('main'); assert 'They spread too much' in t and 'A bit flat' in t and '2 1/4 cups' in t; v = g.locator('.vs').all_inner_texts(); assert v[0].startswith('★ 5') and v[1].startswith('★ 3')

def test_filters(page):
    g = page; api('save', {'title': 'Plain Rice', 'ingredients': [{'amount': '1', 'unit': 'cup', 'item': 'rice'}], 'steps': ['Boil.'], 'time': '20 minutes'}); home(g); g.evaluate('home()'); g.wait_for_selector('.r:has-text("Plain Rice")'); g.click('#ff')
    names = lambda: [x.split('★')[0].strip() for x in g.locator('.nm').all_inner_texts()]
    g.select_option('[data-s1=stars]', '5'); assert len(names()) == 1 and names()[0].startswith('Sugar'); g.click('#fcl'); g.select_option('[data-s1=stars]', 'never'); assert names() == ['Plain Rice']; g.click('#fcl')
    g.select_option('[data-s1=time]', '30'); assert names() == ['Plain Rice']; g.click('#fcl'); g.click('#ff')

def test_find_old_recipes(page):
    g = page; g.click('#add'); g.click('[data-way=find]'); g.click('#st'); g.wait_for_selector('.fr:has-text("Beef Stew")'); g.click('.fr [data-a=preview]'); g.wait_for_selector('.cmp .got [data-k=title]'); assert g.input_value('.cmp .got [data-k=title]') == 'Beef Stew'; g.wait_for_function("document.querySelector('.cmp .orig iframe')?.contentDocument?.body?.innerText.includes('Beef Stew')"); g.click('#pa'); g.wait_for_function("document.querySelector('#tb').innerText.includes('Accepted (1)')")
    g.keyboard.press('Escape'); home(g); g.wait_for_selector('.r:has-text("Beef Stew")')

def test_it_shows_how_much_is_left_to_look_at(page):
    g = page; base = {'running': True, 'step': 'list', 'seen': 412345, 'files': 0, 'left': 0, 'secs': 0, 'part': .07, 'closed': [], 'unreadable': 0, 'already': 0, 'where': 'C:\\Old', 'total': 0, 'found': []}; now = [base]
    g.route('**/api/scan', lambda r: r.fulfill(json=now[0])); g.evaluate('results()'); g.wait_for_selector('#ps >> text=412,345 so far'); bar = lambda: g.evaluate("document.querySelector('#ps progress').value"); assert bar() == .07 and 'Step 1 of 2' in g.inner_text('#ps')
    now[0] = {**base, 'step': 'read', 'files': 9000, 'left': 88529, 'secs': 149, 'part': .45}; g.wait_for_selector('#ps >> text=88,529 files left'); t = g.inner_text('#ps'); assert 'Step 2 of 2' in t and 'about 2 minutes' in t and bar() == .45
    now[0] = {**base, 'step': 'read', 'files': 9000, 'left': 20, 'secs': 9, 'part': .99}; g.wait_for_selector('#ps >> text=less than a minute')
    now[0] = {**base, 'running': False, 'step': 'read', 'part': 1, 'closed': ['D:\\Users\\Joe']}; g.wait_for_selector('#ps >> text=D:\\Users\\Joe'); t = g.inner_text('#ps'); assert 'double-click' in t and 'Continue' in t and g.locator('#ps progress').count() == 0
    asked = []; g.route('**/api/show', lambda r: (asked.append(r.request.post_data_json), r.fulfill(json={}))); g.click('#ps [data-closed]'); g.wait_for_timeout(200); assert asked == [{'what': 'closed', 'n': 0}]
    g.unroute('**/api/scan'); g.unroute('**/api/show'); home(g)
def test_an_old_cookbook_is_named_in_plain_words(page):
    g = page; f = {'id': 0, 'type': 'recipe', 'title': 'Barley Soup', 'path': 'D:\\RP\\INGRED.RP', 'file': 'INGRED.RP', 'folder': 'D:\\RP', 'status': 'new', 'sure': True, 'recipe': None}
    g.route('**/api/scan', lambda r: r.fulfill(json={'running': False, 'step': 'read', 'seen': 6, 'files': 0, 'left': 0, 'secs': 0, 'part': 1, 'closed': [], 'unreadable': 0, 'already': 0, 'where': '', 'total': 1, 'found': [f]})); g.evaluate('results()'); g.wait_for_selector('#rc >> text=Barley Soup'); t = g.inner_text('#rc')
    assert 'From The Recipe Processor' in t and 'INGRED' not in t, t; g.unroute('**/api/scan'); home(g)
def test_switches_beside_a_recipe_have_room(page):
    g = page; change(g); assert g.evaluate("[...document.querySelectorAll('#xp .sw')].every((e,i,a)=>e.offsetWidth>200&&e.scrollHeight<=e.offsetHeight+1&&(!i||e.getBoundingClientRect().top>=a[i-1].getBoundingClientRect().bottom-1))"); home(g)
def test_filter_by_where_it_came_from(page):
    g = page
    for t, w in (('Pin Pie', 'https://www.pinterest.com/pin/12345678/'), ('Tok Tacos', 'https://www.tiktok.com/@a/video/7'), ('Site Stew', 'https://www.foods.example.com/stew')): api('save', {'title': t, 'web': w, 'ingredients': [{'amount': '1', 'unit': 'cup', 'item': 'milk'}], 'steps': ['Stir.']})
    home(g); g.evaluate('home()'); g.wait_for_selector('text=Pin Pie')
    if g.locator('#flt').is_hidden(): g.click('#ff')
    names = lambda: g.evaluate("[...document.querySelectorAll('.r .nm')].map(e=>e.firstChild.data.trim())"); see = lambda v: (g.select_option('[data-s1=from]', v), names())[1]
    assert see('posts') == ['Pin Pie', 'Tok Tacos'] and see('sites') == ['Site Stew'] and see('links') == ['Pin Pie', 'Site Stew', 'Tok Tacos'] and see('Pinterest') == ['Pin Pie'] and 'Pin Pie' not in see('own') and see('foods.example.com') == ['Site Stew']
    g.click('#fcl'); g.fill('#q', 'tiktok'); assert names() == ['Tok Tacos']; g.fill('#q', '')
def test_feedback_shows_what_is_sent(page):
    g = page; group(g, 'help'); g.click('.fbk >> visible=true'); g.wait_for_selector('#fi2'); g.click('#dlg summary'); assert 'Screen: Settings' in g.inner_text('#dlg pre'); g.fill('#ft2', 'Hi'); g.click('#fg'); g.wait_for_function("!document.querySelector('#dlg').open")
    note = g.evaluate("api('feedback',{text:'x',info:'I',image:''}).then(r=>r.folder)"); d = os.path.dirname(note); n = sorted(os.listdir(d))[0]
    with open(os.path.join(d, n, 'note.txt'), encoding='utf-8') as f: assert 'Window:' in f.read()
    with open(os.path.join(d, n, 'picture.png'), 'rb') as f: assert f.read(2) == b'\xff\xd8'
def test_a_join_that_cannot_reach_the_server_is_reported(page):
    """The program is blocked and the page is not: the reason shows, and the page sends it, without the invitation."""
    g = page; s = __import__('socket').socket(); s.bind(('127.0.0.1', 0)); to = f'http://127.0.0.1:{s.getsockname()[1]}'; s.close(); got = []      # nobody answers there
    g.route('**/feedback', lambda r: r.continue_() if '/api/' in r.request.url else (got.append(r.request.post_data), r.fulfill(body='{}')))
    g.evaluate(f"joinDialog(()=>{{}},'{to}/join/SecretSecret_123')"); g.fill('#mn', 'David'); g.click('#jn'); g.wait_for_selector('#de:has-text("connection was closed")'); g.wait_for_selector('#de:has-text("has been told")', timeout=40000)
    n = json.loads(got[0]); assert len(got) == 1 and 'Connection: ' in n['text'] and 'Secret' not in got[0] and 'David' not in got[0]
    g.click('#jx'); g.unroute('**/feedback')
def test_feedback_has_what_it_takes_to_fix_it(page):
    """The buttons and where it went wrong, but never the name of a recipe unless that recipe is sent, and nothing that was typed."""
    g = page; g.evaluate("api('save',{title:'Hidden Pie',ingredients:[{amount:'1',unit:'cup',item:'flour'}],steps:['Bake.']}).then(()=>home())"); change(g, 'Hidden Pie'); g.evaluate("guard(()=>api('nothing-here'))()"); g.wait_for_function('troubles.some(t=>t.asked)')
    g.click('.fbk >> visible=true'); g.wait_for_selector('#ft2'); g.click('#fs2'); assert g.locator('.fbd').is_visible(); t = g.locator('.fbd').text_content(); assert '(asked for nothing-here)' in t and 'app.js:' in t and 'app.py:' in t and 'The recipe that was open' in t and 'flour' in t
    g.uncheck('#fr2'); t = g.locator('.fbd').text_content(); assert 'flour' not in t and 'Hidden Pie' not in t.split('Pressed before this')[1]
    g.click('[data-k=idea]'); assert g.is_hidden('#fo2') and g.is_visible('#fe2'); g.click('[data-k=other]'); assert g.is_hidden('#fe2'); g.click('[data-k=wrong]')
    g.fill('#ft2', 'It broke'); g.fill('#fe2', 'It should work'); g.select_option('#fo2', 'Sometimes'); g.fill('#fa2', 'not an address'); g.click('#fg'); g.wait_for_selector('#toast:has-text("does not look right")'); g.fill('#fa2', 'ann@example.com')
    g.evaluate("()=>{window.api2=api;api=(p,q)=>p==='feedback'?(window.sentNote=q,Promise.resolve({sent:true})):api2(p,q)}"); g.click('#fg'); g.wait_for_function("window.sentNote&&!document.querySelector('#dlg').open"); q = g.evaluate('sentNote'); g.evaluate('api=api2;0')
    assert q['text'] == 'It broke\n\nWhat should have happened?\nIt should work\n\nDoes it happen every time? Sometimes' and (q['kind'], q['reply']) == ('wrong', 'ann@example.com') and q['no'] in q['details'] and 'flour' not in q['details']
    g.evaluate("localStorage.removeItem('recipe-box-answer-to');flush().then(()=>home())"); g.wait_for_selector('#ls')
def test_feedback_says_why_it_waits(page):
    """Only a note that nobody answered waits for the internet."""
    g = page; group(g, 'help')
    for r, want in (({'offline': True}, 'when the internet is back'), ({'offline': False}, 'could not be sent now'), ({'offline': False, 'why': 'RESEND_KEY is missing'}, 'RESEND_KEY is missing')):
        g.evaluate("r=>{window.api1=window.api1||api;api=(p,q)=>p==='feedback'?Promise.resolve({sent:false,can:true,...r}):api1(p,q)}", r); g.click('.fbk >> visible=true'); g.fill('#ft2', 'Hi'); g.click('#fg'); g.wait_for_function("w=>document.querySelector('#toast').textContent.includes(w)", arg=want)
        assert 'internet' in g.inner_text('#toast') or not r['offline']; assert r['offline'] or 'internet' not in g.inner_text('#toast')
    g.evaluate('api=api1;0'); home(g)
def test_the_start_code_is_not_lost(page):
    g = page; g.evaluate("createServer(()=>{})"); g.wait_for_selector('#sc1'); code = g.input_value('#sc1'); assert len(code) == 28
    with g.expect_download() as d: g.click('#scs')
    with open(d.value.path(), encoding='utf-8') as f: assert code in f.read()
    g.fill('#su', 'https://a.example.dev'); g.click('#dlg h2'); g.click('#cb'); g.click('#cx'); g.evaluate("createServer(()=>{})"); g.wait_for_selector('text=same code as last time'); assert g.input_value('#sc1') == code and g.input_value('#su') == 'https://a.example.dev'
    g.evaluate("api('family/code',{code:''})"); g.evaluate("codeDialog('abc','https://a.example.dev')"); assert g.input_value('#sc1') == 'abc'; g.click('#cx')
def test_cooking_view_and_larger_words(page):
    g = page; more(g, 'Follow along', 'Sugar'); g.click('[data-t=i0]'); assert g.locator('.cb .off').count() == 1; g.click('#cx'); g.wait_for_selector('#ls')
    g.click('[data-go=help]'); g.click('[data-v="1.5"]'); home(g); assert g.evaluate('document.documentElement.scrollWidth<=innerWidth+1'); change(g); assert g.evaluate("document.querySelector('.ing [data-c=item]').offsetWidth>120")
    home(g); g.click('[data-go=help]'); g.click('[data-v="1"]'); home(g)

def test_family_in_a_shared_folder(page):
    g = page; g.click('[data-go=fam]'); g.click('#fc'); g.click('[data-k=folder]'); g.fill('#mn', ''); g.click('#cg'); g.wait_for_function("document.querySelector('#de').innerText.includes('your own name')")
    g.fill('#mn', 'Ann'); g.fill('#fn1', 'Bakers'); g.click('#cg'); g.wait_for_selector('#fo'); g.click('#ix'); g.wait_for_selector('.famc h3:has-text("Bakers")'); g.click('[data-do=people]'); g.wait_for_selector('.where:has-text("Ann")'); g.click('#px')
    home(g); g.wait_for_function("fam.recipes.some(r=>r.title==='Beef Stew')"); more(g, 'from Bakers', 'Beef Stew'); g.click('#sy'); g.wait_for_function("fam.families[0].trash.length===1")
    group(g, 'family'); g.click('[data-do=more]'); g.click('#menu >> text=Deleted'); g.click('[data-b]'); g.wait_for_selector('text=Nothing is in the trash'); g.click('#px'); home(g)
def test_invitation_link_opens_the_join_window(page):
    g = page; link = 'https://family.example.dev/join/abcdefghijklmnop'; g.goto('about:blank'); g.goto(URL + '#invite=' + link); g.wait_for_selector('#fl1'); assert g.input_value('#fl1') == link and 'family.example.dev' in g.inner_text('#jh') and '#' not in g.url; g.click('#jx')
    g.goto('about:blank'); g.goto(URL + '#invite=javascript:alert(1)'); g.wait_for_selector('#add'); assert not g.locator('#fl1').count()

def test_the_way_out(page):
    g = page; home(g); g.click('#add'); g.click('[data-way=new]'); assert not g.locator('header [data-go=home]').count() and g.locator('.flow button').all_inner_texts() == ['Print', 'Save and exit']
    g.fill('#steps textarea', 'Stir.'); g.click('#se'); assert g.locator('.title').count() == 1 and 'name' in g.inner_text('#toast')                                     # asks for a name first
    g.fill('.title', 'Quick Stir'); g.click('#tp'); g.wait_for_selector('.stage .pg'); g.click('#tw'); assert g.input_value('.title') == 'Quick Stir'; g.click('#se'); g.wait_for_selector('.r:has-text("Quick Stir")')
    g.click('#rm'); assert g.evaluate("[...document.querySelectorAll('#menu button')].slice(1).every(e=>getComputedStyle(e).borderTopWidth!=='0px')"); g.keyboard.press('Escape')

def test_pictures(page, tmp_path):
    g = page; d = g.evaluate("(()=>{const c=document.createElement('canvas');c.width=2400;c.height=1600;const x=c.getContext('2d');x.fillStyle='#b5651d';x.fillRect(0,0,2400,1600);x.fillStyle='#fff';x.fillRect(900,500,600,600);return c.toDataURL('image/png').split(',')[1]})()"); f = tmp_path / 'soup.png'; f.write_bytes(__import__('base64').b64decode(d))
    home(g); change(g, 'Quick Stir'); g.check('[data-x=pics]'); g.set_input_files('#pf1', str(f)); g.wait_for_selector('.pix img'); g.wait_for_function("document.querySelector('.pix img').naturalWidth===1400")
    g.click('#tp'); g.wait_for_selector('.stage .px img'); assert 'do not fit' not in g.inner_text('#fit'); g.uncheck('#ppr'); g.wait_for_function("!document.querySelector('.stage .px')"); g.click('#se'); g.wait_for_selector('.r img.th')
    r = next(x for x in api('recipes') if x['title'] == 'Quick Stir'); assert len(r['pics']) == 1 and r['pics'][0]['print'] is False
    (tmp_path / 'no.png').write_text('not a picture'); change(g, 'Quick Stir'); g.set_input_files('#pf1', str(tmp_path / 'no.png')); g.wait_for_function("document.querySelector('#toast').innerText.includes('not a picture')"); home(g)

def test_move_the_recipes(page, tmp_path):
    g = page; before = sorted((r['id'], r['title']) for r in api('recipes')); new = tmp_path / 'Flash drive'; new.mkdir(); old = api('settings')['folder']; group(g, 'backups')
    g.click('#mv1'); g.wait_for_selector('.fold [data-p]'); g.evaluate("p=>{const b=document.querySelector('.fold [data-p]');b.dataset.p=p}", str(tmp_path)); g.click('.fold [data-p]'); g.click('.fold >> text=Flash drive'); g.click('#fy:not([disabled])'); g.click('#sy')
    g.wait_for_function("document.querySelector('#toast').innerText.includes('were moved')"); assert api('settings')['folder'] == str(new / 'Recipe Box') and not os.path.exists(old) and sorted((r['id'], r['title']) for r in api('recipes')) == before
    home(g); g.wait_for_selector('.r img.th'); g.wait_for_function("document.querySelector('.r img.th').naturalWidth>0")

def test_a_folder_is_chosen_only_once_it_is_open(page, tmp_path):
    """Opening a folder and pressing the button at once must not use the folder that was there before."""
    g = page; (tmp_path / 'Inside').mkdir(); group(g, 'backups'); g.click('#mv1'); g.wait_for_selector('.fold [data-p]'); g.evaluate("p=>{const b=document.querySelector('.fold [data-p]');b.dataset.p=p}", str(tmp_path)); g.click('.fold [data-p]'); g.wait_for_selector('.fold >> text=Inside')
    assert g.evaluate("(()=>{const y=$('#fy'),was=y.disabled;[...document.querySelectorAll('.fold [data-p]')].find(b=>b.textContent==='Inside').click();return[was,y.disabled,$('#fnw').disabled]})()") == [False, True, True]
    g.wait_for_selector('#fy:not([disabled])'); assert g.inner_text('#fp') == str(tmp_path / 'Inside')
    g.evaluate("p=>{const b=document.querySelector('.fold [data-p]');b.dataset.p=p}", str(tmp_path / 'gone')); g.click('.fold [data-p]'); g.wait_for_selector('#fy:not([disabled])'); g.click('#fx')      # a folder that cannot be opened leaves the one that is

def test_cookbook_prints_only_what_changed(page):
    g = page; I = [{'amount': '1', 'unit': 'cup', 'item': 'milk'}]; mk = lambda t, c, **k: api('save', {'title': t, 'category': c, 'ingredients': I, 'steps': ['Stir.'], **k})
    a = mk('Zucchini Bread', 'Bread'); mk('Apple Cake', 'Dessert'); mk('Bean Soup', 'Soup'); home(g); g.click('[data-go=book]'); g.click('#bn1'); g.fill('#kn', 'For Pat'); g.click('[data-md=pick]'); g.wait_for_selector('[data-ki]')
    for t in ('Zucchini Bread', 'Apple Cake', 'Bean Soup'): g.check(f'.pickg label:has-text("{t}") input')
    g.evaluate('window.print=()=>{window.printed=[...document.querySelectorAll("#print>*")].map(e=>{const w=document.createTreeWalker(e,4),o=[];while(w.nextNode())o.push(w.currentNode.data.trim());return o.filter(Boolean).join("\\n")})}')
    def go(yes=True):
        g.evaluate('window.printed=null'); g.click('#kp'); g.wait_for_function('window.printed'); g.click('#kyes' if yes else '#kno'); g.wait_for_timeout(400); return g.evaluate('window.printed')
    first = go(False); assert len(first) == 5 and 'Family Recipes' in first[0] and [x for x in first[1].split('\n') if x in ('Bread', 'Dessert', 'Soup')] == ['Bread', 'Dessert', 'Soup']
    assert len(go()) == 5; g.wait_for_function("document.querySelector('#kp').disabled")                                             # nothing left to print
    lines = lambda t: dict(zip(*[iter([x for x in t.split('\n') if x.strip() and x not in ('Contents', 'Bread', 'Dessert', 'Soup')])] * 2)); assert lines(first[1]) == {'Zucchini Bread': '1', 'Apple Cake': '2', 'Bean Soup': '3'}
    # one changes and grows, one is added before the others by type, and one leaves
    api('save', {**next(r for r in api('recipes') if r['id'] == a['id']), 'steps': ['Stir well for a long time. ' * 40] * 9, 'session': 'another day'}); mk('Almond Buns', 'Bread'); g.click('#kx'); g.wait_for_selector('.r:has-text("For Pat")'); assert '1 changed' in g.inner_text('.r'); g.click('.r >> text=Open')
    g.check('.pickg label:has-text("Almond Buns") input'); g.uncheck('.pickg label:has-text("Bean Soup") input'); p = go(); slip = p[0].replace('\n', ' ')
    assert 'How to update this book' in slip and 'Zucchini Bread' in slip and '1, 1b' in slip and 'Bean Soup' in slip and 'Apple' not in ' '.join([p[0], *p[2:]]) and lines(p[1]) == {'Almond Buns': '4', 'Zucchini Bread': '1', 'Apple Cake': '2'}
    assert any('\n1b' in x or x.strip().startswith('1b') or '1b\n' in x for x in p[2:]); b = api('books')[0]; assert {v['no'] for v in b['sent'].values()} == {1, 2, 4} and b['next'] == 5
    # history and both sides
    g.check('[data-kp=story]'); g.check('#k2'); g.wait_for_function("document.querySelector('#kw').innerText.includes('Look different now')"); p = go(); assert len(p) % 2 == 0 and any('The story of Zucchini Bread' in x for x in p)
    g.click('#kx'); g.wait_for_selector('.r'); home(g)

def test_a_slow_screen_never_covers_the_next_one(page):
    """Someone presses Cookbooks while the list is still loading, or the other way round."""
    late = "async([a,b,want])=>{const real=api;let n=0;api=async(p,q)=>{const wait=n++<3,r=await real(p,q);if(wait)await new Promise(k=>setTimeout(k,500));return r};try{const x=window.nav0[a]();await new Promise(k=>setTimeout(k,20));await window.nav0[b]();await x;return!!document.querySelector(want)}finally{api=real}}"
    page.evaluate('window.nav0=nav'); home(page)
    for a, b, want in (('home', 'book', '#bn1'), ('book', 'home', '#ls'), ('home', 'help', '#sc'), ('help', 'home', '#ls')): assert page.evaluate(late, [a, b, want]), (a, b)
def test_make_your_own_style(page, tmp_path):
    g = page; home(g); change(g); g.click('#tp'); g.click('.styles [data-s=garden]'); g.click('#ty'); g.fill('#tn', 'Ours'); g.click('#a1'); g.click('[data-dd=cupcake]'); g.wait_for_selector('.hnd.on')
    x = lambda: g.evaluate("(()=>{const r=document.querySelector('.hnd.on').getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]})()"); a = x(); g.mouse.move(*a); g.mouse.down(); g.mouse.move(a[0] - 60, a[1] - 90, steps=4); g.mouse.up(); b = x(); assert abs(a[0] - 60 - b[0]) < 3 and abs(a[1] - 90 - b[1]) < 3
    g.keyboard.press('ArrowRight'); assert x()[0] > b[0] + 2
    g.click('#a2'); r = g.locator('#dw').bounding_box(); g.mouse.move(r['x'] + 40, r['y'] + 40); g.mouse.down(); g.mouse.move(r['x'] + 200, r['y'] + 160, steps=6); g.mouse.up(); g.click('#dk'); g.wait_for_function("document.querySelectorAll('.hnd').length===2")
    f = tmp_path / 'art.png'; f.write_bytes(__import__('base64').b64decode(g.evaluate("(()=>{const c=document.createElement('canvas');c.width=300;c.height=150;const x=c.getContext('2d');x.fillStyle='#36c';x.fillRect(0,0,300,150);return c.toDataURL().split(',')[1]})()"))); g.set_input_files('#af', str(f)); g.wait_for_selector('.stage image'); g.check('#ib'); g.click('[data-tab=cover]'); g.wait_for_selector('.stage .cover'); assert not g.locator('.hnd').count()
    g.click('#tok'); g.wait_for_selector('.stage .pg'); assert g.locator('.styles .on:has-text("Ours")').count() == 1 and g.locator('.stage image').count() == 1; t = api('themes')[0]; assert [i['k'] for i in t['items']] == ['d', 's', 'p'] and t['base'] == 'garden' and t['items'][2]['a'] == 2 and t['items'][2]['blend']
    # a book notices when the design changes, and ours are untouched
    assert g.evaluate("(()=>{const id=themes[0].id,a=lookKey(id);STYLES[id].my.name='z';const b=lookKey(id);STYLES[id].my.name='Ours';return a!==b&&lookKey('garden')==='garden'&&!STYLES.garden.my})()")
    # nothing from a bad file reaches the page
    bad = g.evaluate("""JSON.stringify(cleanTheme({id:'x"><img>',name:'<b>',base:'__proto__',c:{t:'red;}'},f:{t:'zz'},items:[{k:'s',v:[{c:'"><script>',w:3,d:'M0 0L9 9"/><script>'}]},{k:'d',v:'constructor',x:'NaN'},{k:'p',v:'../x'}]}))"""); assert 'script' not in bad and 'red' not in bad and 'proto' not in bad and '../' not in bad and 'constructor' not in bad
    g.click('#ty'); g.wait_for_selector('#tdel'); g.click('#tdel'); g.click('#sy'); g.wait_for_selector('#tdel', state='detached'); assert api('themes') == []; home(g)

def test_follow_along_remembers_and_ends_with_a_score(page):
    g = page; api('save', {'title': 'Toast Points', 'ingredients': [{'amount': '2', 'unit': 'slice', 'item': 'bread'}], 'steps': ['Toast it.', 'Butter it.']}); home(g); g.evaluate('home()'); more(g, 'Follow along', 'Toast Points'); assert g.inner_text('#cmd') == 'I made this' and g.locator('.st.now').inner_text().strip().startswith('Step 1')
    g.click('[data-t=i0]'); g.click('[data-t=d0]'); assert g.locator('.st.now').inner_text().strip().startswith('Step 2'); g.reload(); g.wait_for_selector('#cc'); assert 'Toast Points' in g.inner_text('#ck'); g.click('#cc'); assert g.locator('.cb .off').count() == 2
    g.click('[data-t=d1]'); assert 'All done' in g.inner_text('#cf'); g.click('#cmd'); g.click('[data-s5="4"]'); g.click('#s5k'); g.wait_for_selector('.r:has-text("Toast Points") .st5'); assert 'Toast Points' not in g.inner_text('#ck')

def test_a_book_for_a_printer(page):
    g = page; home(g); g.click('[data-go=book]'); g.click('#bn1'); g.click('#by [data-s=garden]'); g.wait_for_timeout(700); g.click('#kbk'); g.click('[data-pk=soft]'); g.wait_for_selector('#de:has-text("at least 32")'); g.click('[data-pk=coil]'); g.wait_for_selector('#pko', timeout=120000); g.click('#kx1')
    d = os.path.join(os.environ['RECIPEBOX_DATA_TEST'] if 'RECIPEBOX_DATA_TEST' in os.environ else os.path.dirname(api('settings')['mine']), 'Books to print'); F = sorted(os.listdir(d)); assert [f.rsplit(' - ', 1)[1] for f in F] == ['cover.pdf', 'inside.pdf']
    size = lambda f: {tuple(float(x) for x in m.split()) for m in __import__('re').findall(r'/MediaBox\s*\[([^]]+)\]', open(os.path.join(d, f), 'rb').read().decode('latin-1'))}
    assert all(abs(b[2] - 630) < 1 and abs(b[3] - 810) < 1 for b in size(F[1])) and all(abs(b[2] - 1242) < 1 and abs(b[3] - 810) < 1 for b in size(F[0])); g.click('#kx'); home(g)

def test_times_in_directions(page):
    g = page; f = lambda t: [x['sec'] for x in g.evaluate('t=>findTimes(t)', t)]
    for t, w in {'Bake for 10 to 12 minutes at 350F.': [600], 'Rest 1 hour and 30 minutes, then stir 45 seconds.': [5400, 45], 'Simmer 1 1/2 hours.': [5400], 'Cook ½ hour': [1800], '45 Minuten backen, 2-3 Std. ruhen.': [2700, 7200], 'Cuire 25 minutes': [1500], 'Hornear 1 hora': [3600], '30分焼く': [1800], 'Выпекать 20 минут': [1200], 'Bake at 350F in a 9x13 pan. Add 2 eggs.': [], 'Microwave 2 min. Stir. Microwave 2 min.': [120]}.items(): assert f(t) == w, (t, f(t))

def test_search_looks_inside(page):
    g = page
    I = lambda *x: [{'amount': a, 'unit': u, 'item': i} for a, u, i in x]
    api('save', {'title': 'Potato Soup', 'ingredients': I(('6', '', 'potatoes'), ('1', 'cup', 'cream')), 'steps': ['Simmer.']}); api('save', {'title': 'Shepherd Pie', 'ingredients': I(('3', '', 'large potatoes, peeled'), ('1', 'pound', 'beef')), 'steps': ['Layer it.']}); api('save', {'title': 'Fish Supper', 'ingredients': I(('4', '', 'cod fillets')), 'steps': ['Fry.', 'Serve with potato chips.']}); api('save', {'title': 'Licorice Drops', 'ingredients': I(('1', 'cup', 'sugar')), 'steps': ['Boil.']})
    home(g); g.evaluate('home()'); names = lambda q: (g.fill('#q', q), g.evaluate("[...document.querySelectorAll('.r .nm')].map(e=>e.firstChild.data.trim())"))[1]
    for q in ('potato', 'Potatoes'): assert names(q) == ['Potato Soup', 'Shepherd Pie', 'Fish Supper'], q
    assert g.locator('.r .why').all_inner_texts() == ['Uses 3 large potatoes, peeled', 'In step 2'] and names('potato beef') == ['Shepherd Pie'] and names('rice') == ['Plain Rice', 'Licorice Drops']
    names('')

def test_a_pasted_recipe_leaves_the_emojis_behind(page):
    g = page; g.click('#add'); g.click('[data-way=new]'); g.click('#paste'); g.fill('#tx', '🍐 Pear Loaf 🤠\n\n1 cup flour 🌾\n2 pears 🍐\n\nMix it all 😋.\nBake for 30 minutes 🔥.\n'); g.click('#ok'); g.wait_for_selector('.title')
    g.wait_for_function("document.querySelector('.title')?.value"); assert g.input_value('.title') == 'Pear Loaf' and not g.evaluate("/\\p{Extended_Pictographic}/u.test(JSON.stringify(cur))"), g.evaluate('JSON.stringify(cur)')
    g.fill('.title', 'Pear Loaf 🍐'); g.click('#se'); g.wait_for_selector('.r:has-text("Pear Loaf 🍐")')          # typed by hand, so it stays

def test_the_shopping_list_says_what_to_buy(page):
    """Nobody buys a tablespoon of vanilla. Cups and spoons are left out; several eggs, cans and pounds of meat are not."""
    got = page.evaluate("""()=>{const was=shopList;shopList=[];putOn([['1','teaspoon','vanilla extract'],['3','','large eggs'],['1','','banana'],['3','','ripe bananas, mashed'],['1/2','','onion, chopped'],['1 1/2','','lemons'],['2','can','diced tomatoes'],['2','pound','chicken thighs'],['8','ounce','pasta'],['500','gram','flour'],['3','clove','garlic, minced'],['1/2','cup','butter, melted'],['2-3','','carrots'],['1','bunch','cilantro'],['','','salt to taste']].map(([amount,unit,item])=>({amount,unit,item})));const t=shopText();shopList=was;return t.split('\\n')}""")
    assert got == ['Vanilla extract', 'Large eggs (3)', 'Banana (4)', 'Onion', 'Lemons (2)', 'Tomatoes (2 cans)', 'Chicken thighs (2 pounds)', 'Pasta (8 ounces)', 'Flour', 'Garlic', 'Butter', 'Carrots (3)', 'Cilantro (1 bunch)', 'Salt']

def test_any_size_and_what_there_is(page):
    """One more button beside Half and Double. It takes a number of cookies, or what someone has of one thing."""
    g = page; api('save', {'title': 'Egg Cookies', 'servings': '24 cookies', 'ingredients': [{'amount': a, 'unit': u, 'item': i} for a, u, i in (('3', '', 'large eggs'), ('2 1/4', 'cup', 'flour'), ('1', 'cup', 'butter, softened'), ('1', 'teaspoon', 'vanilla'), ('250', 'gram', 'chocolate'), ('2-3', 'tablespoon', 'milk'), ('', '', 'salt'))], 'steps': ['Mix the eggs and flour.', 'Bake.']})
    home(g); g.evaluate('home()'); more(g, 'Follow along', 'Egg Cookies'); assert g.locator('#cm button').all_inner_texts() == ['Half', 'Regular', 'Double', 'Triple', 'Other']
    lines = lambda: [x.replace('\n', ' ').strip() for x in g.locator('.cb [data-t^=i]').all_inner_texts()]
    # only one egg
    g.click('#cm >> text=Other'); assert g.input_value('#zy') == '24' and g.locator('#zu').is_hidden(); g.fill('#zh', '1'); assert g.input_value('#zy') == '8' and '1/3 of the recipe. Makes 8 cookies' in g.inner_text('#zs'); g.click('#zk')
    assert lines() == ['1 large eggs', '3/4 cup flour', '1/3 cup butter, softened', '1/4 teaspoon vanilla', '83 grams chocolate', '2/3-1 tablespoons milk', 'salt'] and g.inner_text('#cm .on') == '1/3×' and '1/3 of the recipe' in g.inner_text('.pbar') and 'oven' in g.inner_text('.cb')
    g.reload(); more(g, 'Follow along', 'Egg Cookies'); assert 'Egg Cookies' in g.inner_text('.pbar')
    # another measure of the same kind, and a number of cookies
    g.click('#cm [data-m=other]'); g.select_option('#zi', label='Butter'); g.fill('#zh', '1'); g.select_option('#zu', 'stick'); assert 'Makes 12 cookies' in g.inner_text('#zs') and '1 1/2 eggs' in g.inner_text('#zs')
    g.click('#zk'); assert g.inner_text('#cm .on') == 'Half'                                                    # an ordinary size after all
    g.click('#cm [data-m=other]'); g.fill('#zy', 'x'); assert g.locator('#zk').is_disabled(); g.fill('#zy', '36'); assert '1 1/2 times the recipe. Makes 36' in g.inner_text('#zs'); g.keyboard.press('Enter'); assert lines()[1] == '3 1/3 cups flour'
    g.click('#cm [data-m="1"]'); assert lines()[0] == '3 large eggs'; g.click('#cx')
    # sums a kitchen can measure
    got = g.evaluate("""()=>[['1','cup',.37],['1','teaspoon',1/3],['1','tablespoon',.5],['2','cup',1/3],['1/4','cup',1/3],['5','gram',1/3],['1','pound',1/3],['1/2','teaspoon',1/4],['3','cup',1.25]].map(([a,u,m])=>{const x=measured(a,u,m);return x.amount+' '+x.unit})""")
    assert got == ['6 tablespoon', '1/4 teaspoon', '1 1/2 teaspoon', '2/3 cup', '1 1/2 tablespoon', '1 1/2 gram', '1/3 pound', '1/8 teaspoon', '3 3/4 cup']

def test_saying_thanks(page):
    g = page; home(g)
    for w in (1440, 1100, 1000, 700):                                                                                             # at the top right of the main pages, whatever the size of the window. Tristan wants it there: ask before moving it
        g.set_viewport_size({'width': w, 'height': 900})
        for at in ('home', 'shop', 'fam', 'help'):
            g.click(f'header [data-go={at}]'); g.wait_for_selector(f'header [data-go={at}][aria-current]'); c = g.evaluate("[...document.querySelectorAll('header.top .cof')].map(c=>{const b=c.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width,height:b.height,seen:c.checkVisibility({visibilityProperty:true}),href:c.getAttribute('href')}})")      # in one step, because the page may draw itself again between two
            x = c[0]; assert len(c) == 1 and x['seen'] and x['width'] > 0 and x['height'] > 0 and x['x'] > w / 2 and x['x'] + x['width'] <= w and x['y'] < 100 and x['href'] == 'https://ko-fi.com/tristang115', (w, at, c)
            assert g.evaluate("(()=>{const h=document.querySelector('header.top');return h.scrollWidth<=h.clientWidth&&(innerWidth<900||h.offsetHeight<90)})()"), (w, at)
    g.set_viewport_size({'width': 1440, 'height': 900}); home(g); look(g, tabsAt='side'); assert g.locator('header.rail .cof').is_visible(); look(g, tabsAt='top'); group(g, 'help'); g.wait_for_selector('h2:has-text("About Recipe Box")'); assert 'stays free' in g.inner_text('main')
    c = g.locator('main .cof'); assert c.inner_text() == 'Buy me a coffee' and c.get_attribute('href') == 'https://ko-fi.com/tristang115' and 'noopener' in c.get_attribute('rel')
    g.click('#add'); g.click('[data-way=new]'); g.wait_for_selector('.title'); assert not g.locator('.cof').count()                # never in the way of writing
    g.fill('.title', 'Room for every size'); g.click('#tp'); g.wait_for_selector('.side [data-m=other]')
    assert g.evaluate("(()=>{const o=document.querySelector('.side [data-m=other]').getBoundingClientRect(),s=document.querySelector('.side .seg').getBoundingClientRect();return o.width>30&&o.right<=s.right+1&&s.right<=innerWidth})()")
    home(g)

def test_long_directions_can_be_split(page):
    """A recipe from before, with everything in one step. It is offered on its own page, done only when asked, and can be undone."""
    from test_steps import CROCK, NOTE
    g = page; g.evaluate("([a,b])=>{open({...fresh(),title:'Crock Cabbage',ingredients:[{amount:'5',unit:'pound',item:'cabbage'}],steps:['Mix.']});cur.steps=[a,b];write()}", [CROCK, NOTE])
    g.wait_for_selector('#cuts button'); assert g.locator('.step').count() == 2 and 'very long' in g.inner_text('#cuts')
    g.click('#cuts button'); g.wait_for_function('cur.steps.length>3'); assert g.locator('#cuts button').count() == 0 and g.evaluate("cur.steps.join(' ')") == CROCK and g.input_value('[data-f=notes]') == NOTE
    g.click('#toast button'); g.wait_for_function('cur.steps.length===2'); assert g.evaluate('cur.steps') == [CROCK, NOTE] and not g.evaluate('cur.notes')
    g.fill('.step[data-n="0"] textarea', 'Mix it.'); assert g.locator('#cuts button').count() == 0; g.wait_for_function("document.querySelector('#saved').textContent==='Saved'&&cur.id"); g.evaluate("api('delete',{id:cur.id})")

def test_a_recipe_opens_to_be_read(page):
    g = page; api('save', {'title': 'Reading Rolls', 'servings': '12 rolls', 'time': '40 minutes', 'author': 'Rose', 'notes': 'Freeze well.', 'ingredients': [{'amount': '2', 'unit': 'cup', 'item': 'flour'}, {'amount': '1', 'unit': '', 'item': 'egg'}], 'steps': ['Mix it.', 'Bake it.']}); look(g, homeAs='cards')
    g.wait_for_selector('.r:has-text("Reading Rolls") .ix:has-text("2 cups flour")')                                                # no picture, so it looks like a card from a recipe box
    g.click('.r:has-text("Reading Rolls") .n'); g.wait_for_selector('.rs'); t = g.inner_text('.rs'); assert 'Makes 12 rolls' in t and 'By Rose' in t and 'Freeze well.' in t and not g.locator('.rs input').count()
    g.click('#rx [data-m="2"]'); assert '4 cups' in g.inner_text('.ril') and 'Makes 24 rolls' in g.inner_text('.fx')
    g.click('#rf'); assert '4 cups' in g.inner_text('.cb'); g.click('#cx'); g.wait_for_selector('.rs h1:has-text("Reading Rolls")')                 # back to where it was opened
    g.click('#rp'); g.wait_for_selector('.stage .pg'); assert '4 cups' in g.inner_text('.stage'); g.click('#tw'); g.wait_for_selector('.rs h1:has-text("Reading Rolls")')
    g.click('#rm'); assert not {'Print it', 'Change it', 'Follow along'} & set(g.locator('#menu button').all_inner_texts()); g.keyboard.press('Escape')
    g.click('#rs'); g.click('#kd1'); g.wait_for_function("document.querySelector('#shb').textContent==='Shopping list (2)'"); g.click('#shb'); g.wait_for_selector('.buyl >> text=Flour'); g.click('#kz1'); g.wait_for_function("document.querySelector('#shb').textContent==='Shopping list'"); look(g, homeAs='side')

def test_a_press_is_not_lost_when_the_list_is_drawn_again(page):
    """News from the family can arrive while a button is held down."""
    g = page; api('save', {'title': 'Pressed Pie', 'ingredients': [{'amount': '1', 'unit': 'cup', 'item': 'milk'}], 'steps': ['Stir.']}); look(g, homeAs='side'); g.click('.r:has-text("Pressed Pie") .n'); g.wait_for_selector('.rs h1:has-text("Pressed Pie")'); g.wait_for_timeout(300)
    g.focus('.r .n'); g.hover('#rf', position={'x': 20, 'y': 20}); g.mouse.down(); g.evaluate('homeQuiet()'); g.mouse.up(); g.wait_for_selector('#cm'); g.click('#cx'); g.wait_for_selector('#ls')
    api('save', {'title': 'Arrived Later', 'ingredients': [], 'steps': ['Stir.']}); g.evaluate('homeQuiet()'); g.wait_for_selector('.r:has-text("Arrived Later")')      # and it is drawn again once the button is let go

def test_nothing_moves_when_the_calories_arrive(page):
    """The calories come a moment after the recipe. The buttons below them stay where they are, or a press lands on the wrong one."""
    g = page; api('save', {'title': 'Slow Sums', 'ingredients': [{'amount': '3', 'unit': 'cup', 'item': 'milk'}], 'steps': ['Stir.']}); hold = []; look(g, homeAs='side'); g.route('**/api/calories', lambda r: hold.append(r) if 'Slow Sums' in (r.request.post_data or '') else r.continue_())
    where = lambda: g.evaluate("[$('#rf').getBoundingClientRect().y,$('.fx').innerText.trim()]"); g.evaluate("CALS.clear()"); g.click('.r:has-text("Slow Sums") .n'); g.wait_for_selector('.rs h1:has-text("Slow Sums")'); g.wait_for_timeout(300); a = where(); assert hold and a[1] == ''
    for r in hold: r.continue_()
    g.unroute('**/api/calories'); g.wait_for_selector('.fx:has-text("calories")'); b = where(); assert a[0] == b[0], (a, b)

def test_news_during_a_refresh_is_not_forgotten(page):
    """The list is being drawn from what it had just read, and something new comes in that moment."""
    g = page; hold = []; look(g, homeAs='side'); g.route('**/api/cooks', lambda r: hold.append(r)); g.evaluate('void homeQuiet()'); g.wait_for_timeout(300); assert hold
    api('save', {'title': 'Just In Time', 'ingredients': [], 'steps': ['Stir.']}); g.evaluate('homeQuiet()')
    for r in list(hold): r.continue_()
    g.unroute('**/api/cooks'); g.wait_for_selector('.r:has-text("Just In Time")')
    hold.clear(); g.route('**/api/cooks', lambda r: r.continue_() if hold else hold.append(r)); g.evaluate('void home()'); g.wait_for_timeout(300); assert hold                    # the first answer is slow, the second is not
    api('save', {'title': 'Newer Nuts', 'ingredients': [], 'steps': ['Stir.']}); g.evaluate('home()'); g.wait_for_selector('.r:has-text("Newer Nuts")'); hold[0].continue_(); g.wait_for_timeout(400); assert g.locator('.r:has-text("Newer Nuts")').count(); g.unroute('**/api/cooks')

def test_the_list_says_who_made_it_and_when(page):
    """Both looks on a computer: who made it and when, who changed it last and when, unless that is turned off."""
    g = page; i = api('save', {'title': 'Sunday Dumplings', 'author': 'Rose', 'made': '1962', 'updated': 'May 4, 2026', 'editors': [{'name': 'Bob', 'date': 'May 4, 2026'}], 'ingredients': [{'amount': '2', 'unit': 'cup', 'item': 'flour'}], 'steps': ['Mix.']})['id']; row = '#ls .r:has-text("Sunday Dumplings")'
    r = next(x for x in api('recipes') if x['id'] == i); last = f"Last changed by {r['editors'][-1]['name']}, {r['updated']}"
    for k in ('side', 'cards'):
        said = lambda: (g.wait_for_selector(row), g.locator(row + ' .who span').all_inner_texts())[1]
        look(g, homeAs=k, listWho=True, listChanged=True); assert said() == ['By Rose, Written down by Ann, 1962', last]
        assert g.evaluate("[...document.querySelectorAll('#ls .who span')].every(e=>e.scrollWidth<=e.clientWidth+1)")      # nothing is cut off
        look(g, listChanged=False); assert said() == ['By Rose, Written down by Ann, 1962']
        look(g, listWho=False, listChanged=True); assert said() == [last]
        look(g, listChanged=False); assert said() == []
    group(g, 'screen'); g.check('[data-opt=listWho]'); g.check('[data-opt=listChanged]'); g.wait_for_function("opt('listWho')&&opt('listChanged')"); home(g); g.wait_for_selector(row); assert said()[1] == last
    look(g, homeAs='side', listWho=True); api('delete', {'id': i}); look(g)

def test_types_to_press(page):
    g = page; look(g, homeAs='cards'); n = g.locator('.cards .r').count(); g.click('#tps >> text=Soup'); assert g.locator('.cards .nm').all_inner_texts() == ['Bean Soup'] and g.get_attribute('#tps >> text=Soup', 'aria-pressed') == 'true'; g.click('#tps >> text=All'); assert g.locator('.cards .r').count() == n; look(g, homeAs='side')

def test_the_shopping_list_and_cookbooks_can_be_hidden(page):
    """Not everyone uses them. Off means off everywhere, and nothing is lost."""
    g = page; g.evaluate("api('list',{items:[{t:'Milk',q:[],from:[],done:false}]})"); group(g, 'screen'); g.uncheck('[data-opt=useShop]'); g.wait_for_selector('#shb', state='detached'); g.uncheck('[data-opt=useBooks]'); g.wait_for_selector('[data-go=book]', state='detached'); home(g); assert not g.locator('[data-go=shop], [data-go=book]').count()
    g.wait_for_selector('.rs'); assert not g.locator('#rs').count(); look(g, homeAs='cards'); g.click('.r [data-m] >> nth=0'); assert 'hopping' not in g.inner_text('#menu'); g.keyboard.press('Escape'); look(g, homeAs='side')
    g.evaluate('tour()'); g.wait_for_selector('.tip'); assert not g.evaluate("TOUR.some(t=>/shop|book/.test(t[1]))"); g.click('#tk'); g.wait_for_selector('#tour', state='hidden')
    group(g, 'screen'); g.check('[data-opt=useShop]'); g.wait_for_selector('#shb'); g.check('[data-opt=useBooks]'); g.wait_for_selector('[data-go=book]'); g.click('#shb'); g.wait_for_selector('.buyl >> text=Milk'); g.click('#kz1'); home(g)

def test_settings_are_short(page):
    """One group at a time, and nothing about versions or paper sizes to choose."""
    g = page; home(g); g.click('[data-go=help]'); g.wait_for_selector('[data-gr]:visible'); assert g.locator('[data-gr]:visible').count() == 1 and g.locator('[data-sg]').all_inner_texts() == ['Screen', 'Family', 'On your phone', 'Adding recipes', 'Backups', 'Help']
    for k in ('screen', 'family', 'phone', 'adding', 'backups', 'help'): g.click(f'[data-sg={k}]'); assert g.locator('[data-gr]:visible').get_attribute('data-gr') == k and g.evaluate('document.documentElement.scrollWidth<=innerWidth')
    t = g.locator('main').text_content(); assert 'New versions arrive by themselves' in t and not re.search('paper size|earlier version|Food database key', t, re.I); home(g)

def test_look_for_a_new_version(page):
    g = page; home(g); group(g, 'help'); said = lambda t: g.wait_for_selector(f'#hus:has-text("{t}")'); new = {'current': '2.0.0', 'newer': '', 'notes': '', 'error': '', 'auto': False, 'ask': False, 'items': []}; asked = []
    g.click('#hu2'); said('Check the internet connection')                    # the tests have no way to GitHub
    def answer(r): asked.append(r.request.post_data_json); r.fulfill(json=new)
    g.route('**/api/update', answer); g.click('#hu2'); said('You are up to date. Version 2.0.0 is the newest.'); assert asked == [{'force': True}]      # it really looks, also when it looked an hour ago
    new.update(newer='99.0.0', items=['Something good.']); g.click('#hu2'); g.wait_for_selector('#dlg >> text=Something good.'); assert g.locator('#u1').is_visible() and not g.locator('#u3').is_visible(); g.click('#u2'); said('Version 99.0.0 is ready.')
    g.unroute('**/api/update'); g.route('**/api/update/store', lambda r: r.fulfill(json={})); g.evaluate('set.store=true'); g.click('#hu2'); said('The Microsoft Store is open'); g.unroute('**/api/update/store'); home(g)

def test_a_paper_size_can_be_saved_and_removed_where_it_is_used(page):
    g = page; home(g); change(g); g.click('#tp'); g.click('[data-z=custom]'); g.fill('#cw', '6'); g.locator('#cw').blur(); g.click('#sz'); g.fill('#dlg input', 'Big card'); g.keyboard.press('Enter'); g.wait_for_selector('[data-pp]:has-text("Big card")')
    g.click('#szx'); g.wait_for_selector('[data-pp]', state='detached'); assert api('settings')['papers'] == []; g.click('[data-z=letter]'); home(g)

def test_after_an_update_one_quiet_line(page):
    g = page; home(g); api('settings', {'seen': '1.25.0'}); g.reload(); g.wait_for_selector('#nwb'); assert 'Recipe Box has been updated.' in g.inner_text('#nwb') and 'just as they' not in g.inner_text('main') and not g.locator('#dlg[open]').count()
    g.click('[data-go=help]'); g.wait_for_selector('.sgn'); home(g); g.click('#nws'); g.wait_for_selector('.news li'); g.click('#nk'); g.wait_for_selector('#nwb', state='detached'); g.wait_for_timeout(300); assert api('settings')['seen'] == api('settings')['version']; g.reload(); g.wait_for_selector('#ls'); g.wait_for_timeout(500); assert not g.locator('#nwb').count()

def test_the_list_stays_beside_the_recipe(page):
    """How it starts: the list, the ingredients and the directions together, and pressing another recipe only changes the recipe."""
    g = page; g.set_viewport_size({'width': 1440, 'height': 900}); look(g); t = g.locator('#ls .n').first; assert t.get_attribute('aria-current') == 'true' and g.inner_text('.rs h1') == t.locator('.nm').inner_text()                       # never an empty half
    g.fill('#q', 'reading'); more(g, 'I made this', 'Reading Rolls'); g.keyboard.press('Escape'); assert g.input_value('#q') == 'reading' and g.locator('#ls .n[aria-current]').inner_text().startswith('Reading Rolls')                          # the search stays too
    a, b, c = (g.locator(x).bounding_box() for x in ('.lft', '.rl', '.rr')); assert a['x'] + a['width'] <= b['x'] and b['x'] + b['width'] <= c['x'] and abs(b['y'] - c['y']) < 2 and c['y'] < 900 and g.evaluate('document.documentElement.scrollHeight<=innerHeight+1')
    g.click('#rx [data-m="2"]'); assert '4 cups' in g.inner_text('.ril'); g.evaluate('homeQuiet()'); g.wait_for_timeout(300); assert '4 cups' in g.inner_text('.ril')            # news from the family does not undo the size
    g.click('#re'); g.wait_for_selector('#ings'); g.click('#se'); g.wait_for_selector('.rs h1:has-text("Reading Rolls")'); g.click('#rp'); g.wait_for_selector('.stage .pg'); g.click('#tw'); g.wait_for_selector('#ls .n[aria-current]:has-text("Reading Rolls")')
    g.click('#rm'); g.click('#menu .red >> nth=0'); g.wait_for_function("!all.some(r=>r.title==='Reading Rolls')"); g.wait_for_selector('#ls .n[aria-current]'); g.wait_for_selector('.rs h1'); g.click('#toast button'); g.wait_for_function("all.some(r=>r.title==='Reading Rolls')")   # the family may still have it

def test_tabs_and_recipes_can_be_set_another_way(page):
    g = page; home(g); assert g.locator('.top').count() and g.locator('.sbs').count(); group(g, 'screen'); g.click('[data-ch=tabsAt] >> text=left side'); g.wait_for_selector('.rail')
    for w, h in ((1440, 900), (911, 600)):
        g.set_viewport_size({'width': w, 'height': h})
        for k in ('home', 'shop', 'book', 'fam', 'help'):
            g.click(f'.rail [data-go={k}]'); g.wait_for_selector(f'.rail [data-go={k}][aria-current]'); g.wait_for_timeout(100); r, m = g.locator('.rail').bounding_box(), g.locator('main').bounding_box(); assert m['x'] >= r['x'] + r['width'] - 1 and g.evaluate('document.documentElement.scrollWidth<=innerWidth'), (w, k)
    g.set_viewport_size({'width': 1440, 'height': 900}); group(g, 'screen'); g.click('[data-ch=homeAs] >> text=Picture cards'); g.wait_for_selector('[data-ch=homeAs] .on:has-text("Picture cards")'); home(g); g.wait_for_selector('.rail'); g.click('.cards .n >> nth=0'); g.click('#rb'); g.wait_for_selector('.cards')
    g.set_viewport_size({'width': 600, 'height': 800}); g.wait_for_selector('.top'); assert not g.locator('.rail').count()                                                        # no room beside anything
    g.set_viewport_size({'width': 1440, 'height': 900}); g.wait_for_selector('.rail'); look(g, tabsAt='top', homeAs='side'); assert g.locator('.top').count() and g.locator('.sbs').count()

def test_the_square_for_the_authenticator(page, tmp_path):
    """The square holds the same key as the text beside it, and someone whose phone has no code can start again."""
    g = page; g.set_viewport_size({'width': 1200, 'height': 900}); g.evaluate("lockSetup({id:'x',name:'Us',admin:true,lock:false})"); g.wait_for_selector('.qr.scan svg'); k = g.input_value('#lk')
    assert re.fullmatch('[A-Z2-7]{32}', k) and g.evaluate('k=>lockLink(k)', k) == f'otpauth://totp/Recipe%20Box:My%20server?secret={k}&issuer=Recipe%20Box'
    assert g.evaluate("k=>$('.qr path').getAttribute('d')===qrPath(lockLink(k)).d", k) and 'Add one of type' in g.inner_text('#dlg'); shot = os.environ.get('SHOTS')
    if shot: g.locator('#dlg').screenshot(path=os.path.join(shot, 'first.png'))
    g.set_viewport_size({'width': 700, 'height': 800}); assert g.evaluate("$('#dlg').scrollWidth<=$('#dlg').clientWidth+1"); g.set_viewport_size({'width': 1200, 'height': 900}); g.click('#px')
    g.evaluate("adminLogin({id:'x',name:'Us',admin:true,lock:true})")
    if shot: g.locator('#dlg').screenshot(path=os.path.join(shot, 'login.png'))
    g.click('#an'); g.wait_for_selector('.qr.scan svg'); assert g.input_value('#lk') != k and 'Change ADMIN_TOTP to this key' in g.inner_text('#dlg')
    if shot: g.locator('#dlg').screenshot(path=os.path.join(shot, 'again.png')); open(os.path.join(shot, 'k'), 'w').write(k)
    g.click('#px'); g.evaluate("adminLogin({id:'x',name:'Us',admin:false,lock:true})"); assert not g.locator('#an').count(); g.click('#px')      # a phone cannot change the key
