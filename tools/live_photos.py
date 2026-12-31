"""Looks for photos the way the app does, on the real internet: free ones of a dish on Wikimedia Commons, and the ones on real recipe pages. Runs on GitHub, in "Real websites".

    python tools/live_photos.py pages 40"""
import base64, concurrent.futures, glob, json, os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'), os.path.dirname(os.path.abspath(__file__))]
import webimport as W, check_reader as C
from playwright.sync_api import sync_playwright
DISHES = ('Grandma’s Best Apple Pie', 'Easy Chicken Noodle Soup', 'Banana Bread', 'The Ultimate Beef Chili', 'Peanut Butter Cookies', 'Mom’s Meatloaf', 'Potato Salad (for a crowd)', 'Slow Cooker Pulled Pork')
def api(path, q):
    try:
        if path == 'web/page': u, page = W.fetch(q['url']); return {'url': u, 'html': page}
        return {'data': base64.b64encode(W.picture(q['url'])).decode()}
    except ValueError as e: return {'no': str(e)}
def main(folder, most):
    H = {}
    for f in sorted(glob.glob(os.path.join(folder, 'tests', 'test_data', '**', '*.json'), recursive=True)):
        d = json.load(open(f, encoding='utf-8'))
        if isinstance(d, dict) and str(d.get('canonical_url')).startswith('http'): H.setdefault(d.get('host'), d['canonical_url'])
    L = list(H.values()); L = L[::max(1, len(L) // most)][:most]
    def get(u):
        try: return W.fetch(u)
        except Exception: return None
    with concurrent.futures.ThreadPoolExecutor(12) as pool: pages = [x for x in pool.map(get, L) if x]
    with sync_playwright() as p:
        g = p.chromium.launch(channel=os.environ.get('BROWSER') or None).new_page(); g.route('**/*', lambda r: r.fulfill(content_type='text/html', body='<p>')); g.goto('http://localhost/'); g.expose_function('ask', api)
        g.evaluate("()=>{window.api=async(p,q)=>{const r=await ask(p,q);if(r.no)throw Error(r.no);return r}}")
        for f in ('text.js', 'reader.js', 'post.js', 'pictures.js'): g.add_script_tag(path=os.path.join(C.ROOT, f))
        good = 0
        for t in DISHES:
            x = g.evaluate("async t=>{const q=dishName(t);try{const L=await similar(q),ok=await Promise.all(L.map(x=>webPhoto(x.url).then(()=>1,e=>e.message)));const b=L[0]?await larger(L[0]).catch(()=>null):null;return{q,n:ok.filter(x=>x===1).length,no:ok.filter(x=>x!==1),big:b?.w,L:L.map(x=>x.title+' | '+x.by)}}catch(e){return{q,n:0,no:[e.message],L:[]}}}", t)
            good += x['n'] > 2; print(f"{t} -> {x['q']}: {x['n']} photos, the first {x.get('big')} wide {x['no'] or ''}\n   " + '\n   '.join(x['L']))
            if not x['n']: r = api('web/page', {'url': g.evaluate("q=>`${COMMONS}&generator=search&gsrnamespace=6&gsrlimit=2&iiurlwidth=500&gsrsearch=${encodeURIComponent(q)}`", x['q'])}); print('   It said:', (r.get('html') or r.get('no'))[:1500])
        some = 0
        for u, page in pages:
            n = g.evaluate("async([u,h])=>{const L=photosIn(h,u).slice(0,4),ok=await Promise.all(L.map(x=>webPhoto(x).then(()=>1,()=>0)));return ok.filter(Boolean).length}", [u, page]); some += bool(n)
            if not n: print('no photo:', u[:110])
    print(f'RESULT free photos for {good} of {len(DISHES)} dishes, photos on {some} of {len(pages)} pages')
    if good < 6 or some < .7 * len(pages): sys.exit('Fewer photos than there should be.')
if __name__ == '__main__': main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 40)
