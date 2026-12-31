"""Opens real posts the way someone would who pastes a link, and says how much of a recipe came out. Needs the internet. Sites change, so this never fails a build."""
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app')]
import webimport as W
from playwright.sync_api import sync_playwright
LINKS = '''https://www.instagram.com/reel/DTA203ZEcq4/
https://www.threads.com/@grandmas.recipes_/post/DXFhHQygkMV/classic-banana-bread-recipe-ingredients-ripe-bananas-very-ripe-sweeter-better
https://www.threads.com/@lindseyvonn/post/DC18Mg8vVY3?hl=en
https://www.threads.com/@hunt4shredz/post/DYujbMHApDQ/video-the-only-banana-bread-recipe-you-need-save-this-because-youre-gonna-want-it/
https://www.facebook.com/100057450128424/videos/ingredients-beef-1lb2-tbsp-oyster-sauce1-tbsp-soy-sauce1-tsp-fish-sauce-1-tsp-su/603227220402996/
https://www.tiktok.com/@iheartveggies/video/7402229167657487662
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
https://www.pinterest.com/pin/887561039131069873/
https://www.pinterest.com/pin/721842646573375026/
https://www.pinterest.com/pin/840413980512097839/
https://www.pinterest.com/pin/267260559118659827/
https://www.pinterest.com/pin/225883737547837615/
https://www.pinterest.com/pin/151715081194219522/
https://www.facebook.com/triedandtruerecipeswatch/videos/only-4-ingredients-recipe-here-httpstherecipecriticcomrotel-dip-rotel-easyrecipe/816397022816501/
https://www.facebook.com/cookingwithcjchannel/videos/easiest-chicken-and-dumplings/2094893110636486/
https://www.facebook.com/ambitiouskitchen/videos/how-to-make-an-easy-roasted-chicken/798733840865297/
https://www.facebook.com/chefdong2014/videos/chef-dong-receipe-chicken-fried-rice/2764760273571678/
https://www.facebook.com/natashaskitchen/videos/roast-spatchcock-chicken-one-pan-chicken-dinner/3525341594222883/
https://www.facebook.com/natashaskitchen/videos/juicy-roast-chicken-how-to-bake-a-whole-chicken/419406425831840/
https://www.facebook.com/notanothercookingshow/videos/roasted-chicken-with-easy-pan-gravy/168415330512681/
https://www.facebook.com/delish/videos/how-to-make-pasta-e-fagioli/346858362786399/
https://www.facebook.com/FoodNetwork/videos/grated-pasta-chicken-soup/459414816244896/
https://www.facebook.com/gianteagleinc/videos/how-to-make-5-ingredient-italian-tomato-pasta-soup/925563984827388/
https://www.facebook.com/feelgoodfoodie/videos/baked-feta-tomato-soup/956137511774243/
https://www.facebook.com/RachaelRayShow/videos/how-to-make-vegetable-soup-with-leftovers/3251259855099182/
https://www.lemon8-app.com/@teamj070121/7669591590997967390?region=us'''.split()
def see(g, u):
    """What the site really sent, in short."""
    try: a, h = W.fetch(u)
    except Exception as e: print('SENT', type(e).__name__, str(e)[:80]); return
    import re; print('SENT', a[:110], 'captions listed:', g.evaluate("h=>['Facebook','YouTube'].map(a=>Post.captionLinks(a,h).length).join()+' '+(h.match(/captionTracks/g)||[]).length+' '+/exp=xpe/.test(h)", h), len(h), repr((re.findall(r'<title[^>]*>([^<]{0,80})', h) or [''])[0]), 'desc' if 'shortDescription' in h else '', 'links', list(dict.fromkeys(re.findall(r'"(\w*(?:link|url)\w*)":"https?:(?:\\?/){2}((?!i\.pinimg|www\.pinterest|s\.pinimg|v1\.pinimg)[\w.-]+)', h, re.I)))[:8])
def names(u):
    """Which name each app answers best: a browser, or a program that says what it is."""
    import re, urllib.request
    for n, h in (('browser', {'User-Agent': W.UA, 'Accept': 'text/html,application/xhtml+xml', 'Accept-Language': 'en-US,en;q=0.9'}), ('RecipeBox', {'User-Agent': 'RecipeBox/1.24', 'Accept': '*/*'})):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=25) as f: t = f.read(8_000_000).decode('utf-8', 'replace'); m = re.search(r'"shortDescription":"(.{0,90})' if 'youtube' in u else r'og:description"[^>]*?content="([^"]{0,90})', t); print('NAME', n, u[:70], len(t), f.geturl()[:60], '|', m[1] if m else 'nothing')
        except Exception as e: print('NAME', n, u[:70], str(e)[:80])
def main():
    seen = {}
    for u in LINKS: seen.setdefault(u.split('/')[2], []).append(u)
    for L in seen.values():
        for u in L[:2]: names(u)
    n = 0
    with sync_playwright() as p:
        g = p.chromium.launch(channel=os.environ.get('BROWSER') or None).new_page(); g.set_content('<p>')
        def page(u):
            try: a, h = W.fetch(u); return {'url': a, 'html': h}
            except Exception as e: return {'error': str(e)[:80]}
        g.expose_function('getPage', page); g.evaluate("()=>{window.api=async(p,q)=>{const r=await getPage(q.url);if(r.error)throw Error(r.error);return r}}")
        for f in ('text.js', 'reader.js', 'post.js'): g.add_script_tag(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'web', f))
        for u in LINKS:
            r = g.evaluate("async u=>{try{const r=await Post.open(u);return{t:r.title,i:r.ingredients.map(x=>[x.amount,x.unit,x.item].filter(Boolean).join(' ').slice(0,38)),s:r.steps.length,w:r.web,h:!!r.heard}}catch(e){return{e:e.message}}}", u)
            if 'e' in r: print('NO  ', u, '|', r['e'], '|', g.evaluate("async u=>{try{const w=await Post.words(u);return JSON.stringify([w.title,w.text.length,w.text.slice(0,260),w.link||''])}catch(e){return 'ERR '+e.message}}", u)); see(g, u)
            else: n += 1; print('YES ', u, '|', r['t'][:60], '|', len(r['i']), 'ingredients,', r['s'], 'steps |', '; '.join(r['i'][:4]), '|', r['w'][:70], 'HEARD' if r['h'] else '')
        for u in LINKS:
            if 0: print('SAID ', u[25:70], g.evaluate("async u=>{try{const w=await Post.words(u);return JSON.stringify([(w.said||'').length,(w.said||'').slice(0,400)])}catch(e){return 'ERR '+e.message}}", u))
    print(f'POSTS {n} of {len(LINKS)} gave a recipe')
if __name__ == '__main__': main()
