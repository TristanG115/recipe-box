/* What is in a recipe: protein, carbohydrates, fat, vitamins and minerals.
   The weights come from the same estimate as the calories. What is in 100 grams of each food comes from the USDA: for common foods from nutrients.json, and for others through the family's server, which keeps every answer. */
/* number at the USDA, name, unit, and the Daily Value on food labels in the United States (FDA, for adults and children from 4 years) */
const NUTR=[['203','Protein','g',50,'main'],['205','Carbohydrates','g',275,'main'],['204','Fat','g',78,'main'],
 ['291','Fiber','g',28,'more'],['269','Sugar','g',0,'more'],['606','Saturated fat','g',20,'more'],['601','Cholesterol','mg',300,'more'],['307','Sodium','mg',2300,'more'],
 ['320','Vitamin A','µg',900,'vit'],['404','Vitamin B1 (thiamin)','mg',1.2,'vit'],['405','Vitamin B2 (riboflavin)','mg',1.3,'vit'],['406','Vitamin B3 (niacin)','mg',16,'vit'],['410','Vitamin B5','mg',5,'vit'],['415','Vitamin B6','mg',1.7,'vit'],['435','Vitamin B9 (folate)','µg',400,'vit'],['418','Vitamin B12','µg',2.4,'vit'],['401','Vitamin C','mg',90,'vit'],['328','Vitamin D','µg',20,'vit'],['323','Vitamin E','mg',15,'vit'],['430','Vitamin K','µg',120,'vit'],
 ['301','Calcium','mg',1300,'min'],['303','Iron','mg',18,'min'],['304','Magnesium','mg',420,'min'],['305','Phosphorus','mg',1250,'min'],['306','Potassium','mg',4700,'min'],['309','Zinc','mg',11,'min'],['312','Copper','mg',.9,'min'],['315','Manganese','mg',2.3,'min'],['317','Selenium','µg',55,'min']];
const KCAL='208',ELSE={269:['269.3'],435:['417'],291:['293']};
const inFood=(n,k)=>n[k]??(ELSE[k]||[]).map(x=>n[x]).find(x=>x!=null);
const amt=v=>v>=100?Math.round(v).toLocaleString('en-US'):v>=10?String(Math.round(v)):v>=1?String(Math.round(v*10)/10):v>0&&v<.01?'less than 0.01':String(Math.round(v*100)/100);
/* what the USDA says about each of these foods. Common ones come with the app. Any other is asked for once, and then kept on this device too. */
let OWN;const ownFacts=()=>OWN||=fetch('nutrients.json').then(r=>r.json()).then(d=>q=>{const L=d.foods[q];return L?{name:q,n:Object.fromEntries(d.keys.map((k,i)=>[k,L[i]]).filter(([,v])=>v!=null))}:null}).catch(e=>{OWN=null;throw e});
async function factsOf(F){const key=f=>f.q+'|'+Math.round(f.kcal),all={},own=await ownFacts(),mine=f=>own(f.q)||own(f.base),want=opt('lookup')?[...new Map(F.filter(f=>!mine(f)).map(f=>[key(f),{q:f.q,kcal:f.kcal}])).values()]:[];let wait=false;
  const get=async L=>{for(let n=0;L.length&&n<12;n++){const d=await api('nutrition',{foods:L.slice(0,40)});Object.assign(all,d.facts);const rest=L.filter(f=>!(key(f) in all));if(d.wait||rest.length===L.length){wait=wait||rest.length>0;return}L=rest}};
  try{await get(want)}catch(e){if(want.length&&!F.some(mine))throw e;wait=true}        // what is known is better than nothing
  // a brand or another word for it that the USDA does not have: the ordinary name instead
  const again=wait?[]:F.filter(f=>all[key(f)]===null&&f.base&&f.base!==f.q).map(f=>({q:f.base,kcal:f.kcal}));if(again.length)await get([...new Map(again.map(f=>[key(f),f])).values()]);
  return{of:f=>mine(f)||all[key(f)]||(f.base?all[key({...f,q:f.base})]:null)||null,wait}}
/* all of it added up, for the whole recipe */
async function nutritionOf(r){const c=await api('calories',{recipe:{title:r.title,servings:r.servings,ingredients:r.ingredients,steps:[],cal:r.cal||{}}}),rows=c.rows,weighed=rows.filter(x=>x.g!=null&&x.foods.length),facts=weighed.length?await factsOf(weighed.flatMap(x=>x.foods)):{of:()=>null,wait:false},sum={},left=[];
  for(const x of rows){const L=x.g==null?[]:x.foods.map(facts.of).filter(Boolean);if(!L.length){if(x.by!=='you'||x.kcal)left.push(x.key);continue}for(const f of L)for(const[k]of NUTR){const v=inFood(f.n,k);if(v!=null)sum[k]=(sum[k]||0)+v*x.g/100/L.length}}
  if(c.any)sum[KCAL]=c.total;const typed=/^\d+(\.\d+)?$/.test(r.calories||'')?+r.calories:null;if(typed!=null)sum[KCAL]=typed*(c.n||1);
  return{sum,n:c.n,unit:c.unit,left,rows:rows.length,known:rows.length-left.length,wait:facts.wait}}
const NUTS=new Map,nutSoon=r=>{const k=sigOf(r)+'|'+(r.calories||'')+opt('lookup');if(!NUTS.has(k))NUTS.set(k,nutritionOf(r).then(x=>{if(x.wait)NUTS.delete(k);return x},e=>{NUTS.delete(k);throw e}));return NUTS.get(k)};
const part=(s,by)=>Object.fromEntries(Object.entries(s).map(([k,v])=>[k,v*by])),macros=s=>[s[KCAL]!=null&&`${nice(s[KCAL])} calories`,...[['203','protein'],['205','carbs'],['204','fat']].map(([k,n])=>s[k]!=null&&`${amt(s[k])} g ${n}`)].filter(Boolean);
/* a table like the one on a package */
function nutTable(s){const row=([k,n,u,dv])=>{if(s[k]==null)return'';const p=dv?Math.round(s[k]/dv*100):null;return`<tr><th scope="row">${n}</th><td>${amt(s[k])} ${u}</td><td>${p==null?'':p+'%'}</td></tr>`},group=(g,t)=>{const h=NUTR.filter(x=>x[4]===g).map(row).join('');return h?`<tbody>${t?`<tr class="ng"><th colspan="3">${t}</th></tr>`:''}${h}</tbody>`:''};
  return`<table class="nut"><thead><tr><th>${s[KCAL]!=null?`<b>${nice(s[KCAL])}</b> calories`:''}</th><td></td><td>Of a day</td></tr></thead>${group('main')}${group('more')}${group('vit','Vitamins')}${group('min','Minerals')}</table>`}
const nutNote=x=>`${x.wait?'<p class="note">Some foods are still being looked up. Try again in a little while.</p>':''}${x.left.length?`<p class="hint">Not counted: ${esc(x.left.slice(0,12).join(', '))}${x.left.length>12?', and more':''}. The real numbers are higher.</p>`:''}`;
const NUTSAY='An estimate from raw ingredients, not medical advice. The percentages are of the Daily Values on food labels. Food facts: U.S. Department of Agriculture, FoodData Central.';
const nutDialog=guard(async r=>{const D=dialog('<h2>Nutrition</h2><p>Looking up what is in it…</p><progress></progress>');let x;try{x=await nutSoon(r)}catch(e){D.close();throw e}if(!D.open)return;const each=x.n>0,show=one=>{const s=one?part(x.sum,1/x.n):x.sum;$('#nt1').innerHTML=Object.keys(s).length?nutTable(s):'<p>There is not enough to go on yet. Add ingredients with amounts.</p>';$$('#nt0 button').forEach(b=>b.classList.toggle('on',(b.dataset.w==='1')===one))};
  dialog(`<h2>Nutrition</h2><p>${esc(r.title||'')}</p>${each?`<span class="seg" id="nt0"><button data-w="1">One ${esc(x.unit)}</button><button data-w="">All of it</button></span>`:'<p class="hint">Fill in how much it makes to see one serving.</p>'}<div id="nt1"></div>${nutNote(x)}<p class="hint">${NUTSAY}</p>${foot('<span class="grow"></span><button class="go big" id="ntx">Close</button>')}`);
  show(each);if(each)$('#nt0').onclick=e=>{const w=e.target.dataset.w;if(w!=null)show(!!w)};$('#ntx').onclick=()=>D.close()});
/* on the recipe itself */
const nutCard=r=>opt('calories')&&!r.hide?.cal&&r.ingredients.some(i=>i.item&&i.amount)?'<div class="nutc" id="nuc"><button id="nu1">Nutrition</button><p class="hint" id="nu3"></p></div>':'';
function nutWire(r){if(!$('#nuc'))return;$('#nu1').onclick=()=>nutDialog(r);nutSoon(r).then(x=>{const e=$('#nu3');if(!e||cur!==r)return;const L=macros(x.n?part(x.sum,1/x.n):x.sum).slice(1);if(L.length)e.textContent=`${L.join(', ')} ${x.n?'per '+x.unit:'in all'}`}).catch(()=>{})}
