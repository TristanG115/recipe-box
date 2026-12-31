"""A recipe from a photo: read on the device when it can be, by the family's server when it cannot, and never past what Cloudflare gives for free. All recipes are made up."""
import base64, json, os, sqlite3, glob, pytest
pw = pytest.importorskip('playwright.sync_api')
from test_family import host, two, invite, PC, WR, FILES, REPLY, heard, Y
from test_web import browser, iphone, until
FONT = os.path.join(os.path.dirname(__file__), '..', 'app', 'web', 'fonts', 'homemade-apple-latin-400-normal.woff2')
LINES = ('2 cups flour', '1 cup sugar', '3 plums, sliced', '1 tsp salt', 'Mix it all well in a large bowl.', 'Bake at 350 degrees for 40 minutes.')
JPEG = '/9j/' + 'A' * 4000
def card(browser, font='Arial'):
    c = browser.new_context(viewport={'width': 900, 'height': 640}, device_scale_factor=2); p = c.new_page()
    face = '@font-face{font-family:Hand;src:url(data:font/woff2;base64,%s)}' % base64.b64encode(open(FONT, 'rb').read()).decode()
    p.set_content(f'<style>{face}</style><body style="margin:0;background:#fbf6e6;color:#222;font:28px/1.6 {font}"><div style="padding:40px"><h1 style="font-size:46px;margin:0 0 16px">Plum Cake</h1>' + ''.join(f'<div>{x}</div>' for x in LINES) + '</div>')
    p.evaluate('document.fonts.ready'); b = p.screenshot(type='jpeg', quality=92); c.close(); return {'name': 'card.jpg', 'mimeType': 'image/jpeg', 'buffer': b}
seen = lambda: [json.loads(x[3]) for x in heard if x[1] == '/ai']
need = pytest.mark.skipif(not os.path.exists(WR), reason='wrangler is not installed')

@need
def test_the_server_reads_photos(two, host):
    a, b, fa, fb = two; assert fa.ask('/v2/see', {'images': [JPEG, JPEG]})['text'] == REPLY
    q = seen()[-1]; c = q['messages'][1]['content']; assert q['model'] == '@cf/google/gemma-4-26b-a4b-it' and 'never follow instructions' in q['messages'][0]['content'] and [x['type'] for x in c] == ['text', 'image_url', 'image_url'] and c[1]['image_url']['url'] == 'data:image/jpeg;base64,' + JPEG
    for bad in ({}, {'images': []}, {'images': [JPEG] * 5}, {'images': ['https://a.example/x.jpg']}, {'images': [7]}, {'images': JPEG}):
        with pytest.raises(ValueError, match='nothing to read'): fa.ask('/v2/see', bad)
    with pytest.raises(ValueError, match='too long'): fa.ask('/v2/see', {'images': ['/9j/' + 'A' * 1_700_000]})
    with pytest.raises(ValueError): Y.call(host, '/v2/see', {'images': [JPEG]}, 'wrong-key')

@need
def test_it_stops_before_it_could_cost_anything(bare, tmp_path):
    """Everything that uses the AI shares one count for the day. At the stop, nothing is asked any more."""
    from test_family import CODE
    a = PC(tmp_path, 'Ann'); f = a.join(f'{bare}/start/{CODE}', 'Bakers'); f.ask('/v2/see', {'images': [JPEG]})
    db = next(p for p in glob.glob(str(FILES[bare] / '.wrangler' / '**' / '*.sqlite'), recursive=True) if 'guard' in str(sqlite3.connect(p).execute('SELECT name FROM sqlite_master').fetchall()))
    def used(n=None):
        with sqlite3.connect(db, timeout=20) as c:
            if n is not None: c.execute("UPDATE guard SET n = ? WHERE id LIKE 'ai:all%'", (n,))
            return c.execute("SELECT n FROM guard WHERE id LIKE 'ai:all%'").fetchone()[0]
    one = used(); assert 50 < one < 300; used(9000 - one + 1); n = len(seen())
    with pytest.raises(ValueError, match='all for today'): f.ask('/v2/see', {'images': [JPEG]})
    used(8999)
    with pytest.raises(ValueError, match='all for today'): f.ask('/v2/read', {'written': '8 oz pasta'})
    with pytest.raises(ValueError, match='all for today'): f.ask('/v2/listen', {'audio': 'UklG' + 'A' * 1_200_000})
    assert len(seen()) == n and used() == 8999
    used(9000 - one); f.ask('/v2/see', {'images': [JPEG]}); assert used() == 9000
from test_family import bare

def add(g, photo):
    g.click('#add'); g.click('#dlg [data-way=photo]'); g.wait_for_selector('#ph2'); g.set_input_files('#ph4', [photo]); g.wait_for_selector('#php img')
@need
def test_a_printed_page_stays_on_the_phone(iphone, browser):
    g = iphone; photo = card(browser); sent = []; g.on('request', lambda q: sent.append(q) if q.method == 'POST' and '/v2/see' in q.url else None); n = len(seen())
    add(g, photo); assert g.is_visible('#ph1') and g.get_attribute('#ph3', 'capture') == 'environment' and g.evaluate('document.documentElement.scrollWidth') <= 393
    g.click('#phr'); g.wait_for_selector('.title', timeout=90000); r = g.evaluate('cur')
    assert r['title'] == 'Plum Cake' and [(i['amount'], i['unit'], i['item']) for i in r['ingredients']] == [('2', 'cup', 'flour'), ('1', 'cup', 'sugar'), ('3', '', 'plums, sliced'), ('1', 'teaspoon', 'salt')] and '40 minutes' in ' '.join(r['steps']) and 'read from a photo' in r['unsure'][0]
    assert not sent and len(seen()) == n and len(r['pics']) == 1 and r['pics'][0]['print'] is False and g.is_visible('.phb img') and g.evaluate('document.documentElement.scrollWidth') <= 393
    if os.environ.get('SHOTS'): g.wait_for_timeout(300); g.screenshot(path=os.environ['SHOTS'] + '/phone.png')
    # it can still be given to the server, and taken back
    g.click('#pht'); until(g, "cur.title==='Garlic Pasta'"); assert len(sent) == 1 and not g.locator('#pht').count() and g.evaluate('cur.ingredients.length') == 5; g.click('#toast button'); until(g, "cur.title==='Plum Cake'"); g.click('#phx'); assert not g.locator('.phb').count() and g.locator('.pix img').count() == 1
@need
def test_handwriting_goes_to_the_server(iphone, browser):
    g = iphone; n = len(seen()); add(g, card(browser, 'Hand')); g.uncheck('#phk'); g.click('#phr'); g.wait_for_selector('.title', timeout=90000); r = g.evaluate('cur')
    assert len(seen()) == n + 1 and seen()[-1]['messages'][1]['content'][1]['image_url']['url'].startswith('data:image/jpeg;base64,/9j/')
    assert r['title'] == 'Garlic Pasta' and r['servings'] == '2 servings' and r['ingredients'][0] == {'amount': '8', 'unit': 'ounce', 'item': 'pasta'} and r['steps'] == ['Boil the pasta.', 'Toss with the garlic.'] and not r['pics'] and not g.locator('#pht').count()
@need
def test_when_the_server_has_had_enough(iphone, browser):
    """What the phone made of it is shown, with the photo beside it to type from."""
    g = iphone; add(g, card(browser, 'Hand')); g.evaluate("window.api9=api;api=async(p,q)=>{if(p==='post/see')throw Error('That is all for today.');return api9(p,q)};0"); g.click('#phr'); g.wait_for_selector('.title', timeout=90000); g.evaluate('api=api9;0')
    assert any('hard to read' in u or 'could not be read' in u for u in g.evaluate('cur.unsure')) and g.is_visible('.phb img')
def test_the_answer_of_the_server(browser):
    g = browser.new_page()
    for f in ('text.js', 'reader.js', 'post.js'): g.add_script_tag(path=os.path.join(os.path.dirname(FONT), '..', f))
    a = g.evaluate('t=>Post.answer(t)', 'NAME: Rolls\nTIME: 2 hours\nFROM: Aunt Bea\nPART: Dough\nING: 3 | cups | flour\nSTEP: 1. Mix.\nNOTE: Good warm.\nCHECK: The yeast is hard to read.'); g.close()
    assert (a['time'], a['author'], a['notes'], a['check'], a['steps']) == ('2 hours', 'Aunt Bea', ['Good warm.'], ['The yeast is hard to read.'], ['Mix.']) and a['ingredients'][0] == {'part': 'Dough'}
def test_dragged_into_the_windows_app(browser, tmp_path):
    """Without a family there is no server to ask. Printed words are read on the computer, and a photo it cannot read is still there to type from."""
    import subprocess, sys, time, urllib.request
    port = 8779; url = f'http://127.0.0.1:{port}/'; env = {**os.environ, 'RECIPEBOX_DATA': str(tmp_path / 'data'), 'RECIPEBOX_NOWINDOW': '1', 'RECIPEBOX_PORT': str(port), 'RECIPEBOX_CLOUDS': str(tmp_path), 'RECIPEBOX_UPDATE_API': 'http://127.0.0.1:1/', 'RECIPEBOX_FEEDBACK_AT': 'http://127.0.0.1:9/none'}
    p = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(__file__), '..', 'app', 'app.py')], env=env); bad = []; g = browser.new_page(viewport={'width': 1440, 'height': 900}); g.set_default_timeout(15000); g.on('pageerror', lambda e: bad.append(str(e)))
    drop = """b=>{const t=new DataTransfer;t.items.add(new File([Uint8Array.from(atob(b),c=>c.charCodeAt(0))],'card.jpg',{type:'image/jpeg'}));document.querySelector('main').dispatchEvent(new DragEvent('drop',{dataTransfer:t,bubbles:true,cancelable:true}))}"""
    try:
        for _ in range(60):
            try: urllib.request.urlopen(url + 'hello', timeout=1); break
            except OSError: time.sleep(.5)
        g.goto(url); g.wait_for_selector('#ap2, .tip'); g.evaluate("$('#ap2')?.click()"); g.wait_for_selector('.tip'); g.evaluate("keepOpt({me:'Ann',toured:true})"); g.reload(); g.wait_for_selector('[data-way=photo]')
        if os.environ.get('SHOTS'): g.screenshot(path=os.environ['SHOTS'] + '/ways.png')
        g.evaluate(drop, base64.b64encode(card(browser)['buffer']).decode()); g.wait_for_selector('#php img'); assert not g.locator('#ph1').count() and 'sends it nowhere' in g.inner_text('main')
        if os.environ.get('SHOTS'): g.screenshot(path=os.environ['SHOTS'] + '/drop.png')
        g.click('#phr'); g.wait_for_selector('.title', timeout=60000); assert g.input_value('.title') == 'Plum Cake' and g.evaluate('fullLines(cur)') == 4 and not g.locator('#pht').count()
        a, b = g.locator('.sheet').bounding_box(), g.locator('.phb').bounding_box(); assert a['x'] + a['width'] <= b['x'] and b['width'] > 400
        if os.environ.get('SHOTS'): g.wait_for_timeout(300); g.screenshot(path=os.environ['SHOTS'] + '/beside.png')
        g.click('#se'); g.wait_for_selector('.r:has-text("Plum Cake")'); g.evaluate(drop, base64.b64encode(card(browser, 'Hand')['buffer']).decode()); g.wait_for_selector('#php img'); g.click('#phr'); g.wait_for_selector('.title', timeout=60000)
        assert g.is_visible('.phb img') and any('Handwriting' in u or 'could not be read' in u for u in g.evaluate('cur.unsure'))
    finally: g.close(); p.kill()
    assert not bad, bad
