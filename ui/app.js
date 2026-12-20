'use strict';
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
const paths={radar:"M12 12 21 3M19 7a9 9 0 1 1-5-4M16 12a4 4 0 1 1-4-4",
chart:"M3 3v18h18M8 16v-6m5 6V5m5 11v-4",info:"M12 11v6m0-10v.3M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0",
sliders:"M3 5h4m4 0h10M3 12h10m4 0h4M3 19h5m4 0h9M7 3h4v4H7zM13 10h4v4h-4zM8 17h4v4H8z",
play:"M6 4v16l14-8Z",pause:"M7 4v16M17 4v16",reset:"M3 11a9 9 0 1 1 2 7M3 4v7h7",
flame:"M12 2c5 4 0 7 5 9l2-4c7 17-17 20-15 6l4-6v6c6-4 3-8 4-11Z",
drone:"M5 5l14 14M5 19 19 5M8 5a3 3 0 1 1-6 0 3 3 0 1 1 6 0M22 5a3 3 0 1 1-6 0 3 3 0 1 1 6 0M8 19a3 3 0 1 1-6 0 3 3 0 1 1 6 0M22 19a3 3 0 1 1-6 0 3 3 0 1 1 6 0"};
function icon(name){return '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[name]+'"/></svg>'}
$$('[data-icon]').forEach(x=>x.innerHTML=icon(x.dataset.icon));
const embedded=window.parent!==window;
function post(type,fields={}){parent.postMessage({isStreamlitMessage:true,type:'streamlit:'+type,...fields},'*')}
let lib,run,id,idx=0,layer='fire',page='live',tab='fleet',playing=false,timer,speed=1,busy=false,ready=false;
const labels=['Gerçekleşen yangın','Toplam tespit','İHA ile tespit','Henüz tespitsiz','Toplam tespit (%)','Sansürlü tespit gecikmesi (dk)','Tespitte aktif alan (km²)','Etkilenen alan (km²)','Yüksek risk gözetim yaşı (dk)','Enerji (eşdeğer dk)','Uçuş (km)','Hava sahası ihlali','Zorunlu iniş','Dış kaynaklı tespit'];
const modes={idle:'Beklemede',fly:'Hedefe uçuş',scan:'Tarama',return:'Üsse dönüş',verify:'Alarm kontrolü',charge:'Şarj',hold:'Yerde bekleme',grounded:'Zorunlu iniş'};
const num=(v,n=1)=>v==null||v===''||!Number.isFinite(+v)?'—':(+v).toLocaleString('tr-TR',{maximumFractionDigits:n,minimumFractionDigits:n});
const pad=n=>String(n).padStart(2,'0'), cell=c=>c<0?'—':Math.floor(c/10)+', '+c%10;
const clock=t=>pad(Math.floor(t/60+run.hour)%24)+':'+pad(t%60);
const name=m=>lib.methods[m], frame=r=>r.frames[idx], last=()=>run.runs[0].frames.length-1;
const timeNow=()=>idx===last()?1440:idx*run.dt;
const heading=i=>'<span class="sideTag '+(i?'orange':'')+'">'+(i?'B':'A')+'</span> '+name(run.runs[i].method);
function table(headers,rows){return '<div class="scroll"><table><thead><tr>'+headers.map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr class="'+(row[0]==='NÖBET'?'best':'')+'">'+row.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'}
function kpis(pairs){return '<div class="kpis">'+pairs.map(([label,v,c])=>'<div><b style="color:'+(c||'inherit')+'">'+v+'</b><span>'+label+'</span></div>').join('')+'</div>'}
const glossary={
 seed:'Aynı senaryonun tekrar üretilebilmesini sağlayan başlangıç değeri.',
 risk_sigma:'Simülasyondaki risk tahmininin hata düzeyi.',
 planning_sigma:'Algoritmaya dışarıdan verilen belirsizlik tahmini. Gerçek hata planlayıcıya verilmez.',
 external_rate:'İHA dışındaki kaynaklardan gerçekleşen yangın tespiti.',
 'Gözetim yaşı':'Bir bölgenin son kontrolünden beri geçen süre.',
 'Sansürlü tespit gecikmesi':'Tespit edilemeyen yangınlarda gözlem sonuna kadar geçen zamanı da hesaba katan gecikme ölçüsü.',
 'Güven aralığı':'Hesaplanan farkın istatistiksel belirsizliğini gösteren aralık.',
 'Yüzde puan':'İki yüzde değeri arasındaki mutlak fark.'
};
function benchmark(){
 $('#terms').innerHTML=Object.entries(glossary).map(([k,v])=>`<dt>${lib.fields[k]?.[4]||k}</dt><dd>${v}</dd>`).join('');
 const stat=(policy,metric)=>lib.adaptive_statistics.find(r=>+r.sigma===1&&r.policy===policy&&r.metric===metric);
 const base=stat('fixed','total_share'), current=stat('adaptive_nobet','total_share');
 if(!base||!current){$('#benchmark').textContent='Adaptif arşiv yüklenemedi.';return}
 const delay=m=>+stat(m,'mean_delay_censored_min').mean;
 const diff=current.mean-base.mean;
 const bar=r=>`<div class="share"><span>${name(r.policy)}</span><meter min="0" max="100" value="${r.mean}"></meter><b>%${num(r.mean,2)}</b></div>`;
 $('#benchmark').innerHTML=`<div class="eyebrow">ADAPTİF ARŞİV · CANLI AYARLARDAN BAĞIMSIZ</div>
 <h2>${current.n} Bağımsız Senaryonun Ortalama Sonuçları</h2>
 <p>3 İHA · 100 km² sentetik orman · 24 saat · σ = 1 · Toplam tespit oranı (İHA + dış kaynak)</p>
 ${bar(base)}${bar(current)}
 <p>Mutlak fark <b>+${num(diff,2)} yüzde puan</b> · Göreli artış <b>≈ %${num(100*diff/base.mean)}</b> · Sansürlü tespit gecikmesinde azalma <b>${num(delay('fixed')-delay('adaptive_nobet'),2)} dk</b> · NÖBET ile tespit edilemeyen <b>%${num(100-current.mean,2)}</b></p>`;
}
function controls(){
 benchmark();
 for(let k of ['left','right']) $('#'+k).innerHTML=Object.entries(lib.methods).map(([m,t])=>'<option value="'+m+'">'+t+'</option>').join('');
 $('#fields').innerHTML=Object.entries(lib.fields).map(([k,[v,min,max,step,title]])=>'<label title="'+(glossary[k]||'')+'">'+title+(k==='seed'?'':'<output id="val_'+k+'"></output>')+'<input required id="'+k+'" type="'+(k==='seed'?'number':'range')+'" min="'+min+'" max="'+max+'" step="'+step+'"></label>').join('');
 $('#maps').innerHTML=[0,1].map(i=>'<article class="mapCard"><div class="mapTitle"></div><div class="mapbox"><canvas aria-label="Gözetim haritası '+(i+1)+'"></canvas><div hidden class="hint"></div></div><div class="counts"></div></article>').join('');
 $$('.mapbox canvas').forEach((el,i)=>{
   el.onpointermove=e=>{let [w,h]=el.grid, x=Math.floor((e.offsetX-24)/w),y=Math.floor((e.offsetY-18)/h),c=y*10+x;
    let tip=el.nextElementSibling;tip.hidden=x<0||x>=10||y<0||y>=10;
    if(!tip.hidden) tip.textContent='Hücre '+cell(c)+' · Risk payı %'+num(run.risk[c]*100,3)+' · Yaş '+frame(run.runs[i]).age[c]+' dk'};
   el.onpointerleave=()=>el.nextElementSibling.hidden=true;
 });
 $('#setup').oninput=()=>{updateValues();$('#status').textContent='Değişiklikler yeni koşuda uygulanır.'};
 $('#setup').onsubmit=async e=>{
  e.preventDefault();if(busy)return;
  let params=Object.fromEntries(Object.keys(lib.defaults).map(k=>[k,k in lib.fields?Number($('#'+k).value):$('#'+k).value]));
  if(params.left===params.right){$('#status').textContent='İki farklı görev yöntemi seçin.';return}
  pause();busy=true;$('#start').disabled=true;$('#status').textContent='Ortak senaryo hesaplanıyor…';
  let req={id:Date.now().toString(),params};
  if(embedded) post('setComponentValue',{value:req,dataType:'json'});
  else try{let r=await fetch('/run',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(req)});accept(await r.json())}catch(err){failure(err)}
 };
 $('#toggle').onclick=()=>playing?pause():play();
 $('#reset').onclick=()=>{pause();idx=0;render()};
 $('#timeline').oninput=e=>{idx=+e.target.value;pause()};
 $('#speed').onclick=()=>{speed=speed===16?1:speed*2;$('#speed').textContent=speed+'×'};
 $$('[data-layer]').forEach(b=>b.onclick=()=>{layer=b.dataset.layer;mark('[data-layer]',b);render()});
 $$('[data-tab]').forEach(b=>b.onclick=()=>{tab=b.dataset.tab;mark('[data-tab]',b);details()});
 $$('[data-page]').forEach(b=>b.onclick=()=>{
    pause();page=b.dataset.page;mark('[data-page]',b);$$('main>section').forEach(s=>s.hidden=s.id!==page);
    if(page==='live')render();else if(page==='science'&&!$('#science').innerHTML)science();
    else if(page==='about')about();
    window.scrollTo(0,0);
 });
}
function mark(sel,b){$$(sel).forEach(x=>x.classList.toggle('sel',x===b))}
function updateValues(){for(let k of Object.keys(lib.fields))if(k!=='seed')$('#val_'+k).value=num($('#'+k).value,k==='external_rate'?4:(k==='risk_sigma'||k==='planning_sigma')?1:0)}
function failure(e){busy=false;$('#start').disabled=false;$('#status').textContent='Hesaplanamadı. '+e}
function accept(f){
 if(f.error){failure(f.error);return}
 if(f.id===id)return;
 clearInterval(timer);playing=false;id=f.id;run=f.result;busy=false;$('#start').disabled=false;$('#status').textContent='';
 for(let [k,v] of Object.entries(run.params))$('#'+k).value=v;
 updateValues();$('#timeline').max=last();
 let p=run.params;
 $('#params').textContent=p.n_drones+' İHA   ·   '+p.wind_kmh+' km/sa rüzgâr   ·   σ '+num(p.risk_sigma)+' / varsayılan σ '+num(p.planning_sigma)+'   ·   Tohum '+p.seed+'   ·   Ortak senaryo';
 idx=id==='initial'?Math.round(720/run.dt):0;
 terrain=[];render();if(id!=='initial'&&page==='live')play();
}
function play(){if(idx===last())idx=0;playing=true;render();clearInterval(timer);
 timer=setInterval(()=>{idx=Math.min(last(),idx+speed);if(idx===last())pause();else render()},220)}
function pause(){clearInterval(timer);playing=false;if(run&&page==='live')render()}
let terrain=[];
const palette=['#163d32','#215540','#337558','#699353','#abaa4a','#d69942','#e47537','#cf4535'];
function path(ctx,pts,color,width=1){ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();for(let p of pts)ctx.lineTo(...p);ctx.stroke()}
function forest(ctx,w,h){
 let seed=17;const rand=()=>((seed=seed*16807%2147483647)/2147483647);
 for(let c=0;c<100;c++){
  let x=c%10*w,y=Math.floor(c/10)*h, fuel=run.fuel[c];
  ctx.fillStyle='hsl('+(149-fuel*12)+' 38% '+(31-fuel*14)+'%)';ctx.fillRect(x,y,w+1,h+1);
  for(let j=0;j<22;j++){
   let a=x+rand()*w,b=y+rand()*h,r=1+rand()*3;
   ctx.fillStyle=rand()<.5?'#092e2380':'#88b26745';
   ctx.beginPath();ctx.moveTo(a,b-r);ctx.lineTo(a+r*.85,b+r);ctx.lineTo(a-r*.85,b+r);ctx.fill()
  }
 }
}
function draw(el,r,i){
 const W=el.clientWidth,H=el.clientHeight;if(!W||!H)return;
 const dpr=Math.min(devicePixelRatio,2),w=(W-36)/10,h=(H-30)/10;
 el.grid=[w,h];if(el.width!==Math.round(W*dpr)||el.height!==Math.round(H*dpr)){el.width=Math.round(W*dpr);el.height=Math.round(H*dpr)}
 let f=frame(r),ctx=el.getContext('2d');ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,W,H);ctx.translate(24,18);
 ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='11px Consolas,monospace';ctx.fillStyle='#9db8a8';
 for(let a=0;a<10;a++){ctx.fillText(a,(a+.5)*w,-9);ctx.fillText(a,-12,(a+.5)*h)}
 if(!terrain[i]||terrain[i].width!==el.width||terrain[i].height!==el.height){
  let t=document.createElement('canvas');t.width=el.width;t.height=el.height;let tc=t.getContext('2d');tc.scale(dpr,dpr);forest(tc,w,h);terrain[i]=t}
 ctx.save();ctx.beginPath();ctx.rect(0,0,w*10,h*10);ctx.clip();
 ctx.drawImage(terrain[i],0,0,W,H);
 const max=Math.max(...run.risk),center=c=>[(c%10+.5)*w,(Math.floor(c/10)+.5)*h];
 for(let c=0;c<100;c++){
   const x=c%10*w,y=Math.floor(c/10)*h;
   if(layer!=='fire'){
     const norm=layer==='risk'?run.risk[c]/max:Math.min(f.age[c]/720,1);
     ctx.fillStyle=palette[Math.min(7,Math.floor(norm*8))];ctx.fillRect(x,y,w+1,h+1);
     if(w>33){ctx.fillStyle='#fff';ctx.font='11px Consolas, monospace';ctx.fillText(layer==='risk'?num(run.risk[c]*100,2):f.age[c],x+w/2,y+h/2)}
   }else if(f.burn.includes(c)||f.fire.includes(c)){
     ctx.fillStyle=f.fire.includes(c)?'#953927':'#493e36';ctx.fillRect(x,y,w+1,h+1)
   }
   if(run.restricted.includes(c)||f.block.includes(c)){
    ctx.save();ctx.beginPath();ctx.rect(x,y,w,h);ctx.clip();let restricted=run.restricted.includes(c);
    ctx.fillStyle=restricted?'#342729e8':'#ffb23b22';ctx.fillRect(x,y,w,h);
    for(let l=-h;l<w;l+=8)path(ctx,[[x+l,y+h],[x+l+h,y]],restricted?'#ed8a86aa':'#ffc964aa',1.6);
    ctx.restore()
   }
   ctx.strokeStyle='#b7ecd533';ctx.lineWidth=.8;ctx.strokeRect(x,y,w,h)
 }
 const base=center(run.station);ctx.fillStyle='#112220';ctx.fillRect(base[0]-12,base[1]-10,24,20);
 ctx.strokeStyle='#f3f3e8';ctx.strokeRect(base[0]-12,base[1]-10,24,20);
 ctx.fillStyle='#fff';ctx.font='bold 10px Segoe UI';ctx.fillText('ÜS',...base);
 const tone=i?'#ffb168':'#91f4cf';
 f.pos.forEach((p,j)=>{
    let pts=r.frames.slice(Math.max(0,idx-12),idx+1).map(fr=>[fr.pos[j][1]*w,fr.pos[j][0]*h]);
    if(idx<12)pts.unshift(base);path(ctx,pts,'#0e241b99',4);path(ctx,pts,tone,1.8);
    if(f.mode[j]==='fly'||f.mode[j]==='return'){ctx.setLineDash([4,4]);path(ctx,[pts.at(-1),center(f.target[j])],tone,1.4);ctx.setLineDash([])}
 });
 for(let c of f.fire){
    const [x,y]=center(c);ctx.save();ctx.translate(x,y);ctx.shadowColor='#ff7529';ctx.shadowBlur=9;
    ctx.fillStyle='#ff743d';ctx.fill(new Path2D('M0 -12 C10 -5 2 -5 7 -2 L9 -6 C18 13 -12 16 -9 -1 L-5 -6 Q-5 2 0 -12'));
    ctx.fillStyle='#fff0a3';ctx.fill(new Path2D('M0 -4 Q-8 9 0 9 Q8 8 0 -4'));ctx.restore();
    if(f.known.includes(c)){ctx.strokeStyle='#ffefad';ctx.lineWidth=2;ctx.beginPath();ctx.arc(x,y,14,0,Math.PI*2);ctx.stroke()}
 }
 ctx.restore();
 const grouped=new Map();
 f.pos.forEach((p,j)=>{const key=p.join('_');if(!grouped.has(key))grouped.set(key,[]);grouped.get(key).push(j)});
 grouped.forEach(ids=>{
    const p=f.pos[ids[0]],x=p[1]*w,y=p[0]*h;
    ctx.save();ctx.translate(x,y);ctx.shadowBlur=5;ctx.shadowColor='#071510';
    ctx.fillStyle='#0c241c';ctx.beginPath();ctx.arc(0,0,13,0,Math.PI*2);ctx.fill();ctx.strokeStyle=tone;ctx.lineWidth=1.5;
    ctx.translate(-10,-10);ctx.scale(.83,.83);ctx.stroke(new Path2D(paths.drone));ctx.restore();
    let label=ids.length>1?ids.length+'×':pad(ids[0]+1);
    ctx.fillStyle=tone;ctx.fillRect(x-10,y+11,20,12);ctx.fillStyle='#0b1a14';ctx.font='bold 10px Consolas';ctx.fillText(label,x,y+17);if(x===base[0]&&y===base[1]){ctx.fillStyle='#10231e';ctx.fillRect(x+13,y-8,20,16);ctx.fillStyle='#fff';ctx.fillText('ÜS',x+23,y)}
 });
}

function render(){
 if(!run||page!=='live')return;
 let tm=timeNow();
 $('#toggle').innerHTML=icon(playing?'pause':'play')+(playing?'Duraklat':idx===last()?'Yeniden':idx?'Devam et':'Oynat');
 $('#timeline').value=idx;$('#time').textContent=clock(tm).replace(':','.');$('#day').textContent=tm+run.hour*60>=1440?'2. gün':'1. gün';
 $('#elapsed').innerHTML='<small>Geçen simülasyon süresi</small>'+Math.floor(tm/60)+' saat '+(tm%60?tm%60+' dk ':'')+'/ 24 saat';
 $$('.mapCard').forEach((card,i)=>{
   const r=run.runs[i],f=frame(r),v=f.values;
   card.querySelector('.mapTitle').innerHTML=heading(i)+'<small><em class="dot"></em>'+(playing?'Oynatılıyor':idx===last()?'Tamamlandı':idx?'Duraklatıldı':'Hazır')+'</small>';
   draw(card.querySelector('canvas'),r,i);
   card.querySelector('.counts').innerHTML=kpis([['Gerçekleşen yangın',v[0]],['İHA ile tespit',v[2]],['Dış kaynaklı tespit',v[1]-v[2]],['Toplam tespit',v[1],'#a2e3bc'],['Tespit edilemeyen',v[3],'#ffad70'],['Toplam tespit oranı',v[4]===null?'—':'%'+num(v[4],2)]]);
 });
 const sw=(c,text)=>'<span><b class="swatch" style="background:'+c+'"></b>'+text+'</span>';
 $('#legend').innerHTML=(layer==='fire'?sw('#337558','Orman')+sw('#704f40','Yanmış'):'<span>'+(layer==='age'?'Yaş · 0':'Risk payı · %0')+'<b style="width:68px;height:10px;background:linear-gradient(90deg,'+palette.join(',')+')"></b>'+(layer==='age'?'720+ dk':'%'+num(100*Math.max(...run.risk),2))+'</span>')+
 '<span class="orange">'+icon('flame')+'Aktif</span><span>◎ Tespit edilmiş</span>'+sw('repeating-linear-gradient(135deg,#4c3030 0 3px,#e9897a 3px 5px)','Yasak')+sw('repeating-linear-gradient(135deg,#604832 0 3px,#fec662 3px 5px)','Müdahale')+'<span>'+icon('drone')+'İHA · × adet</span><span>ÜS · '+cell(run.station)+'</span><span>━ İz &nbsp; ┄ Hedef</span>';
 details()
}
function download(items,title,type){
 const keys=Object.keys(items[0]);
 const quote=x=>'"'+String(x??'').replaceAll('"','""')+'"';
 const csv='\ufeff'+[keys.map(quote).join(','),...items.map(o=>keys.map(k=>quote(o[k])).join(','))].join('\r\n');
 const url=URL.createObjectURL(new Blob([type==='csv'?csv:JSON.stringify(items,null,2)],{type:type==='csv'?'text/csv;charset=utf-8':'application/json'}));
 const a=document.createElement('a');a.download='NOBET_'+title+'.'+type;a.href=url;a.click();setTimeout(()=>URL.revokeObjectURL(url),3000)
}
function downloads(el,fn,title){
 el.innerHTML='<button data-format="csv">↓ CSV indir</button><button data-format="json">↓ JSON indir</button>';
 el.querySelectorAll('button').forEach(b=>b.onclick=()=>download(fn(),title,b.dataset.format))
}
function eventLine(e){
 let drone='İHA-'+pad(e.i+1),txt={
  dispatch:drone+' → Hücre '+cell(e.c)+' · Risk payı %'+num(e.risk*100,3)+' · Yaş '+e.age+' dk · Yol '+num(e.travel)+' dk · Enerji '+num(e.need)+' / '+num(e.bat)+' dk',
  visit:drone+' · Hücre '+cell(e.c)+' tarandı.',hold:drone+' · Hava sahası kısıtı, yerde bekleme.',
  return:drone+' · Üsse dönüş.',alarm:drone+' · Yanlış alarm doğrulaması.',
  energy_error:drone+' · Enerji planlama hatası.',ign:'Yangın #'+e.id+' · Hücre '+cell(e.c)+' · Ateşleme (izleyici bilgisi).',
  uav:'Yangın #'+e.id+' · İHA tespiti · Aktif alan '+e.area+' km²',external:'Yangın #'+e.id+' · Dış tespit · Aktif alan '+e.area+' km²',
  burning:'Hücre '+cell(e.c)+' zaten yanıyor. Ateşleme engellendi.',spent:'Hücre '+cell(e.c)+' önceden yanmış. Ateşleme engellendi.'
 };
 return '<div class="entry"><time>'+clock(e.t)+'</time>'+txt[e.kind]+'</div>'
}
function performanceValues(r){
 const v=frame(r).values;
 return [...v,v[1]-v[2]];
}
function details(){
 const el=$('#content'),now=timeNow();
 if(tab==='metrics'){
   el.innerHTML=table(['Geçerli koşu',...run.runs.map(r=>name(r.method))],labels.map((l,j)=>[l,...run.runs.map(r=>num(performanceValues(r)[j],j<4||j>10?0:2))]))+
   '<p>Gecikme, henüz tespit edilmeyenler için ateşlemeden izlenen ana kadar hesaplanır. Son karede 24 saatlik gözlem sonu kullanılır. Aktif alan yalnız tespit edilmiş olaylara aittir. Gözetim yaşı üst %20 gerçek risk kümesinin zaman ortalamasıdır. — hesaplanamadı.</p><div class="actions"></div>';
   downloads(el.querySelector('.actions'),()=>run.runs.map(r=>({yöntem:name(r.method),...run.params,dakika:timeNow(),...Object.fromEntries(labels.map((k,j)=>[k,performanceValues(r)[j]]))})),'senaryo');
   return
 }
 if(tab==='decisions'){
   let r=run.runs.find(r=>r.method==='adaptive_nobet')||run.runs.find(r=>r.method==='hazard_age');
   const adapt=r?.method==='adaptive_nobet';
   let choices=r?.entries.filter(e=>e.kind==='dispatch'&&e.t<=now).reverse()||[];
   let x=choices[0];
   el.innerHTML='<h3>'+(adapt?'NÖBET 2.0 · Öncelik = Uyarlanmış risk × Gözetim yaşı':'Risk ve Gözetim Yaşı · Öncelik = Tahmini tehlike × Gözetim yaşı')+'</h3>'+(adapt?'<p>Uyarlanmış risk = w × tahmini risk + (1−w) / 100; w = 1 / (1 + varsayılan σ²). Gerçek hata ve planlayıcının varsayımı ayrı ayarlanabilir; gerçek yangınlar bilinmez.</p>':'')+'<p>Uygun hücreler, önceliğin yol ve tarama süreleri toplamına bölünmesiyle sıralanır. Tahmini tehlike, toplam risk içindeki paydır. Yasak güzergâhlar, dolu hedefler ve üsse dönüş enerjisi yetersiz görevler elenir.</p>'+
   (!r?'<p>NÖBET kararlarını incelemek için iki yöntemden birini NÖBET seçerek yeni bir koşu başlatın.</p>':!x?'<p>Henüz görev atanmadı.</p>':'<p class="orange"><strong>'+clock(x.t)+' · İHA-'+pad(x.i+1)+' → Hücre '+cell(x.c)+'</strong> · %'+num(100*x.effective_risk,3)+' × '+x.age+' dk / ('+num(x.travel,2)+' + '+run.scan+' dk) · Skor '+num(1000*x.effective_risk*x.age/(x.travel+run.scan),3)+' (ölçek ×1000). Dönüş ve '+run.reserve+' dk rezerv dahil '+num(x.need)+' dk gerekli, '+num(x.bat)+' dk mevcut. '+(x.age===0?'Başlangıçta yaşlar sıfırsa eşit puanlar hücre sırasıyla çözülür.':'')+'</p><div class="scroll">'+choices.map(eventLine).join('')+'</div>');
   return
 }
 const scrolls=Array.from(el.querySelectorAll('.scroll'),s=>s.scrollTop);
 el.innerHTML='<div class="twocol">'+run.runs.map((r,i)=>{
  const f=frame(r);
  const rows=f.bat.map((b,j)=>{
    let pct=100*b/run.params.endurance_min;
    return '<div class="fleet"><b>İHA-'+pad(j+1)+'</b><div>%'+num(pct,0)+'<div class="battery"><div style="width:'+pct+'%;background:'+(pct<25?'#f7984b':'#7bd5a7')+'"></div></div></div><span>'+modes[f.mode[j]]+'</span><span>'+cell(f.target[j])+'</span></div>'
  }).join('');
  return '<div><div class="fleetTitle">'+heading(i)+'</div>'+(tab==='fleet'?'<div class="fleet muted"><span>Kimlik</span><span>Batarya</span><span>Görev</span><span>Hedef</span></div>'+rows:'<div class="scroll">'+r.entries.filter(e=>e.t<=now).reverse().map(eventLine).join('')+'</div>')+'</div>'
 }).join('')+'</div>';
 el.querySelectorAll('.scroll').forEach((x,i)=>x.scrollTop=scrolls[i]||0)
}
function science(){
 const data=lib.statistics, configs=lib.configurations, a=lib.all_runs;
 const list=Object.entries(lib.methods).filter(([m])=>m!=='adaptive_nobet');
 const cols={total_share:'Tespit %',missed_share:'Tespitsiz %',uav_share:'İHA %',mean_delay_censored_min:'Gecikme (dk)',mean_area_at_detection:'Aktif km²',mean_age_top20_min:'Yaş (dk)'};
 const stats=list.map(([m,n])=>[n,...Object.keys(cols).map(k=>{let x=data.find(r=>r.metric===k&&r.method===m);return num(x.mean,2)+' ± '+num(x.half,2)})]);
 const figTitles=['Tespit gecikmesi','Tespit kaynakları','Tespitte aktif alan','Gözetim yaşı','Filo büyüklüğü','Risk tahmin hatası','Karşılaştırmalı harita','Gözetim yaşı haritası','Risk hatasının etkisi','Tespiti etkileyen koşullar'];
 const options=(items)=>items.map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('');
 const met=k=>({main:'Ana deney',main_30:'Ana deney · ilk 30 tohum',battery:'Batarya 60 dk',charge:'Şarj 30 dk',sensor:'Kusursuz algılama',airspace:'Kısıtlar kapalı (tanı)'})[k]||
 (k.startsWith('sigma')?'Risk σ = '+num(k.split('_')[1]):k.startsWith('ext')?'Dış tespit '+num(k.split('_')[1],4):k.split('_')[1]+' İHA');
 const pairKeys=[...new Set(lib.paired.map(x=>x.experiment))];
 const change=['drones_12','battery','charge','sensor','airspace','ext_0.0','ext_0.0001','ext_0.002','sigma_3.0'].map(k=>{
   let r=lib.effects.find(x=>x.experiment===k);return [met(k),r.n,num(r.mean,2),num(r.low,2),num(r.high,2)]
 });
 $('#science').innerHTML='<div class="eyebrow">ARAŞTIRMA ARŞİVİ · SENTETİK VERİ</div><h1>Temel deney arşivi</h1><p class="muted">Arşiv sonuçları geçerli simülasyon ayarlarından bağımsızdır.</p><br>'+
 kpis([['Temel koşu',num(a.length,0)],['Yapılandırma',configs.length],['Ana deney tohumu',configs[0].seeds],['Ana deney koşusu',lib.main.length]])+
 '<div class="card"><h2>Ana deney · 3 İHA, σ = 1</h2><p>Ortalama ± %95 güven aralığı yarı genişliği · Tohumlar eşit ağırlıklı.</p>'+table(['Yöntem',...Object.values(cols)],stats)+
 '<p>Tespit olmayan '+lib.main.filter(x=>!x.mean_area_at_detection).length+' koşuda alan tanımsız. Gecikmede tespitsiz yangınlar gözlem sonuna kadar sayılır.</p><div class="actions"><select id="exportSet" aria-label="İndirilecek veri"><option value="main">Ana deney</option><option value="all_runs">Tüm temel koşular</option><option value="configurations">Yapılandırmalar</option><option value="statistics">Ana istatistikler</option><option value="paired">Tespit farkları</option></select><div class="actions" style="margin:0" id="downloads"></div></div></div>'+
 '<div class="card"><h2>Bilimsel grafikler</h2><div class="actions"><select aria-label="Grafik" id="chart">'+options(Object.keys(lib.figures).map((k,i)=>[k,figTitles[i]]))+'</select></div><p>Temel algoritma = Risk ve Gözetim Yaşı (hazard_age). Adaptif yöntem bu deneylere dahil değildir.</p><img id="plot" alt=""></div>'+
 '<div class="card"><h2>Temel algoritma hangi koşullarda önde?</h2><p>Toplam tespit oranında temel algoritma eksi diğer yöntem. Eşleştirilmiş %95 güven aralığı sıfırı kapsıyorsa fark belirsizdir.</p><div class="actions"><select id="condition" aria-label="Deney koşulu">'+options(pairKeys.map(k=>[k,met(k)]))+'</select></div><div id="comparison"></div></div>'+
 '<div class="card"><h2>Tek parametre değiştiğinde</h2><p>Temel algoritmanın aynı tohumlardaki ana koşuya göre toplam tespit farkı. Farklar yüzde puan cinsindendir.</p>'+table(['Senaryo','Tohum','Fark','Alt sınır','Üst sınır'],change)+'<p>Tam kör noktada dış tespit sıfırdır. Kısıtların kaldırılması yalnızca simülasyon içinde yapılan bir tanı deneyidir. Çoklu karşılaştırma düzeltmesi uygulanmadı.</p></div>';
 const newer=lib.adaptive_statistics||[];
 if(newer.length){
   const sigmas=[0,.5,1,2,3];
   const policies=['fixed','risk_interval','age_only','hazard_age','adaptive_nobet'];
   const rows=sigmas.map(s=>[num(s,1),...policies.map(m=>num(newer.find(r=>+r.sigma===s&&r.policy===m&&r.metric==='total_share')?.mean,2))]);
   const pairs=(lib.adaptive_paired||[]).filter(r=>r.candidate==='adaptive_nobet'&&r.baseline==='hazard_age'&&r.metric==='total_share').map(r=>[num(r.sigma,1),num(r.mean,2),num(r.low,2)+' / '+num(r.high,2),num(r.win_pct,1),+r.low>0?'Adaptif lehine':+r.high<0?'Temel algoritma lehine':'Belirsiz']);
   $('#science').insertAdjacentHTML('afterbegin','<div class="card"><h2>Adaptif deney arşivi · Bağımsız doğrulama</h2><p>100 yeni tohum (10000–10099), 5 risk-hatası değeri. Aynı 3 İHA, aynı fizik, aynı dışsal ateşleme adayları. İlk arşivden ayrıdır. Planlayıcıya hata tahmini verildiği varsayılır.</p>'+table(['σ',...policies.map(name)],rows)+'<h3>Adaptif NÖBET − temel algoritma farkı (yüzde puan)</h3>'+table(['σ','Fark','%95 GA','Kazanma %','Sonuç'],pairs)+'<p>Temel algoritma = Risk ve Gözetim Yaşı (hazard_age) · Adaptif NÖBET = NÖBET – Adaptif Gözetim (adaptive_nobet)</p>'+(lib.adaptive_figure?'<img alt="Risk hatası ve tespit oranı" src="data:image/png;base64,'+lib.adaptive_figure+'">':'')+'</div>');
 }
 $('#science').insertAdjacentHTML('afterbegin',`<h1>Deneyler ve analiz</h1><p>Temel arşiv · ${num(a.length,0)} koşu &nbsp; | &nbsp; Adaptif arşiv · ${num(lib.adaptive_count,0)} koşu &nbsp; | &nbsp; Toplam · ${num(a.length+lib.adaptive_count,0)} koşu</p>
 <p>Arşivlerin senaryoları farklıdır. Karşılaştırmaları her arşivin kendi içinde yapın. Güven aralığı farkın istatistiksel belirsizliğini gösterir. Yüzde puan iki oran arasındaki mutlak farktır.</p>`);
 const chart=$('#chart');chart.onchange=()=>{$('#plot').alt=chart.selectedOptions[0].text;$('#plot').src='data:image/png;base64,'+lib.figures[chart.value]};chart.onchange();
 const condition=$('#condition');condition.onchange=()=>{$('#comparison').innerHTML=table(['Diğer yöntem','n','Puan farkı','%95 GA','Temel algoritma kazanma %','Avantaj'],lib.paired.filter(x=>x.experiment===condition.value).map(r=>[name(r.reference),r.n,num(r.mean,2),num(r.low,2)+' / '+num(r.high,2),num(r.win_pct),+r.low>0?'Temel algoritma':+r.high<0?name(r.reference):'Belirsiz']))};condition.onchange();
 downloads($('#downloads'),()=>lib[$('#exportSet').value],'deney')
}
function about(){
 $('#about').innerHTML=`<div class="hero"><span class="eyebrow">TEAM404 · Burdur Aerothon · Havacılık Teknolojileri</span>
 <h1>NÖBET – Orman Yangınlarının Erken Tespiti İçin Adaptif İHA Gözetim ve Görev Planlama Sistemi</h1>
 <h2>Daha akıllı gözetim, daha erken tespit.</h2><p>Hiranur Doğan ve Rüveyda Başboğa</p></div>
 <div class="card"><h2>Amaç ve çalışma biçimi</h2>
 <p>NÖBET, mevcut İHA filosunun görevlerini daha verimli planlayarak orman yangınlarının erken fark edilmesine yardımcı olmayı amaçlar. Sistem yangın söndürmez.</p>
 <ol><li>Tahmini yangın riskini değerlendirir.</li><li>Her bölgenin son kontrolünden beri geçen süreyi hesaplar.</li>
 <li>Dışarıdan verilen belirsizlik tahmini arttıkça riskin ağırlığını azaltır. Gerçek hatayı ve yangın konumlarını önceden bilmez.</li>
 <li>Uçuş ve tarama sürelerini, bataryayı, dönüş rezervini ve hava sahası kısıtlarını değerlendirir.</li><li>Uygun gözetim hedefini seçer.</li></ol></div>
 <div class="twocol"><div class="card"><h2>Bilimsel sınırlılıklar</h2>
 <p>Veriler sentetiktir. Saha doğrulaması yapılmadı. Risk belirsizliği katsayısı gerçek saha verileriyle henüz kalibre edilmedi.</p>
 <p>Her hücre 1 km² olduğundan küçük yangınlar hassas biçimde modellenemez. Sınırlı filo, batarya ve şarj süreleri kesintisiz gözetimi engeller. Tüm yangınların tespiti garanti edilmez.</p>
 <p>NÖBET adaptif sezgisel bir görev planlama algoritmasıdır. Eğitilmiş bir makine öğrenmesi modeli kullanılmaz.</p></div>
 <div class="card"><h2>Gelecekteki hedefler</h2><ul><li>Risk tahminini gerçek yangın kayıtlarıyla kalibre etmek</li>
 <li>Mevcut İHA filolarıyla entegrasyon sağlamak</li><li>Termal kamera, uydu ve gözetleme kuleleriyle birlikte çalışmak</li>
 <li>Orman modelinin çözünürlüğünü artırmak</li><li>Burdur ve Akdeniz bölgesinde kontrollü saha pilotu yapmak</li></ul></div></div>`;
}
function mount(args){
 if(!ready){lib=args.dataset;controls();$('#loading').hidden=true;$('main').hidden=false;ready=true}
 if(args.flight.id!==id)accept(args.flight)
}
window.addEventListener('resize',()=>{if(ready&&page==='live')render()});
if(embedded){
 window.addEventListener('message',e=>{if(e.source===parent&&e.data.type==='streamlit:render')mount(e.data.args)});
 new ResizeObserver(()=>post('setFrameHeight',{height:Math.ceil(document.body.getBoundingClientRect().height)+4})).observe(document.body);
 post('componentReady',{apiVersion:1});
}else fetch('/data').then(r=>r.json()).then(mount).catch(e=>$('#loading').textContent='Veri yüklenemedi. '+e);
