/* ---- posts that only open from a home. A computer at home reads them, and the recipe fills itself in here.
   The link is a recipe of its own from the start, so it is never lost, whatever happens to the rest. ---- */
const HOMED='recipe-box-homed',homed=()=>{try{return JSON.parse(localStorage.getItem(HOMED))||{}}catch{return{}}},setHomed=(id,v)=>{const h=homed();h[id]=v;const K=Object.keys(h);for(const k of K.slice(0,Math.max(0,K.length-300)))delete h[k];try{localStorage.setItem(HOMED,JSON.stringify(h))}catch{}};
let HOMEWAIT=new Set;const HOMEPAGES=new Map;
/* set up at all, and heard from in the last quarter of an hour */
const homeFam=()=>fam.families?.find(f=>f.home),homeAwake=()=>fam.families?.some(f=>f.home&&Date.now()-Date.parse(f.home)<9e5);
const BLOCKS=/^(Instagram|Facebook|Threads)$/;
const linkRecipe=(id,url)=>({...fresh(),id,title:`Recipe from ${Post.appOf(url)||siteOf(url)}`,web:url});
/* while a link is being written down, a recipe that is missing is one that is not there yet, not one that was deleted */
let sending=0,sent=0;
async function sendHome(url){sending++;try{const{id}=await api('home/new',{url});setHomed(id,1);HOMEWAIT.add(id);await api('save',Post.plain(linkRecipe(id,url)))}finally{sending--;sent++}await home();if(!ONWEB)syncSoon(true);toast(homeAwake()?'The link is saved. The recipe fills itself in, in a moment.':'The link is saved. The recipe comes when your home computer is on again.');watchHome()}
let homeBusy=false,watching=0;
/* looks for finished ones. Returns how many are still on their way. */
async function homework(){if(homeBusy||!homeFam()||!navigator.onLine)return 0;homeBusy=true;let news=0;let asked=false;const s0=sent;try{const{errands}=await api('home/list'),mine=new Map((await api('recipes')).map(r=>[r.id,r])),here=id=>mine.get(id)||fam.recipes.find(r=>r.id===id);HOMEWAIT=new Set(errands.filter(e=>e.state==='new'||e.state==='out').map(e=>e.id));
    for(const e of errands){let r=here(e.id);if(!r&&(sending||sent!==s0))continue;const known=homed()[e.id];if(!r&&!known){if(!ONWEB)continue;if(!asked){asked=true;await syncNow();r=here(e.id)}}      // saved on another device: it may be on its way here
      if(!r&&known){await api('home/clear',{id:e.id});continue}                     // it was deleted here
      if(!r){r=await api('save',Post.plain(linkRecipe(e.id,e.url)));setHomed(e.id,1);news++}
      if(e.state==='no'){setHomed(e.id,e.why||'It could not be read.');await api('home/clear',{id:e.id});news++;continue}
      if(e.state!=='done'||!onlyLink(r)){if(e.state==='done')await api('home/clear',{id:e.id});continue}
      try{const p=await api('home/page',{id:e.id});HOMEPAGES.set(e.url,p);let got;try{got=await Post.open(e.url)}finally{HOMEPAGES.delete(e.url)}
        if(got.post){got.original=got.post;delete got.post}Txt.sortType(got,TYPES);const{by,at,rev,fams,online,lastBy,families,...keep}=r,named1=r.title!==linkRecipe(e.id,e.url).title;if((await api('home/clear',{id:e.id})).cleared===0)continue;await api('save',Post.plain({...keep,...got,id:e.id,title:named1?r.title:got.title,web:got.web||r.web,wrote:r.wrote,wid:r.wid}));setHomed(e.id,2);news++;toast(`${named1?r.title:got.title} is ready.`,'Open it',()=>{Promise.all([api('recipes'),api('family')]).then(([L,q])=>{const x=[...L,...q.recipes].find(y=>y.id===e.id);if(x){const{by,at,rev,fams,online,lastBy,...y}=x;use(y);isPhone()?readView():write()}})})}
      catch(x){if(/offline/i.test(x.message))throw x;setHomed(e.id,x.message);news++}
      await api('home/clear',{id:e.id})}}catch{}finally{homeBusy=false}
  if(news){if(view==='home'&&!$('#dlg').open&&!$('#menu'))await homeQuiet();if(fam.on)syncSoon(true)}      // after the list, which puts off the next look
  return HOMEWAIT.size}
/* while someone is looking, for two minutes */
async function watchHome(){const me=++watching;for(let n=0;n<50&&me===watching;n++){await new Promise(k=>setTimeout(k,n<10?1500:3000));if(document.hidden)continue;if(!await homework()&&n>1)return}}
const homeSaid=id=>{const h=homed()[id];return HOMEWAIT.has(id)?'<span class="tag">Getting the recipe…</span>':typeof h==='string'?`<span class="tag">Only the link so far</span><small>${esc(h)}</small>`:'<span class="tag">Only the link so far</span>'};
{setTimeout(()=>homework().then(n=>n&&watchHome()),2500);addEventListener('visibilitychange',()=>{if(!document.hidden)setTimeout(()=>homework().then(n=>n&&watchHome()),800)})}

/* the owner of a family adds a computer that is always on */
const homeDialog=guard(async f=>{const{helpers}=await famDo(f,'helpers'),D=dialog(`<h2>Read posts at home</h2><p>Instagram and a few other apps do not show their posts to a server, but they do show them to a home. A computer at home that is always on can open them for ${esc(f.name)}. Then you share a link, and the recipe fills itself in.</p>
  ${helpers.map(h=>`<div class="where"><div><b>${esc(h.name)}</b><div class="hint">${Date.now()-Date.parse(h.seen)<9e5?'On and waiting for links':'Last heard from '+esc(when(h.seen))}</div></div><button class="red" data-off="${esc(h.id)}">Remove</button></div>`).join('')}<div class="cdb"><p><b>${helpers.length?'Add another computer':'Set one up'}</b></p><p class="hint">For a Linux computer. It is meant for a family’s own few links a day. The app that made a post can have rules against reading it this way.</p><button class="${helpers.length?'':'go '}big" id="hg1">Show me how</button></div>${foot('<button id="px">Close</button>')}`);
  $('#px').onclick=()=>D.close();$$('[data-off]',D).forEach(b=>b.onclick=tried(async()=>{await famDo(f,'helperoff',{who:b.dataset.off});b.closest('.where').remove()}));
  $('#hg1').onclick=tried(async()=>{const v=await famDo(f,'helperadd'),cmd=`curl -fsSLo recipebox-helper.py ${v.host}/app/recipebox-helper.py && python3 recipebox-helper.py install ${v.host} ${v.code}`;$('.cdb',D).innerHTML=`<ol class="stp"><li>Open a terminal on that computer.</li><li>Paste this line and press Enter. It says Done when it works.</li></ol><textarea id="hc1" readonly rows="5" aria-label="The line to paste" style="font-family:monospace;font-size:16px">${esc(cmd)}</textarea><div class="row"><button class="go" id="hc2">Copy it</button></div><p class="hint">You have an hour to paste it, and it works once. After that the program stays on for good and starts by itself with the computer. It opens no ports, and only opens links to posts. To take it off again: <b>python3 recipebox-helper.py remove</b></p>`;$('#hc2').onclick=e=>copyFrom($('#hc1'),e.target)})});

/* Share, then Recipe Box: nothing has to be opened */
const shareDialog=guard(async()=>{const f=homeFam(),{key}=await famDo(f,'sharekey'),at=`${location.origin}/v2/share?k=${key}`,s=SHORTCUT.share,D=dialog(`<h2>Save from the Share button</h2><p>Then you press <b>Share</b> on any post, choose <b>Save to Recipe Box</b>, and that is all. The recipe is waiting when you open this app.</p>
  <p><b>Your own address.</b> It can only add links, and only as you.</p><div class="row" style="flex-wrap:nowrap"><input id="sa1" class="grow" readonly value="${esc(at)}" aria-label="Your address"><button class="go" id="sa2">Copy</button></div>
  ${s.link?`<ol class="stp"><li>Press Copy.</li><li>Press the button below, then Add Shortcut. Paste your address when it asks.</li></ol><p><a href="${s.link}"><button class="go big" tabindex="-1">Get the shortcut</button></a></p>`:`<ol class="stp">${STEPS.share.map(x=>`<li>${x}</li>`).join('')}</ol><div class="row"><button class="big" id="kn2">Open a new shortcut</button></div>`}${foot('<button class="go big" id="kx1">Done</button>')}`);
  $('#sa2').onclick=e=>copyFrom($('#sa1'),e.target);if($('#kn2'))$('#kn2').onclick=()=>toApp('shortcuts://create-shortcut');$('#kx1').onclick=()=>D.close()});
