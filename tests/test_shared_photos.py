"""Photos of recipes, of the times they were made, and originals, on the way between the family's phones and computers. All made up."""
import base64, json, os, urllib.error, urllib.request, pytest
pw = pytest.importorskip('playwright.sync_api')
from test_family import host, two, serve, PC, WR, FILES, SHOWN, CODE, Y
from test_web import browser, iphone, until
from test_photos import PLATE
pytestmark = pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')
jpeg = lambda n=3000: base64.b64encode(b'\xff\xd8\xff\xe0' + os.urandom(n)).decode()

def test_originals_and_reviews_reach_the_family(two):
    a, b, fa, fb = two; card, made, plate = (a.add_picture(jpeg()) for _ in 'abc'); orig = {'name': 'card.jpg', 'pics': [card], 'text': 'as it was'}
    a.write('pie0001', 'Pie', 'Bake.', orig=orig, pics=[{'id': plate, 'print': False, 'by': 'Jo Baker, CC0', 'web': 'https://commons.wikimedia.org/wiki/File:Pie.jpg'}]); a.sync()
    a.k = [{'id': 'cook0001', 'recipe': 'pie0001', 'by': 'Ann', 'mine': True, 'sent': {}, **Y.tidy_cook({'date': '2026-12-30', 'stars': 5, 'note': 'Golden', 'pics': [made]})}]; a.sync(); b.sync(); b.sync()
    d = fb.box['recipes']['pie0001']['data']; assert d['orig'] == orig and d['pics'][0]['by'] == 'Jo Baker, CC0' and all(b.picture(p) for p in (card, made, plate)); k, = b.k; assert (k['by'], k['pics'], bool(k['mine'])) == ('Ann', [made], False)
def test_a_change_by_an_older_app_keeps_the_original(two):
    """It does not know about originals and drops them. They stay here, and nobody is told that two people changed the recipe."""
    a, b, fa, fb = two; orig = {'name': 'pie.txt', 'pics': [], 'text': 'as it was'}; a.write('pie0001', 'Pie', 'Bake.', orig=orig); a.sync(); b.sync(); d = {**fb.box['recipes']['pie0001']['data'], 'steps': ['Bake longer.']}; del d['orig']
    fb.ask('/v2/recipes/pie0001', {'base': fb.base('pie0001')['rev'], 'data': d}, 'PUT'); a.sync(); assert list(a.r) == ['pie0001'] and a.r['pie0001']['steps'] == ['Bake longer.'] and a.r['pie0001']['orig'] == orig; a.sync(); b.sync(); assert fb.box['recipes']['pie0001']['data']['orig'] == orig
def test_nothing_looks_changed_after_the_update():
    """What was already shared keeps the same fingerprint, so an update does not send every recipe again."""
    r = {'title': 'Pie', 'ingredients': [], 'steps': ['Bake.'], 'pics': [{'id': 'a' * 32, 'print': True}]}; assert Y.mark(r) == Y.mark({**r, 'orig': {}}) != Y.mark({**r, 'orig': {'name': 'x', 'text': 'y'}}) and set(Y.tidy(r)['pics'][0]) == {'id', 'print'}
    assert 'pics' not in Y.tidy_cook({'stars': 3}) and 'pics' not in Y.tidy_cook({'stars': 3, 'pics': ['no', 7]})

def test_photos_of_other_websites_safely(two, host):
    a, b, fa, fb = two; o = 'http://' + FILES['outside']; b1 = base64.b64decode(jpeg()); SHOWN.update({'/a.jpg': ('image/jpeg', b1), '/x.svg': ('image/svg+xml', b'<svg/>'), '/page.jpg': ('text/html', b'<script>'), '/big.jpg': ('image/jpeg', b'0' * 15_000_001)})
    def get(u, k=a.c[fa.id]['key'], path='/v2/picture'):
        try:
            with urllib.request.urlopen(urllib.request.Request(host + path, json.dumps({'url': u}).encode(), {'Authorization': 'Bearer ' + k, 'Content-Type': 'application/json'})) as f: return f.status, f.headers, f.read()
        except urllib.error.HTTPError as e: return e.code, e.headers, e.read()
    s, h, t = get(o + '/a.jpg'); assert (s, t) == (200, b1) and h['Content-Type'] == 'application/octet-stream' and h['X-Content-Type-Options'] == 'nosniff' and get(o + '/a.jpg', 'x' * 40)[0] == 401 and get(o + '/a.jpg', path='/v2/open/picture')[2] == b1
    for u in (o + '/x.svg', o + '/page.jpg', o + '/big.jpg', o + '/inside', o + '/blocked', 'http://10.0.0.1/a.jpg', 'http://localhost/a.jpg', 'file:///etc/passwd', 'nonsense'): assert get(u)[0] == 502, u
def test_a_full_server_still_takes_recipes(tmp_path, monkeypatch):
    monkeypatch.setitem(FILES, 'outside', '')              # put back afterwards: the other tests use the other server
    for h in serve(tmp_path / 'server', 'TEST_PICS_FULL="1000"\n'):
        a = PC(tmp_path, 'Ann'); f = a.join(f'{h}/start/{CODE}', 'Bakers'); p = a.add_picture(jpeg()); a.write('pie0001', 'Pie', 'Bake.', pics=[{'id': p, 'print': True}]); a.sync(False); assert 'no room for more pictures' in f.error
        assert f.box['recipes']['pie0001']['data']['title'] == 'Pie'

def test_on_a_phone(iphone, two):
    g = iphone; a, b, fa, fb = two; o = 'http://' + FILES['outside']; plate = lambda *x: base64.b64decode(g.evaluate(PLATE, list(x))); fits = lambda: g.evaluate('document.documentElement.scrollWidth') <= 394
    SHOWN.update({'/stew.jpg': ('image/jpeg', plate(1600, 1200, '#b5391d', '#4f7a2a', 260)), '/stew': ('text/html', b'<html><head><meta property="og:image" content="/stew.jpg"></head><body><h1>Red Stew</h1><h2>Ingredients</h2><ul><li>2 cups beans</li><li>1 cup tomatoes</li><li>1 tsp salt</li></ul><h2>Directions</h2><ol><li>Mix it all.</li><li>Simmer it.</li></ol></body></html>')})
    g.click('#add'); g.evaluate("document.querySelector('#dlg').close();webView()"); g.evaluate("u=>webGet(u)", o + '/stew'); g.wait_for_selector('#pkg1 button:not([hidden])'); assert fits(); SHOT(g, 'phone-pick'); g.click('#pkg1 button'); g.click('#pky'); until(g, "cur.pics.length===1&&!dirty&&!saving")
    g.click('#pix [data-fit]'); g.wait_for_selector('#cut'); assert fits(); b1 = g.locator('#cut').bounding_box(); assert abs(b1['width'] / b1['height'] - 4 / 3) < .03; SHOT(g, 'phone-cut'); g.fill('#cz', '1.5'); g.click('#cs'); until(g, "!document.querySelector('#dlg').open&&!dirty&&!saving"); g.click('#se'); g.wait_for_selector('.r')
    # a review with a photo, and what the family sees of it on a computer
    p = a.add_picture(base64.b64encode(plate(900, 700, '#d79a45', '#8c4a17', 120)).decode()); a.write('pie0001', a.r['pie0001']['title'], 'Bake it for 30 minutes.', orig={'name': 'loaf.jpg', 'pics': [p], 'text': ''}); a.sync(); g.evaluate("syncNow().then(()=>home())"); g.wait_for_selector('.r .om'); SHOT(g, 'phone-list')
    g.click('.r:has(.om) .n'); g.click('[data-orig]'); g.wait_for_selector('.origv img'); until(g, "document.querySelector('.origv img').naturalWidth>0"); assert fits(); g.click('#og2')
    g.click('#ri'); g.set_input_files('#s5f', [{'name': 'a.jpg', 'mimeType': 'image/jpeg', 'buffer': plate(2400, 1800, '#d79a45', '#8c4a17', 260)}]); g.wait_for_selector('#s5g img'); g.click('[data-s5="4"]'); g.fill('#s5n', 'Moist'); assert fits(); g.click('#s5k'); g.wait_for_selector('.mades .mpx img'); g.locator('.mades').scroll_into_view_if_needed(); assert fits(); SHOT(g, 'phone-made')
    g.evaluate('syncNow()'); until(g, "log.length>0"); g.wait_for_timeout(1500); b.sync(); b.sync(); k, = b.k; assert k['note'] == 'Moist' and len(k['pics']) == 1 and 20_000 < len(b.picture(k['pics'][0])) * 3 / 4 <= 131_000 and any(c['data']['title'] == 'Red Stew' and c['data']['pics'] for c in fb.box['recipes'].values())
def SHOT(g, n):
    if os.environ.get('SHOTS'): g.wait_for_timeout(300); g.screenshot(path=f"{os.environ['SHOTS']}/{n}.png")
