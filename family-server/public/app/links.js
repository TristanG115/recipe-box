/* Recipes from links: the second reading by the family's server, what is said in a video, and where a recipe came from. */
const canRead=()=>!!(fam?.on&&fam.families.some(f=>f.ai));
Post.useSecond(async q=>canRead()?(await api('post/read',q)).text:'');
/* a video of up to 5 minutes. A longer one would use up most of what the server may listen to in a day. */
Post.useEars(async url=>{if(!canRead())return'';const say=t=>{const p=$('#ww p');if(p&&$('#ww progress'))p.textContent=t};say('The recipe is not written down. Getting the video…');const v=await api('web/video',{url});return hear(v instanceof Blob?v:new Blob([Uint8Array.from(atob(v.data),c=>c.charCodeAt(0))]),say,300)});
/* where a recipe came from, for the filter and for search */
const WEBNAME={youtube:'YouTube',tiktok:'TikTok'};
const cameFrom=r=>{const u=String(r.web||'').match(/https?:\/\/\S+/)?.[0]||(/^[\w-]+(\.[\w-]+)+(\/|$)/.test(r.web||'')?'https://'+r.web:'');if(!u)return'';const a=Post.appOf(u);if(a)return a;try{return new URL(u).hostname.replace(/^(www|m)\./,'')}catch{return''}};
const siteOf=u=>{try{return new URL(u).hostname.replace(/^(www|m)\./,'')}catch{return'a website'}};
/* the way back to where a recipe was found: first the post, then the page it leads to */
const srcLine=r=>{const L=[...new Set([r.seen,r.web])].filter(u=>/^https?:\/\//.test(u||''));return L.length?`<p class="src">${L.map(u=>{const a=Post.appOf(u);return`<a href="${esc(u)}" target="_blank" rel="noopener noreferrer">See the ${a?({Pinterest:'pin',YouTube:'video',TikTok:'video'}[a]||'post')+' on '+a:'page on '+esc(siteOf(u))}</a>`}).join('')}</p>`:''};
const onlyLink=r=>!!r.web&&!hasWords({pics:[],...r});
const isPost=r=>!!Post.appOf(String(r.web||'').match(/https?:\/\/\S+/)?.[0]||'');
const FROM={links:['Any link',r=>!!cameFrom(r)],posts:['A post or video',isPost],sites:['A website',r=>!!cameFrom(r)&&!isPost(r)],own:['Not from a link',r=>!cameFrom(r)]};
const fromOK=(r,v)=>FROM[v]?FROM[v][1](r):cameFrom(r)===v;
const fromList=(L,count)=>[...Object.entries(FROM).map(([k,v])=>[k,`${v[0]} (${L.filter(v[1]).length})`]).filter(([,t])=>!/\(0\)$/.test(t)),...count(r=>cameFrom(r)?[[cameFrom(r),cameFrom(r)]]:[])];

/* ---- a link that did not work, or was read wrong. One press tells the maker of the app, with what helps to find out why. Nothing is sent without that press. ---- */
const reported=new Set,REPORT=t=>`<div class="row rpl"><button data-report>${t}</button><small>Sends this link, what Recipe Box could read there, and your name and family to the person who makes the app.</small></div>`;
function reportable(at,url,why,more){const b=$('[data-report]',at);if(!b)return;const done=()=>{b.disabled=true;b.textContent='Reported. Thank you!'};if(reported.has(url))return done();
  b.onclick=guard(async()=>{b.disabled=true;const was=b.textContent;b.textContent='Sending…';const no=[...crypto.getRandomValues(new Uint8Array(6))].map(x=>'23456789ABCDEFGHJKMNPQRSTUVWXYZ'[x%31]).join(''),{words='',recipe=null}=more?.()||{},f=homeFam();
    const info=[`Screen: ${NAMES[view]||view}`,`Version: ${set.version||''}`,`Device: ${ONWEB?gadget()+', web app':'computer app'}`,`Helper: ${f?homeAwake()?'reading':'quiet':'none'}`].join('\n');
    try{const r=await api('feedback',{text:`${recipe?'A link was read wrong':'A link did not work'}: ${url}\n\nRecipe Box said: ${why}`,screen:NAMES[view]||view,info,image:'',kind:'wrong',reply:'',no,details:[`Report ${no}`,`Link: ${url}`,`Kind: ${Post.appOf(url)||siteOf(url)}`,`Recipe Box said: ${why}`,words&&'What it could read there\n'+words.slice(0,6000),recipe&&'The recipe it made\n'+JSON.stringify({title:recipe.title,web:recipe.web,ingredients:recipe.ingredients,steps:recipe.steps},null,1)].filter(Boolean).join('\n\n')});
      reported.add(url);done();toast(r.sent?'Sent. Thank you!':r.why||'Saved. It is sent later.')}catch(e){b.disabled=false;b.textContent=was;throw e}})}

/* A link that did not become a recipe is told to the maker of the app by itself, without saying whose it was. What a link can say about a person, or let someone in with, is taken off first. */
const bareLink=u=>{try{const x=new URL(u);if(!/^https?:$/.test(x.protocol)||!/\.[a-z][a-z0-9-]+$/i.test(x.hostname)||/\.(?:local|lan|home|internal)$/i.test(x.hostname))return'';x.username=x.password=x.hash='';for(const k of[...x.searchParams.keys()])if(/^(?:utm_.*|fbclid|gclid|igsh(?:id)?|mibextid|rdid|si|_r|_t|share_.*|sender.*|user.*|name|invite.*)$|mail|token|key|sig|auth|code|pass|session/i.test(k))x.searchParams.delete(k);return x.href.slice(0,1500)}catch{return''}};
const canTell=(url,e)=>!!(opt('missed')&&bareLink(url)&&!noContact(e));
function missed(url,e){if(!canTell(url,e))return;const f=homeFam();api('link/missed',{link:bareLink(url),why:String(e.message||'').slice(0,300),words:String(e.words||'').slice(0,3000),ver:set.version||'',how:`${ONWEB?'web app':'computer app'}, ${f?homeAwake()?'helper is on':'helper is off':'no helper'}`}).catch(()=>{})}
const toldOr=(url,e)=>canTell(url,e)?'<p class="hint" data-told>Recipe Box tells the person who makes it that this link did not work, so it can be fixed. Your name is not sent. You can turn this off in Settings, under Help, Links that do not work.</p>':REPORT('Report this link');

/* ---- what is said in a video that someone has saved ---- */
async function hear(file,say,most=660){if(file.size>400e6)throw Error('That video is too large. A video of up to 10 minutes works best.');say('Opening the video…');let b;
  try{const A=window.OfflineAudioContext||window.webkitOfflineAudioContext;b=await new A(1,16000,16000).decodeAudioData(await file.arrayBuffer())}catch{throw Error('The sound of that file could not be opened. Try the original video, or paste the words instead.')}
  if(b.duration>most)throw Error('That video is longer than '+most/60+' minutes. Paste its transcript instead.');if(b.duration<2)throw Error('There is no sound in that video.');
  const A=window.OfflineAudioContext||window.webkitOfflineAudioContext,c=new A(1,Math.ceil(b.duration*16000),16000),s=c.createBufferSource();s.buffer=b;s.connect(c.destination);s.start();const x=(await c.startRendering()).getChannelData(0);
  const out=[];let at=0;while(at<x.length-3200){let end=Math.min(x.length,at+28*16000);
    // cut where it is quiet, so no word is split
    if(end<x.length){let best=end,low=1e9;for(let i=end-5*16000;i<end;i+=1600){let e=0;for(let k=i;k<i+3200&&k<x.length;k+=8)e+=x[k]*x[k];if(e<low){low=e;best=i+1600}}end=best}
    say(`Listening… ${Math.round(100*at/x.length)}%`);const t=(await api('post/listen',{audio:wav(x.subarray(at,end))})).text.trim();if(t)out.push(t);at=end}
  const t=out.join(' ').replace(/\s+/g,' ').trim();if(t.split(' ').length<12)throw Error('Nobody says the recipe in that video. It may only show words on the screen.');return t}
function wav(x){const n=x.length,d=new DataView(new ArrayBuffer(44+n*2)),w=(o,s)=>[...s].forEach((c,i)=>d.setUint8(o+i,c.charCodeAt(0)));w(0,'RIFF');d.setUint32(4,36+n*2,true);w(8,'WAVEfmt ');d.setUint32(16,16,true);d.setUint16(20,1,true);d.setUint16(22,1,true);d.setUint32(24,16000,true);d.setUint32(28,32000,true);d.setUint16(32,2,true);d.setUint16(34,16,true);w(36,'data');d.setUint32(40,n*2,true);for(let i=0;i<n;i++)d.setInt16(44+i*2,Math.max(-1,Math.min(1,x[i]))*32767,true);const u=new Uint8Array(d.buffer);let s='';for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode(...u.subarray(i,i+8192));return btoa(s)}
function pickVideo(then,say){const i=Object.assign(document.createElement('input'),{type:'file',accept:'video/*,audio/*'});i.onchange=()=>{const f=i.files[0];if(f)hear(f,say).then(then).catch(e=>{trouble(e.message);say('');toast(e.message)})};i.click()}
/* how to get at the words that are said */
const howSaid=app=>app==='YouTube'?'On a computer, open the video, press <b>more</b> under it, then <b>Show transcript</b>. Copy those words.':app==='TikTok'||app==='Instagram'||app==='Facebook'?`If ${app} lets you save the video to your ${isPhone()?'phone':'computer'}, choose that video here.`:'Copy the captions or the transcript of the video.';
function videoDialog(r){const D=$('#dlg'),app=Post.appOf(r.web||'');D.innerHTML=`<h1>Check it against the video</h1><p style="margin-top:10px">Recipe Box compares what is said in the video with this recipe. It fills in amounts that are missing, and tells you where the two differ.</p><p>${howSaid(app)}</p>${canRead()?'<p><button class="big" id="vf">Choose a saved video</button></p>':''}<textarea id="vt" rows="5" aria-label="The words of the video" placeholder="Or paste the transcript here"></textarea><p id="vs" role="status" class="hint" style="min-height:1.4em"></p><div class="row" style="justify-content:flex-end"><button id="vc">Cancel</button><button class="go big" id="vg">Compare</button></div>`;
  const done=async t=>{const say=$('#vs');if(say)say.textContent='Comparing…';let o;if(r.ingredients.filter(i=>i.item).length<2){o=await Post.best({spoken:t,title:r.title==='Untitled recipe'?'':r.title,web:r.web});if(!o)throw Error('No recipe was heard in those words.');Object.assign(r,{ingredients:o.ingredients,steps:o.steps,unsure:o.unsure});if(!r.title||r.title==='Untitled recipe')r.title=o.title}
    else{const c=Post.compare(r,t);Object.assign(r,{ingredients:c.r.ingredients,steps:c.r.steps});const n=c.notes.length?c.notes:[c.match?`The video says the same as this recipe. ${c.match} amount${c.match===1?'':'s'} matched.`:'No amounts are said in the video, so there was nothing to compare.'];r.unsure=[...new Set([...n,...(r.unsure||[])])].filter(x=>!(r.steps.length&&/did not include the directions/.test(x))).slice(0,9)}
    r.heard=true;D.close();touch();write();scrollTo(0,0)};
  D.showModal();$('#vc').onclick=()=>D.close();$('#vg').onclick=guard(async()=>{const t=$('#vt').value.trim();if(t.split(/\s+/).length<12){$('#vt').focus();return toast('Paste the words of the video first.')}$('#vg').disabled=true;try{await done(t)}finally{if($('#vg'))$('#vg').disabled=false}});
  if($('#vf'))$('#vf').onclick=()=>pickVideo(t=>done(t).catch(e=>toast(e.message)),x=>{if($('#vs'))$('#vs').textContent=x})}

/* ---- the words of a post, from screenshots of it. This device reads them. The pictures are not sent anywhere. ---- */
/* what the app itself writes around the words of a post */
const SHOTNOISE=/^\W*(?:\d{1,2}:\d\d(?:\s?[ap]m)?\b.{0,12}|(?:reply|send|share|follow(?:ing)?|comments?|posts?|reels?|save|likes?|more|less|author|translate|for you|friends|search|top comments|original audio|add a comment.*|add comment.*|see translation.*|view (?:all|more|\d+).*(?:comment|repl).*|hide replies|liked by .*|[\d.,]+[km]? (?:likes?|views?|comments?)|[\d.,]+[km]?|\d+ ?(?:s|m|h|d|w|min|hours?|days?|weeks?) ?(?:ago)?|(?:edited\W*)?\d+ ?[smhdw]\b.{0,14}reply.*))\W*$/i;
/* what is often misread */
const shotLine=t=>t.replace(/\s+/g,' ').replace(/^[©®°»«¢=~_|]+\s+(?=\S)/,'• ').replace(/([\d¼½¾⅓⅔] ?)[tT][bhk6lo][s5$]p(s?)\b/g,'$1tbsp$2').replace(/([\d¼½¾⅓⅔] ?)[tT][5$]p(s?)\b/g,'$1tsp$2').replace(/([\d¼½¾⅓⅔] ?)[0O]z\b/g,'$1oz').replace(/(^|\d ?)[Il|]bs?\b/g,(m,a)=>a+(m.endsWith('s')?'lbs':'lb')).replace(/(^|[\s(])[Il|](?=\/[2348]\b| (?:cups?|tbsp|tsp|tablespoons?|teaspoons?|lbs?|oz|pound|clove|can|large)\b)/g,'$11').trim();
function shotWords(pages){const out=[],seen=new Set;for(const L of pages){const R=Math.max(1,...L.map(l=>l.bbox.x1));let was=null;for(const l of L){const t=shotLine(l.text);if(!/[\p{L}\p{N}]/u.test(t)||l.confidence<35||SHOTNOISE.test(t)){was=null;continue}
  const k=t.toLowerCase().replace(/[^\p{L}\p{N}]/gu,'');if(k.length>3&&seen.has(k)){was=null;continue}seen.add(k);
  // a long line goes on in the next one
  if(was&&was.bbox.x1>R*.62&&/^[\p{Ll}(&]/u.test(t)&&out.length)out[out.length-1]+=' '+t;else out.push(t);was=l}}return out.join('\n')}
function shots(go){const i=Object.assign(document.createElement('input'),{type:'file',accept:'image/*',multiple:true});i.onchange=guard(async()=>{const F=[...i.files].slice(0,8);if(!F.length)return;F.sort((a,b)=>a.lastModified-b.lastModified);const say=(t,p)=>{const e=$('#wsay');if(e)e.innerHTML=`${esc(t)}<progress max="1" ${p==null?'':`value="${p}"`}></progress>`},b=$('#ws');b.disabled=true;say(ONWEB?'Getting ready. The first time takes a little longer.':'Getting ready.');
  try{const P=[];for(const[n,f]of F.entries()){const m=await createImageBitmap(f),s=Math.min(1.5,2200/Math.max(m.width,m.height)),c=document.createElement('canvas');c.width=m.width*s;c.height=m.height*s;c.getContext('2d').drawImage(m,0,0,c.width,c.height);P.push((await ocr(c,p=>say(F.length>1?`Reading picture ${n+1} of ${F.length}`:'Reading the picture',(n+p)/F.length))).ls)}
    const t=shotWords(P);if(t.split(/\s+/).length<8)throw Error('There were not enough words in that picture. Make sure the words of the post are showing, then try again.');$('#wsay').textContent='';await go(t)}
  finally{if(b.isConnected){b.disabled=false;if($('#wsay progress'))$('#wsay').textContent=''}}});i.click()}
