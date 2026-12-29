"""Opens real posts the way someone would who pastes a link, and says how much of a recipe came out. Needs the internet. Sites change, so this never fails a build."""
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app')]
import webimport as W
from playwright.sync_api import sync_playwright
LINKS = '''https://www.tiktok.com/@iheartveggies/video/7402229167657487662
https://www.tiktok.com/@ellie_teale/video/7435316816869739818
https://www.tiktok.com/@allrecipes/video/7625383623671155982
https://www.tiktok.com/@ruhamasfood/video/7629490665986034957
https://www.tiktok.com/@theveganpigeon/video/7382321223591611691
https://www.tiktok.com/@lifeofchefmom/video/7221620165354540330
https://www.tiktok.com/@sisterscook4theirmisters/video/7282526403172502830
https://www.tiktok.com/@nutritionalsarah/video/7308801767440026926
https://www.youtube.com/watch?v=6iFTwmZGKIw
https://www.youtube.com/shorts/mE0_y5XDX74
https://www.youtube.com/watch?v=XropXseGDKY
https://www.youtube.com/shorts/XvSQvWD8MAw
https://www.youtube.com/watch?v=No8m1qQVKn4
https://www.youtube.com/watch?v=prWMUgiYtVw
https://www.pinterest.com/pin/23925441769792550/
https://www.pinterest.com/pin/721842646573280937/
https://www.pinterest.com/pin/119134352640501089/
https://www.pinterest.com/pin/1065664330611402445/
https://www.pinterest.com/pin/470555861091278302/
https://www.pinterest.com/pin/676314069093669979/
https://www.lemon8-app.com/@teamj070121/7669591590997967390?region=us'''.split()
def see(g, u):
    """What the site really sent, in short."""
    try: a, h = W.fetch(u)
    except Exception as e: print('SENT', type(e).__name__, str(e)[:80]); return
    import re; print('SENT', a[:110], len(h), repr((re.findall(r'<title[^>]*>([^<]{0,80})', h) or [''])[0]), 'desc' if 'shortDescription' in h else '', 'links', list(dict.fromkeys(re.findall(r'"(\w*(?:link|url)\w*)":"https?:(?:\\?/){2}((?!i\.pinimg|www\.pinterest|s\.pinimg|v1\.pinimg)[\w.-]+)', h, re.I)))[:8])
def main():
    n = 0
    with sync_playwright() as p:
        g = p.chromium.launch(channel=os.environ.get('BROWSER') or None).new_page(); g.set_content('<p>')
        def page(u):
            try: a, h = W.fetch(u); return {'url': a, 'html': h}
            except Exception as e: return {'error': str(e)[:80]}
        g.expose_function('getPage', page); g.evaluate("()=>{window.api=async(p,q)=>{const r=await getPage(q.url);if(r.error)throw Error(r.error);return r}}")
        for f in ('text.js', 'reader.js', 'post.js'): g.add_script_tag(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'web', f))
        for u in LINKS:
            r = g.evaluate("async u=>{try{const r=await Post.open(u);return{t:r.title,i:r.ingredients.map(x=>[x.amount,x.unit,x.item].filter(Boolean).join(' ').slice(0,38)),s:r.steps.length,w:r.web}}catch(e){return{e:e.message}}}", u)
            if 'e' in r: print('NO  ', u, '|', r['e'], '|', g.evaluate("async u=>{try{const w=await Post.words(u);return JSON.stringify([w.title,w.text.length,w.text.slice(0,260),w.link||''])}catch(e){return 'ERR '+e.message}}", u)); see(g, u)
            else: n += 1; print('YES ', u, '|', r['t'][:60], '|', len(r['i']), 'ingredients,', r['s'], 'steps |', '; '.join(r['i'][:4]), '|', r['w'][:70])
    print(f'POSTS {n} of {len(LINKS)} gave a recipe')
if __name__ == '__main__': main()
