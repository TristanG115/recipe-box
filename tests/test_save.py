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
    if 'youtube' in web: assert r['heard']
    assert not g.evaluate('window.liked') and not errors; c.close()

def test_selected_words_come_first(page):
    c = page.context.browser.new_context(); g = c.new_page(); g.route('**/*', lambda r: r.fulfill(body=f'<meta charset=utf-8><p>9 cups glue</p><p>8 cups paint</p><div id=a>{CAP}</div>', content_type='text/html')); g.goto('https://x.example/')
    g.evaluate('getSelection().selectAllChildren(document.querySelector("#a"))')
    with c.expect_page() as got: g.evaluate(page.evaluate('decodeURIComponent(saver().slice(11))'))
    n = got.value; n.wait_for_selector('#ings'); assert len(n.evaluate('cur.ingredients.filter(i=>i.item)')) == 5; c.close()

def test_getting_the_button(page):
    g = page; g.evaluate("$('#tour')?.remove();webView()"); g.click('#wb'); g.wait_for_selector('#bt1'); assert g.get_attribute('#bt1', 'href').startswith('javascript:void'); g.click('#bt1'); g.wait_for_selector('#toast:has-text("Drag it")'); g.click('#bt3')
    g.goto(URL + '#take=%7Bbad'); g.reload(); g.wait_for_selector('#add')
