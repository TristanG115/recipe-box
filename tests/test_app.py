import os, json, threading, hashlib, pytest
from http.server import BaseHTTPRequestHandler, HTTPServer
import app, webimport as W, updater as U, feedback as F

PAGE = '''<html><head><title>x</title><script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":"WebPage","name":"My life story"},
{"@type":["Recipe"],"name":"Grandma&#39;s Oatmeal Cookies","recipeYield":["24","24 cookies"],"recipeCategory":"Dessert","recipeIngredient":["1 1/2 cups brown sugar, packed","3 cups old-fashioned oats","1 tsp salt"],
"recipeInstructions":[{"@type":"HowToSection","name":"Dough","itemListElement":[{"@type":"HowToStep","text":"Mix the <b>brown sugar</b> and salt."},{"@type":"HowToStep","text":"Stir in the oats."}]},{"@type":"HowToStep","text":"Bake 10 minutes."}],
"nutrition":{"@type":"NutritionInformation","calories":"120 kcal","fatContent":"5 g"}}]}</script></head><body><p>When I was a girl...</p></body></html>'''
MICRO = '''<div itemscope itemtype="http://schema.org/Recipe"><h1 itemprop="name">Fudge</h1><ul><li itemprop="ingredients">2 cups sugar</li><li itemprop="ingredients">1 cup <a href="#">milk</a></li></ul><div itemprop="recipeInstructions"><p>Boil it.</p><p>Cool it.<img src=x></p></div></div>'''
PLAIN = '<nav>Home 2 cups</nav><h1>Chili</h1><p>I love fall.</p><h3>Ingredients</h3><ul><li>2 lbs beef</li><li>3 cans beans</li><li>1 tsp cumin</li></ul><h3>Directions</h3><p>Brown the beef.</p><p>Add the rest and simmer.</p><footer>Share this</footer>'
got = {}
class Site(BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        body = {'/r': PAGE.encode(), '/setup.exe': b'NEW'}.get(s.path)
        if s.path == '/latest':
            u = f'http://127.0.0.1:{s.server.server_port}'
            body = json.dumps({'tag_name': 'v99.0.0', 'body': '', 'assets': [{'name': 'RecipeBoxSetup.exe', 'browser_download_url': u + '/setup.exe', 'digest': 'sha256:' + got.get('sha', '')}]}).encode()
        s.send_response(200 if body else 403); s.send_header('Content-Type', 'text/html; charset=utf-8'); s.end_headers(); s.wfile.write(body or b'')
    def do_POST(s):
        got['post'] = s.rfile.read(int(s.headers['Content-Length'])); s.send_response(got.get('code', 204)); s.end_headers()
@pytest.fixture(scope='module')
def site():
    h = HTTPServer(('127.0.0.1', 0), Site); threading.Thread(target=h.serve_forever, daemon=True).start(); yield f'http://127.0.0.1:{h.server_port}'; h.shutdown()

def test_website_takes_only_the_recipe(site):
    r = W.get(site + '/r')
    assert r['title'] == "Grandma's Oatmeal Cookies" and r['servings'] == '24 cookies' and r['web'].endswith('/r')
    assert r['ingredients'][0] == {'amount': '1 1/2', 'unit': 'cup', 'item': 'brown sugar, packed'}
    assert r['steps'] == ['Mix the brown sugar and salt.', 'Stir in the oats.', 'Bake 10 minutes.'] and '120 Calories' in r['nutrition']
def test_older_and_plain_pages():
    r = W.parse_page(MICRO); assert r['title'] == 'Fudge' and len(r['ingredients']) == 2 and r['steps'] == ['Boil it.', 'Cool it.']
    r = W.parse_page(PLAIN); assert r['title'] == 'Chili' and [i['item'] for i in r['ingredients']] == ['beef', 'beans', 'cumin'] and len(r['steps']) == 2
def test_website_errors_are_plain(site):
    with pytest.raises(ValueError, match='would not let'): W.get(site + '/blocked')
    with pytest.raises(ValueError, match='web address'): W.get('apple pie')
    with pytest.raises(ValueError, match='No recipe'): W.parse_page('<p>hello</p>')

def test_saving_keeps_a_readable_copy():
    app.setup(); mine = lambda: sorted(os.listdir(app.MINE))
    assert 'Apple Pie.html' in mine()
    r = app.save({'title': 'Soup: "best"?', 'ingredients': [{'amount': '2', 'unit': 'cup', 'item': 'water'}], 'steps': ['Boil.'], 'notes': ''}); assert 'Soup best.html' in mine()
    app.save({**r, 'title': 'Stew', 'file': ''}); assert 'Stew.html' in mine() and not any(n.startswith('Soup') for n in mine())
    app.api('delete', {'id': r['id']}); assert 'Stew.html' not in mine()
    app.api('restore', {'id': r['id']}); assert 'Stew.html' in mine()

def test_feedback(site):
    assert app.api('feedback', {'text': 'Too small', 'image': 'data:image/png;base64,AAAA', 'screen': 'Home'})['sent'] is False
    with pytest.raises(ValueError): app.api('settings', {'feedbackLink': 'https://evil.example/hook'})
    st = app.api('settings', {'feedbackLink': site + '/hook'}); assert st['canSend'] and 'feedbackLink' not in st
    assert app.api('feedback', {'text': 'Second', 'screen': 'Home'})['sent'] is True      # also sends the one that was waiting
    assert b'Second' in got['post']; got['code'] = 500
    assert app.api('feedback', {'text': 'Third'})['sent'] is False; got['code'] = 204
    assert F.send_waiting(app.NOTES, site + '/hook') == 0

def test_update_checks_the_download(site, monkeypatch):
    monkeypatch.setattr(U, 'API', site + '/latest'); monkeypatch.setitem(os.environ, 'RECIPEBOX_UPDATE_API', 'x')
    assert U.check(True)['newer'] == '99.0.0'
    with pytest.raises(ValueError, match='damaged'): U.install()
    got['sha'] = hashlib.sha256(b'NEW').hexdigest(); U.check(True)
    with pytest.raises(ValueError, match='from source'): U.install()
    monkeypatch.delitem(os.environ, 'RECIPEBOX_UPDATE_API')
    with pytest.raises(ValueError, match='unexpected place'): U.install()
