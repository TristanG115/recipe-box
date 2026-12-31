/* Builds the printed page: styles, sizes, fitting, splitting onto extra pages, and marking ingredients. */
const FONTS={Arial:'Arial,"Liberation Sans",sans-serif',Garamond:'"EB Garamond",Garamond,serif','Slab':'"Zilla Slab",serif',Typewriter:'"Courier Prime",monospace',Handwriting:'"Patrick Hand",cursive','Easy to read':'Hyper,Verdana,sans-serif','Brush':'"Caveat Brush",cursive','Tall and skinny':'"Amatic SC",cursive','Neat pen':'Kalam,cursive','Bubbly':'"Fuzzy Bubbles",cursive','Crayon':'Gaegu,cursive','Old cursive':'"Homemade Apple",cursive'};
const G='#3f5a1f';
const picUrl=id=>typeof webApi==='function'?webApi.pic(id):'/pictures/'+id+'.jpg';
const STYLES={
 classic:{name:'Classic',layout:3,cls:'',t:{font:'Arial',size:2.3,color:G,bold:1,align:'center'},i:{font:'Garamond',size:1.12,color:G,italic:1},d:{font:'Arial',size:1,color:'#111111'},mark:G,ing:30,gap:1.15,ig:.12},
 cookbook:{name:'Cookbook',layout:2,cls:'count',t:{font:'Garamond',size:2.9,color:'#7a1f2b',align:'left'},i:{font:'Garamond',size:1.12,color:'#222222'},d:{font:'Garamond',size:1.12,color:'#222222'},mark:'#7a1f2b',ing:33,gap:.7,ig:.25},
 card:{name:'Recipe card',layout:2,cls:'lines',t:{font:'Typewriter',size:1.7,color:'#1b2a4a',bold:1,align:'left'},i:{font:'Typewriter',size:.98,color:'#1b2a4a'},d:{font:'Typewriter',size:.98,color:'#1b2a4a'},mark:'#b3261e',ing:38,gap:.6,ig:.15},
 large:{name:'Large print',layout:2,cls:'box count',t:{font:'Easy to read',size:1.9,color:'#000000',bold:1,align:'left'},i:{font:'Easy to read',size:1,color:'#000000',bold:1},d:{font:'Easy to read',size:1,color:'#000000'},mark:'#8a1c14',ing:38,gap:.7,ig:.35,boost:1.45},
 gingham:{name:'Picnic',layout:2,cls:'picnic count',t:{font:'Slab',size:2.6,color:'#b3261e',bold:1,align:'center'},i:{font:'Slab',size:1.08,color:'#222222'},d:{font:'Slab',size:1.08,color:'#222222'},mark:'#b3261e',ing:34,gap:.7,ig:.25,top:.3},
 hand:{name:'Handwritten',layout:1,cls:'lines',t:{font:'Handwriting',size:2.4,color:'#24408e',align:'left'},i:{font:'Handwriting',size:1.2,color:'#24408e'},d:{font:'Handwriting',size:1.2,color:'#24408e'},mark:'#b3261e',ing:40,gap:.8,ig:.1},
 /* the homemade ones, with drawings from art.js. pad: room for the drawings on a full page, in inches: top, sides, bottom */
 scrap:{name:'Scrapbook',art:'scrap',layout:2,cls:'art scrap',t:{font:'Brush',size:3.1,color:'#c2413f',align:'left'},i:{font:'Neat pen',size:1.02,color:'#4a3428'},d:{font:'Neat pen',size:1.02,color:'#33261d'},mark:'#c2413f',ing:36,gap:.8,ig:.12,pad:[.85,.85,1],side:1.5},
 garden:{name:'Garden',art:'garden',layout:2,cls:'art garden',t:{font:'Tall and skinny',size:4.2,color:'#5d7a45',bold:1,align:'center'},i:{font:'Crayon',size:1.14,color:'#4b5a3c',bold:1},d:{font:'Crayon',size:1.14,color:'#333b2b'},mark:'#cf6f7c',ing:35,gap:.8,ig:.05,pad:[.7,.8,1.35],side:1.2,both:1},
 kitchen:{name:'Old recipe card',art:'kitchen',layout:2,cls:'art kitchen',t:{font:'Old cursive',size:2,color:'#2b3f63',align:'left'},i:{font:'Neat pen',size:1.04,color:'#2b3f63'},d:{font:'Neat pen',size:1.04,color:'#2b3f63'},mark:'#b8433f',ing:36,gap:.8,ig:.05,pad:[.45,.6,.6],side:1.35,head:1.05},
 berry:{name:'Strawberry',art:'berry',layout:2,cls:'art berry',t:{font:'Bubbly',size:2.5,color:'#d9534f',bold:1,align:'left'},i:{font:'Bubbly',size:.96,color:'#7a4038',bold:1},d:{font:'Bubbly',size:.96,color:'#4a3430'},mark:'#d9534f',ing:36,gap:.7,ig:.2,pad:[1.15,1.02,1.1],side:1.1},
 baking:{name:'Baking day',art:'baking',layout:2,cls:'art baking',t:{font:'Brush',size:3,color:'#35557a',align:'left'},i:{font:'Crayon',size:1.14,color:'#35557a',bold:1},d:{font:'Crayon',size:1.14,color:'#27323f'},mark:'#c65a4e',ing:35,gap:.7,ig:.08,pad:[1.05,1.08,1.05],side:1.1},
 stitch:{name:'Cross-stitch',art:'stitch',layout:2,cls:'art stitch',t:{font:'Slab',size:2.3,color:'#b8433f',bold:1,align:'center'},i:{font:'Slab',size:1.06,color:'#41618f',bold:1},d:{font:'Slab',size:1.06,color:'#3b3426'},mark:'#b8433f',ing:34,gap:.7,ig:.2,pad:[.62,.85,1.5],side:1.1,both:1,head:.75}};
/* homemade ones first, then the simple ones */
const styleGroups=f=>[['Yours',Object.entries(STYLES).filter(([,s])=>s.my&&!s.my.from)],['From your families',Object.entries(STYLES).filter(([,s])=>s.my?.from)],['Homemade',Object.entries(STYLES).filter(([,s])=>s.art&&!s.my)],['Simple',Object.entries(STYLES).filter(([,s])=>!s.art)]].filter(([,L])=>L.length).map(([n,L])=>`<h3 class="sgh">${n}</h3><div class="styles">${L.map(([k,s])=>f(k,s)).join('')}</div>`).join('');
const HOMEMADE=Object.keys(STYLES).filter(k=>STYLES[k].art);
const SIZES={letter:{name:'Full page',w:8.5,h:11,m:.75,base:12.5,min:9},half:{name:'Half page',w:5.5,h:8.5,m:.45,base:11.5,min:8.5},card46:{name:'4 × 6 card',w:6,h:4,m:.25,base:10.5,min:7.5},card35:{name:'3 × 5 card',w:5,h:3,m:.2,base:10,min:7},custom:{name:'Other size'}};
const PL={each:'each',pinch:'pinches',dash:'dashes',bunch:'bunches',box:'boxes'};
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function num(a){let m=String(a).split('-').pop().trim().match(/^(?:(\d+)\s+)?(\d+)\/(\d+)$/);return m?(+m[1]||0)+m[2]/m[3]:parseFloat(a)||0}
function unitText(u,a){return !u?'':!UNITS.includes(u)&&(/[^\x00-\x7f]|\.$/.test(u)||Lang.knows(u)||typeof Reader==='object'&&Reader.FSET.has(u.toLowerCase()))?u:num(a)>1?(PL[u]||(/s$/.test(u)?u:u+'s')):u}
const qty=i=>[i.amount,unitText(i.unit,i.amount)].filter(Boolean).join(' ');
const ingText=i=>[qty(i),i.item].filter(Boolean).join(' ');

/* --- amounts for half, double and triple --- */
const MULTS=[[.5,'Half'],[1,'Regular'],[2,'Double'],[3,'Triple']];
function parseNum(s){s=s.trim();const m=s.match(/^(?:(\d+)\s+)?(\d+)\/(\d+)$/);return m?(+m[1]||0)+m[2]/m[3]:/^\d*\.?\d+$/.test(s)?+s:NaN}
function showNum(x){const w=Math.floor(x+1e-9),f=x-w;if(f<.02)return String(w);if(f>.98)return String(w+1);
  for(const d of[2,3,4,6,8,16])for(let n=1;n<d;n++)if(Math.abs(f-n/d)<.008)return(w?w+' ':'')+n+'/'+d;return String(Math.round(x*100)/100)}
const times=(s,m)=>{const p=String(s).split(/\s*-\s*/).map(parseNum);return p.some(isNaN)||!s?s:p.map(x=>showNum(x*m)).join('-')};
function batch(r,m){if(m===1)return r;const y=String(r.servings||'').match(/^(\D*)(\d[\d\s\/.]*(?:-\s*\d+)?)(.*)$/s);
  return{...r,batch:{.5:'Half batch.',2:'Double batch.',3:'Triple batch.'}[m]||cap(sizeSaid(m)),servings:!isSize(m)&&yieldOf(r)?String(r.servings).replace(/\d+(?:\.\d+)?/,yieldFor(yieldOf(r),m)):y?y[1]+times(y[2].trim(),m)+(/^\s/.test(y[3])||!y[3]?'':' ')+y[3]:r.servings,ingredients:r.ingredients.map(i=>({...i,...(isSize(m)?{amount:times(i.amount,m)}:measured(i.amount,i.unit,m))}))}}
function historyText(r){const o=[];if(r.author)o.push('Recipe by '+r.author+(r.made?', '+r.made:''));else if(r.made)o.push('First made '+r.made);
  const e=(r.editors||[]).filter(x=>x.name);if(e.length)o.push('Changed by '+e.map(x=>x.name+(x.date&&e.length<5?` (${x.date})`:'')).join(', '));else if(r.updated)o.push('Last changed '+r.updated);return o.length?o.join('. ')+'.':''}
const mineSize=k=>k.size==='custom'&&typeof opt==='function'?opt('papers').find(p=>p.w===(+k.w||5)&&p.h===(+k.h||7)):undefined;
function yieldText(s){s=String(s).replace(/^(serves|makes|yields?:?)\s+/i,'').trim();const m=s.match(/^([\d\s\-–to]+?)\s*(servings?|people|persons?)?$/i);return m?'Serves '+m[1].trim():'Makes '+s}

/* --- which ingredients does each step mention? --- */
const FLUFF=new Set('a an of the and or with cold hot warm cool large small medium fresh dried ground chopped minced diced sliced melted softened packed sifted peeled grated shredded finely coarsely white all purpose all-purpose unsalted salted boneless skinless extra virgin plain whole ripe frozen beaten cooked uncooked double single optional'.split(' '));
const stem=w=>w.toLowerCase().replace(/ies$/,'y').replace(/([^s])s$/,'$1').replace(/(tomato|potato)e$/,'$1');
/* "Frosting:" is a heading in the list, not something to buy or measure */
const isHead=i=>!i.amount&&!i.unit&&/:\s*$/.test(i.item||''),numOf=(L,n)=>L.slice(0,n+1).filter(x=>!isHead(x)).length,nameOf=i=>i.item.replace(/^\s*\([^)]*\)\s*/,'').replace(/\s*\(.*/,'')||i.item;
const LETTER='[\\w\\u00c0-\\u024f\\u0400-\\u04ff]';
function phrases(items){
  const out=[],heads={};let part=0;
  items.forEach((it,n)=>{
    if(isHead(it))return void part++;const at=part;
    const s=(it.item||'').toLowerCase().replace(/\(.*?\)|\(.*$/g,' ').split(/,| -- | - /)[0].replace(/\d+[:\d]*/g,' ').trim();if(!s)return;
    const w=s.split(/[^\p{L}\p{M}'’\/-]+/u).filter(Boolean),core=w.filter(x=>!FLUFF.has(x));if(!core.length)core.push(...w);if(!core.length)return;
    const set=new Set([w.join(' '),core.join(' ')]);
    if(core.length>2)set.add(core.slice(-2).join(' '));
    const h=core.at(-1).split('/');h.forEach(x=>set.add(x));
    set.forEach(p=>{if(p.length>2){out.push({p,n,part:at});(heads[stem(p)]??=new Map).set(n,at)}})});
  // "sugar" alone is unclear when there are both white and brown sugar, unless one is for the cake and the other for the frosting
  return out.filter(o=>new Set(heads[stem(o.p)].values()).size===heads[stem(o.p)].size||items[o.n].item.toLowerCase().trim()===o.p).sort((a,b)=>b.p.length-a.p.length)}
function find(text,ph){
  const hits=[];
  for(const {p,n} of ph){
    const re=new RegExp('(?<!'+LETTER+')'+p.split(' ').map((w,i,a)=>i<a.length-1?w.replace(/[/\-]/g,'\\$&'):stem(w).replace(/[/\-]/g,'\\$&').replace(/y$/,'(?:y|ies)')+'(?:es|s)?').join('\\s+')+'(?!'+LETTER+')','gi');
    for(const m of text.matchAll(re)){const a=m.index,b=a+m[0].length;if(!hits.some(h=>a<h.b&&b>h.a))hits.push({a,b,n,p})}}
  // the same thing in two parts of a recipe: the part the rest of the step is about
  const same=h=>ph.filter(o=>stem(o.p)===stem(h.p)),votes={};for(const h of hits){const s=same(h);if(s.length===1)votes[s[0].part]=(votes[s[0].part]||0)+1}
  for(const h of hits){const s=same(h);if(s.length>1)h.n=s.reduce((x,y)=>(votes[y.part]||0)>(votes[x.part]||0)?y:x).n}
  return hits.sort((x,y)=>x.a-y.a)}
const usesAll=t=>/\b(all|remaining|rest of(?: the)?|dry|wet)\s+(?:of\s+)?(?:the\s+)?(?:other\s+)?ingredients\b/i.test(t);
function markStep(text,ph,items,seen,k){
  let o='',at=0;for(const h of find(text,ph)){const q=k.amounts&&!seen.has(h.n)?qty(items[h.n]):'';seen.add(h.n);
    const w=esc(text.slice(h.a,h.b));o+=esc(text.slice(at,h.a))+`<mark${q&&q!=='1 each'?` data-a="${esc(q)}"`:''}>${k.nums?`<span data-num="${numOf(items,h.n)}">${w}</span>`:w}</mark>`;at=h.b}
  return o+esc(text.slice(at))}

/* --- look --- */
const defLook=()=>({style:'classic',size:'letter',marks:false,nums:false,amounts:false,cut:true,t:{},i:{},d:{}});
function dims(k){if(k.size!=='custom')return SIZES[k.size]||SIZES.letter;
  const w=Math.min(11,Math.max(2.5,+k.w||5)),h=Math.min(17,Math.max(2,+k.h||7)),a=Math.sqrt(w*h);return{w,h,m:Math.min(.75,a*.075),base:a>8?12.5:a>5.5?11.5:10.5,min:a>8?9:a>5.5?8.5:7.5}}
function css(k,pt){const s=STYLES[k.style]||STYLES.classic,z=dims(k),v={},m=k.margin??z.m;
  const small=z.w<7,q=z.w/8.5,pad=s.pad&&[Math.min(1,q*1.05)*s.pad[0],Math.min(1,q*1.05)*s.pad[1],Math.min(1,q*(z.h<5?.85:1.05))*s.pad[2]];
  for(const [p,a] of [['t','t'],['i','i'],['d','d']]){const c={...s[p],...k[p]};
    let f=(c.size||1)*(k[p].scale||1);if(p==='t'&&small)f=1+(f-1)*.62;
    v[`--${a}f`]=FONTS[c.font]||FONTS.Arial;v[`--${a}s`]=f+'em';v[`--${a}c`]=c.color;v[`--${a}w`]=c.bold?700:400;v[`--${a}i`]=c.italic?'italic':'normal'}
  v['--ta']=k.t.align||s.t.align;if(v['--ta']==='left')v['--tr']='right';v['--mc']=k.mark||s.mark;v['--ig']=(k.space??1)*s.ig*(small?.5:1)+'em';v['--sg']=(k.space??1)*(small?.55:1)+'em';v['--cg']=s.gap*(small?.7:1)*1.6+'em';v['--bg']=k.bg||'#fff';
  if(s.art){v['--side']=(s.side||0)*Math.min(1,q)+'in';v['--head']=(s.head||0)*Math.min(1,q)+'in';if(k.bg)v['--bg']=k.bg}
  return{pad,style:Object.entries(v).map(([a,b])=>`${a}:${b.replace?b.replace(/"/g,"'"):b}`).join(';')+`;width:${z.w}in;height:${z.h}in;font-size:${pt}pt`,m,top:(s.top||0)}}
/* part: {ing:[from,to], steps:[from,to], last:bool, first:bool} */
function pageHTML(r,k,pt,part,ctx){
  const s=STYLES[k.style]||STYLES.classic,z=dims(k),c=css(k,pt),ed=ctx.edit?' contenteditable="plaintext-only" spellcheck="false"':'';
  const ings=r.ingredients.slice(...part.ing),steps=r.steps.slice(...part.steps),wide=z.w>=7;
  const nut=part.last&&r.nutrition,note=part.last&&r.notes,side=nut&&s.layout===3&&wide;
  const seen=new Set;r.steps.slice(0,part.steps[0]).forEach(t=>find(t,ctx.ph).forEach(h=>seen.add(h.n)));
  const fix=h=>ctx.edit||!r.tongue?h:Lang.whole(h),il=ings.length?`<div class="il">${ings.map((x,n)=>`<div data-k="i${part.ing[0]+n}"${isHead(x)?' class="ihd"':''}${ed}>${k.nums&&!isHead(x)?`<span data-num="${numOf(r.ingredients,part.ing[0]+n)}">${esc(fix(ingText(x)))}</span>`:esc(fix(ingText(x)))}</div>`).join('')}</div>`:'';
  const dl=`<div><div class="dl" style="--from:${part.steps[0]}">${steps.map((x,n)=>`<div data-k="d${part.steps[0]+n}"${ed}>${k.marks||k.nums||k.amounts?fix(markStep(x,ctx.ph,r.ingredients,seen,k)):esc(fix(x))}</div>`).join('')}</div>${note?`<div class="nt" data-k="n"${ed}>${esc(r.notes)}</div>`:''}</div>`;
  const iw=k.ing??s.ing,twoCol=s.layout>1&&il&&(steps.length||note);
  const g=twoCol?(side?`${iw*.8}fr ${(100-iw)*.75}fr 23fr`:`minmax(0,${iw}fr) minmax(0,${100-iw}fr)`):'minmax(0,1fr)';
  const nu=nut?`<div class="nu${side?'':' full'}" data-k="u"${ed}>${esc(r.nutrition)}</div>`:'';
  const px=part.first?(r.pics||[]).filter(p=>p.print):[],ph=Math.min(z.h*.42,z.h*.24*(k.pic||1)),pics=px.length?`<div class="px" style="height:${ph}in">${px.map(p=>`<img src="${picUrl(p.id)}" alt="" style="max-width:${(100-2*(px.length-1))/px.length}%">`).join('')}</div>`:'';
  const by=part.last&&!r.hide?.pics?(r.pics||[]).filter(p=>p.print&&p.by).map(p=>`Photo: ${p.by}.`).join(' '):'',hs0=part.last&&(r.book||typeof opt!=='function'||opt('printHistory'))?r.abroad?[r.author,r.made].filter(Boolean).join(', '):historyText(r):'',hs=[hs0,by].filter(Boolean).join(' ');
  return `<div class="pg ${s.cls}${k.marks?' clr':''}"${r.tongue||''} style="${esc(c.style)}">${s.art?sheet(z.w*100,z.h*100,paint(s,z.w*100,z.h*100,r,{first:part.first})):''}<div class="in" style="inset:${c.pad?`${c.pad[0]+(k.margin!=null?k.margin-z.m:0)}in ${c.pad[1]+(k.margin!=null?k.margin-z.m:0)}in ${c.pad[2]}in`:`${c.m+c.top}in ${c.m}in ${c.m}in`}"><h1 class="pt"${part.first?` data-k="t"${ed}`:' style="font-size:1.25em"'}>${esc(r.title||'Untitled recipe')}${part.first?'':r.abroad?' …':', continued'}</h1>${part.first&&(r.servings||r.time||r.batch||r.calt)?`<div class="srv">${esc([r.batch,r.servings&&(r.abroad?r.servings:yieldText(r.servings))+(r.time||r.calt?'.':''),r.time&&(r.abroad?'':'Takes ')+r.time+(r.servings||r.calt?'.':''),r.calt&&r.calt+(r.servings||r.time?'.':'')].filter(Boolean).join(' '))}</div>`:''}${part.first&&r.intro?`<div class="nt bt" data-k="b"${ed}>${esc(r.intro)}</div>`:''}${pics}<div class="bd" style="grid-template-columns:${g}">${il}${!twoCol&&il&&steps.length?'<div style="height:.7em"></div>':''}${steps.length||note?dl:''}${nu}</div>${hs?`<div class="hs">${esc(hs)}</div>`:''}</div></div>`}
let bench;
function fits(h){if(!bench){bench=document.createElement('div');bench.style.cssText='position:absolute;left:-9999px;top:0;visibility:hidden';document.body.append(bench)}
  bench.innerHTML=h;const e=bench.querySelector('.in');return e.scrollHeight<=e.clientHeight+1&&e.scrollWidth<=e.clientWidth+1}
function layout(r,k,edit){
  const s=STYLES[k.style]||STYLES.classic,z=dims(k),ctx={edit,ph:phrases(r.ingredients)};
  if(typeof calText==='function'&&shows('cal',{...r,show:r.show||{},hide:r.hide||{},editors:r.editors||[]}))r={...r,calt:calText(r)};
  if(r.hide){const h=r.hide;r={...r,...(h.intro&&{intro:''}),...(h.servings&&{servings:''}),...(h.time&&{time:''}),...(h.notes&&{notes:''}),...(h.nutrition&&{nutrition:''}),...(h.pics&&{pics:[]}),...(h.from&&{author:'',made:'',updated:'',editors:[]})}}
  r={...r,ingredients:r.ingredients.filter(x=>x.item||x.amount),steps:r.steps.filter(x=>x.trim())};ctx.ph=phrases(r.ingredients);
  r.abroad=Lang.foreign(r);r.tongue=Lang.attr(r);
  const I=r.ingredients.length,S=r.steps.length,one={ing:[0,I],steps:[0,S],first:true,last:true};
  const max=z.base*(s.boost||(s.art&&z.w>=7?1.2:1)),min=z.min*(s.boost?1.2:1);let pt=k.pt;
  if(!pt){ if(fits(pageHTML(r,k,max,one,ctx)))pt=max;
    else if(fits(pageHTML(r,k,min,one,ctx))){let a=min,b=max;for(let n=0;n<7;n++){const m=(a+b)/2;fits(pageHTML(r,k,m,one,ctx))?a=m:b=m}pt=a}
    else pt=(min+max)/2 }
  if(fits(pageHTML(r,k,pt,one,ctx)))return{pt,pages:[pageHTML(r,k,pt,one,ctx)],over:false};
  const pages=[];let i=0,d=0,over=false;
  while((i<I||d<S||!pages.length||pages.pending)&&pages.length<30){
    pages.pending=false;const first=!pages.length;let ni=I,nd=S,last=true;
    const mk=()=>pageHTML(r,k,pt,{ing:[i,ni],steps:[d,nd],first,last},ctx);
    if(!fits(mk())){last=false;while(nd>d&&!fits(mk()))nd--;if(nd===d)while(ni>i+1&&!fits(mk()))ni--;
      if(ni===i&&nd===d&&d<S){nd=d+1;over=true}                      // one step longer than a whole page
      else if(!fits(mk()))over=true;
      if(ni===I&&nd===S)pages.pending=true}
    pages.push(mk());i=ni;d=nd;if(last)break}
  return{pt,pages:[...pages],over}}
/* sheets that go to the printer */
function sheets(r,k,edit){const L=layout(r,k,edit),z=dims(k);
  if(k.cut&&z.w<=7.9&&z.h<=10.2&&k.size!=='letter'){const per=Math.max(1,Math.floor(10.2/(z.h+.08)))*Math.max(1,Math.floor(8.3/(z.w+.04))),o=[];
    for(let n=0;n<L.pages.length;n+=per)o.push(`<div class="sheetp" style="width:8.5in;height:11in">${L.pages.slice(n,n+per).join('')}</div>`);return{...L,w:8.5,h:11,sheets:o}}
  return{...L,w:z.w,h:z.h,sheets:L.pages}}
