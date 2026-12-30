/* A "Save to Recipe Box" button for the browser. It is a bookmark. Pressed on any page, it takes the words that are on the screen, where the person is already signed in, and opens them here.
   It knows nothing about any one website: it looks for the smallest part of the page that holds most of the amounts. */
async function grab(base){
  const d=document,A=/(?:\d|[½¼¾⅓⅔⅛⅜⅝⅞])\s*(?:cups?|c\.|tbsps?|tablespoons?|tsps?|teaspoons?|oz|ounces?|lbs?|pounds?|cloves?|cans?|sticks?|pinch|kg|gr?|grams?|ml|cl|dl|l|EL|TL|Stück|cucharad\w+|cdas?|cdtas?|tazas?|c\.? à [sc]\.?|cuill\w+|cucchia\w+|colher\w*|xícaras?|ст\.?\s?л|ч\.?\s?л|г|мл|大さじ|小さじ|グラム|克|큰술|작은술)(?![a-z])/gi;
  const text=e=>(e&&e.innerText||'').trim(),n=t=>(t.match(A)||[]).length,seen=e=>{const r=e.getBoundingClientRect();return r.width>150&&r.height>40&&r.bottom>0&&r.top<innerHeight&&r.right>0&&r.left<innerWidth},nap=t=>new Promise(r=>setTimeout(r,t));
  const mid=e=>{const r=e.getBoundingClientRect();return Math.abs((Math.max(r.top,0)+Math.min(r.bottom,innerHeight))/2-innerHeight/2)};
  // a post that is open on top of the page, or the one in the middle of the screen
  const post=()=>[...d.querySelectorAll('[role=dialog],dialog[open],[aria-modal=true]')].filter(e=>seen(e)&&(e.querySelector('article,video,img')||n(text(e))>1)&&text(e).length>40).pop()||(L=>L.sort((a,b)=>mid(a)-mid(b))[0])([...d.querySelectorAll('article,[role=article],shreddit-post')].filter(e=>seen(e)&&!e.parentElement.closest('article,[role=article]')))||d.body;
  const sel=String(getSelection()).trim();let e=post();
  if(sel.length<60){
    // words that are folded away
    const more=/^(?:…|\.\.\.)?\s*(?:(?:see|show|read|view)?\s*more|mehr (?:ansehen|anzeigen)|ver más|voir plus|en voir plus|mostra altro|altro|ver mais|mais|もっと見る|续|展开|더 보기)\s*(?:…|\.\.\.)?$/i;
    [...e.querySelectorAll('button,[role=button],tp-yt-paper-button,span,div')].filter(b=>text(b).length<25&&more.test(text(b))&&!b.closest('a[href],nav,header,aside,[role=navigation],[role=menu],[role=menubar]')&&text(b.closest('p,div:not([role=button]),span:not([role=button])')?.parentElement?.parentElement||b).length>40&&![...b.children].some(c=>more.test(text(c)))).slice(0,3).forEach(b=>b.click());await nap(700)}
  let said='';for(const t of d.querySelectorAll('[class*=transcript i],[id*=transcript i],[target-id*=transcript i]'))if(seen(t)&&text(t).length>Math.max(200,said.length))said=text(t);
  const v=[...d.querySelectorAll('video')].filter(seen).sort((a,b)=>mid(a)-mid(b))[0];
  if(!said&&v)for(const t of v.textTracks||[])if(/captions|subtitles/.test(t.kind)){const was=t.mode;if(was==='disabled'){t.mode='hidden';await nap(900)}try{const s=[...t.cues||[]].map(c=>c.text).join(' ').replace(/<[^>]+>/g,'');if(s.length>said.length)said=s}catch(x){}t.mode=was}
  if(n(text(e))<2&&e!==d.body&&n(text(d.body))>3&&d.querySelectorAll('article,[role=article]').length<3)e=d.body;
  const N=n(text(e));if(N>1)for(let k;k=[...e.children].find(c=>n(text(c))>=N*.8);)e=k;
  const m=k=>(d.querySelector(`meta[property="${k}"],meta[name="${k}"]`)||{}).content||'',mine=(()=>{try{return new URL(m('og:url')).pathname===location.pathname}catch(x){return false}})();
  const o={web:location.href.split('#')[0],title:(mine&&m('og:title')||d.title).slice(0,200),text:(sel.length>59?sel:text(e)).slice(0,14000),said:said.slice(0,15000),about:mine?m('og:description').slice(0,6000):''};
  const L=[...d.querySelectorAll('script[type*="ld+json" i]')].map(s=>s.textContent).filter(t=>/recipeIngredient/.test(t)&&t.length<90000).slice(0,2);
  if(L.length)o.data=L;else if(d.querySelectorAll('h1,h2,h3').length>1&&d.querySelectorAll('li').length>3){const c=d.body.cloneNode(true);c.querySelectorAll('script,style,svg,noscript,iframe,video,nav,footer,form,template').forEach(x=>x.remove());c.querySelectorAll('*').forEach(x=>{for(const a of [...x.attributes])if(!/^(?:class|id|itemprop|itemtype|itemscope)$/.test(a.name))x.removeAttribute(a.name)});const h=c.innerHTML.replace(/<!--.*?-->/gs,'').replace(/\s+/g,' ');if(h.length<220000)o.html=h}
  const u=base+'#take='+encodeURIComponent(JSON.stringify(o)),w=window.open(u,'_blank');if(w)try{w.opener=null}catch(x){}else location.href=u}
const saver=()=>'javascript:'+encodeURIComponent(`void(${grab.toString().replace(/^\s*\/\/.*$/gm,'').replace(/\n\s*/g,'\n')})(${JSON.stringify(location.origin+(ONWEB?'/app/':'/'))})`);

/* what the button sent */
function taken(){const h=location.hash;if(h==='#button'){history.replaceState(null,'',location.pathname);buttonDialog();return true}if(!h.startsWith('#take='))return false;history.replaceState(null,'',location.pathname);let o;try{o=JSON.parse(decodeURIComponent(h.slice(6)))}catch{return false}
  const s=(k,n)=>typeof o[k]==='string'?o[k].slice(0,n):'';if(!/^https?:\/\//.test(s('web',2000)))return false;guard(takeIn)({web:s('web',2000),title:s('title',300),text:s('text',15000),said:s('said',16000),about:s('about',7000),html:s('html',230000),data:Array.isArray(o.data)?o.data.filter(x=>typeof x==='string').slice(0,2):[]});return true}
async function fromTaken(o){const app=Post.appOf(o.web),ok=r=>r&&r.ingredients.filter(i=>i.item).length>1?r:null,rd=h=>{try{return ok(Reader.read(h,o.web))}catch{return null}};
  let r=o.data?.length?rd(o.data.map(t=>`<script type="application/ld+json">${t.replace(/<\/script/gi,'')}</script>`).join('')):null;if(!r&&!app&&o.html)r=rd(`<title>${esc(o.title)}</title>`+o.html);if(r)return r;
  // "Anna on Instagram: ..." and "(3) Pasta - YouTube" are not names of a dish
  const title=o.title.replace(/^\(\d+\)\s*/,'').replace(/\s+[-|•·]\s+(?:YouTube|TikTok|Facebook|Instagram|Pinterest|Threads|X|Reddit).*$/i,'').replace(/^.{2,80}? on (?:Instagram|Threads|Facebook|X|TikTok)\s*:?\s*/i,'').replace(/^(?:Instagram|Facebook|TikTok.*|YouTube|Threads|X)$/i,'').replace(/^["“]|["”]$/g,'').split('\n')[0].slice(0,120);
  for(const t of [...new Set([o.text,o.about])])if(t||o.said){r=ok(await Post.best({written:t,spoken:o.said,title,web:o.web}));if(r){r.original=[t,o.said&&'What is said in the video:\n'+o.said].filter(Boolean).join('\n\n');if(o.said)r.heard=true;return r}}
  return null}
async function takeIn(o){webView(o.web);$('#wg').disabled=true;$('#ww').innerHTML='<p>Reading the recipe…</p><progress></progress>';const r=await fromTaken(o);if(view!=='website')return;if(!r)return webGet(o.web);
  r.web=o.web;Txt.sortType(r,TYPES);use(r);touch();write();toast('Here it is. Look it over, then save.')}

/* how to get the button */
const plainWindow=()=>!ONWEB&&!(window.locationbar?.visible??true);
function buttonDialog(){const D=$('#dlg'),bar=/Mac/.test(navigator.platform)?'Command, Shift and B':'Ctrl, Shift and B',out=plainWindow();
  D.innerHTML=`<h1>A Save button for your browser</h1><p style="margin-top:10px">It works on Instagram, Facebook, TikTok, YouTube, Pinterest and nearly any other website, because it reads the page you are looking at.</p>${out?`<p>First open Recipe Box in your browser, where your bookmarks are.</p><p><button class="go big" id="bt2">Open it in ${esc(set.usual||'my browser')}</button></p>`:`<ol class="howto"><li>Press ${bar} on the keyboard until you see your row of bookmarks.</li><li>Drag this button up to that row and let go:<p style="margin:14px 0"><a class="drag" id="bt1" href="${esc(saver())}">Save to Recipe Box</a></p></li><li>Open a post or a video with a recipe and press the button in that row.</li></ol><p class="hint">${ONWEB?'':'Keep Recipe Box open while you use it. '}If the words are folded away, or it picks the wrong part, select the words of the recipe first. For what is said in a video, open its transcript first.</p>`}<div class="row" style="justify-content:flex-end"><button id="bt3">Close</button></div>`;
  D.showModal();$('#bt3').onclick=()=>D.close();if($('#bt1'))$('#bt1').onclick=e=>{e.preventDefault();toast('Drag it up to your row of bookmarks. Pressing it here does nothing.')};if($('#bt2'))$('#bt2').onclick=guard(async()=>{await api('tab');D.close()})}
// in the window without tabs, a link opens in the browser where the person is signed in
document.addEventListener('click',ev=>{const a=ev.target.closest?.('a[target="_blank"]');if(!a||!plainWindow()||!/^https?:/.test(a.href)||a.origin===location.origin)return;ev.preventDefault();guard(()=>api('browse',{url:a.href}))()});
