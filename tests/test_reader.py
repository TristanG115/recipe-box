"""Reading recipes out of web pages. These small pages were written for the tests; tools/check_reader.py uses over a thousand real ones."""
import os, sys, pytest
pw = pytest.importorskip('playwright.sync_api')
WEB = os.path.join(os.path.dirname(__file__), '..', 'app', 'web')
@pytest.fixture(scope='module')
def read():
    with pw.sync_playwright() as w:
        b = w.chromium.launch(channel='msedge' if sys.platform == 'win32' else 'chrome'); g = b.new_page(); g.goto('about:blank')
        for f in ('text.js', 'reader.js'): g.add_script_tag(path=os.path.join(WEB, f))
        def go(h): r = g.evaluate("h=>{try{return Reader.read(h,'https://x.test/r')}catch(e){return{error:e.message}}}", h); return r
        go.line = lambda l, e=False: g.evaluate('([l,e])=>{const p=Reader.line(l,e);return[p.amount,p.unit,p.item]}', [l, e]); yield go; b.close()
LD = lambda d: f'<html lang="en"><script type="application/ld+json">{d}</script><h1>Cake</h1><p>When I was a girl...</p><img src=x onerror="window.BAD=1">'
def test_the_tidy_copy(read):
    r = read(LD('''{"@context":"https://schema.org","@graph":[{"@type":"WebPage","name":"My life story"},{"@type":["Recipe"],"name":"Baker&#39;s Oatmeal Cookies","recipeYield":["24","24 cookies"],"recipeCategory":"Dessert","totalTime":"PT1H15M","author":[{"@type":"Person","name":"Ann Baker"}],"recipeIngredient":["1 1/2 cups brown sugar, packed","3 cups old-fashioned oats","1 tsp salt"],
      "recipeInstructions":[{"@type":"HowToSection","name":"Dough","itemListElement":[{"@type":"HowToStep","name":"Step 1","text":"Mix the <b>brown sugar</b> and salt."},{"@type":"HowToStep","text":"Stir in the oats."}]},{"@type":"HowToStep","name":"Bake it","text":"Put them in for 10 minutes."}],"nutrition":{"@type":"NutritionInformation","calories":"120 kcal","fatContent":"5 g"}}]}'''))
    assert r['title'] == "Baker's Oatmeal Cookies" and r['servings'] == '24 cookies' and r['time'] == '1 hour 15 minutes' and r['author'] == 'Ann Baker' and r['calories'] == '120' and '120 Calories' in r['nutrition'] and r['web'] == 'https://x.test/r' and 'unsure' not in r
    assert r['ingredients'][0] == {'amount': '1 1/2', 'unit': 'cup', 'item': 'brown sugar, packed'} and r['steps'] == ['Dough:', 'Mix the brown sugar and salt.', 'Stir in the oats.', 'Bake it: Put them in for 10 minutes.']
def test_messy_copies(read):
    for d in ('{"@type":"Recipe","name":"Tea","recipeIngredient":["1 bag tea","2 cups water",],"recipeInstructions":"1. Boil the\nwater. 2. Steep the tea. 3. Drink it."}', '<!-- [{"@type":"Recipe","name":"Tea","recipeIngredient":["1 bag tea","2 cups water"],"recipeInstructions":["Boil the water.","Steep the tea.","Drink it."]}] -->',
              '{"@type":"Recipe","name":"Tea","description":"the "best" one","recipeIngredient":["1 bag tea","2 cups water"],"recipeInstructions":["Boil the water.","Steep the tea.","Drink it."]}'):
        r = read(LD(d)); assert r.get('title') == 'Tea' and [i['item'] for i in r['ingredients']] == ['tea', 'water'] or 'bag' in r['ingredients'][0]['item'], (d, r); assert [s.rstrip('.') for s in r['steps']] == ['Boil the water', 'Steep the tea', 'Drink it'], (d, r)
def test_older_and_plain_pages(read):
    r = read('<div itemscope itemtype="http://schema.org/Recipe"><h1 itemprop="name">Fudge</h1><ul><li itemprop="ingredients">2 cups sugar</li><li itemprop="ingredients">1 cup <a href="#">milk</a></li></ul><div itemprop="recipeInstructions"><p>Boil it.</p><p>Cool it.<img src=x></p></div></div>'); assert r['title'] == 'Fudge' and len(r['ingredients']) == 2 and r['steps'] == ['Boil it.', 'Cool it.']
    r = read('<nav>Home 2 cups</nav><h1>Chili</h1><p>I love fall.</p><h3>Ingredients</h3><ul><li>2 lbs beef</li><li>3 cans beans</li><li>1 tsp cumin</li></ul><h3>Directions</h3><p>Brown the beef.</p><p>Add the rest and simmer.</p><h3>You may also like</h3><p>Ten more soups for a cold day.</p><footer>Share this</footer>')
    assert r['title'] == 'Chili' and [i['item'] for i in r['ingredients']] == ['beef', 'beans', 'cumin'] and r['steps'] == ['Brown the beef.', 'Add the rest and simmer.'] and r['unsure']
    assert 'No recipe' in read('<p>hello</p>')['error'] and 'No recipe' in read('')['error']
@pytest.mark.parametrize('lang,ing,how,lines,steps', [('de', 'Zutaten', 'Zubereitung', ['200 g Mehl', '2 EL Zucker', '1 Prise Salz'], ['Alles verrühren.', '30 Minuten backen.']), ('fr', 'Ingrédients', 'Préparation', ['250 g de farine', '2 cuillères à soupe de sucre', '3 œufs'], ['Mélanger le tout.', 'Cuire 30 minutes.']), ('es', 'Ingredientes', 'Preparación', ['200 g de harina', '1 cucharada de aceite', '2 huevos'], ['Mezclar todo bien.', 'Hornear 30 minutos.']),
    ('ja', '材料', '作り方', ['しょうゆ 大さじ2', '玉ねぎ 1個', '塩 少々'], ['玉ねぎを切ります。', '全部混ぜます。']), ('ru', 'Ингредиенты', 'Приготовление', ['200 г муки', '2 ст. л. сахара', '3 яйца'], ['Смешать всё.', 'Выпекать 30 минут.']), ('el', 'Υλικά', 'Εκτέλεση', ['200 γρ. αλεύρι', '2 κ.σ. ζάχαρη', '3 αυγά'], ['Ανακατεύουμε καλά.', 'Ψήνουμε 30 λεπτά.'])])
def test_other_languages(read, lang, ing, how, lines, steps):
    r = read(f'<html lang="{lang}"><h1>X</h1><h2>{ing}</h2><ul>{"".join(f"<li>{x}</li>" for x in lines)}</ul><h2>{how}</h2><ol>{"".join(f"<li>{x}</li>" for x in steps)}</ol>'); assert r['steps'] == steps and len(r['ingredients']) == 3 and all(i['amount'] for i in r['ingredients'] if '少々' not in i['amount']), r
def test_lines(read):
    for l, w in {'200g Mehl': ['200', 'g', 'Mehl'], '2 EL Öl': ['2', 'EL', 'Öl'], '1,5 dl mjölk': ['1.5', 'dl', 'mjölk'], '2 c. à soupe de sucre': ['2', 'c. à soupe', 'de sucre'], '½ TL Salz': ['1/2', 'TL', 'Salz'], '2-3 huevos': ['2-3', '', 'huevos'], 'Salz': ['', '', 'Salz'], '醤油 大さじ1': ['大さじ1', '', '醤油'], '3 cucharadas de aceite': ['3', 'cucharadas', 'de aceite']}.items(): assert read.line(l) == w, (l, read.line(l))
