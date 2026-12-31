/* ---- posts that do not open on this phone or computer. A helper of the family's server reads them, and the recipe fills itself in
   here. There is nothing to set up. The link is a recipe of its own from the start, so it is never lost, whatever happens to the rest. ---- */
const HOMED='recipe-box-homed',homed=()=>{try{return JSON.parse(localStorage.getItem(HOMED))||{}}catch{return{}}},setHomed=(id,v)=>{const h=homed();h[id]=v;const K=Object.keys(h);for(const k of K.slice(0,Math.max(0,K.length-300)))delete h[k];try{localStorage.setItem(HOMED,JSON.stringify(h))}catch{}};
let HOMEWAIT=new Set;const HOMEPAGES=new Map;
/* set up at all, and reading links right now. The server says so with every answer, and until then it counts when it was heard from in the last quarter of an hour */
let homeOn=null,heard=false;
const homeFam=()=>fam.families?.find(f=>f.home),homeAwake=()=>homeOn??!!fam.families?.some(f=>f.home&&Date.now()-Date.parse(f.home)<9e5),homeTold=d=>{if(typeof d.on==='boolean')homeOn=d.on;return d};
/* links that were saved without contact with the server. They are sent, or read, once there is contact again. */
const LATER='recipe-box-later',later=()=>{try{return JSON.parse(localStorage.getItem(LATER))||{}}catch{return{}}},setLater=(id,url)=>{const L=later();if(url)L[id]=url;else delete L[id];try{localStorage.setItem(LATER,JSON.stringify(L))}catch{}};
const noContact=e=>!navigator.onLine||/you are offline|could not be reached|server had a problem/i.test(e?.message||'');
const BLOCKS=/^(Instagram|Facebook|Threads)$/;
const linkRecipe=(id,url)=>({...fresh(),id,title:`Recipe from ${Post.appOf(url)||siteOf(url)}`,web:url});
/* while a link is being written down, a recipe that is missing is one that is not there yet, not one that was deleted */
let sending=0,sent=0;
async function sendHome(url){let away=false;const wish=randomWord(12,'abcdef0123456789');sending++;try{const{id}=homeTold(await api('home/new',{url,id:wish}));setHomed(id,1);HOMEWAIT.add(id);await api('save',Post.plain(linkRecipe(id,url)))}catch(e){if(!noContact(e))throw e;away=true}finally{sending--;sent++}if(away)return keepLink(url,wish);
  await home();if(!ONWEB)syncSoon(true);toast(homeAwake()?'The link is saved. The recipe fills itself in, in a moment.':'The link is saved. The part of the server that reads posts is off right now. The recipe fills itself in when it is back.');watchHome()}
async function keepLink(url,id=randomWord(12,'abcdef0123456789')){setLater(id,url);await api('save',Post.plain(linkRecipe(id,url)));await home();toast('The link is saved. There is no contact with the server right now. The recipe fills itself in when there is.')}
/* asked anew: a recipe that was just shared has left the first list, and the screen may not know yet that it is in the second one */
const everyRecipe=async()=>{const[L,f]=await Promise.all([api('recipes'),api('family')]);return new Map([...f.recipes,...L].map(r=>[r.id,r]))};
let sendingLater=false;
async function sendLater(){const L=Object.entries(later());if(sendingLater||!L.length||!navigator.onLine)return;sendingLater=true;let news=0;
  const mine=async id=>(await everyRecipe()).get(id),hand=async(id,url)=>{const x=homeTold(await api('home/new',{url,id}));setHomed(x.id,1);HOMEWAIT.add(x.id);if(x.id!==id){if(await mine(x.id))setHomed(id,'You saved this link twice. The recipe is in the other one.');else{await api('save',Post.plain(linkRecipe(x.id,url)));await api('delete',{id})}}setLater(id)};      // the server already had this link, or is an older one that gives out the numbers itself
  try{for(const[id,url]of L){const r=await mine(id);if(!r||!onlyLink(r)){setLater(id);continue}
    const app=Post.appOf(url);sending++;try{if(ONWEB&&homeFam()&&BLOCKS.test(app))await hand(id,url);else{let got;try{got=await Post.open(url)}catch(e){if(noContact(e))break;if(!homeFam()||!app)throw e;await hand(id,url)}if(got){const now=await mine(id);if(now&&onlyLink(now))await fillIn(now,got,url);setLater(id)}}news++}
    catch(e){if(noContact(e))break;missed(url,e);setHomed(id,e.message);setLater(id);news++}finally{sending--;sent++}}}
  catch{}finally{sendingLater=false}if(news){if(atHome()&&!$('#dlg').open&&!$('#menu'))await homeQuiet();if(fam.on)syncSoon(true);watchHome()}}
/* puts what was read in the place of the link. A name that someone typed stays. */
async function fillIn(r,got,url){if(!r.pics?.length&&!got.pics?.length)got.pics=await firstPhoto(got,url).catch(()=>[]);if(got.post){got.original=got.post;delete got.post}Txt.sortType(got,TYPES);const{by,at,rev,fams,online,lastBy,families,...keep}=r,id=r.id,title=r.title!==linkRecipe(id,url).title?r.title:got.title;await api('save',Post.plain({...keep,...got,id,title,web:got.web||r.web,wrote:r.wrote,wid:r.wid}));setHomed(id,2);
  toast(`${title} is ready.`,'Open it',()=>{Promise.all([api('recipes'),api('family')]).then(([L,q])=>{const x=[...L,...q.recipes].find(y=>y.id===id);if(x){const{by,at,rev,fams,online,lastBy,...y}=x;use(y);readView()}})})}
/* what the screen for a link says about it, looked up again while that screen is open */
async function linkState(){const e=$('#wst');if(!e)return;let on=navigator.onLine?null:'away';if(!on&&homeFam())try{homeTold(await api('home/list'));on=homeAwake()?'on':'off'}catch(x){on=noContact(x)?'away':null}
  if(!e.isConnected)return;e.className='lst '+(on||'');e.innerHTML=on?`<i aria-hidden="true"></i><span>${{on:'<b>Connected.</b> Links to Instagram, Facebook and other posts can be read right now.',off:'<b>Posts have to wait.</b> The part of the server that reads Instagram and similar links is off right now. You can still save the link, and the recipe fills itself in when it is back.',away:`<b>No contact with the ${homeFam()?'server':'internet'}.</b> You can still save the link. The recipe fills itself in when there is contact again.`}[on]}</span>`:'';setTimeout(()=>e.isConnected&&linkState(),15000)}
let homeBusy=false,watching=0;
/* looks for finished ones. Returns how many are still on their way. */
async function homework(){if(homeBusy||!homeFam()||!navigator.onLine)return 0;homeBusy=true;let news=0;let asked=false;const s0=sent;try{const{errands}=homeTold(await api('home/list')),mine=await everyRecipe(),here=id=>mine.get(id)||fam.recipes.find(r=>r.id===id);HOMEWAIT=new Set(errands.filter(e=>e.state==='new'||e.state==='out').map(e=>e.id));heard=true;
    for(const e of errands){let r=here(e.id);if(!r&&(sending||sent!==s0))continue;const known=homed()[e.id];if(!r&&!known){if(!ONWEB)continue;if(!asked){asked=true;await syncNow();r=here(e.id)}}      // saved on another device: it may be on its way here
      if(!r&&known){await api('home/clear',{id:e.id});continue}                     // it was deleted here
      if(!r){r=await api('save',Post.plain(linkRecipe(e.id,e.url)));setHomed(e.id,1);news++}
      if(e.state==='no'){missed(e.url,{message:e.why||'It could not be read.'});setHomed(e.id,e.why||'It could not be read.');await api('home/clear',{id:e.id});news++;continue}
      if(e.state!=='done'||!onlyLink(r)){if(e.state==='done')await api('home/clear',{id:e.id});continue}
      try{const p=await api('home/page',{id:e.id});HOMEPAGES.set(e.url,p);let got;try{got=await Post.open(e.url)}finally{HOMEPAGES.delete(e.url)}
        if((await api('home/clear',{id:e.id})).cleared===0)continue;await fillIn(r,got,e.url);news++}
      catch(x){if(/offline/i.test(x.message))throw x;missed(e.url,x);setHomed(e.id,x.message);news++}
      await api('home/clear',{id:e.id})}}catch{}finally{homeBusy=false}
  if(news){if(atHome()&&!$('#dlg').open&&!$('#menu'))await homeQuiet();if(fam.on)syncSoon(true)}      // after the list, which puts off the next look
  return HOMEWAIT.size}
/* while someone is looking, for two minutes */
async function watchHome(){const me=++watching;for(let n=0;n<50&&me===watching;n++){await new Promise(k=>setTimeout(k,n<10?1500:3000));if(document.hidden)continue;if(!await homework()&&n>1)return}}
const homeSaid=id=>{const h=homed()[id];return later()[id]?'<span class="tag">Waiting for the server</span><small>It fills itself in when there is contact again.</small>':HOMEWAIT.has(id)||h===1&&!heard?homeAwake()&&navigator.onLine?'<span class="tag">Getting the recipe…</span>':'<span class="tag">Waiting for the server</span><small>It fills itself in when there is contact again.</small>':typeof h==='string'?`<span class="tag">Only the link so far</span><small>${esc(h)}</small>`:'<span class="tag">Only the link so far</span>'};
{const go=()=>sendLater().then(homework).then(n=>n&&watchHome());setTimeout(go,2500);addEventListener('visibilitychange',()=>{if(!document.hidden)setTimeout(go,800)});addEventListener('online',()=>{linkState();setTimeout(go,800)});addEventListener('offline',()=>linkState());
  setInterval(()=>{if(!document.hidden&&(Object.keys(later()).length||HOMEWAIT.size))go()},30000)}

/* Share, then Recipe Box: nothing has to be opened */
const shareDialog=guard(async()=>{const f=homeFam(),{key}=await famDo(f,'sharekey'),at=`${location.origin}/v2/share?k=${key}`,s=SHORTCUT.share,D=dialog(`<h2>Save from the Share button</h2><p>Then you press <b>Share</b> on any post, choose <b>Save to Recipe Box</b>, and that is all. The recipe is waiting when you open this app.</p>
  <p><b>Your own address.</b> It can only add links, and only as you.</p><div class="row" style="flex-wrap:nowrap"><input id="sa1" class="grow" readonly value="${esc(at)}" aria-label="Your address"><button class="go" id="sa2">Copy</button></div>
  ${s.link?`<ol class="stp"><li>Press <b>Copy</b> above.</li><li>Press <b>Get the shortcut</b> below, and add it there. When it asks for your address, press in the box and choose <b>Paste</b>.</li><li>Press Share on any post and choose <b>Save to Recipe Box</b>. The first time, allow it to send to your family’s server.</li></ol><p><a href="${s.link}"><button class="go big" tabindex="-1">Get the shortcut</button></a></p><p class="hint">Is it not in the Share list? Press Edit Actions at the bottom of that list, and add it.</p>`:`<ol class="stp">${STEPS.share.map(x=>`<li>${x}</li>`).join('')}</ol><div class="row"><button class="big" id="kn2">Open a new shortcut</button></div>`}${foot('<button class="go big" id="kx1">Done</button>')}`);
  $('#sa2').onclick=e=>copyFrom($('#sa1'),e.target);if($('#kn2'))$('#kn2').onclick=()=>toApp('shortcuts://create-shortcut');$('#kx1').onclick=()=>D.close()});
