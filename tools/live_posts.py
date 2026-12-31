"""Opens real posts the way someone would who pastes a link, and says how much of a recipe came out. Needs the internet. Sites change, so this never fails a build."""
import os, re, sys
from concurrent.futures import ThreadPoolExecutor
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
https://www.lemon8-app.com/@teamj070121/7669591590997967390?region=us
https://www.facebook.com/share/r/19RQPfQTMP
https://www.facebook.com/share/r/1ADx23macc
https://www.facebook.com/share/r/1D8u551rvY
https://www.facebook.com/share/r/1EEqnqoyUT
https://www.facebook.com/share/r/1WY8zMtWtt
https://www.facebook.com/share/p/12J8FCGTmG9
https://www.facebook.com/share/p/14sr6jKYGv
https://www.facebook.com/share/p/14u6eZF93tD
https://www.facebook.com/share/p/16LYSEgT7j
https://www.facebook.com/share/p/17E6xevmdP
https://www.facebook.com/share/p/17oXNu4FBZ
https://www.facebook.com/share/p/19tSyz3tMT
https://www.facebook.com/share/p/1BYPTFUTD5
https://www.facebook.com/share/p/1GdtbEhqkf
https://www.facebook.com/share/p/1HNq3JgHWC
https://www.facebook.com/share/p/1QG9qY9RGR
https://www.facebook.com/groups/MamasFavoriteRecipes/posts/2655606097922503/
https://www.facebook.com/groups/easyslowcookerrecipes/posts/1813667359362300/
https://www.facebook.com/groups/easyslowcookerrecipes/posts/1029568557772188/
https://www.facebook.com/groups/1232886286802851/posts/4548274528597327/
https://www.facebook.com/groups/recipesemily/permalink/591811093506322
https://www.facebook.com/groups/subtleasiancooking/permalink/3143204789028304
https://www.facebook.com/groups/subtleasiancooking/permalink/3326226684059446
https://www.facebook.com/groups/subtleasiancooking/permalink/3457106367638143
https://www.facebook.com/groups/subtleasiancooking/permalink/3463503326998447
https://www.facebook.com/groups/iLoveCostco/permalink/1121185428239972
https://www.facebook.com/reel/1279600495953859
https://www.facebook.com/reel/1380816476443408
https://www.facebook.com/reel/1449664100263555
https://www.facebook.com/reel/1489068496405726
https://www.facebook.com/reel/1501496821453220
https://www.facebook.com/reel/1557300292751009
https://www.facebook.com/reel/1668331678345031
https://www.facebook.com/reel/1782855178945272
https://www.facebook.com/reel/2025761834528465
https://www.facebook.com/thehealthyirishman/videos/easy-brining-recipe-for-chicken-breast4-cups-water4-tbsp-kosher-salt4-tbsp-sugar/716111956386403/
https://www.facebook.com/delishph12/videos/crispy-fried-chicken/1252584378218251/
https://www.facebook.com/The.Kaikai.Book/videos/sabee-curry-chicken-recipe-ingredients1-whole-chicken2-tablespoons-of-cooking-oi/2669898716370393/
https://www.instagram.com/share/BBZ133yzEX
https://www.instagram.com/p/DaJH6NGCqwq/
https://www.instagram.com/reel/DPPWTquDq2B/
https://www.instagram.com/reel/DN3Y0tDUj-r/
https://www.instagram.com/p/C2KekJfOzM8
https://www.instagram.com/p/C2LuUnIN2X3
https://www.instagram.com/p/C2fsIFQyet-
https://www.instagram.com/p/C2qkzoWpzEx
https://www.instagram.com/p/C2uhS5NOtSW
https://www.instagram.com/p/C3k_oUAL5Xq
https://www.instagram.com/p/C3nLNzHM2GF
https://www.instagram.com/p/Cq8r2ONqIHH
https://www.instagram.com/p/CzyRwvcJ4c0
https://www.instagram.com/reel/C1H5AUCqZD8
https://www.instagram.com/reel/C2S0b9HgYpO
https://www.instagram.com/reel/C50-qMstkPy
https://www.instagram.com/reel/C6MBC9rLlzv
https://www.instagram.com/reel/C8KkPRVpqsI
https://www.instagram.com/reel/C_y9HUQyh9d
https://www.instagram.com/reel/Cc07iHHKgsk
https://www.instagram.com/reel/CjIr9ZSr51o
https://www.instagram.com/reel/CylackPOyT1
https://www.instagram.com/reel/CzJ5ToUvRaE
https://www.instagram.com/reel/CzuXWS2xFJX
https://www.instagram.com/reel/DBL1OovIjQY
https://www.instagram.com/reel/DDpiy23IaRx
https://www.instagram.com/reel/DFiSsnmuDsA
https://www.youtube.com/shorts/RY2L2a9IKTQ
https://www.youtube.com/watch?v=jc8QZKkKWis
https://www.youtube.com/watch?v=MafXUxsUj-I
https://www.youtube.com/watch?v=gd9_MdXwfIE
https://www.youtube.com/watch?v=_l5b_6oPSDE
https://youtu.be/1VjF5v5FuoM
https://youtu.be/9C5SpmnHI3Y
https://youtu.be/BGG7UWZ1YTw
https://youtu.be/M9le93pztbU
https://youtu.be/NOFc2sMvsvA
https://youtu.be/W1qpZWkrQMA
https://www.youtube.com/watch?v=2rcf0MzBjy0
https://www.youtube.com/watch?v=71_lLTlE8vM
https://www.youtube.com/watch?v=KhGI83cHJgo
https://www.youtube.com/watch?v=O4qazwRvO6E
https://www.youtube.com/watch?v=RGO1cLw7P6c
https://pin.it/7iaz0cJkv'''.split()
def see(g, u):
    """What the site really sent, in short."""
    try: a, h = W.fetch(u)
    except Exception as e: print('SENT', type(e).__name__, str(e)[:80]); return
    print('SENT', a[:110], 'captions listed:', g.evaluate("h=>['Facebook','YouTube'].map(a=>Post.captionLinks(a,h).length).join()+' '+(h.match(/captionTracks/g)||[]).length+' '+/exp=xpe/.test(h)", h), len(h), repr((re.findall(r'<title[^>]*>([^<]{0,80})', h) or [''])[0]), 'desc' if 'shortDescription' in h else '', 'links', list(dict.fromkeys(re.findall(r'"(\w*(?:link|url)\w*)":"https?:(?:\\?/){2}((?!i\.pinimg|www\.pinterest|s\.pinimg|v1\.pinimg)[\w.-]+)', h, re.I)))[:8])
def main():
    # opened a few at a time beforehand, and read one after another
    def early(u):
        try: return u, W.fetch(u)
        except Exception as e: return u, e
    with ThreadPoolExecutor(6) as p: first = dict(p.map(early, LINKS))
    count = {}
    n = 0
    with sync_playwright() as p:
        g = p.chromium.launch(channel=os.environ.get('BROWSER') or None).new_page(); g.set_content('<p>')
        def page(u):
            try:
                if isinstance(first.get(u), Exception): raise first[u]
                a, h = first.get(u) or W.fetch(u); return {'url': a, 'html': h}
            except Exception as e: return {'error': str(e)[:80]}
        g.expose_function('getPage', page); g.evaluate("()=>{window.api=async(p,q)=>{const r=await getPage(q.url);if(r.error)throw Error(r.error);return r}}")
        for f in ('text.js', 'reader.js', 'post.js'): g.add_script_tag(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'web', f))
        for u in LINKS:
            r = g.evaluate("async u=>{try{const r=await Post.open(u);return{t:r.title,i:r.ingredients.map(x=>[x.amount,x.unit,x.item].filter(Boolean).join(' ').slice(0,38)),s:r.steps.length,w:r.web,h:!!r.heard}}catch(e){return{e:e.message}}}", u)
            app = g.evaluate('u=>Post.appOf(u)', u); c = count.setdefault(app, [0, 0]); c[1] += 1; c[0] += 'e' not in r
            if 'e' in r: print('NO  ', u, '|', r['e'], '|', g.evaluate("async u=>{try{const w=await Post.words(u);return JSON.stringify([w.title,w.text.length,w.text.slice(0,260),w.link||''])}catch(e){return 'ERR '+e.message}}", u)); see(g, u)
            else: n += 1; print('YES ', u, '|', r['t'][:60], '|', len(r['i']), 'ingredients,', r['s'], 'steps |', '; '.join(r['i'][:4]), '|', r['w'][:70], 'HEARD' if r['h'] else '')
            if 'e' not in r and re.search(r'^(Untitled|Subtitles)|\blikes\b|^\W*\d+\W*$|\b(and|is)$', r['t']): print('NAME?', g.evaluate("async u=>{const w=await Post.words(u);return JSON.stringify([w.title,w.text.slice(0,170),w.text.slice(-30)])}", u))
    print(f'POSTS {n} of {len(LINKS)} gave a recipe: ' + ', '.join(f'{a} {x} of {y}' for a, (x, y) in count.items()))
if __name__ == '__main__': main()
