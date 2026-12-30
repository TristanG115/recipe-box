"""The "Save to Recipe Box" button, pressed on made-up pages that are built the way the well-known ones are."""
import json, pytest
from test_screens import page, URL
CAP = 'Creamy Garlic Pasta 🍝<br><br>Ingredients:<br>8 oz pasta<br>3 cloves garlic, minced<br>1 cup heavy cream<br>1/2 cup parmesan<br>1 tsp salt<br><br>Directions:<br>Boil the pasta until tender.<br>Simmer the cream with the garlic for 5 minutes.<br>Stir in the parmesan and the pasta.'
NOISE = '<nav><a href=#>Home</a><div role=button>More</div><a href=#>Reels</a></nav>'
TALK = '<ul><li>yum_yum_99<br>I used 2 cups of milk and it was fine<br>Reply</li><li>bob<br>Looks so good!!! 😍<br>Reply</li></ul>'
OTHER = '<article style="height:500px;margin-top:900px"><p>Banana Bread<br>3 bananas<br>2 cups flour<br>1 cup sugar<br>1 tsp baking soda</p></article>'
PAGES = {
    # a post opened over the feed
    'https://www.instagram.com/p/abc/': f'<title>Instagram</title>{NOISE}<main>{OTHER}</main><div role=dialog style="position:fixed;top:20px;left:200px;width:800px;height:700px;background:#fff"><article><video style="width:200px;height:200px"></video><div><h2>chef_anna</h2><div><span>{CAP}</span></div></div>{TALK}<div role=button onclick="window.liked=1">Like</div></article></div>',
    # a feed: the post in the middle counts. Its words are folded away.
    'https://www.facebook.com/': f'<title>Facebook</title>{NOISE}<div role=feed><div role=article style="height:640px"><b>Anna</b><div><div><span id=c>Creamy Garlic Pasta 🍝 the best dinner of the week, all of it in one pan <div role=button id=m style="display:inline">See more</div></span></div></div>{TALK}</div>{OTHER.replace("article", "div role=article")}</div><script>m.onclick=()=>setTimeout(()=>c.innerHTML={json.dumps(CAP)},150)</script>',
    # a video with its description, and an open transcript
    'https://www.youtube.com/watch?v=abcdefghijk': f'<title>(3) Creamy Garlic Pasta - YouTube</title><div id=desc><div><p>{CAP}</p></div></div><div id=side><p>Next: 10 dinners</p></div><div class="x-transcript-panel" style="height:200px;overflow:auto">{"".join(f"<div>0:{k}0 {t}</div>" for k, t in enumerate(["hello everybody today we make a creamy garlic pasta", "boil eight ounces of pasta", "then three cloves of garlic", "pour in one cup of heavy cream", "half a cup of parmesan goes in now", "and one teaspoon of salt, that is all, enjoy"]))}</div>',
    # the same words are also in hidden parts of the page: the site's own scripts, and a copy nobody can see
    'https://www.youtube.com/watch?v=hiddenparts': f'<title>Creamy Garlic Pasta - YouTube</title><p>Skip to the video</p><script>var data = {json.dumps({"kind": "player " * 2500, "words": CAP.replace("<br>", chr(10))})}</script><div id=app><h1>Creamy Garlic Pasta</h1><div id=desc><p>{CAP}</p></div><ul><li>Dinner in 10 minutes</li></ul></div><script>var more = {json.dumps({"items": [CAP.replace("<br>", chr(10))] * 4})}</script><div style="display:none">{"9 cups glue " * 30}</div>',
    # videos looked at before are still in the page, hidden, each with its own "more" button. Only the one on the screen counts.
    'https://www.youtube.com/shorts/foldedaway': f'<title>Creamy Garlic Pasta - YouTube</title>{"<div style=display:none><p>Another video that was open before this one, with words of its own <button>...more</button></p></div>" * 4}<div><h1>Creamy Garlic Pasta</h1><div id=c>{CAP.split("1/2 cup")[0]}<button id=m>...more</button></div></div><script>m.onclick=()=>c.innerHTML={json.dumps(CAP)}</script>',
    # a feed whose posts are only the parts of the feed, with nothing that says "article". The one in the middle counts.
    'https://www.facebook.com/search/top?q=pasta': f'<title>Facebook</title>{NOISE}<div role=feed>{"".join(f"<div style=height:{h}px><div><b>{who}</b><div>{words}</div></div></div>" for h, who, words in ((90, "Bob", "Soup<br>2 cups water<br>3 onions"), (600, "Anna", CAP), (500, "Carl", "Banana Bread<br>3 bananas<br>2 cups flour<br>1 cup sugar<br>1 tsp baking soda<br>1 tsp salt<br>2 tbsp oil")))}</div>',
    # the recipe that was opened, and under it more recipes by other people, with many more amounts
    'https://postly.example/@anna/1': f'<title>Creamy Garlic Pasta</title><div><div><section><h1>Creamy Garlic Pasta</h1><div>{CAP}</div></section><section><h2>Related posts</h2>{"".join(f"<div><h3>Bread {k}</h3><p>3 cups flour<br>2 cups milk<br>1 cup sugar<br>1 tsp baking soda<br>4 tbsp oil<br>2 tsp yeast</p></div>" for k in range(9))}</section></div></div>',
    # an app nobody has heard of
    'https://newthing.example/v/9': f'<title>Creamy Garlic Pasta</title>{NOISE}<div><div><section><video style="width:300px;height:300px"></video></section><section><div>{CAP}</div></section></div><aside><p>Sign up for our newsletter to get more</p></aside></div>',
    # an ordinary recipe website
    'https://cook.example/pasta': '<title>Cook</title><script type="application/ld+json">' + json.dumps({'@type': 'Recipe', 'name': 'Creamy Garlic Pasta', 'recipeIngredient': ['8 oz pasta', '3 cloves garlic, minced', '1 cup heavy cream', '1/2 cup parmesan', '1 tsp salt'], 'recipeInstructions': ['Boil the pasta.', 'Simmer the cream.', 'Stir.']}) + '</script><p>My life story</p>',
}
WANT = {'pasta': '8', 'garlic': '3', 'heavy cream': '1', 'parmesan': '1/2', 'salt': '1'}
STRICT = {'content-security-policy': "default-src 'self' 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'"}

@pytest.mark.parametrize('web', PAGES)
def test_the_save_button(page, web):
    code = page.evaluate('decodeURIComponent(saver().slice(11))'); assert code.startswith('void(async function grab')
    c = page.context.browser.new_context(viewport={'width': 1300, 'height': 760}); g = c.new_page(); errors = []; c.on('page', lambda p: p.on('pageerror', lambda e: errors.append(str(e))))
    g.route('**/*', lambda r: r.fulfill(body='<!doctype html><meta charset=utf-8>' + PAGES[web], content_type='text/html', headers=STRICT) if r.request.url.startswith(web) else r.abort()); g.goto(web)
    with c.expect_page() as got: g.evaluate(code)
    n = got.value; n.wait_for_selector('#ings', timeout=20000); assert '#' not in n.url and n.url.startswith(URL)
    r = n.evaluate('cur'); food = {i['item'].split(',')[0].lower(): i['amount'] for i in r['ingredients'] if i['item']}
    assert food == WANT and r['web'] == web and 'Creamy Garlic Pasta' in r['title'] and len(r['steps']) == 3, r
    if 'transcript' in PAGES[web]: assert r['heard']
    assert not g.evaluate('window.liked') and not errors; c.close()

def test_selected_words_come_first(page):
    c = page.context.browser.new_context(); g = c.new_page(); g.route('**/*', lambda r: r.fulfill(body=f'<meta charset=utf-8><p>9 cups glue</p><p>8 cups paint</p><div id=a>{CAP}</div>', content_type='text/html')); g.goto('https://x.example/')
    g.evaluate('getSelection().selectAllChildren(document.querySelector("#a"))')
    with c.expect_page() as got: g.evaluate(page.evaluate('decodeURIComponent(saver().slice(11))'))
    n = got.value; n.wait_for_selector('#ings'); assert len(n.evaluate('cur.ingredients.filter(i=>i.item)')) == 5; c.close()

def test_getting_the_button(page):
    g = page; g.evaluate("$('#tour')?.remove();webView()"); g.click('#wb'); g.wait_for_selector('#bt1'); assert g.get_attribute('#bt1', 'href').startswith('javascript:void'); g.click('#bt1'); g.wait_for_selector('#toast:has-text("Drag it")'); g.click('#bt3')
    g.goto(URL + '#take=%7Bbad'); g.reload(); g.wait_for_selector('#add')

def pressed(page, web, body, sites):
    """what the app shows after the button is pressed on a page, when these are the other pages it can reach"""
    c = page.context.browser.new_context(viewport={'width': 1300, 'height': 760}); g = c.new_page(); asked = []
    g.route('**/*', lambda r: r.fulfill(body='<!doctype html><meta charset=utf-8>' + body, content_type='text/html') if r.request.url.startswith(web) else r.abort()); g.goto(web)
    def answer(r):
        u = json.loads(r.request.post_data)['url']; asked.append(u); r.fulfill(status=400, json={'error': 'That website said no.'}) if u in sites and sites[u] is None else r.fulfill(json={'html': sites.get(u, '<title>Nothing</title><p>Hello</p>'), 'url': u})
    c.route('**/api/web/page', answer)
    with c.expect_page() as got: g.evaluate(page.evaluate('decodeURIComponent(saver().slice(11))'))
    n = got.value; n.wait_for_selector('#ings,#wt', timeout=20000); r = n.evaluate("view==='website'?null:cur"); t = n.inner_text('body'); c.close(); return r, asked, t

BLOG = 'https://cook.example/garlic-pasta/'
def test_a_post_that_only_links_to_the_recipe(page):
    post = lambda more: f'<title>Facebook</title>{NOISE}<div role=dialog style="position:fixed;top:20px;left:200px;width:800px;height:700px;background:#fff"><img style="width:200px;height:200px"><p>The best garlic pasta I ever made. The recipe is in the comments!</p><a href="https://www.facebook.com/anna">Anna</a><div role=article>Anna<br>{more}</div></div>'
    go = 'https://l.facebook.com/l.php?u=' + BLOG.replace(':', '%3A').replace('/', '%2F') + '%3Ffbclid%3Dabc&h=xyz'
    r, asked, _ = pressed(page, 'https://www.facebook.com/anna/posts/1', post(f'Recipe: <a href="{go}">cook.example</a>'), {BLOG: PAGES['https://cook.example/pasta']})
    assert r and [i['amount'] for i in r['ingredients']] == ['8', '3', '1', '1/2', '1'] and r['web'] == BLOG and asked[0] == BLOG and 'cook.example' in ' '.join(r['unsure']), (r, asked)
    # a link that leads nowhere useful is no reason to guess
    r, asked, words = pressed(page, 'https://www.facebook.com/anna/posts/1', post('<a href="https://shop.example/pans">pans</a>'), {}); assert r is None and 'cook.example' not in words and 'facebook' not in asked[0], (asked, words)

MORE = ''.join(f'<div><h3>Bread {k}</h3><p>Ingredients: 3 cups flour<br>2 cups milk<br>1 cup sugar<br>1 tsp baking soda<br>4 tbsp oil</p></div>' for k in range(9))
def test_related_posts_are_never_the_recipe(page):
    own = lambda t: f'<title>Fried Fish: Seasoning Secrets</title><div><section><h3>You may also like</h3><div>{MORE}</div></section><section><h1>Fried Fish: Seasoning Secrets</h1><div>{t}</div></section><section><div>Related posts</div><div>{MORE}</div></section></div>'
    r, _, words = pressed(page, 'https://postly.example/@anna/2', own('My best fried fish yet. The seasoning is the secret! So crispy, and the whole family loved it.'), {}); assert r is None, r
    r, _, words = pressed(page, 'https://postly.example/@anna/3', own('Fried Fish<br><br>Ingredients:<br>4 fish fillets<br>Garlic powder<br>Paprika<br>Salt to taste<br>1 lemon<br><br>Steps:<br>1. Season the fish.<br>2. Fry it for 4 minutes on each side.'), {})
    assert r and [i['item'] for i in r['ingredients']] == ['fish fillets', 'Garlic powder', 'Paprika', 'Salt to taste', 'lemon'] and len(r['steps']) == 2, r
def test_a_name_that_is_not_the_name_of_the_dish(page):
    r, _, _ = pressed(page, 'https://postly.example/@anna/4', f'<title>Post by @anna · 1 image</title><div><h1>More like this</h1><h2>x</h2><h2>y</h2></div><div><p>Salmon and Rice Bowl</p><h2>Ingredients:</h2><ul><li>1 lb salmon</li><li>1 cup rice</li><li>1 tbsp oil</li><li>1/2 tsp salt</li></ul><h2>Instructions:</h2><ol><li>Cook the rice until soft.</li><li>Fry the salmon in the oil for 5 minutes.</li></ol></div>', {})
    assert r['title'] == 'Salmon and Rice Bowl' and len(r['ingredients']) == 4 and len(r['steps']) == 2, r
def test_a_post_that_leads_to_several_recipes(page):
    two = BLOG.replace('garlic-pasta', 'red-soup'); r, asked, _ = pressed(page, 'https://www.facebook.com/anna/posts/5', f'<div role=dialog style="position:fixed;top:20px;left:200px;width:800px;height:700px;background:#fff"><img style="width:200px;height:200px"><p>My five best dinners, all in one place, for a cold winter evening.</p><a href="https://cook.example/a.jpg">photo</a><a href="{BLOG}">Pasta recipe</a><a href="{two}">Soup recipe</a></div>', {BLOG: PAGES['https://cook.example/pasta']})
    assert r and any('2 pages' in x and 'first' in x for x in r['unsure']) and asked == [BLOG], (r, asked)
def test_the_directions_beside_the_list_are_taken_too(page):
    r, _, _ = pressed(page, 'https://www.tiktok.com/@anna/video/1', '<title>TikTok</title><div><p>Salmon and Rice Bowl</p><div><h4>Ingredients:</h4><ul><li>1 lb salmon</li><li>1 cup rice</li><li>1 tbsp oil</li><li>1/2 tsp salt</li></ul></div><div><h4>Instructions:</h4><ol><li>Cook the rice until soft.</li><li>Fry the salmon in the oil for 5 minutes.</li></ol></div></div>', {})
    assert r['title'] == 'Salmon and Rice Bowl' and len(r['ingredients']) == 4 and len(r['steps']) == 2, r

def threads(*posts, top=''):
    """A page of posts that does not say anywhere that they are posts. Only the time beside each name leads to the post itself."""
    one = lambda k, who, when, words: f'<div><div><div role=button><div><a href="/@{who}"><span>{who}</span></a> <a href="/@{who}/post/{k}"><time datetime="2026-05-0{k}">{when}</time></a></div><div role=button>Translate</div><div>{words}</div><div><span>1</span><span>/</span><span>3</span></div><div><span>448</span><br><span>18</span></div></div></div></div>'
    return f'<title>(3) Talk</title><div><div>For you<br>Search<br>Messages</div><div>{top}{"".join(one(k + 1, *p) for k, p in enumerate(posts))}</div><div>Follow suggestions<br>Bob<br>I write about 3 cups of tea</div></div>'
def test_a_recipe_that_goes_on_in_the_next_post(page):
    """The writer goes on in posts of their own under the first. What other people answer is left out."""
    web = 'https://talk.example/@anna/post/1'; a = '#TomatoSoup#Keto<br>Ingredients:<br>* 3 tomatoes<br>* 1 cup broth<br>* 2 tbsp olive oil<br>* 1 tsp salt<br>Directions:<br>1. Chop the tomatoes.<br>2.'; b = 'Boil them in the broth.<br>3. Stir in the oil and the salt.'
    r, _, _ = pressed(page, web, threads(('anna', '37m', a), ('anna', '36m', b), ('bob', '20m', 'I used 2 cups of milk and 1 tbsp of butter'), ('carl', '5m', 'Recipe please')), {})
    assert r and [i['item'] for i in r['ingredients']] == ['tomatoes', 'broth', 'olive oil', 'salt'] and [s.rstrip('.') for s in r['steps']] == ['Chop the tomatoes', 'Boil them in the broth', 'Stir in the oil and the salt'] and r['title'].lower() == 'tomato soup', r
def test_a_link_in_an_answer_is_not_the_recipe_of_the_post(page):
    web = 'https://talk.example/@anna/post/1'; r, asked, _ = pressed(page, web, threads(('anna', '11h', 'I am having a friend over for lunch tomorrow. I would like a soup recipe that is interesting. Any ideas?'), ('bob', '8h', f'Our garlic pasta recipe is lovely: <a href="{BLOG}">cook.example</a>')), {BLOG: PAGES['https://cook.example/pasta']})
    assert r is None and BLOG not in asked, (r, asked)
def test_the_post_in_the_middle_of_a_page_of_posts(page):
    tall = lambda t, h=150: f'<div style="min-height:{h}px">{t}</div>'; web = 'https://talk.example/search?q=recipe'
    r, _, _ = pressed(page, web, threads(('bob', '09/20/26', tall('Cheesecake<br>2 cups crumbs<br>1/2 cup butter<br>3 eggs<br>1 cup sour cream')), ('anna', '08/15/26', tall('Tomato Soup<br><b>Ingredients</b><br>\u2022 3 tomatoes<br>\u2022 1 cup broth<br>\u2022 2 tbsp olive oil<br>\u2022 1 tsp salt', 400) + 'AI content'), ('carl', '05/29/26', tall('My uncle makes this every Sunday'))), {})
    assert r and [i['item'] for i in r['ingredients']] == ['tomatoes', 'broth', 'olive oil', 'salt'] and r['title'] == 'Tomato Soup', r
def test_a_list_whose_directions_are_on_another_page(page):
    """The post has the list, and leads to the page with the whole recipe."""
    post = '<title>Garlic Pasta</title><div><h1>Garlic Pasta</h1><a href="%s">See recipe</a><div>Ingredients<br>\u2022 8 oz Pasta<br>\u2022 3 cloves Garlic<br>\u2022 1 cup %s<br>\u2022 1 tsp Salt</div></div>'
    r, asked, _ = pressed(page, 'https://pins.example/pin/1', post % (BLOG, 'Heavy cream'), {BLOG: PAGES['https://cook.example/pasta']})
    assert r and len(r['ingredients']) == 5 and len(r['steps']) == 3 and r['web'] == BLOG and any('no directions' in x and 'cook.example' in x for x in r['unsure']), (r, asked)
    # another dish there: what the post says stays
    r, asked, _ = pressed(page, 'https://pins.example/pin/2', (post % (BLOG, 'Rice')).replace('Pasta', 'Beans').replace('Garlic', 'Leeks').replace('Salt', 'Cumin'), {BLOG: PAGES['https://cook.example/pasta']})
    assert r and len(r['ingredients']) == 4 and not any(r['steps']) and 'Leeks' in r['title'], (r, asked)
def test_the_card_of_a_link_is_not_food(page):
    web = 'https://talk.example/@anna/post/1'; r, _, _ = pressed(page, web, threads(('anna', '37m', 'Oat Pancakes<br>Ingredients<br>\u2022 2 cups oats<br>\u2022 2 eggs<br>\u2022 1 cup milk<br>\u2022 1/2 tsp salt'), ('anna', '36m', '<a href="https://quick.example/?s=oat"><div>quick.example</div><div>Search for "Oat Pancakes with Milk"</div></a>')), {})
    assert r and len(r['ingredients']) == 4 and r['title'] == 'Oat Pancakes', r
def test_the_words_around_the_list_belong_to_the_post(page):
    # a post in a feed that is written as a name, a list, and paragraphs. The headings are in the fancy letters that people copy from elsewhere.
    fancy = lambda s: ''.join(chr(0x1D400 + ord(c) - 65) if 'A' <= c <= 'Z' else chr(0x1D41A + ord(c) - 97) if 'a' <= c <= 'z' else c for c in s)
    list = '<ul>' + ''.join(f'<li><div>{x}</div></li>' for x in ('4 tablespoons butter', '1 medium onion, chopped', '3 cups broth', '1/2 cup cream')) + '</ul>'
    for how in (f'<p>{fancy("INSTRUCTIONS")}</p>', ''):
        post = f'<div><div><a href="/anna">Anna</a> <a href="/anna/posts/1">2 h</a></div><div><div><span><div><p>{fancy("ONION SOUP")}</p><p>{fancy("INGREDIENTS")}</p>{list}{how}<p>{fancy("Cook the onion")}. Melt the butter in a pot. Add the onion and cook for 4 minutes.</p><p>{fancy("Simmer")}. Stir in the broth and the cream and simmer for 10 minutes.</p></div></span></div></div><div><div role=button>Like</div><div role=button>Comment</div><span>45</span></div></div>'
        r, _, _ = pressed(page, 'https://www.facebook.com/search/posts?q=soup', f'<title>soup - Search Results | Facebook</title>{NOISE}<div role=feed><div style="height:60px"><p>Two onions make a soup</p></div>{post}<div style="height:900px"><p>3 cups flour<br>2 cups milk<br>1 cup sugar</p></div></div>', {})
        assert r and r['title'] == 'Onion Soup' and [i['amount'] for i in r['ingredients']] == ['4', '1', '3', '1/2'] and 'Melt the butter' in ' '.join(r['steps']) and 'simmer for 10 minutes' in ' '.join(r['steps']), r
def test_the_page_a_post_leads_to_says_no(page):
    # the message names the website that refused, and not the one with the post
    r, _, words = pressed(page, 'https://www.facebook.com/anna/posts/1', f'<title>Facebook</title>{NOISE}<div role=dialog style="position:fixed;top:20px;left:200px;width:800px;height:700px;background:#fff"><img style="width:200px;height:200px"><p>One of the best soups I ever made!</p><p>Recipe: <a href="{BLOG}">cook.example</a></p></div>', {BLOG: None})
    assert r is None and 'cook.example' in words and 'Facebook did not' not in words, words

def test_the_button_hands_the_recipe_to_the_window(page):
    """The app is a window of its own. What the button took in the browser is opened there, and the page in the browser says so."""
    from urllib.parse import quote
    o = {'web': 'https://postly.example/@anna/9', 'title': 'Pasta', 'text': CAP.replace('<br>', chr(10)), 'links': []}; c = page.context.browser.new_context(); kept = []
    c.route('**/api/hand', lambda r: (kept.append(json.loads(r.request.post_data)['o']), r.fulfill(json={'here': False}))); c.route('**/api/handed', lambda r: r.fulfill(json={'o': kept.pop() if kept else None}))
    c.add_init_script('window.close=()=>{window.shut=1}')          # it closes itself when the browser allows that, as Firefox does
    g = c.new_page(); g.goto(URL + '#take=' + quote(json.dumps(o))); g.wait_for_selector('text=It is open in Recipe Box'); assert g.evaluate('window.shut') == 1 and '#' not in g.url and not g.locator('#ings').count()
    n = c.new_page(); n.goto(URL + '#taken'); n.wait_for_selector('#ings'); assert n.evaluate('cur.web') == o['web'] and '#' not in n.url
    n.goto('about:blank'); n.goto(URL + '#taken'); n.wait_for_selector('#add'); c.close()

def asked_for(page, link, sites):
    """what the app shows when someone pastes a link, and these are the pages it can reach"""
    c = page.context.browser.new_context(viewport={'width': 1300, 'height': 760}); g = c.new_page(); g.set_default_timeout(12000)
    def answer(r): u = json.loads(r.request.post_data)['url']; r.fulfill(json={'html': sites[u], 'url': u}) if u in sites else r.fulfill(status=400, json={'error': 'That website said no.'})
    c.route('**/api/web/page', answer); g.goto(URL); g.wait_for_selector('#add'); g.evaluate("keepOpt({toured:true,seen:set.version})"); g.reload(); g.wait_for_selector('#add'); g.evaluate('u=>{webView();webGet(u)}', link); g.wait_for_selector('#wl,#ings,.stage'); return c, g
def test_a_link_is_kept_even_when_nothing_could_be_read(page):
    post = 'https://www.instagram.com/p/keepme/'; c, g = asked_for(page, post, {})
    assert g.locator('#ww button').first.get_attribute('id') == 'ws'; g.click('#wl'); g.wait_for_selector('.title'); assert g.input_value('.title') == 'Recipe from Instagram' and g.get_attribute('.src a', 'href') == post and 'Instagram' in g.inner_text('.src')
    g.click('#se'); g.click('.r:has-text("Recipe from Instagram") .n'); assert g.get_attribute('.src a', 'href') == post; g.click('#se'); assert 'Only the link' in g.inner_text('.r:has-text("Recipe from Instagram")')
    g.set_viewport_size({'width': 390, 'height': 800}); g.reload(); g.click('.r:has-text("Recipe from Instagram") .n'); g.wait_for_selector('.src a'); assert g.locator('.title').count() == 1          # there is nothing to follow along with yet
    g.evaluate("api('recipes').then(L=>api('delete',{id:L.find(r=>r.title==='Recipe from Instagram').id}))"); c.close()
def test_the_post_is_kept_beside_the_website_it_leads_to(page):
    post = 'https://www.facebook.com/anna/posts/77'; blog = 'https://cook.example/pasta'; words = f'<meta property="og:title" content="Anna"><meta property="og:description" content="The best dinner ever, get it here: {blog}">'
    c, g = asked_for(page, post, {post: words, blog: PAGES[blog]}); g.wait_for_selector('#ings'); assert g.evaluate('[cur.web,cur.seen]') == [blog, post]
    assert [a.get_attribute('href') for a in g.locator('.src a').all()] == [post, blog]; g.evaluate('flush()'); g.wait_for_function('cur.id'); g.evaluate('cook()'); g.wait_for_selector('#cook .src a'); assert g.locator('#cook .src a').first.get_attribute('href') == post; g.evaluate("api('delete',{id:cur.id})"); c.close()
    c, g = asked_for(page, post, {post: words}); g.click('#wl'); assert g.evaluate('[cur.web,cur.seen]') == [blog, post]; c.close()          # the website could not be read either
    r, _, _ = pressed(page, 'https://www.facebook.com/anna/posts/1', f'<div role=dialog style="position:fixed;top:20px;left:200px;width:800px;height:700px;background:#fff"><img style="width:200px;height:200px"><p>The best garlic pasta I ever made. The recipe is on my website!</p><a href="{BLOG}">Pasta</a></div>', {BLOG: PAGES[blog]}); assert [r['web'], r['seen']] == [BLOG, 'https://www.facebook.com/anna/posts/1']
