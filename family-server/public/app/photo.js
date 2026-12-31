/* ---- a recipe from a photo: a card, a page of a cookbook, or a screenshot.
   This device reads it first, and then nothing is sent. Handwriting, and photos it cannot make out, go to the family's server, if there is one that can read. ---- */
const PHOTOS=4,BESIDE=new WeakMap;let photoFiles=[];
const isPic=f=>/^image\//.test(f.type)||/\.(?:jpe?g|png|webp|gif|bmp|hei[cf])$/i.test(f.name||'');
async function openPhoto(f){try{return await createImageBitmap(f)}catch{return shrink(f)}}       // shrink says in plain words what is wrong with it
function onCanvas(m,s){const c=document.createElement('canvas');c.width=Math.max(1,Math.round(m.width*s));c.height=Math.max(1,Math.round(m.height*s));const x=c.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,c.width,c.height);x.drawImage(m,0,0,c.width,c.height);return c}
const fullLines=r=>r?r.ingredients.filter(i=>i.item&&i.amount).length:0,sizeOf=r=>r?r.ingredients.filter(i=>i.item).length*2+Math.min(r.steps.filter(x=>x.trim()).length,6):-1;
/* read here. "good" is whether it can be trusted to be the recipe, and not what a printed-letter reader makes of handwriting. */
async function readHere(files,say){const P=[];let title='',sure=0,all=0;for(const[n,f]of files.entries()){const m=await openPhoto(f),o=await ocr(onCanvas(m,Math.min(m.width<1100?2.4:2,2560/Math.max(m.width,m.height))),p=>say(files.length>1?`Reading photo ${n+1} of ${files.length}`:'Reading the photo',(n+p)/files.length));P.push(o.ls);title||=o.title;for(const w of o.ls.flatMap(l=>l.words))if(/[\p{L}\p{N}]/u.test(w.text)){all++;if(w.confidence>70)sure++}}
  const text=pageWords(P);let r=null;if(text.split(/\s+/).length>7){const t=Post.bare(joined(text)),p=Post.isTold(t)?Post.spoken(t,{}):Post.read(t,{}),a=await api('parse',{text:t});r=sizeOf(p)>sizeOf(a)?p:a;if(!r.title||r.title==='Untitled recipe')r.title=title||'Untitled recipe'}
  return{r:sizeOf(r)>0?r:null,text,good:!!r&&all>12&&sure/all>.7&&fullLines(r)>2&&r.steps.some(x=>x.trim().length>11)}}
/* read by the family's server */
function fromAnswer(t){if(!t||/^\W*NONE\W*$/.test(t))return null;const a=Post.answer(t),r={title:a.title||'Untitled recipe',servings:a.servings,time:a.time,author:a.author,notes:a.notes.join('\n'),steps:a.steps,ingredients:a.ingredients.map(i=>i.part?{amount:'',unit:'',item:i.part.replace(/:?\s*$/,':')}:Reader.line([i.amount,i.unit,i.item].filter(Boolean).join(' '),true))};
  if(sizeOf(r)<1)return null;r.unsure=a.check.slice(0,8);return r}
async function readThere(files,say){say('Your family’s server is reading it');const room=Math.min(600000,Math.floor(1500000/files.length)),images=[];
  for(const f of files){const m=await openPhoto(f);let d='';for(const[side,q]of[[1600,.82],[1600,.65],[1400,.55],[1200,.45],[900,.4]]){d=onCanvas(m,Math.min(1,side/Math.max(m.width,m.height))).toDataURL('image/jpeg',q).split(',')[1];if(d.length<=room)break}images.push(d)}
  return fromAnswer((await api('post/see',{images})).text)}
const LOOKOVER='This was read from a photo. Check the amounts against it before you cook.';
async function readPhotos(files,say){let here=null,no='';try{here=await readHere(files,say)}catch(e){no=e.message;if(!canRead())throw e}
  if(here?.good)return{r:here.r,how:'here',text:here.text};
  if(canRead())try{const r=await readThere(files,say);if(r)return{r,how:'server',text:''}}catch(e){no=e.message}
  return{r:here?.r||null,how:'here',text:here?.text||'',weak:true,no}}
const photoSays=o=>[LOOKOVER,...(o.weak?['The photo was hard to read, so parts may be wrong or missing.'+(canRead()?'':' Handwriting can only be read by a family’s server.')]:[]),...(o.r?.unsure||[]).filter(x=>x!==LOOKOVER&&!/^This came from a post/.test(x)).map(x=>x.replace(/^The post did/,'The photo did').replace(' They may only be in the video.',''))];
/* the recipe opens with the photo beside it */
async function openRead(files,o,keepThem){const r=Post.plain({...fresh(),...(o.r||{}),unsure:o.r?photoSays(o):['The words in this photo could not be read. You can type the recipe while you look at it.'],...(o.text?{original:o.text}:{})});Txt.sortType(r,TYPES);
  if(keepThem){for(const f of files){const id=await keepPic(f,'card');if(!r.pics.some(p=>p.id===id))r.pics.push({id,print:false})}r.orig={name:'',pics:r.pics.map(p=>p.id),text:''}}
  BESIDE.set(r,{files,how:o.how,urls:files.map(f=>URL.createObjectURL(f))});photoFiles=[];use(r);if(o.r||keepThem)touch();write();scrollTo(0,0)}

function photoView(files=[]){view='photo';photoFiles=[];const cam=isPhone();
  app.innerHTML=bar('Get a recipe from a photo')+`<main style="max-width:900px"><div class="sheet" id="phs"><h1>Add photos of one recipe</h1><p style="margin-top:14px">A recipe card, a page of a cookbook, or a screenshot. Both sides of a card, or two pages, can go together.</p>
  <div class="drop" id="phd">${cam?'':'<p><b>Drag photos here</b></p>'}<div class="row">${cam?'<button class="go big" id="ph1">Take a photo</button>':''}<button class="${cam?'':'go '}big" id="ph2">Choose photos</button></div>${cam?'':'<p class="hint">You can also copy a photo and paste it.</p>'}</div>
  <input type="file" id="ph3" accept="image/*" capture="environment" hidden><input type="file" id="ph4" accept="image/*" multiple hidden>
  <div class="pix" id="php"></div><div id="phg" hidden><label class="check"><input type="checkbox" id="phk" checked><span>Keep the photo with the recipe</span></label><button class="go big" id="phr">Read the recipe</button></div><p id="phw" role="status"></p>
  <p class="hint">${canRead()?'This device reads the photo itself. If it cannot, as with handwriting, your family’s server reads it and does not keep it.':'This device reads the photo itself, and sends it nowhere. It reads printed words, not handwriting.'}</p></div></main>`;
  const urls=new Map,draw=()=>{$('#php').innerHTML=photoFiles.map((f,n)=>{if(!urls.has(f))urls.set(f,URL.createObjectURL(f));return`<figure><img src="${urls.get(f)}" alt="Photo ${n+1}"><button class="x" data-n="${n}" title="Remove" aria-label="Remove photo ${n+1}">×</button></figure>`}).join('');$('#phg').hidden=!photoFiles.length};
  const add=F=>{const L=[...F],P=L.filter(isPic);if(!P.length)return void(L.length&&toast('That is not a photo.'));const room=PHOTOS-photoFiles.length;photoFiles.push(...P.slice(0,room));if(P.length>room)toast(`Up to ${PHOTOS} photos can be read together.`);$('#phw').textContent='';draw()};
  photoView.add=add;if($('#ph1'))$('#ph1').onclick=()=>$('#ph3').click();$('#ph2').onclick=()=>$('#ph4').click();$('#ph3').onchange=$('#ph4').onchange=e=>{add(e.target.files);e.target.value=''};
  $('#php').onclick=e=>{const n=e.target.dataset.n;if(n!=null){photoFiles.splice(+n,1);draw()}};
  $('#phr').onclick=guard(async()=>{const sheet=$('#phs'),F=[...photoFiles],keepThem=$('#phk').checked,B=$$('button,input',sheet);photoView.busy=true;B.forEach(b=>b.disabled=true);
    const say=(t,p)=>{const e=$('#phw');if(e)e.innerHTML=`${esc(t)}…<progress max="1" ${p==null?'':`value="${p}"`}></progress>`};say('Getting ready');
    try{const o=await readPhotos(F,say);if(sheet.isConnected)await openRead(F,o,keepThem)}finally{photoView.busy=false;if(sheet.isConnected){B.forEach(b=>b.disabled=false);$('#phw').textContent=''}}});
  if(files.length)add(files)}
/* photos dropped on the list or on that screen, or pasted there */
const photoSpot=()=>(atHome()||view==='photo')&&!$('#dlg').open&&!photoView.busy,gotPhotos=guard(async F=>{if(view==='photo')return photoView.add(F);if(await named())photoView(F)});
document.addEventListener('dragover',e=>{if(e.dataTransfer?.types.includes('Files')&&photoSpot()){e.preventDefault();$('#phd')?.classList.add('over')}});document.addEventListener('dragleave',e=>{if(!e.relatedTarget)$('#phd')?.classList.remove('over')});
document.addEventListener('drop',e=>{if(!e.dataTransfer?.types.includes('Files')||!photoSpot())return;e.preventDefault();$('#phd')?.classList.remove('over');gotPhotos([...e.dataTransfer.files])});
document.addEventListener('paste',e=>{const F=[...(e.clipboardData?.files||[])].filter(isPic);if(F.length&&photoSpot()){e.preventDefault();gotPhotos(F)}});

/* beside the recipe while it is checked */
const besideBox=r=>{const b=BESIDE.get(r);return b?`<section class="phb" aria-label="The photo"><div class="row"><b class="grow">The photo</b>${b.how==='here'&&canRead()?'<button id="pht" title="Not right? Your family’s server can read it again">Try the server</button>':''}<button id="phx">Hide</button></div><div class="phi">${b.urls.map((u,n)=>`<img src="${u}" alt="Photo ${n+1} of the recipe" title="Press to make it larger or smaller">`).join('')}</div></section>`:''};
function wireBeside(r){const b=BESIDE.get(r);if(!b||!$('.phb'))return;$('#phx').onclick=()=>{BESIDE.delete(r);b.urls.forEach(u=>URL.revokeObjectURL(u));write()};$('.phi').onclick=e=>{if(e.target.tagName==='IMG')e.currentTarget.classList.toggle('large')};
  if($('#pht'))$('#pht').onclick=guard(async e=>{const B=e.target;B.disabled=true;try{const g=await readThere(b.files,t=>{B.textContent=t+'…'});if(!g)throw Error('The server found no recipe in that photo.');if(cur!==r||view!=='write')return;
      const K=['title','servings','time','author','notes','ingredients','steps','unsure'],was=structuredClone(Object.fromEntries(K.map(k=>[k,r[k]])));for(const k of K)if(g[k]?.length&&!(k==='title'&&g[k]==='Untitled recipe'))r[k]=g[k];r.unsure=photoSays({r:g});Post.plain(r);b.how='server';touch();write();
      toast('Read again by your family’s server.','Undo',()=>{Object.assign(r,was);b.how='here';touch();if(cur===r&&view==='write')write()})}finally{if(B.isConnected){B.disabled=false;B.textContent='Try the server'}}})}
