"""Takes the pictures in the README again, from the real app with made-up recipes and people.

    WRANGLER=path/to/wrangler python3 tools/pictures.py [name ...]
    WRANGLER=path/to/wrangler python3 tools/pictures.py store

Needs Playwright with Chrome, Pillow, and wrangler for the family server (it runs on this computer only).
Without names, it takes all of them. "store" takes the ones for the Microsoft Store instead, in the sizes it asks for,
and puts them in dist/store-pictures. The photos are in docs/photos, with where they come from."""
import base64, io, json, os, pathlib, shutil, subprocess, sys, tempfile, time, urllib.request
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parent.parent; DOCS = R / 'docs'; want = set(sys.argv[1:]); STORE = 'store' in want; OUT = R / 'dist/store-pictures'
APP, SRV, CODE = 'http://127.0.0.1:8791', 'http://127.0.0.1:8996', 'made-up-code-for-pictures-1234'
IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) AppleWebKit/605.1.15 Version/26.0 Mobile/15E148 Safari/604.1'

# title, type, makes, time, photo, stars, who, ingredients, directions
RECIPES = [
 ('Apple Pie', 'Dessert', '8 slices', '1 hour 30 minutes', 'pie', 5, 'Helen', '8 cups apples, sliced\n3/4 cup sugar\n2 tablespoons flour\n1 teaspoon cinnamon\n1 tablespoon butter\n2 pie crusts', 'Heat the oven to 375F.\nMix the apples, sugar, flour and cinnamon.\nFill one crust, dot with the butter, and cover with the other crust.\nBake 50 minutes, until golden and bubbling.'),
 ('Chocolate Cake', 'Dessert', '12 slices', '1 hour 15 minutes', 'cake', 5, 'Sam', '2 cups flour\n2 cups sugar\n3/4 cup cocoa\n2 teaspoons baking soda\n2 large eggs\n1 cup buttermilk\n1 cup hot coffee\n1/2 cup oil', 'Heat the oven to 350F.\nWhisk the flour, sugar, cocoa and baking soda.\nBeat in the eggs, buttermilk and oil, then the hot coffee.\nBake 32 minutes in two round pans. Cool before frosting.'),
 ('Cinnamon Muffins', 'Bread', '12 muffins', '35 minutes', 'muffins', 4, 'Maria', '2 cups flour\n1/2 cup sugar\n1 tablespoon baking powder\n2 teaspoons cinnamon\n1 cup milk\n1/3 cup oil\n1 large egg', 'Heat the oven to 400F.\nMix the flour, sugar, baking powder and cinnamon.\nStir in the milk, oil and egg.\nBake 18 minutes.'),
 ('Honey Walnut Pancakes', 'Breakfast', '4 servings', '25 minutes', 'pancakes', 5, 'Sam', '1 1/2 cups flour\n1 tablespoon baking powder\n1 1/4 cups milk\n1 large egg\n3 tablespoons butter, melted\n1/2 cup walnuts\n1/4 cup honey', 'Whisk the flour and baking powder.\nStir in the milk, egg and butter.\nCook 1/4 cup at a time, until bubbles form, then turn.\nTop with the walnuts and honey.'),
 ('Lemon Loaf', 'Bread', '10 slices', '1 hour 10 minutes', 'lemon', 4, 'Helen', '1 1/2 cups flour\n1 cup sugar\n1/2 cup butter, softened\n2 large eggs\n1/2 cup milk\n2 lemons\n1 cup powdered sugar', 'Heat the oven to 350F.\nBeat the butter and sugar, then the eggs.\nStir in the flour, milk and the zest of the lemons.\nBake 50 minutes. Cool.\nMix the powdered sugar with a little lemon juice and pour it over.'),
 ('Pesto Pasta Salad', 'Main dish', '6 servings', '25 minutes', 'pasta', 4, 'Maria', '1 pound bow tie pasta\n1 cup pesto\n1 cup cherry tomatoes, halved\n4 cups lettuce', 'Boil the bow tie pasta 11 minutes, then rinse it cold.\nStir in the pesto.\nServe on the lettuce, with the cherry tomatoes on top.'),
 ('Pumpkin Soup', 'Soup', '4 servings', '40 minutes', 'soup', 5, 'Maria', '4 cups pumpkin, cubed\n1 onion, chopped\n3 cups broth\n1/2 cup cream\n1/4 cup feta\n2 tablespoons pumpkin seeds', 'Cook the onion until soft.\nAdd the pumpkin and broth and simmer 25 minutes.\nBlend it smooth and stir in the cream.\nTop with the feta and pumpkin seeds.'),
 ('Roast Chicken', 'Main dish', '6 servings', '1 hour 20 minutes', 'chicken', 5, 'Helen', '1 whole chicken\n4 potatoes, cubed\n3 carrots, sliced\n1 cup green beans\n2 tablespoons oil\n2 teaspoons salt', 'Heat the oven to 425F.\nToss the potatoes, carrots and green beans with half of the oil and salt.\nFlatten the chicken on top and rub it with the rest.\nRoast 1 hour, until it reaches 165F.')]
COOKIE = ('Chocolate Chip Cookies', 'Dessert', '24 cookies', '45 minutes', 'cookies', '1 cup butter, softened\n{} cup brown sugar, packed\n1/2 cup sugar\n2 large eggs\n{} cups flour\n1 teaspoon baking soda\n2 cups chocolate chips', 'Heat the oven to 350F.\nBeat the butter, brown sugar and sugar until creamy. Beat in the eggs.\nStir in the flour and baking soda, then the chocolate chips.\nDrop spoonfuls onto a baking sheet and bake 11 minutes, until golden.')

def call(p, b={}): return json.load(urllib.request.urlopen(urllib.request.Request(APP + '/api/' + p, json.dumps(b).encode(), {'Content-Type': 'application/json'})))
def wait(u):
    for _ in range(80):
        try: return urllib.request.urlopen(u)
        except OSError: time.sleep(.4)
    sys.exit(u + ' did not start')
def pic(n): return [{'id': call('picture', {'data': base64.b64encode((DOCS / 'photos' / (n + '.jpg')).read_bytes()).decode()})['id'], 'print': True}]
def lines(t): return [call('line', {'text': x}) for x in t.split('\n')]
def rounded(i, r):
    m = Image.new('L', (i.width * 4, i.height * 4)); ImageDraw.Draw(m).rounded_rectangle((0, 0, m.width - 1, m.height - 1), r * 4, 255)
    i = i.convert('RGBA'); ImageDraw.Draw(i).rounded_rectangle((0, 0, i.width - 1, i.height - 1), r, outline='#b9c7b2', width=2)      # white screens need an edge on a white page
    i.putalpha(m.resize(i.size, Image.LANCZOS)); return i
def keep(name, data, radius=20, wide=1600):
    i = Image.open(io.BytesIO(data)) if isinstance(data, bytes) else data
    if i.width > wide: i = i.resize((wide, round(i.height * wide / i.width)), Image.LANCZOS)
    rounded(i, radius).save(DOCS / (name + '.webp'), quality=88, method=6); print(name, i.size, os.path.getsize(DOCS / (name + '.webp')) // 1000, 'KB')

# for the Microsoft Store: the screens in their order
SHOTS = ['home', 'phone', 'setup', 'printed', 'cards', 'cook', 'print', 'cookbook', 'write', 'find']; HERO = 'Super hero art 3840 x 2160'
T = pathlib.Path(tempfile.mkdtemp()); S = T / 'server'; S.mkdir()
for x in ('src', 'public'): shutil.copytree(R / 'family-server' / x, S / x)
shutil.copy(R / 'family-server/wrangler.jsonc', S); (S / '.dev.vars').write_text(f'START_CODE="{CODE}"\n')
OLD = T / 'Old computer'; (OLD / 'Kitchen').mkdir(parents=True)
# old files of other recipes, because the app knows the ones it already has
FILES = [('Banana Bread', '3 ripe bananas\n2 cups flour\n1 cup sugar\n1/2 cup butter\n2 large eggs\n1 teaspoon baking soda', 'Heat the oven to 350F.\nMash the bananas and mix in the rest.\nBake 60 minutes in a loaf pan.'),
 ('Beef Stew', '2 pounds beef, cubed\n4 potatoes, cubed\n3 carrots, sliced\n1 onion, chopped\n4 cups broth', 'Brown the beef in a large pot.\nAdd the onion and broth and simmer 1 hour.\nAdd the potatoes and carrots and cook 40 minutes.'),
 ('Corn Chowder', '4 cups corn\n3 potatoes, cubed\n1 onion, chopped\n3 cups milk\n2 tablespoons butter', 'Cook the onion in the butter.\nAdd the potatoes and milk and simmer 20 minutes.\nStir in the corn and cook 5 minutes.'),
 ('Oatmeal Cookies', '1 cup butter\n1 cup brown sugar\n2 large eggs\n1 1/2 cups flour\n3 cups oats\n1 cup raisins', 'Heat the oven to 350F.\nBeat the butter, brown sugar and eggs.\nStir in the flour, oats and raisins.\nBake 12 minutes.'),
 ('Potato Salad', '2 pounds potatoes\n4 large eggs, boiled\n1 cup mayonnaise\n2 stalks celery, chopped', 'Boil the potatoes until soft, then cool and cube them.\nChop the eggs.\nMix everything and chill 2 hours.'),
 ('Skillet Cornbread', '1 cup cornmeal\n1 cup flour\n1 tablespoon baking powder\n1 cup milk\n1 large egg\n1/4 cup butter, melted', 'Heat the oven to 400F.\nMix everything and pour it into a hot skillet.\nBake 22 minutes.'),
 ('Strawberry Shortcake', '4 cups strawberries, sliced\n1/2 cup sugar\n2 cups flour\n1 tablespoon baking powder\n1/2 cup butter\n1 cup cream', 'Mix the strawberries with half of the sugar.\nMix the rest into a dough and cut out biscuits.\nBake 15 minutes at 425F, then fill with the strawberries.')]
for t, a, d in FILES: (OLD / 'Kitchen' / (t.lower() + '.txt')).write_text(f'{t}\n\n{a}\n\n{d}\n')
none = 'http://127.0.0.1:1/'
quiet = dict(stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
w = subprocess.Popen([os.environ.get('WRANGLER', 'wrangler'), 'dev', '--port', '8996', '--ip', '127.0.0.1', '--local'], cwd=S, env={**os.environ, 'CI': '1'}, **quiet)
p = subprocess.Popen([sys.executable, str(R / 'app/app.py')], env={**os.environ, 'RECIPEBOX_DATA': str(T / 'Documents/Recipe Box'), 'RECIPEBOX_NOWINDOW': '1', 'RECIPEBOX_PORT': '8791', 'RECIPEBOX_ROOTS': str(OLD), 'RECIPEBOX_CLOUDS': str(T), 'RECIPEBOX_UPDATE_API': none, 'RECIPEBOX_FOOD_API': none, 'RECIPEBOX_FEEDBACK_AT': none}, **quiet)
# paths the way they read on Windows
PATHS = r"""T=>{const w=document.createTreeWalker(document.body,4);let n;while(n=w.nextNode())if(n.data.includes(T))n.data=n.data.replaceAll(T+'/Documents','C:\\Users\\You\\Documents').replaceAll(T+'/Old computer','D:').replaceAll('/','\\')}"""
try:
    wait(SRV); wait(APP)
    call('settings', {'toured': True, 'tipOff': True, 'me': 'Maria'})
    call('family/join', {'link': f'{SRV}/start/{CODE}', 'me': 'Maria', 'name': 'The Millers', 'all': True})
    t, c, s, m, f, a, d = COOKIE; base = {'title': t, 'category': c, 'servings': s, 'time': m, 'pics': pic(f), 'author': 'Helen', 'made': '1962', 'notes': 'Best the next day, if they last that long.', 'steps': d.split('\n')}
    ck = call('save', {**base, 'ingredients': lines(a.format('1 1/4', '2 1/4')), 'session': 'a'})
    call('cook', {'recipe': ck['id'], 'date': '2026-10-03', 'stars': 3, 'note': 'A little flat, and too sweet.'})
    ck = call('save', {**ck, 'ingredients': lines(a.format('1', '2 1/2')), 'session': 'b', 'why': 'Less sugar and more flour, so they hold their shape'})
    call('cook', {'recipe': ck['id'], 'date': '2026-11-26', 'stars': 5, 'note': 'Perfect. Gone in an hour.'}); call('cook', {'recipe': ck['id'], 'date': '2026-12-20', 'stars': 5, 'note': 'Made a double batch.'})
    for t, c, s, m, f, stars, who, a, d in RECIPES:
        r = call('save', {'title': t, 'category': c, 'servings': s, 'time': m, 'pics': pic(f), 'author': who, 'ingredients': lines(a), 'steps': d.split('\n')}); call('cook', {'recipe': r['id'], 'date': '2026-12-12', 'stars': stars, 'note': ''})
    call('family/sync'); time.sleep(2)
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel='chrome'); g = b.new_page(viewport={'width': 1280, 'height': 800}, device_scale_factor=2); g.set_default_timeout(15000); g.on('pageerror', lambda e: print('ERR', e))
        def tidy(): g.wait_for_timeout(900); g.evaluate("document.querySelector('#toast')?.style.setProperty('display','none')"); g.evaluate(PATHS, str(T))
        def done(n, i): f = OUT / f'Screenshot {SHOTS.index(n) + 1:02} {n}.png'; i.convert('RGB').resize((W * 2, H * 2), Image.LANCZOS).save(f, optimize=True); print(f.name)
        def shot(n):
            if STORE:
                if n in SHOTS: tidy(); done(n, Image.open(io.BytesIO(g.screenshot())))
            elif not want or n in want: tidy(); keep(n, g.screenshot())
        def home(): g.goto(APP + '/'); g.wait_for_selector('.r .th')
        def opened(t): home(); g.click(f'.r:has-text("{t}") .n'); g.wait_for_timeout(500)
        def looks(tabs, how): g.evaluate("([t,h])=>keepOpt({tabsAt:t,homeAs:h}).then(()=>home())", [tabs, how]); g.wait_for_timeout(600)
        W, H = (1440, 810) if STORE else (1280, 800); g.set_viewport_size({'width': W, 'height': H}); OUT.mkdir(parents=True, exist_ok=True)
        opened('Honey Walnut'); shot('home'); looks('side', 'cards'); shot('cards'); looks('top', 'side'); g.click('[data-go=help]'); g.wait_for_timeout(300); shot('settings')
        opened('Honey Walnut'); g.evaluate('cook()'); g.wait_for_selector('#cx'); g.click('.st >> nth=0', position={'x': 20, 'y': 20}); shot('cook'); g.click('#cx')
        opened('Lemon Loaf'); g.evaluate('write()'); shot('write')
        opened('Pumpkin Soup'); g.evaluate('write()'); g.evaluate('page()'); g.wait_for_timeout(500); g.click('text=Scrapbook'); shot('print')
        opened('Chocolate Chip'); g.click('#rm'); g.click('#menu >> text=istory'); g.wait_for_timeout(500); g.evaluate("(document.querySelector('main')||0).style.paddingTop='14px'"); shot('history')
        home(); g.click('[data-go=fam]'); g.wait_for_timeout(4000); shot('families')
        home(); g.click('#add'); g.click('[data-way=find]'); g.click('#st'); g.wait_for_selector('.fr'); g.wait_for_timeout(1500); shot('find')
        home(); g.click('[data-go=book]'); g.click('#bn1'); g.wait_for_timeout(600); g.click('#kv'); g.wait_for_selector('.kpages .holder'); g.evaluate("document.querySelectorAll('.kpages .holder')[4].scrollIntoView()"); g.wait_for_timeout(1500); shot('cookbook')      # two pages with photos
        # the banners
        F = {n: 'data:image/jpeg;base64,' + base64.b64encode((DOCS / 'photos' / (n + '.jpg')).read_bytes()).decode() for n in ('pie', 'cake', 'cookies', 'pancakes', 'lemon', 'pasta', 'soup')}
        SEEN = ['95% 50%', '45% 50%', '62% 50%', '0% 50%', '72% 50%', '35% 60%', '50% 50%']
        FAN = [('pie', -190, 330, -25), ('soup', 190, 330, 25), ('cake', -150, 395, -15), ('pasta', 150, 395, 15), ('lemon', -88, 465, -7), ('cookies', 88, 465, 7), ('pancakes', 0, 330, 0, 290)]
        def art(name, w, h, scale=2, **o):
            if STORE != (name == HERO) or not STORE and want and name not in want: return
            home(); g.set_viewport_size({'width': w, 'height': h}); g.evaluate("Promise.all([...document.fonts].map(f=>f.load()))")
            g.evaluate((R / 'tools/art.js').read_text(encoding='utf-8'), {'w': w, 'h': h, 'check': 45, 'at': SEEN, 'cards': [[F[c[0]], *c[1:]] for c in FAN], **o}); g.wait_for_timeout(500)
            i = Image.open(io.BytesIO(g.locator('#art').screenshot())).convert('RGB')
            if STORE: i.save(OUT / (name + '.png'), optimize=True); print(name, i.size)
            else: keep(name, i, 24)
        art('banner', 1280, 520, x=940, y=338, s=.64, title={'x': 80, 'y': 150, 'size': 128, 'sub': 'Your family\u2019s recipes, in one simple place.', 'align': 'left'}, doodles=[('whisk', 520, 92, 96, 20), ('strawberry', 100, 440, 84, -10), ('sprig', 215, 445, 80, 12), ('lemon', 330, 445, 80, -8)])
        art(HERO, 1920, 1080, x=960, y=690, s=1.42, doodles=[('whisk', 190, 210, 190, -18), ('apple', 1720, 210, 170, 12), ('lemon', 170, 560, 160, -10), ('strawberry', 1760, 560, 165, 10), ('mitt', 215, 900, 200, -12), ('pot', 1715, 905, 210, 6)])
        if STORE: Image.open(R / 'app/web/icon-512.png').convert('RGB').resize((300, 300), Image.LANCZOS).save(OUT / 'Logo 300 x 300.png')
        if not want or 'styles' in want:
            home(); g.set_viewport_size({'width': 2600, 'height': 1000}); g.evaluate("Promise.all([...document.fonts].map(f=>f.load()))")
            g.evaluate("""async()=>{const R=(await api('recipes')).map(r=>ready(r)),at=t=>R.find(r=>r.title===t),W=['Honey Walnut Pancakes','Lemon Loaf','Pumpkin Soup','Apple Pie','Cinnamon Muffins','Chocolate Cake'];
              const H=HOMEMADE.slice(0,6).map((k,i)=>layout(at(W[i]),{...defLook(),style:k,size:'letter'},false).pages[0]);document.body.innerHTML='<div id="all" style="display:grid;grid-template-columns:repeat(3,816px);gap:30px;background:#dde5da;padding:30px;width:max-content">'+H.map(h=>'<div>'+h+'</div>').join('')+'</div>'}""")
            g.wait_for_timeout(1500); keep('styles', g.locator('#all').screenshot())
        if STORE:                                             # three printed pages next to each other
            home(); g.set_viewport_size({'width': 2600, 'height': 1500}); g.evaluate("Promise.all([...document.fonts].map(f=>f.load()))")
            g.evaluate("""async()=>{const R=(await api('recipes')).map(r=>ready(r)),H=[['berry','Apple Pie',-2],['garden','Lemon Loaf',0],['stitch','Chocolate Cake',2]].map(([k,t,d])=>`<div style="transform:rotate(${d}deg);box-shadow:0 4px 8px #1d271933,0 24px 50px #1d271940">${layout(R.find(r=>r.title===t),{...defLook(),style:k,size:'letter'},false).pages[0]}</div>`);
              document.body.innerHTML=`<div id="all" style="display:flex;justify-content:center;align-items:center;gap:34px;width:2600px;height:1462px;background:#c9d6c3">${H.join('')}</div>`}""")
            g.wait_for_timeout(1500); done('printed', Image.open(io.BytesIO(g.locator('#all').screenshot())))
        if not want or 'phone' in want or STORE:
            g.set_viewport_size({'width': 1280, 'height': 800}); home(); g.click('[data-go=fam]'); g.click('[data-do=phone]'); g.wait_for_selector('.qr'); link = g.input_value('#il')
            h = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True, user_agent=IPHONE).new_page(); h.set_default_timeout(15000); h.on('pageerror', lambda e: print('ERR', e)); P, shown = [], []
            def ph(): h.wait_for_timeout(1200); shown.append(h.screenshot()); P.append(rounded(Image.open(io.BytesIO(shown[-1])), 70))
            h.goto(link); h.click('#i1'); h.wait_for_selector('.r .th'); h.click('text=Hide this'); h.wait_for_timeout(2500); ph()
            h.click('.r >> text=Pancakes'); h.wait_for_selector('#rf'); ph()
            h.click('#rf'); h.wait_for_selector('#cg'); h.click('#cg'); h.click('.st >> nth=0', position={'x': 20, 'y': 20}); ph()
            if STORE:                                         # the steps, with a square that opens the Store page if someone scans the picture
                g.set_viewport_size({'width': W, 'height': H}); g.evaluate("document.querySelector('.qr svg').outerHTML=qrSvg('https://apps.microsoft.com/detail/9msq97hmgr5t')"); shot('setup')
                                                              # the same recipe on a computer and a phone
                url = lambda x: 'data:image/png;base64,' + base64.b64encode(x.read_bytes() if isinstance(x, pathlib.Path) else x).decode()
                g.set_viewport_size({'width': W, 'height': H})
                g.set_content(f'''<body style="margin:0;width:{W}px;height:{H}px;overflow:hidden;background:#c9d6c3;position:relative">
                  <img src="{url(OUT / 'Screenshot 01 home.png')}" style="position:absolute;left:60px;top:80px;width:1120px;border-radius:16px;box-shadow:0 4px 8px #1d271933,0 24px 50px #1d271940">
                  <img src="{url(shown[1])}" style="position:absolute;left:1050px;top:66px;width:310px;border-radius:46px;border:9px solid #1d2719;box-shadow:0 6px 12px #1d271944,0 30px 60px #1d271966"></body>''')
                g.wait_for_timeout(600); done('phone', Image.open(io.BytesIO(g.screenshot())))
            i = Image.new('RGB', (3 * 780 + 4 * 60, 1688 + 120), '#c9d6c3')
            for k, x in enumerate(P): i.paste(x, (60 + k * 840, 60), x)
            if not STORE: keep('phone', i, 24)
finally:
    p.kill(); os.killpg(w.pid, 15)
