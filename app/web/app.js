const $=(s,e=document)=>e.querySelector(s),$$=(s,e=document)=>[...e.querySelectorAll(s)],app=$('#app');
const UNITS=['','each','teaspoon','tablespoon','cup','fluid ounce','ounce','pound','pint','quart','gallon','gram','kilogram','milliliter','liter','pinch','dash','clove','can','package','stick','slice','jar','bunch','head','stalk','envelope','box'];
const DEF={scale:1,listWho:true,listMakes:true,listTime:true,extras:[],printHistory:true,track:true,calories:true,lookup:true,listScore:true,listCal:false,listPic:true,updates:'ask',papers:[],show:'both',me:''};
const opt=k=>set[k]??DEF[k],keepOpt=async o=>{set=await api('settings',o);return set};
let log=[],fam={on:false,recipes:[],families:[]},all=[],cur=null,set={},dirty=null,view='home';
const ONWEB=typeof webApi==='function';
async function api(p,b={}){if(ONWEB)return webApi(p,b);let r;try{r=await fetch('/api/'+p,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)})}catch{throw Error('Recipe Box has closed. Close this window and open it again from the desktop.')}
  const j=await r.json();if(!r.ok)throw Error(j.error);return j}
let tt;function toast(m,act,fn){const t=$('#toast');t.textContent=m;if(act){const b=document.createElement('button');b.textContent=act;b.onclick=()=>{t.style.display='none';fn()};t.append(b)}t.style.display='flex';clearTimeout(tt);tt=setTimeout(()=>t.style.display='none',act?9000:4500)}
const guard=f=>async(...a)=>{try{return await f(...a)}catch(e){toast(e.message)}};
setInterval(()=>api('ping').catch(()=>{}),60000);
const sv=t=>{const e=$('#saved');if(e)e.textContent=t};
let sess={id:'x',why:'',old:false,logged:false};
function use(r){cur=ready(r);mult=1;sess={id:Math.random().toString(36).slice(2,12),why:'',old:!!r.id,logged:false};return cur}
function touch(){if(cur?.demo)return;sv('Saving…');clearTimeout(dirty);dirty=setTimeout(flush,500)}
async function flush(){if(!dirty||!cur||cur.demo)return;clearTimeout(dirty);dirty=null;try{const me=cur,S=sess,r=await api('save',{...me,session:S.id,why:S.why});if(S===sess){S.logged=r.logged;whyBar()}me.id=r.id;me.family=r.family;if(r.noted){me.updated=r.updated;me.editors=r.editors;if(cur===me&&view==='write')drawHistory()}const n=all.findIndex(x=>x.id===r.id);n<0?all.push(me):all[n]=me;sv('Saved')}catch(e){sv('Not saved');toast(e.message)}}
addEventListener('beforeunload',e=>{if(dirty){flush();e.preventDefault()}});
const fresh=()=>({title:'',intro:'',servings:'',time:'',category:'',sub:'',author:'',made:'',updated:'',editors:[],pics:[],web:'',ingredients:[{amount:'',unit:'',item:''}],steps:[''],notes:'',nutrition:'',calories:'',cal:{},look:structuredClone(set.look||defLook())});
const ready=r=>{r.look={...defLook(),...(r.look||structuredClone(set.look||{}))};if(!STYLES[r.look.style])r.look.style='classic';for(const p of 'tid')r.look[p]??={};for(const f of ['intro','sub','servings','time','category','notes','nutrition','author','made','updated','web','calories'])r[f]??='';r.cal??={};r.editors??=[];r.pics??=[];r.show??={};r.hide??={};if(!r.ingredients.length)r.ingredients.push({amount:'',unit:'',item:''});if(!r.steps.length)r.steps.push('');return r};
const lookBtn='<button class="lookb" data-go="find" hidden></button>',bar=(t,h='')=>`<header class="bar"><button data-go="home">All recipes</button><span class="t">${esc(t)}</span>${lookBtn}<button class="fbk">Send feedback</button>${h}</header>`;
const nav={home:()=>home(),shop:()=>shopView(),file:()=>openFiles(),find:()=>findView(),web:()=>webView(),help:()=>settingsView(),book:()=>bookView()};
document.addEventListener('click',e=>{const f=e.target.closest('[data-file]');if(f)guard(()=>api('show',{what:'recipe',id:f.dataset.file}))();const g=e.target.closest('[data-go]');if(g)guard(async()=>{await flush();await nav[g.dataset.go]();lookNow()})()});

/* ---- home ---- */
const when=t=>{const d=new Date(t);return isNaN(d)?'':d.toLocaleDateString('en-US',{month:'long',day:'numeric',year:'numeric'})};
function whoLine(r){const a=[r.author?'By '+r.author:'',r.made?(r.author?'':'First made ')+r.made:''].filter(Boolean).join(', '),l=r.editors?.length?r.editors.at(-1):null,by=r.lastBy||l?.name,on=r.updated||l?.date||(r.at?when(r.at):'');
  return[a,by||on?`Last changed${by?' by '+by:''}${on?(by?', ':' ')+on:''}`:''].filter(Boolean)}
const badge=r=>{const s=score(r.id);return s?`<span class="st5" title="${esc(s.text)}">★ ${s.avg}</span>`:''};
const showing=()=>{const s=opt('show');return s==='local'||s==='both'||fam.families.some(f=>f.id===s)?s:s==='family'&&fam.families.length===1?fam.families[0].id:'both'};
/* searching looks at the name first, then what goes in it, then everything else written there. "Potatoes" also finds potato. */
const plainW=s=>String(s||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
const wordRe=w=>{w=plainW(w);let x=w;if(w.length>4&&/ies$/.test(w))x=w.slice(0,-3);else if(w.length>4&&/[^aeiou]y$/.test(w))x=w.slice(0,-1);else if(w.length>4&&/(?:o|ch|sh|ss|x)es$/.test(w))x=w.slice(0,-2);else if(w.length>3&&/[^s]s$/.test(w))x=w.slice(0,-1);return new RegExp('(?<![\\p{L}\\p{N}])'+x.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'),'u')};
function lookIn(r,W){let rank=0,why='';for(const w of W){const re=wordRe(w),t=x=>re.test(plainW(x));if(t(r.title))continue;const i=r.ingredients.find(i=>t(i.item));if(i){rank=Math.max(rank,2);why=why||'Uses '+ingText(i);continue}if([r.category,r.sub,r.author,...(r.editors||[]).map(e=>e.name)].some(t)){rank=Math.max(rank,1);continue}const s=r.steps.findIndex(t);if(s>=0){rank=Math.max(rank,3);why=why||`In step ${s+1}`;continue}if([r.intro,r.notes,r.servings,r.time,r.web].some(t)){rank=Math.max(rank,3);why=why||'In the notes';continue}if(plainW(r.title).includes(plainW(w))){rank=4;continue}return null}return{rank,why}}
async function home(demo){view='home';cur=null;[all,fam,log]=await Promise.all([api('recipes'),api('family'),api('cooks')]);if(quiet&&(view!=='home'||$('#menu')||$('#dlg').open))return void setTimeout(()=>freshList().catch(()=>{}),2500);if(demo&&!all.length&&!fam.recipes.length)all=demo;
  const F0=fam.families,where=[['both','All recipes'],['local',ONWEB?'Not sent yet':'On this computer'],...F0.map(f=>[f.id,f.name])];
  app.innerHTML=`<header class="bar"><span class="t">Recipe Box</span>${lookBtn}<button class="fbk">Send feedback</button><button data-go="help">Settings and help</button></header><main><div id="up"></div><div class="tmz"></div><div id="ck"></div>
  <div class="row hd"><h1 class="grow">My recipes</h1>${fam.on?`<select id="sg" aria-label="Which recipes to show">${where.map(([k,n])=>`<option value="${esc(k)}" ${showing()===k?'selected':''}>${esc(n)}</option>`).join('')}</select>`:''}<button class="go big" id="add">Add a recipe</button></div>
  <div class="row" style="margin-top:14px;flex-wrap:nowrap"><input id="q" class="big" placeholder="Search by name, ingredient or anything else" aria-label="Search my recipes"><button id="ff" class="big" style="white-space:nowrap" aria-expanded="false">Filter and sort</button></div>
  <div id="flt" hidden></div><div class="list" id="ls"></div>
  <p class="hint" style="margin-top:22px"><span id="fs"></span> <span class="pc">Everything saves by itself in <button class="plain" id="of" title="Open this folder">${esc(set.mine)}</button></span></p>
  <p style="margin:0"><button data-go="shop" id="shb">Shopping list</button> <button data-go="book">Cookbooks</button></p></main>`;
  updateNote();famLine();lookNow();cookingNote();showTimers();shopCount();loadThemes().catch(()=>{});
  $('#of').onclick=guard(()=>api('show'));$('#add').onclick=()=>addDialog();
  const here=new Map(all.map(r=>[r.id,r])),byId=id=>here.get(id)||fam.recipes.find(x=>x.id===id),load=r=>{const{by,at,rev,fams,online,lastBy,...x}=structuredClone(r);return use(x)};
  const draw=()=>{const w=$('#q').value.toLowerCase().split(/\s+/).filter(Boolean),show=fam.on?showing():'local',F=new Map(fam.recipes.map(r=>[r.id,r])),names=new Map(F0.map(f=>[f.id,f.name]));
    let L=show==='local'?all:show==='both'?[...all,...fam.recipes.filter(r=>!here.has(r.id)).map(r=>({...r,online:true}))]:fam.recipes.filter(r=>r.fams.includes(show)).map(r=>here.get(r.id)||{...r,online:true});
    L=L.map(r=>F.has(r.id)&&!r.editors?.length?{...r,lastBy:F.get(r.id).rev>1?F.get(r.id).by:'',at:F.get(r.id).rev>1?F.get(r.id).at:''}:r);
    const hits=new Map,got=L.filter(r=>{if(!passes(r))return false;if(!w.length)return true;const h=lookIn(r,w);if(h)hits.set(r.id,h);return!!h}).sort(SORTS[F1.sort][1]);if(w.length)got.sort((a,b)=>hits.get(a.id).rank-hits.get(b.id).rank);filterBar(L,got.length,draw);
    const anyPics=L.filter(r=>r.pics?.length);$('#ls').innerHTML=got.map(r=>{const who=opt('listWho')?whoLine(r):[],side=[opt('listMakes')&&r.servings?yieldText(r.servings):'',opt('listTime')&&r.time?r.time:'',opt('listCal')&&!r.hide?.cal?calText(r):''].filter(Boolean),f=!fam.on?'':famTags(r.online?r.fams:r.to||[])||(show==='both'?'<span class="tag">Only here</span>':'');
      return`<div class="r">${opt('listPic')&&anyPics.length?r.pics?.length&&!r.hide?.pics?`<img class="th" loading="lazy" alt="" src="${picUrl(r.pics[0].id)}">`:'<span class="th"></span>':''}<button class="n" data-o="${r.id}"><span class="nm">${esc(r.title||'Untitled recipe')}${opt('listScore')?badge(r):''}${r.category?`<small>${esc(r.category+(r.sub?', '+r.sub:''))}</small>`:''}${f}</span>${hits.get(r.id)?.why?`<span class="why">${esc(hits.get(r.id).why)}</span>`:''}${who.length?`<span class="who">${who.map(x=>`<span>${esc(x)}</span>`).join('')}</span>`:''}</button>${side.length?`<span class="mk">${side.map(x=>`<span>${esc(x)}</span>`).join('')}</span>`:''}<button data-o="${r.id}">Open</button><button data-m="${r.id}" aria-haspopup="menu">More</button></div>`}).join('')||(L.length?'<p class="empty">No recipe matches that. Try fewer words, or clear the filters.</p>':`<div class="empty"><p style="font-size:22px">No recipes yet. How would you like to add the first one?</p><div class="ways">${WAYS}</div></div>`)};
  draw();$('#q').oninput=draw;$('#ff').onclick=()=>{F1.open=!F1.open;draw()};if($('#sg'))$('#sg').onchange=guard(async e=>{await keepOpt({show:e.target.value});draw()});
  $('#ls').onclick=guard(async e=>{const d=e.target.closest('button')?.dataset;if(!d)return;if(d.way)return addWay(d.way);const id=d.o||d.m,r=byId(id);if(!r)return;if(d.o){load(r);return isPhone()?cook():write()}
    menu(e.target,[['Print it',()=>{load(r);page()}],...(isPhone()?[['Change it',()=>{load(r);write()}]]:[]),['Follow along',()=>{load(r);cook()},'','Large letters. Cross things off as you cook'],['Add to shopping list',()=>{mult=1;shopFor(r)}],['I made this',()=>madeIt(r),'','Give it a score and a note'],['See its history',()=>historyView(load(r)),'','Every change, and every time it was made'],...(r.file&&!r.online?[['Show its file',guard(()=>api('show',{what:'recipe',id}))]]:[]),...(!here.has(id)?[]:[[fam.on?ONWEB?'Throw away my changes':'Delete it from this computer':'Delete it',guard(async()=>{const kept=fam.recipes.some(x=>x.id===id);await api('delete',{id});all=all.filter(x=>x!==r);here.delete(id);draw();toast(kept?ONWEB?'Your changes were thrown away.':`Deleted ${r.title} from this computer. The family still has it.`:`Deleted ${r.title}`,'Undo',guard(async()=>{await api('restore',{id});home()}))}),'red']]),...fam.families.filter(f=>f.creator&&fam.recipes.some(x=>x.id===id&&x.fams.includes(f.id))).map(f=>['Delete it from '+f.name,()=>takeOut(f,r,home),'red'])])});
  if(fam.on)syncSoon(true);if(ONWEB)freshen()}
const WAYS='<button data-way="new"><b>Write it myself</b><span>Type it in, or paste the whole thing</span></button><button data-way="web"><b>Get it from a link</b><span>A website, Pinterest, TikTok, YouTube, Instagram and more</span></button><button data-way="file"><b>Open a file</b><span>A recipe someone sent you, or a backup</span></button><button data-way="find"><b>Find old ones on this computer</b><span>Looks through your files</span></button>';
function addWay(w){if($('#dlg').open)$('#dlg').close();if(w==='new'){use(fresh());write();$('.title').focus()}else nav[w]()}
function addDialog(){const D=dialog(`<h2>Add a recipe</h2><div class="ways">${WAYS}</div><div class="row" style="justify-content:flex-end;margin-top:16px"><button id="an">Cancel</button></div>`);$('#an').onclick=()=>D.close();$('.ways',D).onclick=guard(e=>{const w=e.target.closest('[data-way]')?.dataset.way;if(w)return addWay(w)})}
function menu(at,items){$('#menu')?.remove();const m=document.createElement('div');m.id='menu';m.setAttribute('role','menu');m.innerHTML=items.map(([t,,c,h],n)=>`<button role="menuitem" data-i="${n}" class="${c||''}">${esc(t)}${h?`<small>${esc(h)}</small>`:''}</button>`).join('');app.append(m);const z=opt('scale'),b=at.getBoundingClientRect(),h=m.getBoundingClientRect();
  m.style.left=Math.max(8,b.right-h.width)/z+'px';m.style.top=(b.bottom+h.height+8>innerHeight?Math.max(8,b.top-h.height-4):b.bottom+4)/z+'px';const off=()=>{m.remove();removeEventListener('pointerdown',out,true);removeEventListener('scroll',off,true);at.focus({preventScroll:true})},out=e=>{if(!m.contains(e.target))off()};
  m.onclick=e=>{const i=e.target.closest('[data-i]')?.dataset.i;if(i!=null){off();guard(items[i][1])()}};m.onkeydown=e=>{const B=$$('button',m),i=B.indexOf(document.activeElement);if(e.key==='Escape')off();else if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();B[(i+(e.key==='ArrowDown'?1:-1)+B.length)%B.length].focus()}else if(e.key==='Tab')off()};
  addEventListener('pointerdown',out,true);setTimeout(()=>m.isConnected&&addEventListener('scroll',off,true),400);$('button',m).focus({preventScroll:true})}

function pasteView(){app.innerHTML=bar('Paste a recipe')+`<main><div class="sheet"><p>Paste the whole recipe here: the name first, then the ingredients, then the directions.</p><textarea id="tx" style="min-height:340px;overflow:auto" aria-label="Recipe text"></textarea><p></p><button class="go big" id="ok">Make the recipe</button></div></main>`;
  $('#tx').focus();$('#ok').onclick=guard(async()=>{const t=$('#tx').value.trim();if(!t)return toast('Paste a recipe first.');if(/^https?:\/\/\S+$/i.test(t))return webGet(t);if(/https?:\/\//.test(t))return webGet(t);await fromWords(t)})}
function open(r){use(r);touch();write()}

/* ---- write ---- */
/* the way out is always in the same place: along the bottom */
const flow=w=>`<footer class="flow"><span id="saved" class="grow" role="status">Everything saves by itself</span>${w?'<button class="big" id="tp">Print</button>':'<button class="big" id="tw">Back to writing</button>'}<button class="${w?'go ':''}big" id="se">Save and exit</button>${w?'':'<button class="go big" id="pr">Print</button>'}</footer>`;
const hasWords=r=>r.ingredients.some(i=>i.item||i.amount)||r.steps.some(s=>s.trim())||!!r.pics.length;
function wire(){const r=cur,out=guard(async()=>{const said=r.title||hasWords(r);await flush();await home();if(said&&!r.demo)toast(`Saved ${r.title||'Untitled recipe'}.`)});
  if($('#tw'))$('#tw').onclick=()=>write();if($('#tp'))$('#tp').onclick=()=>page();
  $('#se').onclick=()=>{if(!r.title&&hasWords(r)&&!r.demo){if(view!=='write')write();$('.title').focus();return toast('Give the recipe a name, so you can find it again.','Exit anyway',out)}out()}}
function grow(t){t.style.height='auto';t.style.height=t.scrollHeight+3+'px'}
const EX=[['pics','Pictures','Of the dish, or an old recipe card'],['intro','Notes at the start','Before you begin, or the story behind it'],['type','Type of recipe','Dessert, main dish, and so on'],['servings','How much it makes','24 cookies, or 6 people'],['time','Time to make','45 minutes'],['notes','Notes at the end','Tips, or what to serve it with'],['nutrition','Nutrition',''],['cal','Calories','Worked out for you, and easy to change'],['from','Where it came from','Who made it, when, and who changed it']];
const filled=(k,r)=>k==='pics'?!!r.pics.length:k==='cal'?!!r.calories||opt('calories'):k==='type'?!!r.category:k==='from'?!!(r.author||r.made||r.updated||r.editors.some(e=>e.name)):!!r[k];
const shows=(k,r)=>!r.hide[k]&&(filled(k,r)||r.show[k]||opt('extras').includes(k));
function write(){view='write';const r=cur,src=r.original,on=k=>shows(k,r);
  app.innerHTML=`<header class="bar"><span class="t">${esc(r.title||'New recipe')}</span>${lookBtn}<button class="fbk">Send feedback</button></header><main class="withside"><div>
  ${r.unsure?.length?`<div class="note"><b>Please check</b>${r.unsure.map((u,n)=>`<div class="row"><span>${esc(u)}</span><button data-u="${n}">Done</button></div>`).join('')}</div>`:''}
  <div id="why"></div>
  ${!r.id&&!r.title?'<p>Fill in the boxes below, or <button class="plain" id="paste">paste a whole recipe</button></p>':''}<div class="sheet"><input class="title" value="${esc(r.title)}" placeholder="Recipe name" aria-label="Recipe name">
  <div class="extra four" id="facts">${on('servings')?`<label class="f">How much it makes<input data-f="servings" value="${esc(r.servings)}" placeholder="24 cookies"></label>`:''}${on('time')?`<label class="f">Time to make<input data-f="time" value="${esc(r.time)}" placeholder="1 hour 15 minutes"></label>`:''}${on('type')?`<div class="f">Type<div class="combo" id="c1"></div></div><div class="f">Kind<div class="combo" id="c2"></div></div>`:''}</div>
  ${on('intro')?`<label class="f" style="margin-top:16px">Notes at the start<textarea data-f="intro" rows="2">${esc(r.intro)}</textarea></label>`:''}
  ${on('pics')?'<div id="pix"></div>':''}
  <div class="cols"><section id="isec"><div class="ih"><span></span><span>Amount</span><span>Measure</span><span>Item</span></div><div id="ings"></div><button id="ai">Add an item</button></section>
  <section id="ssec"><div class="sh">Directions</div><div id="steps"></div><button id="as">Add a step</button><p class="hint" id="miss" style="margin-top:14px"></p></section></div>
  ${on('notes')?`<label class="f" style="margin-top:22px">Notes at the end<textarea data-f="notes" rows="2">${esc(r.notes)}</textarea></label>`:''}${on('nutrition')?`<label class="f" style="margin-top:16px">Nutrition<textarea data-f="nutrition" rows="2">${esc(r.nutrition)}</textarea></label>`:''}
  ${on('cal')?'<div id="calb"></div>':''}<div id="hist"></div>${r.web?`<p class="hint" style="margin:18px 0 0">From <a href="${esc(r.web)}" target="_blank" rel="noopener noreferrer">${esc((r.web.split('/')[2]||'').replace(/^www\./,''))}</a></p>`:''}</div>
</div>
  <aside><div class="panel" id="xp"><h2>Add to this recipe</h2>${EX.map(([k,n,h])=>`<label class="sw"><span><b>${n}</b>${h?`<small>${h}</small>`:''}</span><input type="checkbox" role="switch" data-x="${k}" ${on(k)?'checked':''}></label>`).join('')}<p class="hint" style="margin:12px 0 0">Anything left empty never prints.</p></div>
  ${fam.on&&!r.demo?`<div class="panel" id="shp"><h2>Share with</h2>${fam.families.map(f=>`<label class="check"><input type="checkbox" data-to="${esc(f.id)}" ${(r.to||fam.families.filter(x=>x.auto).map(x=>x.id)).includes(f.id)?'checked':''}><span>${esc(f.name)}</span></label>`).join('')}<p class="hint" style="margin:8px 0 0" id="shn"></p></div>`:''}
  ${src?`<div class="panel"><b>Original text</b><pre style="white-space:pre-wrap;font:16px/1.4 Hyper;max-height:50vh;overflow:auto">${esc(r.original)}</pre></div>`:''}</aside></main>${flow(1)}`;lookNow();
  $$('[data-x]').forEach(c=>c.onchange=()=>{const k=c.dataset.x,y=scrollY;if(c.checked){delete r.hide[k];r.show[k]=1}else{delete r.show[k];r.hide[k]=1;if(filled(k,r))toast('Hidden, and it will not print. Your words are kept if you turn it back on.')}touch();write();scrollTo(0,y);if(c.checked)$({pics:'#pa1',intro:'[data-f=intro]',servings:'[data-f=servings]',time:'[data-f=time]',notes:'[data-f=notes]',nutrition:'[data-f=nutrition]',type:'#c1 input',from:'[data-h=author]'}[k])?.focus({preventScroll:false})});
  if(on('type')){const T=typeList(),kinds=()=>[...new Set([...(T.get(r.category)||[])])];
    combo($('#c1'),r.category,()=>[...T.keys()],v=>{if(v!==r.category){r.category=v;r.sub='';touch();const c=$('#c2');combo(c,'',kinds,w=>{r.sub=w;touch()},'Pick or type a kind','Make a new kind')}},'Pick or type a type','Make a new type');
    combo($('#c2'),r.sub,kinds,v=>{r.sub=v;touch()},'Pick or type a kind','Make a new kind')}
  whyBar();
  wire();if($('#paste'))$('#paste').onclick=pasteView;
  drawHistory();calBox();drawPics();
  const shn=()=>{const e=$('#shn');if(e)e.textContent=$$('[data-to]:checked').length?'':ONWEB?'Only on this phone or browser.':'Only on this computer.'};shn();
  $$('[data-to]').forEach(c=>c.onchange=()=>{const was=r.families?.[c.dataset.to];r.to=$$('[data-to]:checked').map(x=>x.dataset.to);touch();shn();if(!c.checked&&was)toast('Your new changes will not go there. That family keeps the version it already has.')});
  $$('[data-u]').forEach(b=>b.onclick=()=>{r.unsure.splice(b.dataset.u,1);touch();write()});
  $('.title').oninput=e=>{r.title=e.target.value;$('.bar .t').textContent=r.title||'New recipe';touch()};
  $$('[data-f]').forEach(f=>{f.oninput=()=>{r[f.dataset.f]=f.value;if(f.dataset.f==='servings')calSoon();if(f.tagName==='TEXTAREA')grow(f);touch()};if(f.tagName==='TEXTAREA')grow(f)});
  const ings=(focus,col='item')=>{$('#ings').innerHTML=r.ingredients.map((x,n)=>`<div class="ing" data-n="${n}"><span class="num"></span><input data-c="amount" value="${esc(x.amount)}" aria-label="Amount"><select data-c="unit" aria-label="Measure">${[...new Set([...UNITS,x.unit])].map(u=>`<option value="${esc(u)}"${u===x.unit?' selected':''}>${esc(u)}</option>`).join('')}<option value="+">Other…</option></select><input data-c="item" value="${esc(x.item)}" aria-label="Item"><button class="x" title="Remove" aria-label="Remove item">×</button></div>`).join('');
    if(focus!=null)$(`.ing[data-n="${focus}"] [data-c=${col}]`)?.focus();uses()};
  const steps=focus=>{$('#steps').innerHTML=r.steps.map((x,n)=>`<div class="step" data-n="${n}"><b>${n+1}</b><div><textarea rows="2" aria-label="Step ${n+1}">${esc(x)}</textarea><div class="uses"></div></div><div class="mini"><button class="x" data-x title="Remove" aria-label="Remove step">×</button>${n?'<button class="x" data-up title="Move up" aria-label="Move step up">↑</button>':''}</div></div>`).join('');
    $$('#steps textarea').forEach(grow);if(focus!=null)$(`.step[data-n="${focus}"] textarea`)?.focus();uses()};
  function uses(){const ph=phrases(r.ingredients),used=new Set,no={};let every=false,c=0;r.ingredients.forEach((x,n)=>{if(x.item||x.amount)no[n]=++c});$$('.ing .num').forEach((e,n)=>e.textContent=no[n]||'');
    $$('.step').forEach((e,n)=>{const t=r.steps[n]||'',s=[...new Set(find(t,ph).map(h=>h.n))];s.forEach(x=>used.add(x));if(usesAll(t))every=true;$('.uses',e).innerHTML=s.length?'Uses '+s.map(x=>esc(r.ingredients[x].item.replace(/\s*\(.*/,''))+`<sub>${no[x]}</sub>`).join(', '):''});
    calSoon();const m=r.ingredients.filter((x,n)=>x.item&&!used.has(n));$('#miss').textContent=!every&&m.length&&r.steps.some(s=>s.trim())?'Not mentioned in the directions: '+m.map(x=>x.item.replace(/\s*\(.*/,'')).join(', '):''}
  const I=$('#ings'),S=$('#steps'),at=e=>+e.target.closest('[data-n]').dataset.n;
  I.oninput=e=>{const n=at(e),c=e.target.dataset.c;if(c==='unit'&&e.target.value==='+'){const p=document.createElement('input');p.placeholder='Measure';p.dataset.c='unit';e.target.replaceWith(p);p.focus();return}r.ingredients[n][c]=e.target.value;uses();touch()};
  // typing "2 cups flour" in the item box fills in all three boxes
  I.addEventListener('change',guard(async e=>{const n=at(e),x=r.ingredients[n];if(e.target.dataset.c!=='item'||x.amount||!/^[\d½¼¾⅓⅔⅛.]/.test(x.item))return;const p=await api('line',{text:x.item});if(p.amount){Object.assign(x,p);const f=document.activeElement?.closest?.('.ing');touch();ings(f?+f.dataset.n:null,document.activeElement?.dataset?.c)}}));
  I.addEventListener('paste',guard(async e=>{const t=e.clipboardData.getData('text');if(e.target.dataset.c!=='item'||!/\n/.test(t.trim()))return;e.preventDefault();const n=at(e),got=await Promise.all(t.split(/\n/).filter(s=>s.trim()).map(text=>api('line',{text})));r.ingredients.splice(n,r.ingredients[n].item?0:1,...got);touch();ings(n+got.length-1)}));
  I.onclick=e=>{if(!e.target.matches('.x'))return;const n=at(e),[g]=r.ingredients.splice(n,1);if(!r.ingredients.length)r.ingredients.push({amount:'',unit:'',item:''});touch();ings();if(g.item)toast('Removed '+g.item,'Undo',()=>{r.ingredients.splice(n,0,g);touch();if(view==='write')ings()})};
  const addI=n=>{r.ingredients.splice(n,0,{amount:'',unit:'',item:''});ings(n,'amount')};
  I.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();addI(at(e)+1)}};$('#ai').onclick=()=>addI(r.ingredients.length);
  S.oninput=e=>{r.steps[at(e)]=e.target.value;grow(e.target);uses();touch()};
  S.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();const n=at(e),t=e.target,p=t.selectionStart,a=t.value.slice(0,p).trim(),b=t.value.slice(p).trim();r.steps[n]=a;r.steps.splice(n+1,0,b);touch();steps(n+1);$(`.step[data-n="${n+1}"] textarea`).setSelectionRange(0,0)}};
  S.onclick=e=>{const b=e.target.closest('.x');if(!b)return;const n=at(e);if('up'in b.dataset)[r.steps[n-1],r.steps[n]]=[r.steps[n],r.steps[n-1]];else{const[g]=r.steps.splice(n,1);if(!r.steps.length)r.steps.push('');if(g.trim())toast('Removed a step','Undo',()=>{r.steps.splice(n,0,g);touch();if(view==='write')steps()})}touch();steps()};
  $('#as').onclick=()=>{r.steps.push('');steps(r.steps.length-1)};ings();steps();scrollTo(0,0)}

function drawHistory(){const h=$('#hist'),r=cur;if(!h||!shows('from',r))return;if(h.contains(document.activeElement))return;
  h.innerHTML=`<h2 style="margin:28px 0 4px">Where it came from</h2><div class="extra four"><label class="f">Who first made it<input data-h="author" value="${esc(r.author)}" placeholder="A name"></label><label class="f">When it was first made<input data-h="made" value="${esc(r.made)}" placeholder="1962, or a full date"></label><label class="f">Last changed<input data-h="updated" value="${esc(r.updated)}"></label></div>
  <p style="font-weight:700;margin:16px 0 6px">People who have changed it</p>${r.editors.map((e,n)=>`<div class="ed" data-n="${n}"><input data-e="name" value="${esc(e.name)}" placeholder="Name" aria-label="Name"><input data-e="date" value="${esc(e.date)}" placeholder="When" aria-label="When"><input data-e="note" value="${esc(e.note||'')}" placeholder="What changed, or why" aria-label="What changed, or why"><button class="x" title="Remove" aria-label="Remove person">×</button></div>`).join('')}<button id="ae">Add a person</button>`;
  h.oninput=e=>{const d=e.target.dataset;if(d.h)r[d.h]=e.target.value;else if(d.e)r.editors[e.target.closest('.ed').dataset.n][d.e]=e.target.value;touch()};
  h.onclick=e=>{if(e.target.matches('.x')){r.editors.splice(e.target.closest('.ed').dataset.n,1);touch();e.target.blur();drawHistory()}else if(e.target.id==='ae'){r.editors.push({name:'',date:''});e.target.blur();drawHistory();$$('.ed [data-e=name]').at(-1).focus()}}}

/* ---- page ---- */
let partSel='t',mult=1;
function page(){view='page';const r=cur,k=r.look;
  app.innerHTML=`<header class="bar"><span class="t">${esc(r.title||'New recipe')}</span>${lookBtn}<button class="fbk">Send feedback</button></header><div class="pv"><div class="stage"></div><div class="side"></div></div>${flow(0)}`;wire();lookNow();$('#pr').onclick=()=>doPrint();
  const stage=$('.stage'),side=$('.side');
  const sample=()=>({...r,pics:[],servings:'',time:'',author:'',made:'',updated:'',editors:[],ingredients:r.ingredients.slice(0,12),steps:r.steps.slice(0,5)});
  const draw=()=>{const L=sheets(batch(r,mult),k,mult===1),z=Math.min(1.5,Math.max(.3,(stage.clientWidth-60)/(L.w*96)));
    stage.innerHTML=L.sheets.map(h=>`<div class="holder" style="width:${L.w*96*z}px;height:${L.h*96*z}px">${h}</div>`).join('')+`<p class="hint">${mult===1?'Click any words on the page to change them.':'Amounts written inside the directions are not changed, so check those.'}</p>`;
    $$('.holder>div',stage).forEach(e=>e.style.transform=`scale(${z})`);
    const f=$('#fit');if(f)f.textContent=L.over?'Some words do not fit. Choose Auto, a larger paper size, or split the longest step in two.':L.pages.length>1?`Uses ${L.pages.length} ${k.size==='letter'?'pages':k.size.startsWith('card')?'cards':'pages'} so the words stay readable.`:`Fits on one ${k.size.startsWith('card')?'card':'page'}.`;
    const p=$('#ptv');if(p)p.textContent=(k.pt?'':'Auto, ')+Math.round(L.pt*10)/10+' pt';return L};
  const chg=(full)=>{touch();if(full)panel();draw()};
  function panel(){const st=STYLES[k.style],c={...st[partSel],...k[partSel]},op=$('details',side)?.open,sc=side.scrollTop;
    side.innerHTML=`<div class="row" style="margin-bottom:20px"><b>Make</b><span class="seg" id="mu">${MULTS.map(([m,n])=>`<button data-m="${m}" class="${mult===m?'on':''}">${n}</button>`).join('')}</span></div>
    <section><h2>Style</h2>${styleGroups((n,s)=>`<button data-s="${n}" class="${k.style===n?'on':''}"><span class="thumb">${pageHTML(sample(),{...defLook(),style:n},s.boost?14:11.5,{ing:[0,12],steps:[0,5],first:true,last:true},{ph:[]})}</span>${esc(s.name)}</button>`)}<div class="row" style="margin-top:12px"><button id="ty">${myStyle(k.style)?'Change this design':'Make my own from this'}</button><button id="tyo">Open a style file</button></div></section>
    <section><h2>Paper size</h2><div class="pick">${Object.entries(SIZES).map(([n,s])=>`<button data-z="${n}" class="${k.size===n&&!(n==='custom'&&mineSize(k))?'on':''}">${s.name}</button>`).join('')}${opt('papers').map((p,n)=>`<button data-pp="${n}" class="${mineSize(k)===p?'on':''}">${esc(p.name)}</button>`).join('')}</div>
    ${k.size==='custom'?`<div class="ctl"><span>Width, inches</span><input id="cw" type="number" step=".25" min="2.5" max="11" value="${k.w||5}"><span>Height, inches</span><input id="ch" type="number" step=".25" min="2" max="17" value="${k.h||7}"></div>${mineSize(k)?'':'<button id="sz" style="margin-top:10px">Save this size</button>'}`:''}
    ${k.size!=='letter'?`<label class="check"><input type="checkbox" id="cut" ${k.cut?'checked':''}>Print on regular paper to cut out</label>`:''}<p class="hint" id="fit" style="margin:10px 0 0"></p></section>
    ${r.pics.length&&!r.hide.pics?`<section><h2>Pictures</h2><label class="check"><input type="checkbox" id="ppr" ${r.pics.some(p=>p.print)?'checked':''}>Print the pictures</label>${r.pics.some(p=>p.print)?`<span class="seg" id="psz">${[[.65,'Small'],[1,'Medium'],[1.6,'Large']].map(([v,n])=>`<button data-pz="${v}" class="${(k.pic||1)===v?'on':''}">${n}</button>`).join('')}</span>`:''}</section>`:''}
    <section><h2>Ingredients in the directions</h2><label class="check"><input type="checkbox" id="nu" ${k.nums?'checked':''}>Number each ingredient</label><label class="check"><input type="checkbox" id="mk" ${k.marks?'checked':''}>Color the ingredient words</label><label class="check"><input type="checkbox" id="am" ${k.amounts?'checked':''}>Show the amount beside it</label></section>
    <details ${op?'open':''}><summary>More choices</summary><section style="margin-top:14px"><h2>Text size</h2><div class="row"><button id="sm">Smaller</button><button id="lg">Larger</button><button id="au" ${k.pt?'':'disabled'}>Auto</button></div><p class="hint" id="ptv" style="margin:8px 0 0"></p></section><div class="pick" style="margin-top:14px">${[['t','Title'],['i','Ingredients'],['d','Directions']].map(([a,b])=>`<button data-part="${a}" class="${partSel===a?'on':''}">${b}</button>`).join('')}</div>
    <div class="ctl"><span>Font</span><select id="ff">${Object.keys(FONTS).map(f=>`<option ${f===c.font?'selected':''}>${f}</option>`).join('')}</select><span>Size</span><input type="range" id="fs" min=".6" max="1.8" step=".05" value="${k[partSel].scale||1}"><span>Color</span><input type="color" id="fc" value="${c.color}">
    <span>Look</span><span class="pick"><button id="fb" class="${c.bold?'on':''}">Bold</button><button id="fi" class="${c.italic?'on':''}"><i>Italic</i></button></span>
    ${partSel==='t'?`<span>Position</span><span class="pick"><button data-al="left" class="${c.align==='left'?'on':''}">Left</button><button data-al="center" class="${c.align==='center'?'on':''}">Center</button></span>`:''}</div>
    <h2 style="margin-top:24px">Whole page</h2><div class="ctl"><span>Margins</span><input type="range" id="mg" min=".15" max="${Math.min(1.5,dims(k).w/5)}" step=".05" value="${k.margin??dims(k).m}"><span>Spacing</span><input type="range" id="sp" min=".2" max="2" step=".1" value="${k.space??1}">${st.layout>1?`<span>Ingredient width</span><input type="range" id="iw" min="18" max="55" value="${k.ing??st.ing}">`:''}<span>Mark color</span><input type="color" id="mc" value="${k.mark||st.mark}"><span>Page color</span><input type="color" id="bg" value="${k.bg||'#ffffff'}"></div>
    <p class="row" style="margin-top:20px"><button id="rs">Undo all changes to this style</button><button id="df">Use this look for new recipes</button></p></details>`;
    $$('.thumb>div',side).forEach(e=>e.style.transform=`scale(${92/816})`);side.scrollTop=sc;
    const on=(id,ev,f)=>{const e=$('#'+id,side);if(e)e[ev]=()=>f(e)};
    $$('[data-s]',side).forEach(b=>b.onclick=()=>{k.style=b.dataset.s;clean();chg(1)});
    $$('[data-z]',side).forEach(b=>b.onclick=()=>{k.size=b.dataset.z;delete k.pt;delete k.margin;chg(1)});
    $('#mu').onclick=e=>{if(e.target.dataset.m){mult=+e.target.dataset.m;panel();draw()}};
    $$('[data-pp]',side).forEach(b=>b.onclick=()=>{const p=opt('papers')[b.dataset.pp];Object.assign(k,{size:'custom',w:p.w,h:p.h});delete k.pt;delete k.margin;chg(1)});
    on('sz','onclick',()=>ask('Name this paper size','For example: Big card',guard(async name=>{await keepOpt({papers:[...opt('papers'),{name,w:+k.w||5,h:+k.h||7}]});panel();draw()})));
    $$('[data-part]',side).forEach(b=>b.onclick=()=>{partSel=b.dataset.part;panel();draw()});$$('[data-al]',side).forEach(b=>b.onclick=()=>{k.t.align=b.dataset.al;chg(1)});
    on('ty','onclick',guard(async()=>{await flush();const done=id=>{k.style=STYLES[id]?id:'classic';clean();touch();page()};myStyle(k.style)?themeView(structuredClone(st.my),done):makeTheme(k.style,done)}));on('tyo','onclick',()=>pickStyle(t=>{k.style=t.id;clean();chg(1)}));
    on('ppr','onchange',e=>{r.pics.forEach(p=>p.print=e.checked);chg(1)});on('psz','onclick',()=>0);$$('[data-pz]',side).forEach(b=>b.onclick=()=>{k.pic=+b.dataset.pz;chg(1)});
    on('cw','onchange',e=>{k.w=+e.value;chg(1)});on('ch','onchange',e=>{k.h=+e.value;chg(1)});on('cut','onchange',e=>{k.cut=e.checked;chg()});
    on('nu','onchange',e=>{k.nums=e.checked;chg()});on('mk','onchange',e=>{k.marks=e.checked;chg()});on('am','onchange',e=>{k.amounts=e.checked;chg()});
    const step=d=>{k.pt=Math.min(40,Math.max(5,Math.round((k.pt||layout(r,k).pt)*2+d)/2));chg(1)};on('sm','onclick',()=>step(-1));on('lg','onclick',()=>step(1));on('au','onclick',()=>{delete k.pt;chg(1)});
    on('ff','onchange',e=>{k[partSel].font=e.value;chg()});on('fs','oninput',e=>{k[partSel].scale=+e.value;chg()});on('fc','oninput',e=>{k[partSel].color=e.value;chg()});
    on('fb','onclick',()=>{k[partSel].bold=!c.bold;chg(1)});on('fi','onclick',()=>{k[partSel].italic=!c.italic;chg(1)});
    on('mg','oninput',e=>{k.margin=+e.value;chg()});on('sp','oninput',e=>{k.space=+e.value;chg()});on('iw','oninput',e=>{k.ing=+e.value;chg()});on('mc','oninput',e=>{k.mark=e.value;chg()});on('bg','oninput',e=>{k.bg=e.value;chg()});
    on('rs','onclick',()=>{clean();chg(1)});on('df','onclick',guard(async()=>{set=await api('settings',{look:k});toast('New recipes will start with this look.')}))}
  const clean=()=>{for(const p of 'tid')k[p]={};for(const p of ['pt','margin','space','ing','mark','bg','pic'])delete k[p]};
  stage.addEventListener('focusin',e=>{const d=e.target.dataset?.k;if(d&&'tid'.includes(d[0])&&partSel!==d[0]){partSel=d[0];panel()}});
  stage.addEventListener('keydown',e=>{if(e.target.dataset?.k&&e.key==='Enter'&&!'nb'.includes(e.target.dataset.k)){e.preventDefault();e.target.blur()}});
  stage.addEventListener('focusout',guard(async e=>{const d=e.target.dataset?.k;if(!d)return;const v=e.target.innerText.replace(/\u00a0/g,' ').trim(),n=+d.slice(1);
    // positions on the page skip empty rows
    const real=(l,f)=>l.map((x,i)=>f(x)?i:-1).filter(i=>i>=0)[n];
    if(d==='t'){if(v===r.title||!v)return draw();r.title=v;$('.bar .t').textContent=v}else if(d==='n'){if(v===r.notes)return;r.notes=v}else if(d==='b'){if(v===r.intro)return;r.intro=v}else if(d==='u'){if(v===r.nutrition)return;r.nutrition=v}
    else if(d[0]==='i'){const j=real(r.ingredients,x=>x.item||x.amount);if(v===ingText(r.ingredients[j]).trim())return;v?r.ingredients[j]=await api('line',{text:v}):r.ingredients.splice(j,1)}
    else{const j=real(r.steps,x=>x.trim());if(v===r.steps[j].trim())return;v?r.steps[j]=v:r.steps.splice(j,1)}
    touch();if(view==='page'&&!stage.contains(document.activeElement))draw()}));
  async function doPrint(){document.activeElement?.blur();await flush();const L=sheets(batch(r,mult),k,false);$('#pagerule').textContent=`@page{size:${L.w}in ${L.h}in;margin:0}`;$('#print').innerHTML=L.sheets.join('');await picsReady();window.print()}
  onresize=()=>view==='page'&&!stage.contains(document.activeElement)&&draw();panel();document.fonts.ready.then(draw);draw();if(shows('cal',r))worked(r).then(c=>{if(c&&view==='page'&&cur===r&&!stage.contains(document.activeElement))draw()})}

/* ---- typed words in a picture (built in, offline) ---- */
function turn(c,d=90){const o=document.createElement('canvas'),q=d%180;o.width=q?c.height:c.width;o.height=q?c.width:c.height;const x=o.getContext('2d');x.translate(o.width/2,o.height/2);x.rotate(d*Math.PI/180);x.drawImage(c,-c.width/2,-c.height/2);return o}
async function ocr(cv,prog){
  if(!window.Tesseract)await new Promise((ok,no)=>{const s=document.createElement('script');s.src='vendor/tesseract.min.js';s.onload=ok;s.onerror=()=>no(Error('The picture reader is missing from the vendor folder.'));document.head.append(s)});
  const b=location.origin+'/vendor/',w=await Tesseract.createWorker('eng',1,{workerPath:b+'worker.min.js',corePath:b,langPath:b,cacheMethod:'none',workerBlobURL:false,logger:m=>m.status==='recognizing text'&&prog(m.progress)});
  try{await w.setParameters({tessedit_pageseg_mode:'3'});const go=async c=>{const{data}=await w.recognize(c,{},{text:true,blocks:true});const ls=(data.blocks||[]).flatMap(x=>x.paragraphs).flatMap(x=>x.lines);
      const good=ls.flatMap(l=>l.words).filter(x=>x.confidence>75&&/^[a-z]{3,}/i.test(x.text)).length;return{text:data.text,ls,good,cv:c}};
    let best=await go(cv);if(best.good<15)for(const d of[270,90,180]){const t=await go(turn(cv,d));if(t.good>best.good*1.5+3)best=t;if(best.good>25)break}
    const h=best.ls.filter(l=>l.confidence>60&&/[a-z]{3}/i.test(l.text)&&l.text.trim().length<45),hs=l=>{const q=l.words.map(x=>x.bbox.y1-x.bbox.y0).sort((a,b)=>a-b);return q[q.length>>1]||0},med=h.map(hs).sort((a,b)=>a-b)[h.length>>1]||0,top=h.sort((a,b)=>hs(b)-hs(a))[0];
    return{text:best.text.replace(/^(\d)(\d\/[2348])(?=\s)/gm,'$1 $2'),title:top&&hs(top)>med*1.25?top.text.trim():'',cv:best.cv}}finally{await w.terminate()}}

/* ---- find old recipes ---- */
const kindName=f=>f.type==='picture'?'Picture':f.type==='other'?'Needs help':f.sure?'':'Not sure this is a recipe';
const DRV={'USB or removable':'Flash drive or removable','Hard drive':'Hard drive','Network drive':'Network drive','CD or DVD':'CD or DVD',Folder:'Folder'};
const findView=guard(async()=>{const st=await api('scan');if(st.running||st.total)return results();view='find';const off=new Set,own=[];let dr=await api('drives');
  app.innerHTML=bar('Find old recipes')+`<main style="max-width:900px"><div class="sheet"><h1>Look for old recipes</h1><p style="margin-top:14px">This looks for anything that might be a recipe. Then you choose which ones to keep. <b>It never changes or deletes your files.</b></p>
  <h2 style="margin-top:26px">Where should it look?</h2><div id="dl"></div><div class="row" style="margin:14px 0 26px"><button id="fo">Add one folder…</button><button class="plain" id="fn1">Uncheck everything</button></div>
  <button class="go big" id="st" style="font-size:26px;padding:20px 34px">Start looking</button><p class="hint" style="margin:14px 0 0">You can keep using Recipe Box while it looks. A flash drive you plug in now shows up here by itself.</p></div></main>`;
  const draw=()=>{$('#dl').innerHTML=[...dr,...own].map(d=>`<label class="check"><input type="checkbox" data-r="${esc(d.path)}" ${off.has(d.path)?'':'checked'}><span><b>${esc(d.name)}</b><br><span class="hint">${esc(DRV[d.kind]||d.kind)}, ${esc(d.path)}</span></span></label>`).join('')};draw();
  $('#dl').onchange=e=>{const p=e.target.dataset.r;e.target.checked?off.delete(p):off.add(p)};$('#fn1').onclick=()=>{[...dr,...own].forEach(d=>off.add(d.path));draw()};
  $('#fo').onclick=guard(async()=>{const p=await pickFolder('Which folder should it look in?','Look in this folder');if(!p||!$('#dl'))return;if(!own.length)dr.forEach(d=>off.add(d.path));own.push({path:p,name:p.split(/[\\/]/).filter(Boolean).pop()||p,kind:'Folder'});off.delete(p);draw()});
  $('#st').onclick=guard(async()=>{const roots=$$('[data-r]').filter(x=>x.checked).map(x=>x.dataset.r);if(!roots.length)return toast('Check at least one place.');await api('scan/start',{roots});results()});
  const mine=$('#dl');(async function watch(){await new Promise(r=>setTimeout(r,3000));if(!mine.isConnected)return;try{const n=await api('drives');if(mine.isConnected&&n.map(d=>d.path).join()!==dr.map(d=>d.path).join()){dr=n;draw()}}catch{}watch()})()});
/* while it looks, every screen shows how it is going */
let looking=null,lookT;
function lookPaint(){for(const b of $$('.lookb')){b.hidden=!looking||view==='find';b.textContent=!looking?'':looking.running?`Looking for recipes: ${looking.n} found`:`Done looking: ${looking.n} found`}}
const lookNow=async()=>{lookPaint();clearTimeout(lookT);let s;try{s=await api('scan',{since:1e9})}catch{return}
  if(view==='find'){looking=s.running?{running:true,n:s.total}:null}else if(s.running)looking={running:true,n:s.total};else if(looking?.running){looking={running:false,n:s.total};if(!$('#dlg').open)toast(`Done looking. Found ${s.total} that might be recipes.`,'See them',guard(async()=>{await flush();findView()}))}
  lookPaint();if(looking?.running)lookT=setTimeout(lookNow,2500)};
function results(){view='find';looking={running:true,n:0};lookNow();const got=[];let tab='new',st={running:true},busy=false;
  app.innerHTML=bar('Find old recipes')+`<main style="max-width:1250px"><div class="sheet" id="ps"></div><div class="tabs" id="tb"></div><div class="list found" id="rc"></div><p id="ft" style="margin-top:18px"></p></main><div id="pvw" hidden></div>`;
  const of=t=>got.filter(f=>f.status===t);
  const row=f=>`<div class="fr" data-id="${f.id}"><div><b class="ft">${esc(f.title)}</b>${kindName(f)?` <span class="tag">${kindName(f)}</span>`:''}<div class="fn">File: ${esc(f.file)}</div><button class="plain path" data-a="show" title="Show this file in File Explorer">${esc(f.folder)}</button></div><div class="acts">${
    f.type==='other'?`<button data-a="show">Show the file</button>${tab==='new'?'<button data-a="keep">Save a copy</button><button class="red" data-a="rejected">Reject</button>':'<button data-a="new">Put back</button>'}`:
    `<button data-a="preview">Preview</button>${tab==='new'?`<button class="go" data-a="accepted">Accept</button><button class="red" data-a="rejected">Reject</button>`:tab==='rejected'?'<button class="go" data-a="accepted">Accept</button>':'<button class="red" data-a="rejected">Reject</button>'}`}</div></div>`;
  const tabsNow=()=>{$('#tb').innerHTML=[['new','To look at'],['accepted','Accepted'],['rejected','Rejected']].map(([t,n])=>`<button data-t="${t}" class="${tab===t?'on':''}">${n} (${of(t).length})</button>`).join('');
    const n=of('new').filter(f=>f.type==='recipe').length;$('#ft').innerHTML=tab==='new'&&!st.running&&n>5?`<button id="aa">Accept all ${n} recipes in this list</button>`:'';
    if($('#aa'))$('#aa').onclick=guard(async e=>{const b=e.target;if(!b.dataset.y){b.dataset.y=1;b.textContent=`Yes, accept all ${n}`;return}b.disabled=true;for(const f of of('new').filter(f=>f.type==='recipe')){f.recipeId=(await api('decide',{id:f.id,status:'accepted'})).recipeId;f.status='accepted'}list();toast(`Accepted ${n} recipes`)})};
  const empty=()=>`<p class="empty">${tab==='new'?st.running?'Recipes will show up here as they are found.':got.length?'All done. You have looked at every one.':'Nothing new was found.':tab==='accepted'?'Nothing accepted yet.':'Nothing rejected.'}</p>`;
  const list=()=>{tabsNow();$('#rc').innerHTML=of(tab).map(row).join('')||empty()};
  const status=()=>{const n=got.filter(f=>f.type!=='other').length;$('#ps').innerHTML=st.running?`<div class="row"><h1 class="grow">Looking… found ${n} so far</h1><button id="sp">Stop looking</button></div><progress style="margin:14px 0 6px"></progress><p class="path one">${esc(st.where||'')}</p><p style="margin:0">You can start choosing now, or <button class="plain" data-go="home" style="padding:0 4px">do something else</button> while it keeps looking.</p>`
      :`<div class="row"><h1 class="grow">Found ${n} possible recipe${n===1?'':'s'}</h1><button id="ag">Look again</button></div><p style="margin:10px 0 0">Choose <b>Preview</b> to see one. <b>Accept</b> puts it in My recipes. <b>Reject</b> hides it. Your original files stay where they are.${st.already?` ${st.already} copies or files you already chose on were left out.`:''}${st.unreadable?` ${st.unreadable} files or folders could not be opened.`:''}</p>`;
    if($('#sp'))$('#sp').onclick=()=>api('scan/stop');if($('#ag'))$('#ag').onclick=guard(async()=>{await api('scan/clear');findView()})};
  async function decide(f,to,quiet){const was=f.status;if(to==='accepted'&&!f.recipe){await preview(f);return false}
    const r=await api('decide',{id:f.id,status:to,recipe:f.type==='picture'?f.recipe:undefined});f.status=to;f.recipeId=r.recipeId;
    $(`#rc [data-id="${f.id}"]`)?.remove();tabsNow();if(!of(tab).length)$('#rc').innerHTML=empty();
    if(!quiet)toast({accepted:'Accepted ',rejected:'Rejected ',new:'Put back '}[to]+f.title,'Undo',guard(async()=>{await decide(f,was,true);if($('#rc'))list()}));return true}
  $('#tb').onclick=e=>{const t=e.target.dataset.t;if(t){tab=t;list()}};
  $('#rc').onclick=guard(async e=>{const a=e.target.dataset.a;if(!a||busy)return;const f=got[e.target.closest('[data-id]').dataset.id];
    if(a==='preview')return preview(f);if(a==='show')return api('show',{id:f.id});
    if(a==='keep'){await api('keep',{id:f.id});e.target.textContent='Copy saved';e.target.disabled=true;return toast('Saved in the "old files" folder inside Recipe Box.')}
    busy=true;try{await decide(f,a)}finally{busy=false}});
  /* what it will look like, with the same choices */
  async function preview(f){const P=$('#pvw'),L=of(tab).filter(x=>x.type!=='other'),n=L.indexOf(f);P.hidden=false;
    const close=()=>{P.hidden=true;P.innerHTML='';onkeydown=null};onkeydown=e=>{if(e.key==='Escape')close()};
    P.innerHTML=`<div class="pbar"><div class="grow"><b class="ft">${esc(f.title)}</b><div class="fn">File: ${esc(f.file)}</div></div>${f.status!=='accepted'?'<button class="go big" id="pa">Accept</button>':''}${f.status!=='rejected'?'<button class="red big" id="pr2">Reject</button>':''}<button class="fbk">Send feedback</button><button class="big" id="pc">Close</button></div>
      <div class="pbody"><button class="big" id="pb" ${n>0?'':'disabled'}>Back</button><div class="ppage"><p>Reading…</p></div><button class="big" id="pn" ${n<L.length-1?'':'disabled'}>Next</button></div><div class="pfoot"><button id="ps2">Show the original file</button></div>`;
    $('#pc').onclick=close;$('#pb').onclick=()=>preview(L[n-1]);$('#pn').onclick=()=>preview(L[n+1]);$('#ps2').onclick=guard(()=>api('show',{id:f.id}));$('#pa,#pr2')?.focus();
    const go=to=>guard(async()=>{const nx=L[n+1]||L[n-1];if(await decide(f,to))nx?preview(nx):close()});if($('#pa'))$('#pa').onclick=go('accepted');if($('#pr2'))$('#pr2').onclick=go('rejected');
    const box=$('.ppage');let note='';
    if(!f.recipe){if($('#pa'))$('#pa').disabled=true;try{const b=await createImageBitmap(await(await fetch('/found/'+f.id)).blob()),s=Math.min(2,2560/Math.max(b.width,b.height)),c=document.createElement('canvas');c.width=b.width*s;c.height=b.height*s;c.getContext('2d').drawImage(b,0,0,c.width,c.height);const o=await ocr(c,()=>{});const r=await api('parse',{text:o.text,title:o.title});r.unsure=['This was read from a picture. Handwriting is not read. Compare every amount with the original picture.'];f.recipe=r}catch{f.recipe=null}
      if(!box.isConnected)return;if(!f.recipe){box.innerHTML='<p>This picture could not be read.</p>';return}if($('#pa'))$('#pa').disabled=false}
    const show=ready(structuredClone(f.recipe)),S=sheets(show,show.look,false),w=Math.min(box.clientWidth-24,f.type==='picture'?620:760),z=w/(S.w*96);
    if(f.type==='picture')note='<p>Pictures can be misread. Check the amounts after you accept it.</p>';
    box.innerHTML=note+(f.type==='picture'?`<img src="/found/${f.id}" alt="The original picture">`:'')+S.sheets.map(h=>`<div class="holder" style="width:${S.w*96*z}px;height:${S.h*96*z}px">${h}</div>`).join('');$$('.holder>div',box).forEach(e=>e.style.transform=`scale(${z})`)}
  const mine=$('#rc');(async function poll(){if(!mine.isConnected)return;try{st=await api('scan',{since:got.length})}catch(e){return toast(e.message)}if(!mine.isConnected)return;
    const add=st.found.filter(f=>f.status===tab);got.push(...st.found);status();tabsNow();if(add.length){$('.empty',mine)?.remove();mine.insertAdjacentHTML('beforeend',add.map(row).join(''))}else if(!of(tab).length)mine.innerHTML=empty();
    if(st.running||got.length<st.total)setTimeout(poll,got.length<st.total?30:900)})()}

/* ---- website ---- */
function webView(link=''){view='website';app.innerHTML=bar('Get a recipe from a link')+`<main style="max-width:900px"><div class="sheet"><h1>Paste the link</h1><p style="margin-top:14px">From a website, Pinterest, TikTok, YouTube, Instagram or Facebook. In those apps, press Share, then Copy link. Recipe Box takes just the recipe and leaves out the rest.</p>
  <input id="wu" class="big" placeholder="https://" aria-label="Link" value="${esc(link)}" inputmode="url" autocapitalize="off" autocorrect="off"><p></p><div class="row"><button class="go big" id="wg">Get the recipe</button>${navigator.clipboard?.readText?'<button class="big" id="wc">Paste what I copied</button>':''}</div><div id="ww" style="margin-top:18px"></div></div></main>`;
  if(!link)$('#wu').focus();$('#wg').onclick=()=>webGet($('#wu').value);$('#wu').onkeydown=e=>{if(e.key==='Enter')webGet(e.target.value)};if($('#wc'))$('#wc').onclick=guard(async()=>{let t='';try{t=await navigator.clipboard.readText()}catch{throw Error('Press in the box above and choose Paste instead.')}if(!t.trim())return toast('Nothing was copied yet.');if(!/https?:\/\//i.test(t))return fromWords(t);$('#wu').value=t;webGet(t)})}
/* words someone copied: a tidy recipe, or a post with a recipe somewhere in it */
async function fromWords(t,web=''){const p=Post.read(t,{web:web||(t.match(/https?:\/\/\S+/)||[])[0]||''}),a=await api('parse',{text:t}),n=r=>r?r.ingredients.filter(i=>i.item).length*2+Math.min(r.steps.length,6):-1,posty=/#\w|@\w|\p{Extended_Pictographic}/u.test(t)||t.split('\n').filter(x=>x.trim()).length<4;const r=p&&(posty||web||n(p)>n(a)+2)?p:a;if(web)r.web=web;open({...r,original:t})}
const webGet=guard(async text=>{if(!text.trim())return toast('Paste a link first.');let url=text.match(/https?:\/\/[^\s<>"]+/i)?.[0]||text.trim();
  // the words of the post came along with the link, so there is nothing to fetch
  const more=text.replace(url,'').trim();if(more.length>80){const p=Post.read(more,{web:url});if(p)return open({...p,original:more})}
  if(!$('#ww'))webView();$('#wu').value=url;$('#wg').disabled=true;$('#ww').innerHTML='<p>Getting the recipe…</p><progress></progress>';
  try{const r=await Post.open(url);if(view!=='website')return;Txt.sortType(r,TYPES);use(r);touch();r.unsure||isPhone()?write():page();toast(r.unsure||isPhone()?'Here it is. Look it over, then save.':'Here it is. Choose Back to writing to change anything.')}
  catch(e){if(!$('#ww'))return;$('#wg').disabled=false;const app=e.app||'';if(app)url=e.url||url;$('#ww').innerHTML=`<div class="note"><p><b>${esc(e.message)}</b></p><p>${e.go?`Open <a href="${esc(e.go)}" target="_blank" rel="noopener">the page with the recipe</a>, copy its words and paste them here. The link is kept too.`:app?`You can still use it. Copy the words under the post and paste them here. The link is kept too.${app==='Instagram'&&onlyApple()?' If the app does not let you copy them, take a screenshot, open it, hold your finger on the words, and choose Copy All.':''}`:'You can copy the words of the recipe and paste them here instead.'}</p><textarea id="wt" rows="6" aria-label="The words of the recipe" placeholder="Paste the words here"></textarea><p></p><div class="row"><button class="go" id="wp">Make the recipe</button><button id="wl">Just save the link</button></div></div>`;
    $('#wp').onclick=guard(async()=>{const t=$('#wt').value.trim();if(!t){$('#wt').focus();return toast('Paste the words first.')}await fromWords(t,url)});$('#wl').onclick=()=>{const r=fresh();r.web=/^https?:/i.test(url)?url:'https://'+url;r.title=e.name||'';use(r);touch();write();$('.title').focus();toast('The link is kept. Add a name, and fill in the rest when you can.')}}});
const onlyApple=()=>/iPhone|iPad/i.test(navigator.userAgent)||navigator.maxTouchPoints>1&&/Mac/.test(navigator.userAgent);

/* ---- a file: a recipe, a saved web page, a Word document, a backup, or a style ---- */
function openFiles(){const i=Object.assign(document.createElement('input'),{type:'file',multiple:true,accept:'.txt,.html,.htm,.docx,.json,.zip,.recipestyle'});i.onchange=guard(async()=>{let added=0,same=0,one=null,no=[];for(const f of i.files)try{const n=f.name.toLowerCase();if(n.endsWith('.recipestyle')){const t=await openTheme(f);toast(`Added the style ${t.name}. Find it on the print page.`);continue}
    if(/\.(zip|json)$/.test(n)){const g=await api('import',{data:await asB64(f),name:f.name});added+=g.added;same+=g.same;continue}
    let r;if(/\.html?$/.test(n))r=Reader.read(await f.text());else{const t=n.endsWith('.docx')?await docText(f):await f.text();r=await api('parse',{text:t,title:''});r.original=t}if(!hasWords({pics:[],...r}))throw Error('No recipe was found in it.');if(i.files.length===1)one=r;else{if(r.title==='Untitled recipe')r.title=f.name.replace(/\.\w+$/,'');await api('save',r);added++}}catch(e){no.push(`${f.name}: ${e.message}`)}
  if(one)return open(one);if(added||same){await home();toast(`Added ${added} recipe${added===1?'':'s'}.${same?` You already had ${same}.`:''}${no.length?' '+no[0]:''}`)}else if(no.length)toast(no[0])});i.click()}
/* the words of a Word document. It is a zip file, and the browser can open those by itself. */
async function docText(f){const x=(await unzip(await f.arrayBuffer(),n=>n==='word/document.xml'))['word/document.xml'];if(!x)throw Error('That Word document could not be read.');const d=new DOMParser().parseFromString(new TextDecoder().decode(x),'text/xml');return[...d.getElementsByTagName('w:p')].map(p=>[...p.getElementsByTagName('*')].map(e=>e.nodeName==='w:t'?e.textContent:e.nodeName==='w:br'?'\n':e.nodeName==='w:tab'?' ':'').join('')).join('\n')}
async function unzip(buf,want=()=>true){const b=new Uint8Array(buf),v=new DataView(buf),o={};let e=b.length-22;while(e>=0&&v.getUint32(e,true)!==0x06054b50)e--;if(e<0)throw Error('That file could not be opened.');let p=v.getUint32(e+16,true),total=0;for(let n=v.getUint16(e+10,true);n--;){if(v.getUint32(p,true)!==0x02014b50)break;const m=v.getUint16(p+10,true),cs=v.getUint32(p+20,true),us=v.getUint32(p+24,true),nl=v.getUint16(p+28,true),at=v.getUint32(p+42,true),name=new TextDecoder().decode(b.subarray(p+46,p+46+nl));p+=46+nl+v.getUint16(p+30,true)+v.getUint16(p+32,true);if(!want(name)||(total+=us)>3e8)continue;const s=at+30+v.getUint16(at+26,true)+v.getUint16(at+28,true),d=b.subarray(s,s+cs);
    o[name]=m===0?d:new Uint8Array(await new Response(new Blob([d]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer())}return o}

/* something sent here with the phone's own Share button */
function shared(){const q=new URLSearchParams(location.search),t=[q.get('link'),q.get('text'),q.get('title')].filter(Boolean).join(' ').trim();if(!t)return;history.replaceState(null,'','./');webView();webGet(t)}

/* ---- feedback ---- */
const NAMES={home:'Home',write:'Writing a recipe',page:'Page and print',find:'Find old recipes',website:'Get from a website',help:'Settings and help',cook:'Cooking view',book:'Cookbooks',history:'Recipe history'};
async function snap(){const p=$$('#pvw,#cook').find(e=>!e.hidden),over=!!p,el=over?p:document.body,o={width:innerWidth,height:innerHeight,pixelRatio:1,backgroundColor:'#dde5da',cacheBust:false,filter:n=>!['dlg','toast','print'].includes(n.id),style:over?{}:{transform:`translateY(${-scrollY}px)`,transformOrigin:'0 0'}};
  return Promise.race([htmlToImage.toPng(el,o),new Promise((_,no)=>setTimeout(()=>no(Error('slow')),9000))])}
document.addEventListener('click',guard(async ev=>{const b=ev.target.closest('.fbk');if(!b)return;const D=$('#dlg');b.disabled=true;b.textContent='One moment…';let img='';if(!ONWEB)try{img=await snap()}catch{}b.disabled=false;b.textContent='Send feedback';
  const screen=(NAMES[view]||view)+(cur?.title?`, ${cur.title}`:'');
  D.innerHTML=`<h1>Tell us what you think</h1><p style="margin-top:10px">What went wrong, or what would make this better?</p><textarea id="ft2" rows="4" style="min-height:120px" aria-label="Your feedback"></textarea>${img?`<label class="check" style="margin-top:16px"><input type="checkbox" id="fi2" checked>Send this picture of the screen too</label><img src="${img}" alt="Picture of the screen">`:''}<div class="row" style="justify-content:flex-end"><button id="fc2">Cancel</button><button class="go big" id="fg">Send</button></div>`;
  D.showModal();$('#ft2').focus();$('#fc2').onclick=()=>D.close();$('#fg').onclick=async()=>{const text=$('#ft2').value;if(!text.trim())return $('#ft2').focus();$('#fg').disabled=true;$('#fg').textContent='Sending…';
    try{const r=await api('feedback',{text,screen,image:$('#fi2')?.checked?img:''});D.close();toast(r.sent?'Sent. Thank you!':set.canSend?'Saved. It will send when the internet is back.':'Saved on this computer. Thank you!')}catch(e){$('#fg').disabled=false;$('#fg').textContent='Send';toast(e.message)}}}));

// waits for the other scripts, because the answer can come back before they have loaded
const loaded=document.readyState==='loading'?new Promise(r=>addEventListener('DOMContentLoaded',r,{once:true})):Promise.resolve();
guard(async()=>{set=await api('settings');await loaded;applyScale();if(!set.lost)await loadThemes();if(set.lost)return lostView();if(ONWEB&&(set.out||inLink().device||inLink().invite)&&!(await webSkip()))return signInView();TYPES=await(await fetch(ONWEB?'types.json':'/types.json')).json();await home();if(ONWEB){homeTip();shared()}else if(!invited())await welcomeBack()})();
