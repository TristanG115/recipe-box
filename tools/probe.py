"""Only for looking into it. Removed before this goes to main."""
import re, html, json, http.client, urllib.parse, urllib.request
S={'User-Agent':'Mozilla/5.0 (compatible; RecipeBox/1.9; +https://github.com/TristanG115/recipe-box)','Accept':'text/html,application/xhtml+xml,application/json;q=0.8','Accept-Language':'en-US,en;q=0.9'}
def get(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=S),timeout=25) as f: return f.geturl(),f.read(8_000_000).decode('utf-8','replace')
    except Exception as e: return str(e)[:90],''
def walk(o,f,path=()):
    if isinstance(o,dict):
        f(o,path)
        for k,v in o.items(): walk(v,f,path+(k,))
    elif isinstance(o,list):
        for v in o: walk(v,f,path)
def blobs(t):
    for m in re.findall(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>',t,re.S):
        try: yield json.loads(m)
        except Exception: pass
for u in ('https://fb.watch/9kOVe6Tb5p/','https://fb.watch/eJGxmBhAS7/','https://fb.watch/gqLsfpHbIa/'):
    x=u
    for n in range(4):
        p=urllib.parse.urlsplit(x); c=http.client.HTTPSConnection(p.netloc,timeout=20); c.request('GET',p.path+('?'+p.query if p.query else ''),headers=S); r=c.getresponse(); print('HOP',n,r.status,x[:110],'->',(r.getheader('Location') or '')[:160],flush=True)
        if not r.getheader('Location'): break
        x=urllib.parse.urljoin(x,r.getheader('Location'))
for u in ('https://www.facebook.com/groups/MamasFavoriteRecipes/posts/2655606097922503/','https://www.facebook.com/share/p/1BnQnnH1P9','https://www.facebook.com/share/r/1EEqnqoyUT','https://www.facebook.com/share/p/18XSQ5KQyN','https://www.facebook.com/groups/1232886286802851/posts/4548274528597327/'):
    e,t=get(u)
    def f(o,p):
        m=o.get('message'); b=o.get('body')
        if isinstance(m,dict) and m.get('text'): print('FBM',u[25:55],len(m['text']),repr(m['text'][:25]),'actors',[a.get('id') for a in o.get('actors') or [] if isinstance(a,dict)],'owner',(o.get('owner') or {}).get('id') if isinstance(o.get('owner'),dict) else None,'post',o.get('post_id'),'/'.join(p[-4:]))
        if isinstance(b,dict) and b.get('text'): print('FBC',u[25:55],len(b['text']),'depth',o.get('depth'),'author',(o.get('author') or {}).get('id') if isinstance(o.get('author'),dict) else None,'/'.join(p[-4:]))
    for j in blobs(t): walk(j,f)
for u in ('https://www.instagram.com/p/DaJH6NGCqwq/','https://www.instagram.com/reel/DPPWTquDq2B/'):
    e,t=get(u)
    def f(o,p):
        x=o.get('text')
        if isinstance(x,str) and len(x)>25: print('IG',u[26:44],len(x),repr(x[:30]),'keys',[k for k in o][:9],'user',((o.get('user') or o.get('owner') or {}) if isinstance(o.get('user') or o.get('owner') or {},dict) else {}).get('username'),'/'.join(p[-5:]))
    for j in blobs(t): walk(j,f)
for u in ('https://www.youtube.com/watch?v=6iFTwmZGKIw','https://www.youtube.com/watch?v=RY2L2a9IKTQ','https://www.youtube.com/watch?v=XropXseGDKY'):
    e,t=get(u)
    for k in ('"videoPrimaryInfoRenderer":','"videoOwnerRenderer":','"attributedDescription":','"attributedDescriptionBodyText":','"captionTracks"','"pinnedCommentBadge"'):
        i=t.find(k); print('YT',u[-11:],k,repr(t[i:i+260]) if i>=0 else 'none')
e,t=get('https://pin.it/7iaz0cJkv'); print('PIN',e[:80])
