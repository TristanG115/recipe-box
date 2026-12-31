"""Things that went wrong when the app was used the way a person would, on an ordinary laptop screen."""
import json, os, re, subprocess, sys, time, urllib.request, pytest
pw = pytest.importorskip('playwright.sync_api')
HERE = os.path.dirname(os.path.abspath(__file__)); PORT = 8743; URL = f'http://127.0.0.1:{PORT}/'
CAKE = {'title': 'Layer Cake', 'ingredients': [{'amount': a, 'unit': u, 'item': i} for a, u, i in (('', '', 'Cake:'), ('2', 'cup', 'flour'), ('1', 'cup', 'milk'), ('', '', 'Frosting:'), ('3', 'cup', 'powdered sugar'), ('2', 'tablespoon', 'milk'), ('1', '', '(14 oz) can cherries'), ('2', '', 'large onions, chopped'))], 'steps': ['Mix the flour and milk. Bake.', 'Beat the powdered sugar with the milk.', 'Top with cherries.']}

@pytest.fixture(scope='module')
def ctx(tmp_path_factory):
    d = tmp_path_factory.mktemp('everyday')
    env = {**os.environ, 'RECIPEBOX_DATA': str(d / 'data'), 'RECIPEBOX_NOWINDOW': '1', 'RECIPEBOX_PORT': str(PORT), 'RECIPEBOX_ROOTS': str(d), 'RECIPEBOX_CLOUDS': str(d), 'RECIPEBOX_UPDATE_API': 'http://127.0.0.1:1/', 'RECIPEBOX_FOOD_API': 'http://127.0.0.1:1/', 'RECIPEBOX_FEEDBACK_AT': 'http://127.0.0.1:1/'}
    p = subprocess.Popen([sys.executable, os.path.join(HERE, '..', 'app', 'app.py')], env=env)
    for _ in range(60):
        try: urllib.request.urlopen(URL + 'hello', timeout=1); break
        except OSError: time.sleep(.5)
    api('settings', {'toured': True, 'me': 'Ann'})
    with pw.sync_playwright() as w:
        b = w.chromium.launch(channel='msedge' if sys.platform == 'win32' else 'chrome'); c = b.new_context(viewport={'width': 1366, 'height': 768}); c.set_default_timeout(10000)
        yield c
        b.close()
    p.kill(); p.wait()
def api(path, b={}): return json.load(urllib.request.urlopen(urllib.request.Request(URL + 'api/' + path, json.dumps(b).encode(), {'Content-Type': 'application/json'})))
@pytest.fixture
def g(ctx):
    for r in api('recipes'): api('delete', {'id': r['id']})
    api('settings', {'scale': 1, 'toured': True}); p = ctx.new_page(); errors = []; p.on('pageerror', lambda e: errors.append(str(e)))
    yield p
    p.close(); assert not errors, errors
def show(g, title=None):
    g.goto(URL); g.wait_for_selector('#add')
    if title: g.locator(f'.r:has-text("{title}") .n').first.click(); g.click('#re'); g.wait_for_selector('#ings')
def saved(title): return next(r for r in api('recipes') if r['title'] == title)

@pytest.mark.parametrize('style', ['classic', 'cookbook', 'card', 'large', 'gingham', 'hand', 'garden', 'stitch'])
def test_the_paper_looks_like_the_screen(g, style):
    api('save', CAKE); show(g, 'Layer Cake'); g.evaluate('()=>{window.print=()=>{window.printed=1}}'); g.click('#tp'); g.click(f'[data-s={style}]'); g.wait_for_selector('.stage .pg'); g.wait_for_timeout(200)
    look = "s=>{const p=document.querySelector(s),a=getComputedStyle(p.querySelector('.il')),b=getComputedStyle(p);return[a.textAlign.replace('start','left'),b.display,b.marginTop,b.fontWeight]}"
    screen = g.evaluate(look, '.stage .pg'); g.click('#pr'); g.wait_for_function('window.printed'); g.emulate_media(media='print')
    assert g.evaluate(look, '#print .pg') == screen and screen[0] == 'left'
    assert len(re.findall(rb'/Type\s*/Page\b', g.pdf(prefer_css_page_size=True, print_background=True))) == g.locator('#print>div').count()

def test_two_windows_lose_nothing(ctx, g):
    def kept(f):
        for _ in range(50):
            if f(saved('Layer Cake')): return
            time.sleep(.1)
        raise AssertionError(saved('Layer Cake'))
    api('save', CAKE); show(g, 'Layer Cake'); kept(lambda r: r.get('est')); h = ctx.new_page(); show(h, 'Layer Cake')           # the calories are worked out and saved a moment after it opens
    g.fill('.ing[data-n="1"] [data-c=amount]', '5'); kept(lambda r: r['ingredients'][1]['amount'] == '5')
    h.evaluate("dispatchEvent(new Event('focus'))"); h.wait_for_function("document.querySelector('.ing[data-n=\"1\"] [data-c=amount]').value==='5'")      # coming back to the other window shows the change
    g.fill('.ing[data-n="1"] [data-c=amount]', '6'); kept(lambda r: r['ingredients'][1]['amount'] == '6')
    h.fill('.ing[data-n="2"] [data-c=item]', 'cream'); h.wait_for_selector('#toast >> text=changed somewhere else'); h.close()                          # without coming back first: say so, and keep both
    E = api('history', {'id': saved('Layer Cake')['id']})['entries']; assert '6' in [e['data']['ingredients'][1]['amount'] for e in E] and E[-1]['data']['ingredients'][2]['item'] == 'cream'

def test_typing_on_in_one_window_never_warns(g):
    api('save', CAKE); show(g, 'Layer Cake')
    for k in range(3): g.fill('.title', f'Layer Cake {k}'); g.wait_for_timeout(650)
    g.wait_for_function("document.querySelector('#saved').textContent==='Saved'"); assert 'somewhere else' not in g.inner_text('#toast')

def test_bring_back_a_deleted_recipe(g):
    id = api('save', CAKE)['id']; api('delete', {'id': id}); show(g); g.click('[data-go=help]'); g.click('[data-sg=backups]'); g.click('#binb'); g.locator('#dlg .where:has-text("Layer Cake") >> text=Bring it back').first.click(); g.wait_for_selector('#toast >> text=Layer Cake'); assert saved('Layer Cake')['id'] == id

def test_headings_are_not_ingredients(g):
    api('save', CAKE); show(g, 'Layer Cake'); u = g.locator('.uses').all_inner_texts(); assert g.locator('.ing .num').all_inner_texts()[:4] == ['', '1', '2', '']
    assert 'Cake' not in ' '.join(u) and u[0] == 'Uses flour1, milk2' and u[1] == 'Uses powdered sugar3, milk4'               # the milk in the frosting, not the milk in the cake
    assert g.inner_text('#miss') == 'Not mentioned in the directions: large onions, chopped' and 'can cherries' in u[2]
    g.click('#tp'); assert g.evaluate("getComputedStyle(document.querySelector('.stage .il>div')).fontWeight") == '700'; g.click('#se'); g.wait_for_selector('#ls')
    g.locator('.r [data-m]').first.click(); g.click('#menu >> text=Follow along'); g.wait_for_selector('.cb'); assert g.locator('.cb [data-t^=i]').count() == 6 and g.inner_text('.cb').count('Frosting:') == 1

def test_items_can_be_read_on_a_laptop(g):
    api('save', CAKE); show(g, 'Layer Cake'); assert g.evaluate("[...document.querySelectorAll('.ing [data-c=item]')].filter(e=>e.scrollWidth>e.clientWidth).map(e=>e.value)") == []
    assert g.evaluate("(()=>{const s=document.querySelector('.ing[data-n=\"5\"] select'),c=document.createElement('canvas').getContext('2d');c.font=getComputedStyle(s).font;return s.clientWidth-c.measureText('tablespoon').width>28})()")

def test_back_goes_to_the_list(g):
    api('save', CAKE); show(g, 'Layer Cake'); g.fill('.title', 'Layer Cake Two'); g.go_back(); g.wait_for_selector('#ls'); assert saved('Layer Cake Two')
    g.click('[data-go=help]'); g.wait_for_selector('#sc'); g.go_back(); g.wait_for_selector('#ls')
    g.click('#add'); g.wait_for_selector('#dlg[open]'); g.go_back(); g.wait_for_selector('#dlg:not([open])', state='attached'); assert g.locator('#add').count()

def test_largest_text_fits(g):
    api('save', CAKE); api('settings', {'scale': 1.5}); show(g); inside = "s=>{const r=document.querySelector(s).getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight+1&&r.left>=0&&r.right<=innerWidth+1}"
    g.click('#add'); assert g.evaluate(inside, '#dlg'); g.click('#an'); assert g.evaluate(inside, '.top #add') and g.evaluate(inside, '.top [data-go=help]'); g.click('[data-go=help]'); g.click('[data-sg=help]'); g.click('.fbk >> visible=true'); g.wait_for_selector('#ft2'); assert g.evaluate(inside, '#dlg'); g.click('#fc2')
    g.click('[data-go=book]'); g.click('#bn1'); g.wait_for_selector('#kp'); assert g.evaluate(inside, '#kp') and g.evaluate('document.documentElement.scrollWidth<=innerWidth')

def test_feedback_can_be_sent_without_scrolling(g):
    show(g); g.click('[data-go=help]'); g.click('[data-sg=help]'); g.click('.fbk >> visible=true'); g.wait_for_selector('#fi2'); g.wait_for_timeout(200); b = g.locator('#fg').bounding_box(); d = g.locator('#dlg').bounding_box(); assert b['y'] + b['height'] <= d['y'] + d['height']; c = g.locator('#fi2').bounding_box(); f = g.locator('.fbf').bounding_box(); assert c['y'] + c['height'] <= f['y']; g.click('#fc2')

@pytest.mark.parametrize('size', [(1211, 908), (1366, 768)])
def test_the_tour_does_not_hide_what_it_shows(g, size):
    g.set_viewport_size({'width': size[0], 'height': size[1]}); show(g); g.evaluate('tour()'); over = "([a,b])=>{const x=document.querySelector(a).getBoundingClientRect(),y=document.querySelector(b).getBoundingClientRect();return Math.min(x.right,y.right)-Math.max(x.left,y.left)>1&&Math.min(x.bottom,y.bottom)-Math.max(x.top,y.top)>1}"
    n = g.evaluate('TOUR.length')
    for k in range(n):
        g.wait_for_function(f"document.querySelector('.tip')?.innerText.includes('Step {k + 1} of')"); t = g.inner_text('.tip')
        a, b = g.locator('#tb1').bounding_box(), g.locator('#tn').bounding_box(); assert abs(a['y'] + a['height'] / 2 - b['y'] - b['height'] / 2) < 4, t
        if 'What will print' in t: assert g.locator('.stage .pt').bounding_box()['y'] > 60
        if 'press Print' in t: assert not g.evaluate(over, ['.tip', '#pr'])
        g.click('#tn')

def test_a_line_of_years_needs_years(g):
    api('save', {**CAKE, 'session': 'a'}); api('save', {**saved('Layer Cake'), 'steps': ['Bake.'], 'session': 'b'}); show(g); g.locator('.r [data-m]').first.click(); g.click('#menu >> text=See its history'); g.wait_for_selector('.ent'); assert 'Through the years' not in g.inner_text('main')

def test_leaving_while_it_is_still_saving(g):
    """On a slow drive the automatic save may still be busy when someone presses Save and exit. The list waits for it, and the recipe is there once."""
    show(g); g.evaluate("""()=>{window.apiWas=api;api=async(p,q)=>{if(p==='save')await new Promise(k=>setTimeout(k,1200));return apiWas(p,q)};open({...fresh(),title:'Slow Drive Soup',ingredients:[{amount:'2',unit:'cup',item:'water'}],steps:['Boil it.'],wrote:'Ann'})}"""); g.wait_for_selector('.title'); g.evaluate("set.me='Ann'"); g.wait_for_timeout(700)
    try:
        g.click('#se'); g.wait_for_selector('.r:has-text("Slow Drive Soup")', timeout=6000); assert g.evaluate("apiWas('recipes').then(L=>L.filter(r=>r.title==='Slow Drive Soup').length)") == 1
    finally: g.evaluate("api=apiWas;0")
