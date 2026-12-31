"""Reading recipes out of web pages. These small pages were written for the tests; tools/check_reader.py uses over a thousand real ones."""
import json, os, sys, pytest
pw = pytest.importorskip('playwright.sync_api')
WEB = os.path.join(os.path.dirname(__file__), '..', 'app', 'web')
@pytest.fixture(scope='module')
def read():
    with pw.sync_playwright() as w:
        b = w.firefox.launch() if os.environ.get('RECIPEBOX_TEST_IN') == 'firefox' else w.chromium.launch(channel='msedge' if sys.platform == 'win32' else 'chrome'); g = b.new_page(); g.goto('about:blank')
        for f in ('text.js', 'reader.js', 'post.js'): g.add_script_tag(path=os.path.join(WEB, f))
        def go(h): r = g.evaluate("h=>{try{return Reader.read(h,'https://x.test/r')}catch(e){return{error:e.message}}}", h); return r
        go.page = g; go.line = lambda l, e=False: g.evaluate('([l,e])=>{const p=Reader.line(l,e);return[p.amount,p.unit,p.item]}', [l, e]); yield go; b.close()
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

POSTS = {
 'one long line': ('This lemon chicken is SO good! \U0001f60d Ingredients 2 lbs chicken thighs Olive oil 1 (15oz) can chickpeas, drained 1/2 tsp salt Salt & pepper to taste Instructions Heat the oven to 400 degrees. Bake for 35 minutes until golden. Follow @someone for more recipes! #dinner', 'Lemon chicken', ['chicken thighs', 'Olive oil', '(15oz) can chickpeas, drained', 'salt', 'Salt & pepper to taste'], ['Heat the oven to 400 degrees.', 'Bake for 35 minutes until golden.']),
 'emoji': ('9K likes, 40 comments - baker on May 3, 2026: "Banana loaf \U0001f34c\n\nsave this for later!\n\nIngredients:\n\U0001f9c8 1/2 cup butter\n\U0001f34c 3 bananas\n\nMethod:\n1\ufe0f\u20e3 Mash it.\n2\ufe0f\u20e3 Bake for 50 min.\n\nTag a friend!\n#baking".', 'Banana loaf', ['butter', 'bananas'], ['Mash it.', 'Bake for 50 min.']),
 'no titles': ('Dinner made easy! 1 lb pork 1 onion, minced 4 cloves garlic 1/4 cup oil 1 can tomatoes Throw this together and bake until bubbly. #easy', 'Dinner made easy', ['pork', 'onion, minced', 'garlic', 'oil', 'tomatoes'], ['Throw this together and bake until bubbly.']),
 'amount last': ('Ingredients:\n\u25cf Milk - 250 ml\n\u25cf Flour - 450 g\nInstructions:\n00:10 Mix it.\n01:20 Bake for 30 minutes.', 'Untitled recipe', ['Milk', 'Flour'], ['Mix it.', 'Bake for 30 minutes.'])}
@pytest.mark.parametrize('k', POSTS)
def test_posts(read, k):
    t, name, items, steps = POSTS[k]; r = read.page.evaluate('t=>Post.read(t,{web:"https://x.test/p"})', t); assert r['title'] == name and [i['item'] for i in r['ingredients']] == items and r['steps'] == steps and r['web'] == 'https://x.test/p' and r['unsure'], r
def test_not_a_recipe(read):
    for t in ('Comment LASAGNA and I will send you the recipe! #lasagna', 'What a day at the beach', ''): assert read.page.evaluate('t=>Post.read(t)', t) is None
    f = lambda u, pages: read.page.evaluate("""async([u,P])=>{window.api=async(p,q)=>{const k=Object.keys(P).find(k=>q.url.startsWith(k));if(!k)throw Error('no');return{url:q.url,html:P[k]}};try{const r=await Post.open(u);return[r.title,r.web,r.ingredients.length]}catch(e){return e.message}}""", [u, pages])
    blog = '<h1>Soup</h1><h2>Ingredients</h2><ul><li>2 cups milk</li><li>1 onion</li></ul><h2>Directions</h2><p>Heat it.</p>'
    assert f('https://www.pinterest.com/pin/1/', {'https://www.pinterest.com': '<script>{"link":"https:\\/\\/blog.test\\/soup"}</script>', 'https://blog.test/soup': blog}) == ['Soup', 'https://blog.test/soup', 2]
    assert f('https://www.tiktok.com/@a/video/12', {'https://www.tiktok.com/oembed': '{"title":"Tea recipe: Ingredients: 1 cup milk 2 bags tea Instructions: 1. Boil. 2. Pour.","author_name":"Ann"}'})[1:] == ['https://www.tiktok.com/@a/video/12', 2]
    assert 'did not show' in f('https://www.instagram.com/p/x/', {'https://www.instagram.com': '<title>Login</title>'}) and 'another way' in f('https://www.instagram.com/p/x/', {'https://www.instagram.com': '<meta property="og:description" content="Comment SOUP for the recipe">'})
def test_a_pin_and_a_lemon8_post(read):
    go = lambda u, P: read.page.evaluate("""async([u,P])=>{window.api=async(p,q)=>{const k=Object.keys(P).find(k=>q.url.startsWith(k));if(!k)throw Error('no');return{url:q.url,html:P[k]}};try{const r=await Post.open(u);return[r.title,r.web,r.ingredients.length,r.steps.length]}catch(e){return[e.message,e.url,e.dish,e.go]}}""", [u, P])
    pin = '<meta property="og:title" content="Pin on Dinner"><meta property="og:description" content="This Pin was discovered by Ann.">{"closeup_unified_description":"%s","grid_title":"Bean \\u0026 Rice Bowl","link":%s}'
    u = 'https://www.pinterest.com/pin/123456789012/'
    assert go(u, {u: pin % ('Ingredients:\\n1 cup rice\\n2 cans beans\\n1 tsp salt\\nInstructions:\\nCook the rice.\\nStir in the beans.', 'null')}) == ['Bean & Rice Bowl', u, 3, 2]
    assert go(u, {u: pin % ('So good for a busy night!', '"https://ann.example.com/bean-bowl/"')}) == ['That pin leads to ann.example.com, but the recipe there could not be read.', u, 'Bean & Rice Bowl', 'https://ann.example.com/bean-bowl/']
    u = 'https://www.lemon8-app.com/@ann/77'
    assert go(u, {u: '<section id="article-content"><h1>Green Rice</h1><article><p>Ingredients</p><p>1 cup rice</p><p>1 lime</p><p>2 cups stock</p><p>Directions</p><p>Boil the rice in the stock.</p><p>Squeeze in the lime.</p></article></section>'}) == ['Green Rice', u, 3, 2]
def test_words_after_the_directions_do_not_take_them_along(read):
    r = read.page.evaluate('t=>Post.read(t)', 'Creamy Garlic Pasta \U0001f35d so easy!! Follow for more Ingredients: 8 oz pasta 4 cloves garlic, minced 1/2 cup parmesan. Instructions: 1. Boil the pasta. 2. Cook the garlic. 3. Toss it all. Save this for later! #pasta')
    assert r['title'] == 'Creamy Garlic Pasta' and [i['item'] for i in r['ingredients']] == ['pasta', 'garlic, minced', 'parmesan'] and r['steps'] == ['Boil the pasta.', 'Cook the garlic.', 'Toss it all.']
SAID = "[Music] hey guys welcome back so today we're making cranberry sauce first you want to take twelve ounces of cranberries and rinse them then add a half a cup of blueberries and a pinch of salt now we're going to add half a teaspoon of cinnamon and a third of a cup of maple syrup and then pour in one and a half cups of water bring it to a simmer and cook it for ten minutes until the berries pop don't forget to subscribe"
def test_what_is_said_in_a_video(read):
    r = read.page.evaluate("t=>Post.spoken(t,{title:'Cranberry Sauce | Holiday'})", SAID); got = [(i['amount'], i['unit'], i['item']) for i in r['ingredients']]
    assert r['title'] == 'Cranberry Sauce' and got == [('12', 'ounce', 'cranberries'), ('1/2', 'cup', 'blueberries'), ('1', 'pinch', 'salt'), ('1/2', 'teaspoon', 'cinnamon'), ('1/3', 'cup', 'maple syrup'), ('1 1/2', 'cup', 'water')], got
    assert any('minutes' in s for s in r['steps']) and not any('subscribe' in s.lower() or 'hey guys' in s for s in r['steps'])
def test_a_half_said_with_a_number(read):
    # captions that were typed by a person say "1/2 a cup"
    r = read.page.evaluate("t=>Post.spoken(t,{title:'Plum Cake'})", "Today we're making plum cake. You'll start with 1/2 a cup of softened butter. Add 3/4 cup of sugar and 1/2 a tsp of vanilla extract. Whisk together one and 1/2 cups of flour and 1/4 of a teaspoon of salt. Then fold in half a cup of raisins and one cup of coarsely chopped, toasted walnuts. Bake it for 50 minutes."); got = [(i['amount'], i['unit'], i['item'].split()[-1]) for i in r['ingredients']]
    assert got == [('1/2', 'cup', 'butter'), ('3/4', 'cup', 'sugar'), ('1/2', 'teaspoon', 'extract'), ('1 1/2', 'cup', 'flour'), ('1/4', 'teaspoon', 'salt'), ('1/2', 'cup', 'raisins'), ('1', 'cup', 'walnuts')], got
def test_the_video_against_the_post(read):
    c = read.page.evaluate("t=>{const r=Post.read('Cranberry Sauce\\nIngredients:\\n12 oz cranberries\\n1/2 cup blueberries\\ncinnamon\\n1/2 cup maple syrup\\n1 1/2 cups water\\n1 pinch salt\\nDirections:\\nSimmer it all.');return Post.compare(r,t)}", SAID)
    assert c['r']['ingredients'][2]['amount'] == '1/2' and c['match'] == 4 and any('Maple syrup' in n and '1/2 cup' in n and '1/3 cup' in n for n in c['notes']), c
def test_nothing_invented_gets_in(read):
    go = lambda w, a: read.page.evaluate("([w,a])=>Post.settle(Post.read(w),a,{written:w})", [w, a]); w = 'Garlic Pasta! 8 oz pasta 2 cloves garlic 1 tbsp butter 1/4 tsp salt 1. Boil the pasta for 9 minutes. 2. Toss with the garlic. #pasta'
    good = 'NAME: Garlic Pasta\nING: 8 | oz | pasta\nING: 2 | cloves | garlic\nING: 1 | tbsp | butter\nING: 1/4 | tsp | salt\nSTEP: Boil the pasta for 9 minutes.\nSTEP: Toss with the garlic.'
    r = go(w, good); assert 'read twice' in r['unsure'][0] and len(r['unsure']) == 1 and len(r['ingredients']) == 4
    r = go(w, good.replace('ING: 8 | oz', 'ING: 2 | oz').replace('1/4 | tsp', '8 | tsp')); assert any('salt: 8 tsp' in u for u in r['unsure']), r['unsure']      # real numbers, but beside the wrong food
    r = go(w, good + '\nING: 3 | cups | unicorn milk'); assert not any('unicorn' in i['item'] for i in r['ingredients'])
    r = go(w, good.replace('| tbsp | butter', '| tbsp | butter').replace('ING: 1 |', 'ING: 5 |')); assert [i['amount'] for i in r['ingredients'] if i['item'] == 'butter'] == [''] and any('butter' in u for u in r['unsure'])
    r = go(w, good.replace('9 minutes', '19 minutes')); assert any('step 1' in u and '19' in u for u in r['unsure'])
    r = go(w, good.replace('ING: 1/4 | tsp | salt\n', '')); assert any('salt missing' in u for u in r['unsure'])
    assert go(w, 'Sorry, here is a poem.')['steps'] == ['Boil the pasta for 9 minutes.', 'Toss with the garlic.']
def test_captions_that_a_page_links_to(read):
    go = lambda u, P: read.page.evaluate("""async([u,P])=>{window.api=async(p,q)=>{const k=Object.keys(P).find(k=>q.url.startsWith(k));if(!k)throw Error('no');return{url:q.url,html:P[k]}};try{const r=await Post.open(u);return[r.title,r.ingredients.map(i=>[i.amount,i.unit,i.item].join(' ')),r.heard,r.unsure]}catch(e){return[e.message,e.go]}}""", [u, P])
    srt = '1\n00:00:00,100 --> 00:00:03,000\nadd two cups of flour and\n\n2\n00:00:03,000 --> 00:00:06,000\none teaspoon of salt then mix in\n\n3\n00:00:06,000 --> 00:00:09,000\na cup of milk and bake it for twenty minutes\n'
    u = 'https://www.facebook.com/watch/videos/123'; r = go(u, {u: '<meta property="og:description" content="4K views · 9 reactions | Easy Milk Bread! | Ann Cooks">{"captions_url":"https:\\/\\/cdn.fbcdn.net\\/a.srt?x=1\\u0026y=2"}', 'https://cdn.fbcdn.net/a.srt?x=1&y=2': srt}); assert r[1] == ['2 cup flour', '1 teaspoon salt', '1 cup milk'] and r[2] and 'Milk Bread' in r[0], r
    u = 'https://www.youtube.com/watch?v=abcdefghijk'; page = lambda q: '{"shortDescription":"Milk Bread\\nIngredients\\n2 cups flour\\n1 tsp salt\\nmilk\\nBake it.","captions":{"captionTracks":[{"baseUrl":"https://www.youtube.com/api/timedtext?v=1%s","languageCode":"en","kind":"asr"}],"audioTracks":[]}}' % q
    xml = '<?xml version="1.0"?><transcript><text start="0">add two cups of flour and one teaspoon of salt then it&amp;#39;s time to</text><text start="3">mix in a cup of milk and bake it for twenty minutes</text></transcript>'
    r = go(u, {u: page(''), 'https://www.youtube.com/api/timedtext': xml}); assert r[1][-1] == '1 cup milk' and r[2] and any('came from the video' in x for x in r[3]), r
    r = go(u, {u: page('\\u0026exp=xpe'), 'https://www.youtube.com/api/timedtext': xml}); assert not r[2] and r[1][-1].strip() == 'milk'      # it asks for its own player's token, so it is left alone
    u = 'https://www.facebook.com/watch/videos/9'; r = go(u, {u: '<meta property="og:description" content="Only 4 ingredients! Recipe here: https://ann.example.com/dip/ #dip">'}); assert r == ['That post leads to ann.example.com, but the recipe there could not be read.', 'https://ann.example.com/dip/']
def test_a_recipe_that_is_only_spoken(read):
    go = lambda u, h, said='add two cups of flour and one teaspoon of salt then mix in a cup of milk and bake it for twenty minutes': read.page.evaluate("""async([u,h,said])=>{let asked=[];window.api=async()=>({url:u,html:h});Post.useEars(async v=>{asked.push(v);return said});try{const r=await Post.open(u);return[r.title,r.ingredients.map(i=>i.item),r.heard,r.unsure[0],asked]}catch(e){return[e.message,e.words,asked]}finally{Post.useEars(null)}}""", [u, h, said])
    v = '{"browser_native_hd_url":"https:\\/\\/video-1.xx.fbcdn.net\\/hd.mp4","browser_native_sd_url":"https:\\/\\/video-1.xx.fbcdn.net\\/sd.mp4?a=1\\u0026b=2"}'; page = lambda t, v=v: f'<meta property="og:description" content="{t}">{v}'
    r = go('https://www.facebook.com/reel/123', page('The best milk bread ever! #bread')); assert r[1] == ['flour', 'salt', 'milk'] and r[2] and 'what is said in the video' in r[3] and r[4] == ['https://video-1.xx.fbcdn.net/sd.mp4?a=1&b=2'], r
    assert go('https://www.instagram.com/reel/x1/', page('So good', '{"video_versions":[{"type":101,"url":"https:\\/\\/scontent.cdninstagram.com\\/v.mp4"}]}'))[4] == ['https://scontent.cdninstagram.com/v.mp4']
    # not when the words hold the recipe, for a picture, for a video kept somewhere else, or when nobody says a recipe
    assert go('https://www.facebook.com/reel/123', page('Milk Bread. Ingredients: 2 cups flour, 1 tsp salt, 1 cup milk. Directions: Mix it all. Bake 20 minutes.'))[4] == []
    assert go('https://www.facebook.com/ann/posts/123', page('So good'))[2] == [] and go('https://www.facebook.com/reel/123', page('So good', v.replace('fbcdn.net', 'evil.example')))[2] == []
    r = go('https://www.facebook.com/reel/123', page('So good'), 'this is my kitchen and I love to dance in it every single day with you'); assert 'No recipe was found' in r[0] and 'love to dance' in r[1]
def test_ingredients_on_a_pin(read):
    r = read.page.evaluate("""async()=>{window.api=async(p,q)=>{if(!q.url.includes('pinterest'))throw Error('no');return{url:q.url,html:'<script type="application/ld+json">{"name":"Roll-Ups","recipeYield":"6","recipeIngredient":["1 lb Shrimp, large","4 cloves Garlic"]}</script>{"link":"https://ann.example.com/rolls/?a=1\\\\u0026b=2"}'}};const r=await Post.open('https://www.pinterest.com/pin/123456789012/');return[r.title,r.servings,r.web,r.ingredients.map(i=>i.item),r.unsure[0]]}""")
    assert r[:4] == ['Roll-Ups', '6 servings', 'https://ann.example.com/rolls/?a=1&b=2', ['Shrimp, large', 'Garlic']] and 'ann.example.com did not let' in r[4], r

def test_amounts_after_the_item(read):
    """Many Italian and Spanish sites write "Sugar 200 g". The amount still belongs in its own box."""
    page = '<html lang="it"><h1>Torta</h1><script type="application/ld+json">' + json.dumps({'@type': 'Recipe', 'name': 'Torta', 'recipeIngredient': ['Farina 00 1 kg', 'Uova 8', 'Biscotti (circa 42 pezzi) 350 g', 'Zucchero 200 g', 'Latte 1,5 l', 'Cacao amaro q.b.'], 'recipeInstructions': ['Mescolare bene tutti gli ingredienti in una ciotola grande.', 'Cuocere in forno per quaranta minuti.']}) + '</script></html>'
    r = read(page); assert [(i['amount'], i['unit'], i['item']) for i in r['ingredients']] == [('1', 'kg', 'Farina 00'), ('8', '', 'Uova'), ('350', 'g', 'Biscotti (circa 42 pezzi)'), ('200', 'g', 'Zucchero'), ('1.5', 'l', 'Latte'), ('', '', 'Cacao amaro q.b.')]
    assert not any('amounts are missing' in u for u in r.get('unsure') or [])
    # one name that happens to end in a number is left alone
    r = read(page.replace('Farina 00 1 kg', '1 kg Farina 00').replace('Uova 8', '8 uova').replace('Biscotti (circa 42 pezzi) 350 g', '350 g biscotti').replace('Zucchero 200 g', '200 g zucchero').replace('Latte 1,5 l', 'Farina tipo 00')); assert r['ingredients'][4] == {'amount': '', 'unit': '', 'item': 'Farina tipo 00'}
# what stands around a post on the page: names, times, likes, and what other people wrote under it
BEST = "async a=>{const r=await Post.best(a);return r&&{title:r.title,food:r.ingredients.filter(i=>i.item).map(i=>[i.amount,i.unit,i.item].filter(Boolean).join(' ')),steps:r.steps,unsure:r.unsure}}"
OAT = 'Oat bars, the ones from last week\nIngredients\n200g oats\n80g butter\n2.5g salt\n1 egg\nDirections\nMix it all.\nBake for 20 minutes.'
def test_comments_are_not_part_of_the_recipe(read):
    best = lambda t, **k: read.page.evaluate(BEST, {'written': t, **k}); bars = ['200 gram oats', '80 gram butter', '2.5 gram salt', '1 egg']
    talk = '85w\nsam.b148\nyum\n1wReply\nkitchen_kim\n• 200g oats = 2 cups\n• 80g butter = 6 tablespoons\n• 2.5g salt = 1/2 teaspoon\nThere you go!\n4w57 likesReply\nView replies (4)\nlee\nMy oven only goes to 170, I used 1 cup of milk\n12w10 likesReply'
    r = best('anna.bakes\n•\nFollow\nOriginal audio\n25.9K likes\n' + OAT + '\n' + talk); assert r['food'] == bars and r['steps'] == ['Mix it all.', 'Bake for 20 minutes.'], r
    # nobody wrote a recipe: a few amounts from different people do not make one
    assert best('anna.bakes\nMy best oat bars ever, come and get them at the shop!\n61w\nsam\nI take 2 cups of oats\n10wReply\nkim\nand 1 cup of butter with 3 eggs\n33w\n2 likesReply\nSee translation\nlee\nMine has 2 tbsp sugar\n40wReply') is None
    # the recipe is in a comment
    r = best('Anna Baker\nOat bars! The recipe is in the comments\n47\n6\n28\nSam\n3h\nLooks great\nReply\nAnna Baker\n2h\nAuthor\n' + OAT + '\nReply\nKim\n1h\nI put in 3 cups of sugar and 2 tbsp honey\nReply'); assert r['food'] == bars and len(r['steps']) == 2, r
    r = best('Oat bars\nposted by someone\n19\nHot\nTop\nanna\n21·\n3 years ago\n' + OAT + '\nslayer of ovens\n7·\n3 years ago\nI wish there were fewer adverts, it costs 5 cups of coffee'); assert r['food'] == bars and r['steps'][:2] == ['Mix it all.', 'Bake for 20 minutes.'] and len(r['steps']) == 2, r
def test_words_a_site_hides_in_a_post(read):
    r = read.page.evaluate(BEST, {'written': 'Facebook\n' * 30 + 'a\u034f\nk\u034f\n7\u034f\n' + OAT + '\n\n#oats #bars See less\n' + 'Facebook\n' * 30, 'title': '(20+) Facebook'})
    r2 = read.page.evaluate(BEST, {'written': 'Oat bars\nLikes\n115K\nViews\n3M\n' + OAT}); assert r2['food'] == r['food'], r2
    assert r['food'] == ['200 gram oats', '80 gram butter', '2.5 gram salt', '1 egg'] and r['steps'] == ['Mix it all.', 'Bake for 20 minutes.'] and r['title'] == 'Oat bars, the ones from last week', r
def test_a_page_without_a_recipe_is_not_guessed_at(read):
    page = 'How to look after your pans\nCook Channel\n21.2M subscribers\nSubscribe\n10,752,247 views\nHere is what you need to know about pans.\nPan one\nWash it by hand, never put it in the machine\nLicensed music\nSoft butter song\nCook Channel\n2 pans on sale at the shop\nBest chocolate cake in 10 minutes\nSweet Kitchen\n3.4M views\n2 years ago\n5 dinners with chicken\nEasy Food\n880K views\n1 month ago'
    assert read.page.evaluate(BEST, {'written': page}) is None and read.page.evaluate('t=>Post.read(t)', page) is None
# lists the way people write them
SEEN = "t=>{const r=Post.read(t);return r&&{title:r.title,all:r.ingredients.map(i=>[i.amount,i.unit,i.item].filter(Boolean).join(' ')),steps:r.steps,notes:r.notes,servings:r.servings}}"
HOW = '\n\nMethod\n1. Heat the pot.\n2. Add everything and cook for 10 minutes.\n3. Serve it hot.'
def test_the_amount_after_the_name(read):
    go = lambda t: read.page.evaluate(SEEN, t)
    r = go('Ham and Rice Soup\n\nIngredients, makes 4 serves\n✅ Fish Stock, 3 cups (700ml)\n✅ Plain Yogurt, 1 tub (approx. 200g)\n✅ Cooked Ham, 2 lb (900g), diced\n✅ Dry Rice, 1 cup (approx. 180g)\n✅ Fresh Spinach, 2 large handfuls\n✅ Salt & Pepper, to taste' + HOW)
    assert r['all'] == ['3 cup Fish Stock (700ml)', '1 tub Plain Yogurt (approx. 200g)', '2 pound Cooked Ham (900g), diced', '1 cup Dry Rice (approx. 180g)', '2 large handfuls Fresh Spinach', 'Salt & Pepper, to taste'] and len(r['steps']) == 3 and r['title'] == 'Ham and Rice Soup' and r['servings'].startswith('4 serv'), r
    r = go('INGREDIENTS\n\nFor the cake:\n\n• Carrots (grated) — about 1⅓ cups\n• Eggs — 2 large\n• Honey — ⅓ cup (100 g), or ⅓ cup sugar\n• Oil — 6 tbsp (85 g)\n• Salt — A pinch\n\nFor the topping:\n\n• Cream Cheese — ¾ cup (180 g)\n• Honey — 1–2 tbsp\n\nINSTRUCTIONS\n\n1. Mash the carrots, about 1⅓ cups.\n\n2. Mix in 6 tablespoons of oil.')
    assert r['all'] == ['For the cake:', '1 1/3 cup Carrots (grated)', '2 large Eggs', '1/3 cup Honey (100 g), or 1/3 cup sugar', '6 tablespoon Oil (85 g)', '1 pinch Salt', 'For the topping:', '3/4 cup Cream Cheese (180 g)', '1-2 tablespoon Honey'] and len(r['steps']) == 2, r
def test_names_of_the_parts_without_a_colon(read):
    r = read.page.evaluate(SEEN, 'Fish Rice Bowl\nRecipe\n**Fish Spices\n- 1 tablespoon paprika\n- 1 teaspoon salt\n- 1 tablespoon oil to cook\n**Green Sauce\n- 1 whole small onion\n- Chopped dill\n- 2 cups cream')
    assert r['all'] == ['Fish Spices:', '1 tablespoon paprika', '1 teaspoon salt', '1 tablespoon oil to cook', 'Green Sauce:', '1 whole small onion', 'Chopped dill', '2 cup cream'], r
    r = read.page.evaluate(SEEN, 'Rice for two\nIngredients\nFor Rice\n2 cups rice\n4 cups water\n\nTo fry greens\n¼ cup carrots\n½ teaspoon salt\n\nSauce + noodles\n2 cups milk\n1 tablespoon butter')
    assert r['all'] == ['For Rice:', '2 cup rice', '4 cup water', 'To fry greens:', '1/4 cup carrots', '1/2 teaspoon salt', 'Sauce + noodles:', '2 cup milk', '1 tablespoon butter'], r
def test_a_list_in_one_sentence(read):
    r = read.page.evaluate(SEEN, 'Garlic Rice at home! So tasty.\n\n🍚 Ingredients\n\nRice, garlic, onion, green chilli, oil, salt, fresh coriander leaves, spices\n\nKeywords:\n\ngarlic rice recipe\nrice recipe\neasy garlic rice')
    assert r['all'] == ['Rice', 'garlic', 'onion', 'green chilli', 'oil', 'salt', 'fresh coriander leaves', 'spices'] and not r['steps'], r
def test_links_and_search_words_are_not_food(read):
    r = read.page.evaluate(SEEN, 'Lemon Rice\n\nIngredients:\n• 1 cup rice\n• 2 tsp oil\n• 1 lemon\n• Salt\n\nInstructions:\n1. Boil the rice.\n2. Add the lemon, mix well and enjoy.\n\n🌟🌟🌟🌟🌟🌟\n\nrice\nrice recipe\nhow to make rice\nlemon rice recipe\nveg rice\neasy rice recipe\nRice recipe at home\n\n🌟🌟🌟🌟🌟🌟')
    assert len(r['all']) == 4 and r['steps'] == ['Boil the rice.', 'Add the lemon, mix well and enjoy.'], r
    r = read.page.evaluate(SEEN, 'Sopa de arroz\nINGREDIENTES:\n1 taza de arroz\n2 cucharadas de aceite\n1 cebolla\n100 gramos de queso\n.\nHaga clic en el siguiente enlace para ver otras recetas\nlinks.example/anna')
    assert len(r['all']) == 4, r
def test_the_oven_and_the_pan_are_kept(read):
    r = read.page.evaluate(SEEN, 'Oat bread\nIngredients\n220g flour\n8g baking powder\n2 eggs\n\nPAN SIZE - 8 x 4 inches\nOVEN TEMP 350F (176C)\nTIME - 40-45 MINUTES')
    assert len(r['all']) == 3 and '350F' in r['notes'] and '40-45' in r['notes'] and '8 x 4' in r['notes'], r
def test_praise_is_not_a_list_of_ingredients(read):
    assert read.page.evaluate(SEEN, 'The best noodles\n\nINGREDIENTS: 👇\n➡️ PRINTABLE RECIPE: https://anna.example/p/1\n\nThese noodles are CRAZY good! Wait until you see how silky this sauce gets.\nWhy you will love this one:\n• Creamy and silky without being too heavy\n• Perfect for an easy dinner with butter\n• The sauce coats every noodle beautifully\n• Simple ingredients, but restaurant flavor') is None

def test_times_beside_a_name_are_not_amounts(read):
    assert read.page.evaluate(SEEN, 'Anna\n•\n3h\nOpen this post\n\nLeek & Walnut Tart\nhttps://\ncook.example/recipe\ns/dinner/leek-walnut-tart/\n\nCook Weekly · 7d\nLeek & Walnut Tart\nThis winter make a leek and walnut tart with butter\n120 saved') is None
def test_one_x_is_a_count(read):
    r = read.page.evaluate(SEEN, 'Two minute lazy Apple Crumble\n\nIngredients;\n1x pack of 4 Annas Snack Apple Pies\n2x Pouches of Happy Cow Greek Style Peach Yogurt\n\nHeat the pies in the microwave for 1 minute, until hot.\n\nPour the yogurt over the top and serve.')
    assert [x.split(' ')[0] for x in r['all']] == ['1', '2'] and r['all'][0].endswith('Apple Pies') and not any(' x ' in x for x in r['all']) and len(r['steps']) == 2 and 'Apple Crumble' in r['title'], r
def test_a_post_that_was_cut_short(read):
    r = read.page.evaluate("t=>Post.read(t)", 'Rice bowl\nIngredients:\n2 cups rice\n4 cups water\n1 tbsp oil\n1 tsp salt\n\nTo fry greens...'); assert any('cut short' in x for x in r['unsure']) and len([i for i in r['ingredients'] if i['item']]) == 4, r
SITE = "h=>{const r=Reader.read(h,'https://annas.example/p/1');return{title:r.title,servings:r.servings,all:r.ingredients.map(i=>[i.amount,i.unit,i.item].filter(Boolean).join(' ')),steps:r.steps,unsure:r.unsure||[]}}"
def test_a_page_with_a_second_part_and_the_name_of_the_site_on_top(read):
    li = lambda *a: '<ul>' + ''.join(f'<li><p>{x}</p></li>' for x in a) + '</ul>'
    r = read.page.evaluate(SITE, '<title>Tomato Noodles (30 Mins) - by Anna</title><meta property="og:title" content="Tomato &amp; Basil Noodles"><h1>Annas Kitchen</h1><h1>Tomato &amp; Basil Noodles</h1><p>So good.</p><h1>Ingredients:<div><div><button>Link</button></div></div></h1><p>(serves 4)</p>' + li('400 g noodles', '1 tbsp salt, for the water') + '<h4>Sauce:</h4>' + li('2 tbsp olive oil', '6 garlic cloves', '500 g tomatoes', 'Black pepper, to taste') + '<h4>Optional for serving:</h4>' + li('Extra cheese') + '<p>Kitchen utensils: a large pot; a knife</p><h1>Method:</h1><ol><li><p>Boil the noodles in a large pot of water.</p></li><li><p>Fry the garlic in the oil until it smells good.</p></li></ol><h2>This post is for paid subscribers</h2><p>Subscribe</p>')
    assert r['title'] == 'Tomato & Basil Noodles' and r['all'] == ['400 gram noodles', '1 tablespoon salt, for the water', 'Sauce:', '2 tablespoon olive oil', '6 garlic cloves', '500 gram tomatoes', 'Black pepper, to taste', 'Optional for serving:', 'Extra cheese'] and len(r['steps']) == 2 and '4' in r['servings'], r
    assert any('paying' in x for x in r['unsure']), r
def test_steps_that_sit_in_the_list_of_ingredients(read):
    r = read.page.evaluate(SITE, '<title>Olive Rice - Easy Dinners with Videos by Chef Anna - ANNAS</title><meta property="og:title" content="Olive Rice - Easy Dinners with Videos by Chef Anna - ANNAS"><meta property="og:site_name" content="Annas"><div class="ingredients-box"><h4>Ingredients</h4><ul><li>2 cups rice</li><li>4 tbsp olive oil</li><li>1 cup olives</li></ul><h4>Steps</h4><ul class="steps"><li><span>Step 1</span><p>Boil the rice until it is soft.</p></li><li><span>Step 2</span><p>Stir in the oil and the olives, and serve.</p></li></ul></div>')
    one = read.page.evaluate(SITE, '<h1>Crumble</h1><h2>Ingredients</h2><ul><li>1x pack of apple pies</li><li>2x pouches of yogurt</li></ul><h2>Method</h2><p>Heat the pies until they are hot, then pour the yogurt over them.</p>'); assert [x.split(' ')[1] for x in one['all']] == ['pack', 'pouches'] or [x.split(' ')[1] for x in one['all']] == ['pack', 'pouch'], one
    assert r['title'] == 'Olive Rice' and len(r['all']) == 3 and r['steps'] == ['Boil the rice until it is soft.', 'Stir in the oil and the olives, and serve.'], r
def test_food_that_sounds_like_a_part(read):
    r = read.page.evaluate("t=>Post.read(t)", 'Rice Bowl\nIngredients:\nCrispy fish:\n4 fish fillets\n1 cup flour\nGarlic powder\nItalian seasoning\nPaprika\n\nLemon Sauce:\n2 cups cream\n14 cup pasta water\nParmesan to garnish\nOlive oil\n\nSteps:\n1. Fry the fish.\n2. Heat the cream.')
    all = [' '.join(filter(None, [i['amount'], i['unit'], i['item']])) for i in r['ingredients']]
    assert 'Italian seasoning' in all and 'Parmesan to garnish' in all and 'Lemon Sauce:' in all, all
    assert '14 cup pasta water' in all and any('14 cup' in x and '1/4' in x for x in r['unsure']), r['unsure']
    assert not any('1/4' in x for x in read.page.evaluate("t=>Post.read(t)", 'Soup\nIngredients:\n12 oz pasta\n14 oz tomatoes\n2 cups water\n1 tsp salt\nSteps:\n1. Boil it all.')['unsure'])
OPENED = "async([h,url])=>{window.api=async()=>({html:h,url});try{return await Post.open(url)}catch(e){return{error:e.message}}}"
def test_a_small_site_that_keeps_the_words_in_its_description(read):
    say = 'Tuna Rice Bowl&#10;&#10;Ingredients:&#10;1 can tuna&#10;2 cups rice&#10;1 tbsp soy sauce&#10;&#10;Steps:&#10;1. Cook the rice.&#10;2. Stir in the tuna and the soy sauce.'
    r = read.page.evaluate(OPENED, [f'<title>Anna: "Tuna"</title><meta property="og:description" content="{say}"><body><p>Press to open the app</p></body>', 'https://small.example/@anna/12'])
    assert r.get('title') == 'Tuna Rice Bowl' and len(r['ingredients']) == 3 and len(r['steps']) == 2, r
def test_the_name_is_in_the_address(read):
    r = read.page.evaluate(OPENED, ['<title>Post by @anna · 1 image</title><meta property="og:title" content="Post by @anna · 1 image"><h2>Ingredients:</h2><ul><li>1 lb salmon</li><li>1 cup rice</li><li>1 tbsp oil</li></ul><h2>Instructions:</h2><ol><li>Cook the rice until it is soft.</li><li>Fry the salmon in the oil for 5 minutes.</li></ol>', 'https://small.example/anna/760148/quick-salmon-and-rice-bowl'])
    assert r.get('title') == 'Quick salmon and rice bowl', r
def test_a_list_inside_a_heading(read):
    r = read.page.evaluate(SITE, '<h1>Rice Bowl</h1><h4>Method</h4><p>Cook the rice in the water until it is soft, then stir in the butter and the salt.</p><h4>Ingredients</h4><h5>• 2 cups rice<br>• 4 cups water<br>• 50g butter<br>• salt<br>• coriander leaves and extra yoghurt</h5>'); assert len(r['all']) == 5 and r['all'][-1].startswith('coriander'), r
READ = "t=>{const r=Post.read(t);return r&&{title:r.title,all:r.ingredients.map(i=>[i.amount,i.unit,i.item].filter(Boolean).join(' ')),steps:r.steps,notes:r.notes,unsure:r.unsure}}"
RETOLD = '''Bean Stew for a Busy Night
A warm and filling stew that takes no effort, ready in half an hour.
%s
- 2 cans white beans
- 1 cup chicken broth
- 2 tbsp olive oil
- 1 packet (1 oz) onion soup mix
%s
Why it works
The beans make their own thick sauce.
%s
1. **Warm the oil:** Heat the olive oil in a large pot.
2. **Add the rest:** Stir in the beans, the broth and the soup mix.
3. Simmer for 20 minutes until thick.
Tips
- Use black beans for a change.
Keywords: bean stew recipe,easy bean stew,one pot beans'''
@pytest.mark.parametrize('ing,how', [('What you need', 'Quick method'), ("#### Ingredients You'll Need", '#### Step-by-Step Instructions'), ("**Ingredients You'll Need:**", '**Simple Instructions:**'), ('Ingredients (makes 4 bowls):', 'Directions:')])
def test_a_recipe_that_is_told_a_second_time(read, ing, how):
    """Some sites put a summary under a post, which tells the same recipe again. It is one recipe, not two."""
    want = ['white beans', 'chicken broth', 'olive oil', 'onion soup mix']; again = RETOLD % (ing, '', how); short = 'Bean Stew \U0001f372\nIngredients:\n\u2022 2 cans white beans\n\u2022 1 cup chicken broth\n\u2022 2 tbsp olive oil\n\u2022 1 packet (1 oz) onion soup mix\n'
    r = read.page.evaluate(SEEN, short + 'Directions:\nHeat the oil in a pot.\nStir in everything else.\nSimmer for 20 minutes.\n#stew\n' + again)
    assert len(r['all']) == 4 and all(w in x for w, x in zip(want, r['all'])) and len(r['steps']) == 3 and r['title'] == 'Bean Stew', r
    # the first telling has no directions, so the second one, which has them, is taken
    r = read.page.evaluate(SEEN, short + '\u2026\nSome dinners are too good to forget\n#stew\n' + again)
    assert len(r['all']) == 4 and all(w in x for w, x in zip(want, r['all'])) and len(r['steps']) == 3 and 'Bean Stew' in r['title'], r
    r = read.page.evaluate(SEEN, again); assert len(r['all']) == 4 and len(r['steps']) == 3, r
def test_two_parts_are_not_the_same_recipe_twice(read):
    r = read.page.evaluate(SEEN, 'Lemon Cake\nIngredients for the cake:\n2 cups flour\n1 cup sugar\n3 eggs\nIngredients for the icing:\n1 cup icing sugar\n2 tbsp lemon juice\nDirections:\n1. Mix and bake it all for 30 minutes.\n2. Stir the icing and pour it over the cake.'); assert len([x for x in r['all'] if x[-1] != ':']) == 5, r
def test_a_list_sorted_by_shelf(read):
    """Pins sort the list by where things stand in the shop. Those names stand between the dots, without one of their own."""
    r = read.page.evaluate(SEEN, 'Leek Soup\nIngredients\nProduce\n\u2022 3 Leeks\n\u2022 2 cloves Garlic\nPasta & Grains\n\u2022 1/2 cup White rice\nBaking & Spices\n\u2022 1 tsp Salt\nOils & Vinegars\n\u2022 1 tbsp Olive oil\nDairy\n\u2022 1 cup Milk')
    assert [x for x in r['all'] if x[-1] != ':'] == ['3 Leeks', '2 clove Garlic', '1/2 cup White rice', '1 teaspoon Salt', '1 tablespoon Olive oil', '1 cup Milk'], r
def test_a_list_told_in_one_sentence(read):
    r = read.page.evaluate(SEEN, 'ALB\u00d3NDIGAS EN SALSA \U0001f35d\n1 kilo de carne picada cocida 1 hora en agua con sal. Para la salsa: aceite, 3 zanahorias, 2 cebollas, un chorro de vinagre y 1 litro de caldo de pollo, bien triturado. Se junta todo y se deja reducir hasta que la salsa quede espesa.\nGuarda la receta y cu\u00e9ntame: \u00bfte gusta picante?')
    all = [x for x in r['all'] if x[-1] != ':']; assert len(all) == 6 and all[0].startswith('1 kilo') and 'zanahorias' in all[2] and 'vinagre' in all[4] and all[5].startswith('1 litro'), r
    assert not any(x.startswith('1 hora') for x in all) and any('Se junta todo' in s for s in r['steps']) and r['title'] == 'Alb\u00f3ndigas En Salsa', r
def test_the_name_is_only_in_the_search_words(read):
    r = read.page.evaluate(SEEN, '#SopaDeTomate#Keto#SinGluten\nFull recipe Link \U0001f517 in bio!\nIngredientes:\n* 3 tomates\n* 1 taza de caldo\n* 2 cucharadas de aceite\nPreparaci\u00f3n:\n1. Corta los tomates.\n2. Cocina todo 20 minutos.'); assert r['title'] == 'Sopa De Tomate' and len(r['all']) == 3, r
def test_tiktok_without_its_short_answer(read):
    """The short answer for other websites often comes without the words. The page of the video has them."""
    say = 'Peach Toast \\ud83c\\udf51\\n\\nIngredients:\\n2 slices bread\\n1 peach\\n1 tbsp honey\\n\\nDirections:\\n1. Toast the bread.\\n2. Slice the peach on top and add the honey.'
    f = """async([P])=>{window.api=async(p,q)=>{const k=Object.keys(P).find(k=>q.url.startsWith(k));if(!k)throw Error('no');return{url:q.url,html:P[k]}};try{const r=await Post.open('https://www.tiktok.com/@ann/video/12');return[r.title,r.web,r.ingredients.length,r.steps.length]}catch(e){return e.message}}"""
    empty = '{"version":"1.0","type":"video","provider_name":"TikTok"}'
    page = '<title>TikTok - Make Your Day</title><script type="application/json">{"seo":{"desc":"Make your day"},"detail":{"itemInfo":{"itemStruct":{"id":"12","desc":"%s","author":{"nickname":"Ann"}}}},"more":[{"desc":"Something else"}]}</script>' % say
    assert read.page.evaluate(f, [{'https://www.tiktok.com/oembed': empty, 'https://www.tiktok.com/@ann/video/12': page}]) == ['Peach Toast', 'https://www.tiktok.com/@ann/video/12', 3, 2]
    assert 'did not show' in read.page.evaluate(f, [{'https://www.tiktok.com/oembed': empty, 'https://www.tiktok.com/@ann/video/12': '<title>TikTok</title>'}])
def test_no_direction_is_lost_when_a_recipe_is_told_twice(read):
    list = 'Ingredients:\n6 chicken cutlets\n1/2 cup yogurt\n1 cup parmesan cheese\n2 green onions, sliced\n'
    first = 'Cheesy Chicken\nThe best one.\n' + list + 'Directions:\nHeat the oven to 400 degrees. Arrange the chicken in a dish.\nIn a bowl, stir the yogurt and the cheese and spread it over the chicken.\nWithout taking it out, turn the oven up until the top is brown. The dish then has to stand for 5 minutes.\n'
    for between in ('\U0001f9d1\u200d\U0001f373: Anna\n#chicken\n#dinner\n', ''):
        r = read.page.evaluate(SEEN, first + between + 'Cheesy Chicken\n' + list + 'Directions:\n1. Heat the oven.\n2. Bake it.'); assert len(r['all']) == 4 and '5 minutes' in ' '.join(r['steps']) and 'Bake it' not in ' '.join(r['steps']), r
def test_a_list_with_dots_in_one_long_line(read):
    r = read.page.evaluate('async t=>{const r=await Post.best({written:t});return{title:r.title,all:r.ingredients.map(i=>[i.amount,i.unit,i.item].filter(Boolean).join(" ")),steps:r.steps}}', '4 ingredients, hardly any work, and dinner is done \U0001f64c \U0001f90d Slow Cooker Garlic Pasta \u2022 2\u20133 chicken breasts \u2022 12 oz bow tie pasta \u2022 1 bottle Tasty Wings Garlic Sauce \u2022 2 cups chicken broth Add chicken, garlic sauce, and broth to your slow cooker. Cover and cook on low for 4 hours, and then shred it. Then stir in the pasta, and cook on high for 30 minutes, so that it is soft. Save this for a busy night, friends! #pasta')
    assert len(r['all']) == 4 and 'Garlic Sauce' in r['all'][2] and r['title'] == 'Slow Cooker Garlic Pasta' and len(r['steps']) >= 1 and r['steps'][0].startswith('Add chicken'), r
def test_chatter_under_a_list_with_dots(read):
    r = read.page.evaluate(SEEN, 'Oat Pancakes\nIngredients\n\u2022 2 cups oats\n\u2022 2 eggs\n\u2022 1 cup milk\n\u2022 pinch of salt\nSome things are too good to forget\nSearch Results for \u201cFluffy Things\u201d \u2013 Annas Place'); assert len(r['all']) == 4, r
    r = read.page.evaluate(SEEN, 'La receta que piden: arroz con leche suave, ideal para fiestas y reuniones.\nIngredientes (porciones para 6-8)\n- 1 taza de arroz\n- 4 tazas de leche\n- 1 raja de canela\nPreparaci\u00f3n\n1. Lava el arroz.\n2. Cocina todo 20 minutos.'); assert r['title'] == 'Arroz con leche suave' and len(r['all']) == 3, r
INPOST = 'async t=>{const r=await Post.best({written:t});return r&&{title:r.title,all:r.ingredients.map(i=>[i.amount,i.unit,i.item].filter(Boolean).join(" ")),steps:r.steps,unsure:r.unsure}}'
def test_a_story_about_food_is_not_a_recipe(read):
    assert read.page.evaluate(INPOST, "I\u2019m telling you now, this neither looks nor smells good, it wasn\u2019t my idea, and I may be wasting a $20 ham.\nBut we\u2019re trusting canned pineapple and mustard powder here. Just saying. So we will know in 8 hours.\nOk so we\u2019re halfway and it looks fine? I keep waiting for the sauce to thicken and it keeps not doing that.\nPeople asked what is in it; it was a ham, one packet of mustard powder, and one can of pineapple. That\u2019s all.\nOkay now we\u2019re talking. Sliced up nicely, and the sauce thickened, so I\u2019m going to let it sit while the potatoes finish and then we will eat.") is None
def test_directions_with_the_amounts_in_them(read):
    r = read.page.evaluate(INPOST, "If you want something easy for a slow morning, try this Apple Toast Bake. It's what we'll be having on Sunday, and then again on Monday!\nIt takes about 10 minutes, so it is quick and it makes the whole house smell good.\n1. Heat the oven to 350\u00b0F.\n2. Open a can of apple slices and set the syrup aside. Then cut the bread and add it to a large bowl.\n3. In another bowl, whisk together 4 eggs, 1/2 cup milk and 1/4 tsp salt. Pour it over the bread.\n4. If you like, stir together 1/3 cup brown sugar and 1/3 cup chopped pecans and add it.\n5. Bake for about 35 minutes, and then drizzle the syrup over the top.")
    assert r and r['title'] == 'Apple Toast Bake' and r['steps'][0].startswith('Heat the oven') and not any('drizzle' in i for i in r['all']) and not any('video' in u for u in r['unsure']), r
    assert {'4 eggs', '1/2 cup milk', '1/4 teaspoon salt', '1/3 cup brown sugar', '1/3 cup chopped pecans'} <= set(r['all']) and len(r['steps']) >= 5 and any('directions' in u for u in r['unsure']), r
def test_a_short_recipe_in_two_sentences(read):
    r = read.page.evaluate(INPOST, "Anna Cooks\n\n\u00b7 12-17\nBanana fritters with just 2 ingredients, no milk! Mash 1 very ripe banana until smooth, whisk in 2 eggs, then spoon it into a pan with a little cooking spray. Cook until golden brown on each side. Would you try it? #BananaFritters #EasyFood\n2-Ingredient Banana Fritters\nLooking for a simple breakfast? Start by mashing the banana. Next, whisk in the two eggs until well combined.\nHeat a pan over medium heat and add a little cooking spray. Cook them until the edges look set.")
    assert r and 'fritters' in r['title'].lower() and len(r['steps']) == 2 and [i for i in r['all'] if i[0].isdigit()] == ['1 very ripe banana', '2 eggs'], r
def test_a_recipe_without_any_amount(read):
    r = read.page.evaluate(INPOST, "Home Tips\n\n\u00b7 9h ago\nStop Buying Waffles! Make These Easy 3-Ingredient Banana Oat Waffles at Home \U0001f60d\n\nWho knew homemade waffles could be this easy? \U0001f929\n\nBlend oats into flour, add a ripe banana, eggs, baking powder, and vanilla. Blend until smooth, cook until golden brown, and finish with a delicious drizzle of honey!\n\nSave this recipe and follow for more!\n#OatWaffles #EasyRecipes")
    assert r and r['title'].endswith('Banana Oat Waffles') and [i for i in r['all']] == ['oats', 'ripe banana', 'eggs', 'baking powder', 'vanilla', 'honey'] and r['steps'][0].startswith('Blend oats') and len(r['steps']) == 2, r
def test_cleaning_is_not_cooking(read):
    assert read.page.evaluate(INPOST, 'How to clean your oven! Mix 1/2 cup baking soda with 3 tbsp water. Spread it in the oven and leave it over night. Spray with 1 cup vinegar and wipe it off. So easy! #cleaning') is None
def test_brackets_inside_brackets(read):
    r = read.page.evaluate("h=>Reader.read(h,'https://cook.example/soup').ingredients.map(i=>i.item)", '<script type="application/ld+json">{"@type":"Recipe","name":"Soup","recipeIngredient":["4 slices bacon ((chopped))","2 chicken breasts ( (about 1 lb))","1 cup rice (long (or short) grain)"],"recipeInstructions":["Boil it all."]}</script>'); assert r == ['bacon (chopped)', 'chicken breasts (about 1 lb)', 'rice (long (or short) grain)'], r
def test_fancy_letters(read):
    bold = lambda s: ''.join(chr(0x1D5D4 + ord(c) - 65) if 'A' <= c <= 'Z' else chr(0x1D5EE + ord(c) - 97) if 'a' <= c <= 'z' else c for c in s)
    r = read.page.evaluate(INPOST, f'{bold("Onion Soup")}\n{bold("Ingredients")}\n4 tbsp butter\n1 onion\n3 cups broth\n{bold("Instructions")}\n{bold("Cook")}. Melt the butter and cook the onion for 4 minutes.\n{bold("Simmer")}. Stir in the broth and simmer.'); assert r['title'] == 'Onion Soup' and len(r['all']) == 3 and len(r['steps']) == 2 and r['steps'][0].startswith('Cook. Melt'), r
NEAT = """Toasted Oat Pear Loaf 🍐

Tell me who you would share it with!!

Ingredients
-3 ripe pears (the softer the better)
-9 tbsp unsalted butter (about ~½ cup once melted)
-1½ cups all-purpose flour
-½ tsp salt
-1 to 1½ cups chocolate chips

Instructions:
1. Melt the butter in a small pan. Swirl it now and then, and take it off when it’s the color of honey.
2. Crush the pears with a fork. Beat in the butter for 1 to 2 mins.
3. Fold in the flour, salt and chocolate chips. Bake for 60 mins.
4. Push a knife into the middle. If it comes out wet, wait 5 more mins.
5. Leave it in the pan for an hour. Enjoy 🤠"""
SHORT = """NAME: Toasted Oat Pear Loaf 🍐
ING: 3 | | ripe pears
ING: 9 | tbsp | unsalted butter
ING: 1 1/2 | cups | all-purpose flour
ING: 1/2 | tsp | salt
ING: 1-1 1/2 | cups | chocolate chips
STEP: Brown the butter.
STEP: Mash pears and whisk in the butter.
STEP: Fold in the rest and bake for 60 mins."""
def test_a_second_reading_never_loses_one_and_a_half(read):
    """1½ was taken for 11/2, so a right amount was thrown away."""
    r = read.page.evaluate("([w,a])=>Post.settle(null,a,{written:w})", [NEAT, SHORT]); A = {i['item']: (i['amount'], i['unit']) for i in r['ingredients']}
    assert A['all-purpose flour'] == ('1 1/2', 'cup') and A['chocolate chips'] == ('1-1 1/2', 'cup') and not [x for x in r['unsure'] if x.startswith('Check the amount')], r
    bad = read.page.evaluate("([w,a])=>Post.settle(null,a,{written:w})", [NEAT, SHORT.replace('ING: 1 1/2 | cups', 'ING: 5 1/2 | cups')]); assert 'Check the amount of all-purpose flour.' in bad['unsure']
def test_a_neat_post_keeps_the_words_of_its_writer(read):
    r = read.page.evaluate("([w,a])=>{Post.useSecond(async()=>a);return Post.best({written:w}).finally(()=>Post.useSecond(null))}", [NEAT, SHORT])
    assert len(r['steps']) == 5 and 'color of honey' in r['steps'][0] and r['steps'][3].startswith('Push a knife'), r['steps']
    assert [i['amount'] for i in r['ingredients']] == ['3', '9', '1 1/2', '1/2', '1-1 1/2'] and 'once melted' in r['ingredients'][1]['item'] and 'read twice' in r['unsure'][0], r
def test_no_emojis_come_along(read):
    r = read.page.evaluate("r=>Post.plain(r)", {'title': '🍐 Pear Loaf 🤠', 'author': 'Anna ✨', 'notes': 'So good ‼️🫶\nKitchenAid® bowl', 'intro': '', 'original': 'Loaf 🍐', 'servings': '8 slices', 'pics': [{'id': 'a'}], 'ingredients': [{'amount': '3', 'unit': '', 'item': 'pears 🍐, ripe'}], 'steps': ['1️⃣ Bake at 350°F 🔥.', 'Eat ❤️ it']})
    assert (r['title'], r['author'], r['notes'], r['original'], r['servings']) == ('Pear Loaf', 'Anna', 'So good\nKitchenAid® bowl', 'Loaf', '8 slices') and r['ingredients'][0]['item'] == 'pears, ripe' and r['steps'] == ['Bake at 350°F.', 'Eat it'] and r['pics'] == [{'id': 'a'}], r

GO = """async([u,P])=>{const asked=[];window.api=async(p,q)=>{asked.push(q.url);const k=Object.keys(P).sort((a,b)=>b.length-a.length).find(k=>q.url.startsWith(k));if(!k)throw Error('no');const[url,html]=[].concat(P[k]).length>1?P[k]:[q.url,P[k]];return{url,html}};
  try{const r=await Post.open(u);return{title:r.title,items:r.ingredients.map(i=>[i.amount,i.unit,i.item].filter(Boolean).join(' ')),steps:r.steps.length,web:r.web,seen:r.seen||'',why:r.unsure||[],post:r.post||'',asked}}catch(e){return{error:e.message,asked}}}"""
SOUP = 'Tomato Soup\n\nIngredients\n2 cups tomatoes\n1 tsp salt\n1 tbsp butter\n3 cups broth\n1/2 cup cream\n\nInstructions\n1. Melt the butter in a pot.\n2. Add the tomatoes and the broth and simmer for 20 minutes.\n3. Stir in the cream.'
def fb(text, comments=(), who='Ann', cut=60):
    """Built like a page of Facebook: the first letters for other programs, and the whole post in what its own program reads."""
    j = {'a': [{'node': {'post_id': '1', 'message': {'text': text}, 'actors': [{'__typename': 'User', 'id': '5', 'name': who}]}}, {'more': {'message': {'text': 'Another post.\nIngredients\n9 cups sand\n8 tsp mud\n7 tbsp glue\n6 cups ash\nMix the sand.'}, 'actors': []}}], 'c': [{'node': {'depth': 0, 'body': {'text': t}, 'author': {'id': n, 'name': n}}} for n, t in comments]}
    return f'<meta property="og:title" content="{who}"><meta property="og:description" content="{text[:cut]}{"..." if len(text) > cut else ""}"><script type="application/json">{json.dumps(j)}</script>'

def test_a_facebook_post_is_read_to_its_end(read):
    """Other programs get the first 200 letters of it. The rest is in the same page."""
    u = 'https://www.facebook.com/share/p/abc'; r = read.page.evaluate(GO, [u, {u: ['https://www.facebook.com/groups/1/permalink/2/', fb(SOUP)]}])
    assert len(r['items']) == 5 and '1/2 cup cream' in r['items'] and r['steps'] == 3 and 'sand' not in str(r)

def test_a_recipe_in_the_comments(read):
    u = 'https://www.facebook.com/ann/posts/1'; say = 'The best soup I ever made! Recipe in the comments.'
    r = read.page.evaluate(GO, [u, {u: fb(say, [('Bob', 'Looks great, I would add 2 cups of love'), ('Ann', SOUP)])}]); assert len(r['items']) == 5 and 'by the person who posted it' in r['why'][0] and 'In the comments:' in r['post']
    r = read.page.evaluate(GO, [u, {u: fb(say, [('Bob', SOUP)])}]); assert len(r['items']) == 5 and 'someone else' in r['why'][0]
    # a link counts only when the writer of the post gave it
    page = '<script type="application/ld+json">' + json.dumps({'@type': 'Recipe', 'name': 'Soup of Ann', 'recipeIngredient': ['2 cups tomatoes', '1 tsp salt', '1 cup cream'], 'recipeInstructions': ['Cook it.']}) + '</script>'; P = {'https://soup.example/': page}
    r = read.page.evaluate(GO, [u, {u: fb(say, [('Ann', 'Here it is: https://soup.example/tomato-soup')]), **P}]); assert r['title'] == 'Soup of Ann' and r['seen'] == u
    r = read.page.evaluate(GO, [u, {u: fb(say, [('Bob', 'Buy this: https://soup.example/tomato-soup')]), **P}]); assert 'error' in r and len(r['asked']) == 1
    r = read.page.evaluate(GO, [u, {u: fb(say, [('Bob', 'Yum, 2 cups of this please')])}]); assert 'error' in r

def test_a_recipe_in_an_instagram_comment(read):
    u = 'https://www.instagram.com/p/abc/'; c = lambda n, t: {'node': {'pk': '1', 'user': {'username': n}, 'child_comment_count': 0, 'text': t}}
    page = lambda n: '<meta property="og:description" content="12 likes, 3 comments - ann.cooks on June 1, 2026: &quot;The best soup. Recipe in the comments!&quot;. "><script type="application/json">' + json.dumps({'x': {'edges': [c('bob', 'yum'), c(n, SOUP)]}}) + '</script>'
    r = read.page.evaluate(GO, [u, {u: page('ann.cooks')}]); assert len(r['items']) == 5 and 'by the person who posted it' in r['why'][0]
    r = read.page.evaluate(GO, [u, {u: page('bob')}]); assert 'someone else' in r['why'][0]

def test_a_youtube_video_that_is_kept_back(read):
    """YouTube asks a server to sign in before it plays the video. The words under it are there all the same."""
    u = 'https://www.youtube.com/watch?v=abcdefghijk'; J = json.dumps
    page = '<script>var a={"playabilityStatus":{"status":"LOGIN_REQUIRED"},"videoPrimaryInfoRenderer":{"title":{"runs":[{"text":"Tomato Soup"}]}},"videoOwnerRenderer":{"thumbnail":{},"title":{"runs":[{"text":"Ann Cooks"}]}},"attributedDescription":{"content":' + J(SOUP) + '}}</script>'
    r = read.page.evaluate(GO, [u, {u: page}]); assert r['title'] == 'Tomato Soup' and len(r['items']) == 5 and r['steps'] == 3
    assert 'did not show' in read.page.evaluate(GO, [u, {u: '<title> - YouTube</title>'}])['error']

def test_a_pin_that_someone_sent(read):
    pin = 'https://www.pinterest.com/pin/12345/'; r = read.page.evaluate(GO, ['https://pin.it/abc', {'https://pin.it/abc': [pin + 'sent/?invite_code=1', '<p>'], pin: '{"closeup_unified_description":' + json.dumps(SOUP) + '}'}])
    assert len(r['items']) == 5 and r['asked'][-1] == pin

def test_a_short_facebook_link_says_what_to_do(read):
    assert 'press Share, then Copy link' in read.page.evaluate(GO, ['https://fb.watch/abc/', {}])['error']

def test_names_that_are_not_names(read):
    # Instagram cuts a very long post off, so the closing mark is missing
    u = 'https://www.instagram.com/reel/abc/'; r = read.page.evaluate(GO, [u, {u: '<meta property="og:description" content="5,871 likes, 37 comments - ann on March 1, 2026: &quot;' + SOUP + '">'}]); assert r['title'] == 'Tomato Soup'
    u = 'https://www.youtube.com/watch?v=abcdefghijk'; page = lambda t, d: '<meta property="og:title" content="' + t + '">{"shortDescription":' + json.dumps(d) + '}'
    r = read.page.evaluate(GO, [u, {u: page('Creamy Tomato Soup | Ann Cooks', 'Butter and flour for the pan\n' + SOUP.split('\n\n', 1)[1])}]); assert r['title'] == 'Creamy Tomato Soup'

def test_an_advertisement_is_not_a_recipe(read):
    shop = '<script type="application/ld+json">' + json.dumps({'@type': 'Recipe', 'name': 'Variety', 'recipeIngredient': ['70%', '(3125)', '20%', '(882)'], 'recipeInstructions': ['Buy it.']}) + '</script>'
    u = 'https://www.youtube.com/watch?v=abcdefghijk'; r = read.page.evaluate(GO, [u, {u: '{"shortDescription":"Thanks to https://shop.example/variety-pack for the money. A nice video."}', 'https://shop.example/': shop}]); assert 'error' in r
    u = 'https://www.instagram.com/reel/abc/'; r = read.page.evaluate(GO, [u, {u: '<meta property="og:description" content="5,871 likes, 37 comments - plantbased.haven on January 19, 2024: &quot;Gochujang tempeh 🤤⬇️\n\nNot only is tempeh a protein STAPLE for me, but it has way more texture than tofu.\n\n1 block of tempeh\n2 cups veggie broth\n\nMarinade:\n1/4 cup gochujang paste\n2 tbsp soy sauce\n1 tbsp maple syrup\n\nCook the tempeh in the broth.\n#veganrecipe #recipes&quot;. ">'}]); assert 'likes' not in r['title'] and 'tempeh' in r['title'].lower(), r['title']
