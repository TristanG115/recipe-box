"""The original file and the recipe, side by side: what went where, and putting it right before it is accepted. All recipes are made up."""
import json, os, subprocess, sys, time, urllib.request
import pytest
pw = pytest.importorskip('playwright.sync_api')
import picture_files as F
HERE = os.path.dirname(os.path.abspath(__file__)); PORT = 8763; URL = f'http://127.0.0.1:{PORT}/'
PLUM = "Plum Cake\nCame from: Marian Holt\n\n2 cups flour\n1 cup sugar\n3 plums\n1 tsp salt\n\nMix it all well.\nBake at 350 for 40 minutes.\n\nUncle Walt liked this one.\n"
SHOT = '<body style="margin:0;background:#fff;color:#000;font:26px/1.5 Arial;width:760px"><div style="padding:30px"><h1 style="font-size:44px">Corn Pudding</h1>%s</div>'
LINES = ''.join(f'<div>{x}</div>' for x in ('2 cups heavy cream', '1 cup sugar', '6 eggs', '1 tablespoon salt', '2 teaspoons black pepper')) + '<p>Mix everything until it is smooth. Bake it for 45 minutes.</p>'
COLS = '<div style="display:flex;gap:70px"><div style="width:300px">%s</div><div style="width:330px">Shake the juice and the oil in a jar. Cover it and chill for one hour. Just before serving, combine the greens and the onion in a large bowl. Pour the dressing on top and toss gently.</div></div>' % ''.join(f'<div>{x}</div>' for x in ('1/2 cup orange juice', '1/3 cup olive oil', '4 teaspoons sugar', '6 cups salad greens', '1 cup red onion', '1 cup cherry tomatoes'))
@pytest.fixture(scope='module')
def page(tmp_path_factory):
    d = tmp_path_factory.mktemp('compare'); old = d / 'Recipes'; old.mkdir(); (d / 'Papers').mkdir()
    with pw.sync_playwright() as w:
        b = w.firefox.launch() if os.environ.get('RECIPEBOX_TEST_IN') == 'firefox' else w.chromium.launch(channel='msedge' if sys.platform == 'win32' else 'chrome'); s = b.new_page(viewport={'width': 820, 'height': 700})
        s.set_content(SHOT % LINES); corn = s.screenshot(); s.set_content(SHOT.replace('Corn Pudding', 'Summer Salad') % COLS); salad = s.screenshot(type='jpeg', quality=95); s.close()
        (old / 'plum.txt').write_text(PLUM); os.utime(old / 'plum.txt', (889000000,) * 2); (old / 'Corn Pudding.docx').write_bytes(F.docx([corn])); (old / 'Summer Salad.pdf').write_bytes(F.pdf([((820, 700, salad), [])]))
        (d / 'Papers' / 'Letter.docx').write_bytes(F.docx([F.png(900, 700)])); (d / 'Papers' / 'Rolls.docx').write_bytes(F.docx([corn], ['Rolls']))
        env = {**os.environ, 'RECIPEBOX_DATA': str(d / 'data'), 'RECIPEBOX_NOWINDOW': '1', 'RECIPEBOX_PORT': str(PORT), 'RECIPEBOX_ROOTS': os.pathsep.join((str(old), str(d / 'Papers'))), 'RECIPEBOX_CLOUDS': str(d), 'RECIPEBOX_UPDATE_API': 'http://127.0.0.1:1/', 'RECIPEBOX_FEEDBACK_AT': 'http://127.0.0.1:9/none'}
        p = subprocess.Popen([sys.executable, os.path.join(HERE, '..', 'app', 'app.py')], env=env); errors = []
        try:
            for _ in range(60):
                try: urllib.request.urlopen(URL + 'hello', timeout=1); break
                except OSError: time.sleep(.5)
            g = b.new_page(viewport={'width': 1440, 'height': 900}); g.set_default_timeout(20000); g.on('pageerror', lambda e: errors.append(str(e))); g.goto(URL); g.wait_for_selector('#ap2, .tip'); g.evaluate("$('#ap2')?.click()"); g.wait_for_selector('.tip'); g.evaluate("keepOpt({me:'Ann',toured:true})"); g.evaluate("document.querySelector('#tour').hidden=true;document.querySelector('#tour').innerHTML=''")
            g.evaluate("api('scan/start',{roots:%s}).then(()=>results())" % json.dumps([str(old), str(d / 'Papers')])); g.wait_for_selector('.fr:has-text("Plum Cake")'); g.wait_for_function("!document.querySelector('#rdn')&&[...document.querySelectorAll('.fr')].length===4", timeout=30000); yield g
        finally: b.close(); p.kill()
    assert not errors, errors
def api(path, b={}): return json.load(urllib.request.urlopen(urllib.request.Request(URL + 'api/' + path, json.dumps(b).encode(), {'Content-Type': 'application/json'})))
def look(g, t): g.click(f'.fr:has-text("{t}") [data-a=preview]'); g.wait_for_selector('.cmp .got [data-k=title]')
def ings(g): return [g.input_value(f'.got [data-i="{n}"]') for n in range(g.locator('.got [data-i]').count())]
def line(g, t): return g.locator('.orig .ol', has_text=t).first

def test_pictures_are_read_without_being_asked(page):
    """A screenshot in a Word file, and a scan with two columns. A letter without a recipe stays out of the list."""
    g = page; t = g.inner_text('#rc'); assert 'Corn Pudding' in t and 'Summer Salad' in t and 'Rolls' in t and 'Letter' not in t and 'Needs help' not in t
    F1 = {f['title']: f for f in api('scan')['found']}; r = F1['Corn Pudding']['recipe']; assert [(i['amount'], i['unit'], i['item']) for i in r['ingredients']] == [('2', 'cup', 'heavy cream'), ('1', 'cup', 'sugar'), ('6', '', 'eggs'), ('1', 'tablespoon', 'salt'), ('2', 'teaspoon', 'black pepper')] and 'Bake it for 45 minutes' in ' '.join(r['steps'])
    r = F1['Summer Salad']['recipe']; assert [i['item'] for i in r['ingredients']] == ['orange juice', 'olive oil', 'sugar', 'salad greens', 'red onion', 'cherry tomatoes'] and ' '.join(r['steps']).startswith('Shake the juice and the oil in a jar. Cover it and chill for one hour.')
SPOT = """t=>{const F=document.querySelector('.orig iframe'),d=F.contentDocument,T=d.createTreeWalker(d.body,4);while(T.nextNode()){const k=T.currentNode.data.indexOf(t);if(k>=0){const g=d.createRange();g.setStart(T.currentNode,k);g.setEnd(T.currentNode,k+t.length);const a=g.getBoundingClientRect(),b=F.getBoundingClientRect();return[b.left+a.left+a.width/2,b.top+a.top+a.height/2]}}}"""
MARKED = "n=>[...(document.querySelector('.orig iframe').contentWindow.CSS.highlights.get(n)||[])].map(String)"
def paper(g, t): g.wait_for_function("document.querySelector('.orig iframe')?.contentWindow.CSS.highlights.has('missed')"); g.mouse.click(*g.evaluate(SPOT, t))
def test_the_file_beside_the_recipe(page):
    """On the left the file as it looks. On the right every part of a recipe, filled in as far as the file goes."""
    g = page; look(g, 'Plum Cake'); g.wait_for_function("document.querySelector('.orig iframe')?.contentWindow.CSS.highlights.has('missed')"); v = lambda k: g.input_value(f'.got [data-k={k}]')
    assert (v('title'), v('author'), v('made')) == ('Plum Cake', 'Marian Holt', 'March 4, 1998') and 'date of the file' in g.inner_text('.got') and ings(g) == ['2 cups flour', '1 cup sugar', '3 plums', '1 teaspoon salt'] and [g.input_value(f'#ct{n} input') for n in (1, 2)] == ['Dessert', 'Cake']
    t = g.inner_text('.got'); assert all(x in t for x in ('Type of recipe', 'How much it makes', 'Time to make', 'Notes at the start', 'Ingredients', 'Directions', 'Notes at the end', 'Nutrition', 'Link')) and g.get_attribute('.got [data-k=time]', 'placeholder') == 'Not in the file'
    a, b = g.locator('.orig').bounding_box(), g.locator('.got').bounding_box(); assert a['x'] + a['width'] <= b['x'] + 1 and abs(a['y'] - b['y']) < 60 and a['width'] > 450 and b['width'] > 450
    assert 'Came from: Marian Holt' in g.evaluate("document.querySelector('.orig iframe').contentDocument.body.innerText") and g.locator('.orig .ol').count() == 0
    paper(g, '1 cup sugar'); assert g.evaluate("document.querySelector('.got .lit [data-i]').value") == '1 cup sugar' and g.evaluate(MARKED, 'lit') == ['1 cup sugar']; g.focus('.got [data-k=author]'); assert g.evaluate(MARKED, 'lit') == ['Came from: Marian Holt']
def test_putting_it_right(page):
    """Words that are not in the recipe are marked in the file. Two presses put them in, and what was typed is still there after going away and coming back."""
    g = page; g.fill('.got [data-k=notes]', ''); g.locator('.got [data-s]').last.fill('Bake at 350 for 40 minutes.'); assert g.evaluate(MARKED, 'missed') == ['Uncle Walt liked this one.'] and g.is_visible('.orig .miss'); paper(g, 'Uncle Walt'); g.click('.put [data-to=notes]'); g.wait_for_function("document.querySelector('.got [data-k=notes]').value.includes('Uncle Walt')"); assert g.evaluate(MARKED, 'missed') == [] and g.is_hidden('.orig .miss')
    paper(g, '3 plums'); g.fill('.got [data-i="2"]', '5 plums, sliced'); g.fill('.got [data-k=author]', 'Zelma Quist'); g.fill('.got [data-k=intro]', 'From the lake.')
    g.evaluate("window.api3=api;api=async(p,q)=>{if(p==='decide')await new Promise(k=>setTimeout(k,900));return api3(p,q)};0"); g.click('#pc'); g.wait_for_function("document.querySelector('#pvw').hidden"); look(g, 'Plum Cake'); g.evaluate('api=api3;0'); assert ings(g)[2] == '5 plums, sliced' and g.input_value('.got [data-k=author]') == 'Zelma Quist'
    f = next(f for f in api('scan')['found'] if f['title'] == 'Plum Cake'); assert f['status'] == 'new' and f['recipe']['ingredients'][2] == {'amount': '5', 'unit': '', 'item': 'plums, sliced'}
    g.click('#pv2'); g.wait_for_selector('.got .holder'); assert '5 plums, sliced' in g.inner_text('.got .holder >> nth=0'); g.click('#pv1')
    g.click('#pa'); g.wait_for_function("document.querySelector('#tb').innerText.includes('Accepted (1)')"); r = next(r for r in api('recipes') if r['title'] == 'Plum Cake'); assert r['author'] == 'Zelma Quist' and 'Uncle Walt' in r['notes'] and r['made'] == 'March 4, 1998' and r['intro'] == 'From the lake.' and (r['category'], r['sub']) == ('Dessert', 'Cake')
def test_words_of_a_screenshot_are_cleaned(page):
    """The rows of signs of a phone go, and lines that only ended because the page is narrow are one sentence again."""
    g = page; mk = "T=>{let y=0;return T.map(t=>{y+=30;let x=0;const words=t.split(' ').map(w=>{const b={text:w,confidence:90,bbox:{x0:x,x1:x+w.length*10,y0:y,y1:y+20}};x+=w.length*10+8;return b});return{text:t,confidence:90,words,bbox:{x0:0,x1:x-8,y0:y,y1:y+20}}})}"
    t = g.evaluate(f"()=>{{const mk={mk};return pageWords([mk(['13/13 results found','| can give you more','12 5 0 5','mins mins mins','«1 teaspoon ground mustard','8 ears of com','2 tbsp olive oll','Advertisement','Broil it slowly at a low heat for','about eight minutes. Serve it warm.'])])}}"); assert t.split('\n') == ['I can give you more', '', '1 teaspoon ground mustard', '8 ears of corn', '2 tbsp olive oil', '', 'Broil it slowly at a low heat for', 'about eight minutes. Serve it warm.']
    assert g.evaluate("t=>joined(t)", t).split('\n')[-1] == 'Broil it slowly at a low heat for about eight minutes. Serve it warm.'
    r = {'title': 'Egg Rolls', 'author': '', 'made': '', 'ingredients': [{'amount': '', 'unit': '', 'item': 'Egg'}], 'steps': [], 'notes': '', 'nutrition': ''}; assert g.evaluate("r=>whereIs('COOKIES',{...r,category:'Dessert',sub:'Cookies'},false)", r) == ['type'] and [g.evaluate("([t,r])=>whereIs(t,r,false)[0]", [t, r]) for t in ('RPW--------------------------', '0', '+++ ---', 'Good with rice')] == ['head', 'head', 'head', ''] and g.evaluate("r=>whereIs('Egg',r,false)", r) == ['ing', 0] and g.evaluate("r=>whereIs('until well done. Then stir it',{...r,steps:['Fry it until well done.','Then stir it again.']},false)", r)[0] == 'step'
def test_the_picture_is_beside_it(page):
    g = page; g.wait_for_selector('.cmp .got [data-k=title]'); seen = g.input_value('.cmp .got [data-k=title]'); g.click('#pc')      # the next one opened by itself
    t = 'Rolls' if seen != 'Rolls' else 'Summer Salad'; g.click(f'.fr:has-text("{t}") [data-a=accepted]'); g.wait_for_selector('.cmp .got [data-k=title]'); assert 'Accepted (1)' in g.inner_text('#tb'); g.click('#pc')      # nobody accepts what was read from a picture without having seen it
    look(g, 'Corn Pudding'); g.wait_for_function("[...document.querySelectorAll('.orig img')].some(i=>i.naturalWidth>700)"); assert 'read from a picture' in g.inner_text('.got'); g.click('.orig [data-v=words]'); assert line(g, 'heavy cream').locator('.wh').inner_text() == 'Ingredients'; g.click('.orig [data-v=picture]')
    g.keyboard.press('Escape'); assert g.locator('#pvw').is_hidden()
def test_a_long_ingredient_can_be_read_whole(page):
    g = page; look(g, 'Corn Pudding'); g.fill('.got [data-i="0"]', '2 cups heavy cream, or half milk and half cream when that is all there is in the house, and a little more on the side for later'); assert g.evaluate("(e=>e.scrollHeight<=e.clientHeight+2&&e.clientHeight>50)(document.querySelector('.got [data-i=\"0\"]'))"); g.keyboard.press('Escape')
def test_an_accepted_one_is_only_shown(page):
    g = page; g.click('#tb [data-t=accepted]'); look(g, 'Plum Cake'); assert g.is_disabled('.got [data-k=title]') and g.locator('#pa').count() == 0; g.click('#pc'); g.click('#tb [data-t=new]')
def test_filling_in_what_was_missed(page):
    g = page; g.evaluate("()=>{window.api1=api;window.lates=[];api=(p,q={})=>p==='scan/late'?(q.ids?(lates.push(q.ids),Promise.resolve({done:q.ids.length})):Promise.resolve([{id:'a',title:'Old Pie',author:'Marian Holt',made:'March 4, 1998'},{id:'b',title:'Soup',made:'May 1, 2001'}])):p==='scan'?api1(p,q).then(s=>({...s,late:lates.length?0:2})):api1(p,q)}"); g.evaluate('results()'); g.click('#lt'); g.wait_for_selector('#dlg >> text=Old Pie'); t = g.inner_text('#dlg'); assert 'Marian Holt' in t and 'May 1, 2001' in t
    g.uncheck('#dlg [data-l=b]'); g.evaluate("()=>{window.api2=api;api=(p,q={})=>q.ids?Promise.reject(Error('That did not work.')):api2(p,q)}"); g.click('#lg'); g.wait_for_selector('#toast >> text=That did not work.'); assert g.is_enabled('#lg'); g.evaluate('api=api2;0'); g.click('#lg'); g.wait_for_function('lates.length'); assert g.evaluate('lates') == [['a']]; g.evaluate('api=api1;0')

def test_photos_get_only_a_quick_look(page, tmp_path):
    """Photos of dinner have no rows of letters, so they are not read. A scan that lies on its side is. Several are read at once, and nothing is counted twice."""
    g = page; food = os.path.join(HERE, '..', 'docs', 'photos'); d = tmp_path / 'Food'; d.mkdir(); s = g.context.browser.new_page(viewport={"width": 820, "height": 700}); s.set_content(SHOT.replace("Corn Pudding", "Fig Bars") % LINES); s.evaluate("document.body.style.cssText+=';transform:rotate(90deg) translate(0,-700px);transform-origin:0 0'"); (d / 'scan0001.png').write_bytes(s.screenshot()); s.close()
    for n in ('cookies', 'pancakes', 'soup', 'muffins', 'pasta'):
        with open(os.path.join(food, n + '.jpg'), 'rb') as f: (d / f'DSC_{n}.jpg').write_bytes(f.read())
    g.evaluate("window.READ=[];if(!window.OCR0){OCR0=ocr;ocr=(c,...a)=>{READ.push(c.width);return OCR0(c,...a)}}0"); api('scan/clear'); g.evaluate("api('scan/start',{roots:%s}).then(()=>results())" % json.dumps([str(d)]))
    g.wait_for_selector('.fr:has-text("Scan0001"), .fr:has-text("Fig Bars")', timeout=40000); g.wait_for_function("!document.querySelector('#rdn')", timeout=30000)
    F1 = api('scan')['found']; assert len(F1) == 6 and all(f.get('read') for f in F1) and sum(not f.get('quiet') for f in F1) == 1 and g.evaluate('READ.length') <= 2 and g.locator('.fr').count() == 1
    assert [i['item'] for i in next(f for f in F1 if not f.get('quiet'))['recipe']['ingredients']][:3] == ['heavy cream', 'sugar', 'eggs']
