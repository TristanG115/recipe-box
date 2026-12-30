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
        u = json.loads(r.request.post_data)['url']; asked.append(u); r.fulfill(json={'html': sites.get(u, '<title>Nothing</title><p>Hello</p>'), 'url': u})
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
