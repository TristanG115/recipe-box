/* Recipes from links: the second reading by the family's server, what is said in a video, and where a recipe came from. */
const canRead=()=>!!(fam?.on&&fam.families.some(f=>f.ai));
Post.useSecond(async q=>canRead()?(await api('post/read',q)).text:'');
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

/* ---- what is said in a video that someone has saved ---- */
async function hear(file,say){if(file.size>400e6)throw Error('That video is too large. A video of up to 10 minutes works best.');say('Opening the video…');let b;
  try{const A=window.OfflineAudioContext||window.webkitOfflineAudioContext;b=await new A(1,16000,16000).decodeAudioData(await file.arrayBuffer())}catch{throw Error('The sound of that file could not be opened. Try the original video, or paste the words instead.')}
  if(b.duration>660)throw Error('That video is longer than 11 minutes. Paste its transcript instead.');if(b.duration<2)throw Error('There is no sound in that video.');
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
