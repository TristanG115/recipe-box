"""Only for looking into it. Removed before this goes to main."""
import re, html, sys, json, urllib.request, urllib.error, concurrent.futures as C
B={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0 Safari/537.36','Accept':'text/html,application/xhtml+xml','Accept-Language':'en-US,en;q=0.9'}
R={'User-Agent':'RecipeBox/1.24','Accept':'*/*'}
S={'User-Agent':'Mozilla/5.0 (compatible; RecipeBox/1.9; +https://github.com/TristanG115/recipe-box)','Accept':'text/html,application/xhtml+xml,application/json;q=0.8','Accept-Language':'en-US,en;q=0.9'}
def get(u,h):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=h),timeout=25) as f: return f.status,f.geturl(),f.read(8_000_000).decode('utf-8','replace')
    except urllib.error.HTTPError as e: return e.code,e.geturl(),e.read(300000).decode('utf-8','replace')
    except Exception as e: return 0,str(e)[:80],''
def uj(s):
    try: return json.loads('"'+s+'"')
    except Exception: return s
def og(t,k='og:description'):
    m=re.search(r'<meta[^>]+(?:property|name)="'+k+r'"[^>]*?content="([^"]*)',t); return html.unescape(m[1]) if m else ''
def one(a):
    n,h,u=a; c,e,t=get(u,h); d=og(t); ti=og(t,'og:title'); msgs=[uj(x) for x in re.findall(r'"message":\{[^{}]*?"text":"((?:[^"\\]|\\.)*)"',t)]+[uj(x) for x in re.findall(r'"text":"((?:[^"\\]|\\.){80,})"',t)]
    msgs=sorted(set(msgs),key=len,reverse=True); body=[uj(x) for x in re.findall(r'"body":\{[^{}]*?"text":"((?:[^"\\]|\\.)*)"',t)]
    return f'{n} {c} {u[:88]} -> {e[8:88]} | {len(t)} | og {len(d)} {d[:50]!r}..{d[-25:]!r} t{len(ti)} | texts {[len(x) for x in msgs[:4]]} {msgs[0][:50] if msgs else ""!r} | comments {len(body)} {[len(x) for x in body[:6]]}'
L=open('tools/probe.txt').read().split()
W=[(n,h,u) for u in L for n,h in (('B',B),('R',R),('S',S))]
with C.ThreadPoolExecutor(6) as p:
    for r in p.map(one,W): print(r.replace('\n',' '),flush=True)

# where the whole text of a post stands
for u in ('https://www.facebook.com/groups/MamasFavoriteRecipes/posts/2655606097922503/','https://www.facebook.com/share/p/1BnQnnH1P9','https://www.facebook.com/share/r/1EEqnqoyUT','https://www.facebook.com/share/r/19RQPfQTMP','https://www.facebook.com/share/p/18XSQ5KQyN'):
    c,e,t=get(u,S); o=re.sub(r'\W+','',og(t).rstrip('. '))[:30]
    for m in re.finditer(r'"text":"((?:[^"\\]|\\.)*)"',t):
        x=uj(m[1])
        if len(x)>60: print('WHERE',u[25:60],'SAME' if re.sub(r'\W+','',x).startswith(o) and o else 'other',len(x),'|',re.sub(r'"[^"]{60,}"','"..."',t[max(0,m.start()-220):m.start()]).replace('\n',' ')[-190:],'|',repr(x[:30]))
c,e,t=get('https://www.youtube.com/watch?v=6iFTwmZGKIw',S)
print('YT',re.findall(r'"playabilityStatus":\{.{0,300}',t)[:1],[k for k in ('attributedDescription','shortDescription','videoDescriptionRuns','structuredDescription','expandableVideoDescriptionBodyRenderer') if k in t])
for m in list(re.finditer(r'"attributedDescription(?:BodyText)?":\{"content":"((?:[^"\\]|\\.)*)"',t))[:2]: print('YTD',len(m[1]),m[1][:80])
