/* ---- how much to make: half, double, any other size, or as much as there is of one thing ---- */
const isSize=m=>MULTS.some(x=>x[0]===m),sizeBtns=m=>MULTS.map(([v,n])=>`<button data-m="${v}" class="${m===v?'on':''}">${n}</button>`).join('')+`<button data-m="other" class="${isSize(m)?'':'on'}" aria-label="${isSize(m)?'Another size':esc(sizeSaid(m))+' Change the size'}">${isSize(m)?'Other':esc(showNum(m))+'×'}</button>`;
const pickSize=(e,r,m,set)=>{const v=e.target.closest('[data-m]')?.dataset.m;if(!v)return;if(v!=='other')return set(+v);sizeDialog(r,m,set)};
/* "1/3 of the recipe." */
const sizeSaid=m=>m<1?`${showNum(m)} of the recipe.`:`${showNum(m)} times the recipe.`;
/* spoons and cups can stand in for each other, and so can weights. Counted in teaspoons and grams. */
const SPOONS={teaspoon:1,tablespoon:3,'fluid ounce':6,cup:48,stick:24,pint:96,quart:192,gallon:768,milliliter:.2029,liter:202.9},WEIGHTS={gram:1,ounce:28.35,pound:453.6,kilogram:1000};
const kindOf=u=>u in SPOONS?SPOONS:u in WEIGHTS?WEIGHTS:null,near=(x,L)=>L.reduce((a,b)=>Math.abs(b-x)<Math.abs(a-x)?b:a);
const FR=[0,1/8,1/4,1/3,1/2,2/3,3/4,1],toFr=x=>x<1/16?x:Math.floor(x)+near(x-Math.floor(x),FR);
/* an amount that a kitchen can measure: 0.37 cup is 6 tablespoons */
function measured(amount,unit,m){const n=parseNum(String(amount||''));if(isNaN(n))return{amount:String(amount||'').split(/\s*-\s*/).map(p=>{const k=parseNum(p);return isNaN(k)?p:showNum(toFr(k*m))}).join('-'),unit};const x=n*m,say=(v,u)=>({amount:showNum(v),unit:u});
  if(unit==='gram'||unit==='milliliter')return say(x>=20?Math.round(x):Math.max(.5,Math.round(x*2)/2),unit);if(!(unit in SPOONS)||/pint|quart|gallon|liter|stick|ounce/.test(unit))return say(toFr(x),unit);
  const t=x*SPOONS[unit],c=t/48,cup=toFr(c);if(c>=.24&&(c%1<.02||c%1>.98||Math.abs(cup-c)/c<.03&&![1/8].includes(+(cup%1).toFixed(3))))return say(cup,'cup');if(t>=2.8&&c<1)return say(Math.max(1,Math.round(t/3*2)/2),'tablespoon');if(c>=1)return say(toFr(c),'cup');return say(Math.max(1/8,near(t,[1/8,1/4,1/2,3/4,1,1.25,1.5,1.75,2,2.25,2.5,2.75,3])),'teaspoon')}
/* the number of cookies or servings, if the recipe has one */
const yieldOf=r=>{const m=String(r.servings||'').match(/^(\D*)(\d+(?:\.\d+)?)(?!\s*[\/\d-])(.*)$/s);return m?{n:+m[2],what:(m[3].trim()||'servings').replace(/\s+/g,' ')}:null};
const yieldFor=(y,m)=>{const x=y.n*m;return x>=4||Number.isInteger(+x.toFixed(6))?String(Math.max(1,Math.round(x))):showNum(toFr(x))};
/* things that come whole, and would have to be split */
const splits=(r,m)=>r.ingredients.filter(i=>/\beggs?\b/i.test(i.item)&&!i.unit&&!isNaN(parseNum(String(i.amount||'')))).map(i=>parseNum(i.amount)*m).filter(x=>Math.abs(x-Math.round(x))>.04);
function sizeDialog(r,m,set){const L=r.ingredients.filter(i=>i.item&&parseNum(String(i.amount||''))>0),y=yieldOf(r);let now=m;
  const D=dialog(`<h2>How much do you want to make?</h2><label class="szl"><span>${y?'Make':'Make it'}</span><input id="zy" autocomplete="off" aria-label="${y?'How many '+esc(y.what):'How many times the recipe'}"><span>${y?esc(y.what):'times the recipe'}</span></label>
  ${L.length?`<p class="szo">Or use what you have</p><div class="szl"><span>I have</span><input id="zh" autocomplete="off" placeholder="1" aria-label="How much you have"><select id="zu" aria-label="Measure"></select><select id="zi" aria-label="Of what">${L.map((i,n)=>`<option value="${n}">${esc(cap(toBuy(i.item)))}</option>`).join('')}</select></div>`:''}<p id="zs" role="status"></p>${foot('<button id="zx">Cancel</button><button class="go big" id="zk">Use this size</button>')}`);
  const read=e=>parseNum(e.value.replace(',','.').replace(/½/g,' 1/2').replace(/¼/g,' 1/4').replace(/¾/g,' 3/4').replace(/⅓/g,' 1/3').replace(/⅔/g,' 2/3').trim()),ok=()=>now>0&&now<=50,
  units=()=>{const u=L[$('#zi').value].unit||'',K=kindOf(u),A=K?Object.keys(K).filter(k=>k===u||(K===SPOONS?['teaspoon','tablespoon','cup','milliliter',...(/butter/i.test(L[$('#zi').value].item)?['stick']:[])]:Object.keys(K)).includes(k)):[u];$('#zu').innerHTML=A.map(k=>`<option value="${esc(k)}"${k===u?' selected':''}>${esc(k)}</option>`).join('');$('#zu').hidden=!u},
  tell=()=>{const e=$('#zs');$('#zk').disabled=!ok();if(!ok()){e.textContent=now>50?'That is more than 50 times the recipe.':'Type a number, such as 12 or 1/2.';return}const s=splits(r,now);e.innerHTML=`<b>${now===1?'The whole recipe.':esc(sizeSaid(now))}</b>${y?` Makes ${esc(yieldFor(y,now))} ${esc(y.what)}.`:''}${s.length?`<br>It needs ${esc(showNum(toFr(s[0])))} eggs. Beat one, and use part of it.`:''}`},
  byYield=()=>{const v=read($('#zy'));now=isNaN(v)?0:y?v/y.n:v;tell()},byHave=()=>{const i=L[$('#zi').value],v=read($('#zh')),u=i.unit||'',K=kindOf(u);if(isNaN(v)&&!$('#zh').value.trim())return;now=isNaN(v)?0:v*(K?K[$('#zu').value]/K[u]:1)/parseNum(i.amount);if(ok())$('#zy').value=y?yieldFor(y,now):showNum(now);tell()};
  $('#zy').value=y?yieldFor(y,m):showNum(m);$('#zy').oninput=()=>{if($('#zh'))$('#zh').value='';byYield()};if(L.length){units();$('#zh').oninput=$('#zu').onchange=byHave;$('#zi').onchange=()=>{units();byHave()}}tell();
  $('#zx').onclick=()=>D.close();const go=()=>{if(!ok())return;const k=MULTS.find(x=>Math.abs(x[0]-now)<.004);D.close();set(k?k[0]:+now.toFixed(5))};$('#zk').onclick=go;$$('input',D).forEach(i=>i.onkeydown=e=>{if(e.key==='Enter')go()});(L.length&&!isPhone()?$('#zy'):$('#zk')).focus()}
