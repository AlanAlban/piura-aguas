// Vista «Región»: se descarga solo al abrirla. No toca el modelo ni los paneles de la ciudad.
// Datos: region.json (quebradas, vías y pueblos, fijo), reportes.json (daños de la prensa), la rama "region" (riesgo y titulares) y el Observatorio Río Piura.
self.REGION=(()=>{
const RAW='https://raw.githubusercontent.com/AlanAlban/piura-aguas/region/vivo.json',OB='https://observatoriopiura.org/data/latest.json',SUT='https://alertasviales.sutran.gob.pe/',H=36e5;
const COL=['#8fa3ad','#f2c200','#f07c12','#d8232a'],NIV=['Bajo','Medio','Alto','Muy alto'],EST=['Sin paso','Con restricción','Activa','Desbordado'],CE=['#d8232a','#e8730c','#7b4a1e','#1f5fa8'];
const BB=[[-81.36,-6.05],[-79.18,-4.05]];
const CSS=`#app.reg>:not(#map):not(#rg),#app.reg #mini,#app.reg #lay,#app.reg #key,#app.reg #av,#app.reg #fx{display:none!important}
#rgH{position:absolute;z-index:4;top:calc(8px + env(safe-area-inset-top));inset-inline:8px;display:grid;grid-template-columns:auto minmax(0,1fr) auto auto;align-items:center;gap:6px;background:var(--bg);border-radius:14px;box-shadow:0 2px 14px #0003;padding:8px}
#rgH h2{margin:0;font-size:18px;text-align:center}#rgH .btn{padding:6px 9px}
#rgP{grid-column:1/-1;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:5px}#rgP button{display:grid;justify-items:center;align-content:start;gap:3px;min-height:64px;padding:6px 2px 4px;text-align:center!important;border:1px solid var(--line);border-radius:10px;background:none;font-size:13.5px;font-weight:500;line-height:1.15;opacity:.55}#rgP button[aria-pressed=true]{opacity:1;background:var(--soft);border-color:var(--mut)}#rgP img{width:22px;height:22px;flex:none}#rgP i{width:16px;height:16px;margin:3px;border-radius:50%;background:linear-gradient(90deg,#f07c12 50%,#d8232a 50%);flex:none}
#app #rgZ{position:absolute;z-index:5;inset:auto 0 0;height:40dvh;transform:none;visibility:visible;border-radius:18px 18px 0 0;padding:0 16px calc(20px + env(safe-area-inset-bottom));background:var(--bg);box-shadow:0 -4px 20px #0004;overflow-y:auto;transition:height .2s}
#rg[data-a=min] #rgZ{height:calc(76px + env(safe-area-inset-bottom));overflow:hidden}#rg[data-a=min] .rgb{visibility:hidden}#rg[data-a=max] #rgZ{height:calc(100dvh - 90px)}
#rgG{position:sticky;top:0;z-index:1;display:block;width:calc(100% + 32px);margin:0 -16px;height:26px;border:0;background:var(--bg);touch-action:none}#rgG:before{content:"";display:block;width:44px;height:5px;border-radius:3px;background:light-dark(#b9c6cc,#4a606c);margin:auto}
#rgS{margin:2px 0 10px}#rgV{border-inline-start:5px solid #d8232a;background:light-dark(#fdebea,#3a1a1b);border-radius:8px;padding:10px 12px;margin:0 0 12px;font-size:15px;line-height:1.4}#rgV b{display:block;font-size:16.5px}#rgV small{display:block;font-size:13.5px;margin-top:4px}#rgZ h2{margin:22px 0 4px}
.rgl{list-style:none;margin:0;padding:0}.rgl button{width:100%;display:grid;grid-template-columns:28px minmax(0,1fr) auto;gap:10px;align-items:start;text-align:start;border:0;border-top:1px solid var(--line);background:none;padding:10px 0;font-size:14.5px;line-height:1.38}.rgl button:hover:not(:disabled){background:var(--soft)}.rgl button:disabled{cursor:default}.rgl b{display:block;font-size:15.5px;font-weight:600}.rgl small{display:block;color:var(--mut);font-size:13.5px}.rgl i{width:14px;height:14px;border-radius:50%;margin:4px 7px}.rgl em{font:600 18px/1.2 var(--fc);text-align:end;white-space:nowrap}.rgl em small{font:400 13.5px var(--f)}
.rgl button.rgt{display:block;text-align:center;font-weight:500;color:var(--ac);min-height:44px;font-size:15px}
.rgs{display:flex;gap:4px;background:var(--soft);border-radius:10px;padding:4px;margin:8px 0}.rgs button{flex:1;border:0;background:none;border-radius:7px;min-height:44px;font-weight:500;font-size:14.5px;padding:2px 4px}.rgs button[aria-pressed=true]{background:var(--bg);box-shadow:0 1px 3px #0003}.rgs button:disabled{opacity:.45;cursor:default}
.rgn{display:flex;gap:16px;font-size:14px;margin:8px 0}.rgn i{display:inline-block;width:12px;height:12px;border-radius:50%;margin-inline-end:6px;vertical-align:-1px}
#rgU{list-style:none;margin:0;padding:0}#rgU li{border-top:1px solid var(--line);padding:9px 0;font-size:14.5px;line-height:1.38}#rgU small{display:block;color:var(--mut);font-size:13.5px}
.rgk{display:inline-block;border-radius:6px;padding:2px 8px;color:#fff;font-weight:600;font-size:14px}
@media(min-width:861px){#rgH{top:12px;inset-inline:12px auto;width:396px}#app #rgZ,#rg[data-a] #rgZ{inset:158px auto 12px 12px;width:396px;height:auto;border-radius:14px;box-shadow:0 2px 14px #0003;padding-top:12px;overflow-y:auto}#rg[data-a] .rgb{visibility:visible}#rgG{display:none}}
@media(prefers-reduced-motion:reduce){#app #rgZ{transition:none}}`;
let c,R,D,V=null,O=null,S={dan:1,act:1,rie:1,rio:1},hz=0,box,ok=false,tm,listo=false,idsC=['pl1','up','upt','cc','pu','pul','pul0'];
const q=s=>box.querySelector(s),dia=f=>{const d=new Date(f+'T12:00:00-05:00');return d.toLocaleDateString('es-PE',{day:'numeric',month:'short',timeZone:'America/Lima'}).replace('.','')},hora=t=>new Date(t).toLocaleTimeString('es-PE',{hour:'2-digit',minute:'2-digit',hour12:false,timeZone:'America/Lima'});
const hace=f=>Math.floor((Date.now()-Date.parse(f+'T00:00:00-05:00'))/864e5),rutaN=r=>!r?'':/^\d{3}/.test(r)?'vía PI-'+r:({'1N':'Panamericana Norte','1NJ':'vía Piura–Olmos','1NK':'vía Piura–Sechura','1NL':'vía Sullana–Suyo','1NR':'vía Tambogrande–Chulucanas–Morropón','02A':'vía La Matanza–Huancabamba','1NT':'vía Paimas–Ayabaca','02':'vía Piura–Paita','1NN':'vía Sullana–Alamor','1NU':'vía Piura–Tambogrande','02D':'vía Piura–Tambogrande','3N':'vía Huancabamba–Ayabaca'})[r]||'vía PE-'+r;
const deP=a=>{const o=[];let x=0,y=0;for(let i=0;i<a.length;i+=2){x+=a[i];y+=a[i+1];o.push([x/1e4,y/1e4])}return o};
const js=async(u,o)=>{const r=await fetch(u,o);if(!r.ok)throw Error(r.status);return r.json()};
const K=12,E=i=>{const e=R.e,b=i*K;return{x:e[b]/1e4,y:e[b+1]/1e4,A:e[b+2]/10,M:e[b+3]/100,L:e[b+4]/10,w:e[b+7],r:R.n[e[b+8]],p:R.n[e[b+9]],q:R.n[e[b+10]],pv:R.pv[e[b+11]-1]||''}};
// tipo de crecida según el relieve de su cuenca (razón de Melton)
const tipo=M=>M>=.6?'Cuenca muy empinada: puede bajar un huaico, con piedras y lodo.':M>=.3?'Cuenca empinada: la crecida puede traer mucho lodo.':'Cuenca de poca pendiente: el agua llega de golpe, aunque aquí no llueva.';
const nom=e=>e.q||(e.w===5?'Quebrada junto a '+e.p:'Quebrada en '+(rutaN(e.r)||'la vía cerca de '+e.p));

function icono(f){const s=document.createElement('canvas');s.width=s.height=60;const x=s.getContext('2d');x.scale(2,2);x.lineJoin=x.lineCap='round';f(x);return x.getImageData(0,0,60,60)}
const disco=(x,k)=>{x.beginPath();x.arc(15,15,12,0,7);x.fillStyle=k;x.fill();x.lineWidth=2.5;x.strokeStyle='#fff';x.stroke()},linea=(x,...p)=>{x.beginPath();p.forEach(([a,b],i)=>i?x.lineTo(a,b):x.moveTo(a,b));x.stroke()};
const IC={i0:x=>{disco(x,CE[0]);x.fillStyle='#fff';x.fillRect(8,12.6,14,4.8)},
 i0p:x=>{disco(x,CE[0]);x.lineWidth=2.4;linea(x,[7,14],[12.5,14],[11,17.5]);linea(x,[23,14],[17.5,14],[19,17.5]);linea(x,[9,14],[9,20]);linea(x,[21,14],[21,20])},
 i1:x=>{x.beginPath();x.moveTo(15,3.5);x.lineTo(27.5,25.5);x.lineTo(2.5,25.5);x.closePath();x.fillStyle=CE[1];x.lineWidth=2.5;x.strokeStyle='#fff';x.stroke();x.fill();x.lineWidth=3;linea(x,[15,11.5],[15,17.5]);x.fillStyle='#fff';x.beginPath();x.arc(15,21.8,1.7,0,7);x.fill()},
 i2:x=>{x.beginPath();x.roundRect(3.5,3.5,23,23,5);x.fillStyle=CE[2];x.fill();x.lineWidth=2.5;x.strokeStyle='#fff';x.stroke();x.lineWidth=2.3;linea(x,[7.5,21.5],[13,10],[16,15],[18.5,11.5],[22.5,21.5]);x.fillStyle='#fff';for(const[a,b]of[[12,20.5],[17,19.5]]){x.beginPath();x.arc(a,b,1.8,0,7);x.fill()}},
 i3:x=>{disco(x,CE[3]);x.lineWidth=2.3;for(const y of[11,15.5,20]){x.beginPath();x.moveTo(7.5,y);x.quadraticCurveTo(11.2,y-3.6,15,y);x.quadraticCurveTo(18.8,y+3.6,22.5,y);x.stroke()}}};
const img=e=>{const s=document.createElement('canvas');s.width=s.height=60;s.getContext('2d').putImageData(icono(IC[e]),0,0);return s.toDataURL()};let IU={};
const ic=r=>r.e===0&&r.k==='puente'?'i0p':'i'+r.e;

function capas(){const m=c.map,{PT,LN,FC}=c,f=['Barlow','Arial'],h='rgba(8,18,24,.85)';
  for(const k in IC)if(!m.hasImage('rg'+k))m.addImage('rg'+k,icono(IC[k]),{pixelRatio:2});
  const g=d=>({type:'geojson',data:d}),v=(n,d)=>m.addSource(n,g(d));
  v('rg-lim',FC(R.lim.flatMap(p=>p.map(r=>LN(r)))));v('rg-v',FC(R.v.map(a=>LN(deP(a[1]),{r:a[0]}))));v('rg-cor',FC(cortes()));v('rg-sen',FC([]));
  v('rg-q',FC([]));v('rg-c',FC([]));v('rg-e',FC([]));v('rg-r',FC(D.r.flatMap((r,i)=>r.x==null?[]:[PT(r.x,r.y,{i,e:r.e,g:'rg'+ic(r),n:r.n.replace(/,.*$/,''),o:r.e*10+hace(r.f)})])));
  v('rg-t',FC(R.t.map((t,i)=>PT(t[1],t[2],{n:t[0],k:i}))));
  const L=[{id:'rg-lim',type:'line',paint:{'line-color':'#fff','line-opacity':.5,'line-width':1.2,'line-dasharray':[3,2]}},
   {id:'rg-sen',type:'fill',paint:{'fill-color':['match',['get','l'],4,COL[3],3,COL[2],COL[1]],'fill-opacity':.13}},
   {id:'rg-v',type:'line',paint:{'line-color':'#fff','line-opacity':.75,'line-width':['interpolate',['linear'],['zoom'],7,1.1,11,3]}},
   {id:'rg-q',type:'line',minzoom:8.6,layout:{'line-cap':'round'},paint:{'line-width':['interpolate',['linear'],['zoom'],9,1.4,13,4.5]}},
   {id:'rg-cor0',type:'line',source:'rg-cor',layout:{'line-cap':'round'},paint:{'line-color':'#fff','line-width':['interpolate',['linear'],['zoom'],7,6,11,10]}},
   {id:'rg-cor',type:'line',layout:{'line-cap':'round'},paint:{'line-color':['match',['get','e'],0,CE[0],CE[1]],'line-width':['interpolate',['linear'],['zoom'],7,3.6,11,7]}},
   {id:'rg-c',type:'circle',paint:{'circle-stroke-color':'#fff','circle-stroke-width':['interpolate',['linear'],['zoom'],8,.4,11,1.6],'circle-radius':['interpolate',['linear'],['zoom'],7,2.2,10,4.5,13,8]}},
   {id:'rg-t',type:'symbol',filter:['<',['get','k'],['step',['zoom'],8,8.2,18,9,34,10,99]],layout:{'text-field':['get','n'],'text-font':f,'text-size':['step',['get','k'],16,8,14.5,20,13.5],'text-padding':3,'text-variable-anchor':['top','bottom','left','right'],'text-radial-offset':.9,'symbol-sort-key':['+',['get','k'],1000]},paint:{'text-color':'#fff','text-halo-color':h,'text-halo-width':1.8}},
   {id:'rg-e',type:'symbol',layout:{'icon-image':['get','g'],'icon-size':1,'icon-allow-overlap':true,'icon-ignore-placement':true,'text-field':['step',['zoom'],'',8.4,['get','n']],'text-font':f,'text-size':14,'text-optional':true,'text-offset':[0,1],'text-anchor':'top'},paint:{'text-color':'#cfe6ff','text-halo-color':h,'text-halo-width':1.8}},
   {id:'rg-r',type:'symbol',layout:{'icon-image':['get','g'],'icon-size':['interpolate',['linear'],['zoom'],7,.78,10,1.1],'icon-allow-overlap':true,'icon-ignore-placement':true,'symbol-sort-key':['-',0,['get','o']],'text-field':['step',['zoom'],'',9,['get','n']],'text-font':f,'text-size':14,'text-optional':true,'text-variable-anchor':['left','right','top'],'text-radial-offset':1.1,'text-max-width':10},paint:{'text-color':'#fff','text-halo-color':h,'text-halo-width':2}}];
  for(const l of L)m.addLayer({source:l.id,...l});
  for(let k=0;k<4;k++)if(!m.hasImage('rge'+k))m.addImage('rge'+k,icono(x=>{x.beginPath();x.moveTo(15,3);x.bezierCurveTo(19,9.5,24,13.5,24,18.5);x.arc(15,18.5,9,0,Math.PI);x.bezierCurveTo(6,13.5,11,9.5,15,3);x.closePath();x.fillStyle=k?COL[k]:'#2c8a6f';x.lineWidth=2.5;x.strokeStyle='#fff';x.stroke();x.fill()}),{pixelRatio:2});
}
// tramo de vía que se pinta alrededor de cada corte: unos 2 km a cada lado
function cortes(){const o=[],P=R.v.map(a=>{const p=deP(a[1]),d=[p[0]];for(let i=1;i<p.length;i++){const n=Math.ceil(Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1])/.003);for(let k=1;k<=n;k++)d.push([p[i-1][0]+(p[i][0]-p[i-1][0])*k/n,p[i-1][1]+(p[i][1]-p[i-1][1])*k/n])}return d});
  for(const r of D.r){if(r.x==null||r.e>1||r.k==='quebrada'&&r.e)continue;let b=.012,L=null,j=0;for(const p of P)for(let i=0;i<p.length;i++){const d=Math.hypot(p[i][0]-r.x,p[i][1]-r.y);if(d<b){b=d;L=p;j=i}}if(L){const s=L.slice(Math.max(0,j-6),j+7);if(s.length>1)o.push(c.LN(s,{e:r.e}))}}return o}
function pinta(){const m=c.map;if(!listo)return;const n='n'+hz,co=['match',['get',n],1,COL[1],2,COL[2],3,COL[3],COL[0]];
  m.setPaintProperty('rg-q','line-color',co);m.setPaintProperty('rg-c','circle-color',co);
  m.setFilter('rg-q',['>=',['get',n],['step',['zoom'],2,10.5,1]]);m.setPaintProperty('rg-q','line-opacity',.95);
  m.setFilter('rg-c',['all',['>=',['get',n],['step',['zoom'],3,8.6,2,10.5,1]],['<=',['get','w'],['step',['zoom'],1,8.6,2,9.6,3,10.5,5]]]);
  const z=(l,o)=>m.setLayoutProperty(l,'visibility',ok&&o?'visible':'none');
  for(const l of['rg-lim','rg-v','rg-t'])z(l,1);for(const l of['rg-sen','rg-q','rg-c'])z(l,S.rie);z('rg-e',S.rio);
  const F=['any',['all',['<',['get','e'],2],!!S.dan],['all',['>=',['get','e'],2],!!S.act]];m.setFilter('rg-r',F);z('rg-r',S.dan||S.act);for(const l of['rg-cor','rg-cor0'])z(l,S.dan)}
function datos(){if(!listo||!V)return;const q=[],p=[],n=R.c.length;for(let i=0;i<n;i++){const a={i,n0:+V.n0[i],n1:+V.n1[i],n2:+V.n2[i],w:R.e[i*K+7]};if(!(a.n0||a.n1||a.n2))continue;p.push(c.PT(R.e[i*K]/1e4,R.e[i*K+1]/1e4,a));if(R.c[i])q.push(c.LN(deP(R.c[i]),a))}
  c.map.getSource('rg-q').setData(c.FC(q));c.map.getSource('rg-c').setData(c.FC(p))}

// el COER y el PECHP miden en el puente Sánchez Cerro o Los Ejidos: esa lectura va aparte de la del Senamhi en el Eguiguren
function coer(){const u=c.ofi?.()||[],a=u.at(-1);if(!a||Date.now()-a.t>24*H)return[];const w=[...u].reverse().find(b=>a.t-b.t>=5.5*H&&a.t-b.t<=18*H),v=a.q;return[{n:'Piura, '+a.l,r:'Piura',o:a.o,x:-80.62377,y:-5.1937,v,l:v>=1900?3:v>=1300?2:v>=900?1:0,t:{yellow:900,orange:1300,red:1900},T:a.t,u:' m³/s',f:x=>c.nf(x),d:w?v-w.q:null,h:w?Math.round((a.t-w.t)/H):6,s:true,k:a}]}
const est=()=>coer().concat((O?.stations||[]).filter(s=>s.river!=='Tumbes'&&typeof s.value==='number'&&s.lat<-4.2).map(s=>{const t=s.thresholds||{},v=s.value,l=t.red&&v>=t.red?3:t.orange&&v>=t.orange?2:t.yellow&&v>=t.yellow?1:0,h=(s.series_72h||[]).filter(a=>typeof a[1]==='number'),u=h.at(-1),T=u&&Date.parse(u[0].length<=16?u[0]+':00-05:00':u[0]),w=u&&[...h].reverse().find(a=>Date.parse(a[0].length<=16?a[0]+':00-05:00':a[0])<=T-5.5*H);
  return{n:s.name,r:s.river,x:s.lon,y:s.lat,v,l,t,T,u:s.unit==='m'?' m':' m³/s',f:x=>s.unit==='m'?x.toFixed(2).replace('.',','):c.nf(x),d:w?v-w[1]:null,h:6,s:!!t.red}})).sort((a,b)=>b.l-a.l||b.v-a.v);
function senamhi(){const z=O?.ravine_warnings;if(!z?.zones)return[];return z.zones.filter(a=>a.outline?.length>2&&a.level>1&&a.level<5)}

const li=(r,i)=>`<li><button data-r="${i}"${r.x==null?' disabled':''}><img src="${IU[ic(r)]}" alt="${EST[r.e]}" width="28" height="28"><span><b>${c.esc(r.n)}</b>${c.esc(r.t)}<small>${dia(r.f)}${hace(r.f)>6?', puede haber cambiado':''}</small></span></button></li>`;
const lis=(id,f)=>{const a=D.r.map((r,i)=>[r,i]).filter(a=>f(a[0])).sort((a,b)=>b[0].f.localeCompare(a[0].f)).map(a=>li(...a)),u=q(id),n=u.dataset.t||a.length<6?a.length:4;u.innerHTML=a.slice(0,n).join('')+(n<a.length?`<li><button data-t="${id}" class="rgt">Ver los ${a.length}</button></li>`:'')};
const listas=()=>{lis('#rgA',r=>r.e===0);lis('#rgB',r=>r.e===1);lis('#rgC',r=>r.e>1)};
function panel(){const N=k=>D.r.filter(r=>r.e===k).length,rv=new Date(D.rev);
  q('#rgS').innerHTML=`<b>${N(0)} puntos por donde no debes pasar</b> y ${N(1)} con restricción`;
  q('#rgF').textContent=`Reportes de prensa, Sutran, MTC y Senamhi revisados el ${dia(D.rev.slice(0,10))} a las ${hora(rv)}.`;
  const v=D.avi,nv=c.evp?.(),e=q('#rgV');e.hidden=!v;if(v)e.innerHTML=`<b>${c.esc(v.n)}</b>${c.esc(v.t)}<small>${c.esc(v.o)}, ${dia(v.f)}${hace(v.f)>0?'. Puede haber cambiado':''}. <a href="${v.s[1]}" target="_blank" rel="noopener">${v.s[0]}</a></small>${nv&&nv.t>Date.parse(v.f+'T00:00:00-05:00')&&nv.u!==v.s[1]?`<small>Lo último, ${hora(nv.t)}: <a href="${c.esc(nv.u)}" target="_blank" rel="noopener">${c.esc(nv.h)}</a></small>`:''}`;
  listas();
  riesgo();rios();tit()}
function riesgo(){const e=q('#rgR'),m=q('#rgM');for(const b of box.querySelectorAll('[data-h]')){b.setAttribute('aria-pressed',+b.dataset.h===hz);b.disabled=!!V&&!V.tl&&+b.dataset.h>0}
  const z=senamhi(),mx=Math.max(0,...z.map(a=>a.level));q('#rgO').innerHTML=mx?`<b>Aviso oficial del Senamhi: nivel ${mx} de 4</b> por posible activación de quebradas${O.ravine_warnings.date?`. Es del ${dia(O.ravine_warnings.date)}${hace(O.ravine_warnings.date)>0?', el último publicado':''}`:''}. Son las zonas sombreadas.`:'Sin zonas de aviso del Senamhi en este momento, o no se pudieron leer.';
  if(!V){e.innerHTML='';m.textContent='No se pudo leer el cálculo de riesgo. Se volverá a intentar solo.';return}
  const s=V['n'+hz],by={},pb=[];let t=0;for(let i=0;i<s.length;i++){const n=+s[i],w=R.e[i*K+7];if(n===3)t++;if(n===3&&w<2){const r=R.n[R.e[i*K+8]];if(r)(by[r]??=[]).push(i)}if(w===5&&n>1&&R.e[i*K+3]>=30)pb.push([n,V[hz?'m1':'m0'][i],i])}
  const viejo=Date.now()-V.t*1e3>1.25*H;m.innerHTML=`${viejo?`<b>Cálculo atrasado ${Math.round((Date.now()-V.t*1e3)/H*10)/10>=2?Math.round((Date.now()-V.t*1e3)/H)+' horas':'más de una hora'}.</b> `:''}Calculado a las ${hora(V.t*1e3)}${V.pl?` con ${V.pl} pluviómetros`:''}${V.tl?' y el pronóstico de lluvia':'. Falta el pronóstico: solo se puede ver «Ahora»'}. ${c.nf(t)} de ${c.nf(s.length)} puntos están en nivel muy alto.`;
  const v=Object.entries(by).sort((a,b)=>b[1].length-a[1].length).slice(0,6);pb.sort((a,b)=>b[0]-a[0]||b[1]-a[1]);const vis={},P=pb.filter(a=>{const n=R.n[R.e[a[2]*K+9]];return vis[n]?0:vis[n]=1}).slice(0,8);
  e.innerHTML=(v.length?`<h3>Carreteras con más quebradas en nivel muy alto</h3><ul class="rgl">${v.map(([r,a])=>{const u=rutaN(r);return`<li><button data-v="${a.join()}"><i style="background:${COL[3]}"></i><span><b>${c.esc(u[0].toUpperCase()+u.slice(1))}</b>${a.length===1?'1 quebrada la cruza':a.length+' quebradas la cruzan'}${/^vía P[EI]-/.test(u)?', por '+c.esc(zona(a)):''}</span></button></li>`}).join('')}</ul>`:'<p>Ninguna carretera principal tiene quebradas en nivel muy alto.</p>')+(P.length?`<h3>Poblados junto a quebradas empinadas</h3><ul class="rgl">${P.map(([n,mm,i])=>{const d=E(i);return`<li><button data-e="${i}"><i style="background:${COL[n]}"></i><span><b>${c.esc(d.p)}</b>${c.esc(d.pv)}. Riesgo ${NIV[n].toLowerCase()}${hz===2?' entre 24 y 48 h':', '+mm+' mm '+(hz?'previstos en 24 h':'en las últimas 24 h')}</span></button></li>`}).join('')}</ul>`:'')}
// los dos lugares más repetidos: ayudan a reconocer una vía que solo tiene código
function zona(a){const n={};for(const i of a){const p=R.n[R.e[i*K+9]];if(p)n[p]=(n[p]||0)+1}return Object.entries(n).sort((x,y)=>y[1]-x[1]).slice(0,2).map(x=>x[0]).join(' y ')}
function rios(){const s=est();q('#rgE').innerHTML=s.length?s.map((a,i)=>`<li><button data-s="${i}"><i style="background:${a.l?COL[a.l]:'#2c8a6f'}"></i><span><b>${c.esc(a.n)}</b>Río ${c.esc(a.r)}${a.T?', '+(Date.now()-a.T>12*H?dia(new Date(a.T-5*H).toISOString().slice(0,10))+' ':'')+hora(a.T):''}${a.o?', '+a.o:''}. ${a.s?['Bajo los umbrales','Sobre el umbral amarillo','Sobre el umbral naranja','Sobre el umbral rojo'][a.l]:'Sin umbral publicado'}</span><em>${a.f(a.v)}${a.u}<small>${a.d==null?'':Math.abs(a.d)<a.v*.03?'estable':a.d>0?'▲ subiendo':'▼ bajando'}</small></em></button></li>`).join(''):'<li>No se pudieron leer las estaciones.</li>';
  const vj=O?.generated_at_utc&&Date.now()-Date.parse(O.generated_at_utc)>2.5*H;q('#rgW').textContent=(vj?'Las estaciones están atrasadas: último envío a las '+hora(Date.parse(O.generated_at_utc))+'. ':'')+'Senamhi, vía Observatorio Río Piura, cada hora. COER y PECHP, según la prensa.';
  const g=(O?.rain_now||[]).filter(r=>typeof r.sum_24h_mm==='number').sort((a,b)=>b.sum_24h_mm-a.sum_24h_mm).slice(0,6);q('#rgL').innerHTML=g.length?`<h3>Donde más llovió en 24 horas</h3><p>${g.map(r=>`${c.esc(r.name)}, <b>${Math.round(r.sum_24h_mm)} mm</b>`).join('; ')}.</p>`:''}
function tit(){const t=(V?.tit||[]).slice(0,8);q('#rgT').hidden=!t.length;if(t.length)q('#rgU').innerHTML=t.map(a=>`<li><a href="${c.esc(a[2])}" target="_blank" rel="noopener">${c.esc(a[1])}</a><small>${c.esc(a[3])}, ${dia(new Date(a[0]*1e3-5*H).toISOString().slice(0,10))} ${hora(a[0]*1e3)}</small></li>`).join('')}

// la ficha se corre hacia abajo si queda tapada por la barra de arriba
const pop=(x,y,h)=>{c.popup(x,y,h);setTimeout(()=>{const e=document.querySelector('.maplibregl-popup');if(!e||!c.mob())return;const d=q('#rgH').getBoundingClientRect().bottom+8-e.getBoundingClientRect().top;if(d>0)c.map.panBy([0,-d],{duration:200})},60)};
const ficha=i=>{const r=D.r[i];pop(r.x,r.y,`<b>${c.esc(r.n)}</b><p><span class="rgk" style="background:${CE[r.e]}">${r.l||EST[r.e]}</span></p><p>${c.esc(r.t)}</p><p class="mut">Reportado hasta el ${dia(r.f)}${hace(r.f)>6?', puede haber cambiado':''}.${r.a?' Ubicación aproximada.':''} Fuente: ${r.s.map(s=>`<a href="${s[1]}" target="_blank" rel="noopener">${s[0]}</a>`).join(', ')}</p>`)};
const fichaQ=i=>{const e=E(i),u=k=>`<span class="rgk" style="background:${COL[k]};color:${k===3||!k?'#fff':'#231c00'}">${NIV[k]}</span>`;pop(e.x,e.y,`<b>${c.esc(nom(e))}</b><p class="mut">${c.esc([e.w<5&&e.q&&rutaN(e.r),e.w<5?'cerca de '+e.p:e.q&&'junto a '+e.p,e.pv].filter(Boolean).join(', '))}</p><p>Riesgo ahora: ${u(+V.n0[i])}</p>${V.tl?`<p>Próximas 24 h: ${u(+V.n1[i])}</p><p>De 24 a 48 h: ${u(+V.n2[i])}</p>`:''}<p>En su cuenca llovieron unos ${V.m0[i]} mm en 24 h${V.tl?`; se esperan ${V.m1[i]} más`:''}.</p><p>${tipo(e.M)}</p><p class="mut">Cálculo por lluvia y relieve, no un reporte. Cuenca de ${e.A<10?String(e.A).replace('.',','):c.nf(e.A)} km².</p>`)};
const fichaE=i=>{const a=est()[i];pop(a.x,a.y,`<b>${c.esc(a.n)}</b><p class="mut">Río ${c.esc(a.r)}</p><p><b>${a.f(a.v)}${a.u}</b>${a.T?' a las '+hora(a.T):''}${a.d==null?'':`, ${a.d>0?'+':'−'}${a.f(Math.abs(a.d))} en ${a.h} horas`}</p>${a.k?`<p>Medido por el ${a.o}, según <a href="${c.esc(a.k.u)}" target="_blank" rel="noopener">${c.esc(a.k.m)}</a>. El Senamhi mide aparte, en el puente Eguiguren.</p>`:''}${a.s?`<p>Umbrales del Senamhi: amarillo ${a.f(a.t.yellow)}, naranja ${a.f(a.t.orange)}, rojo ${a.f(a.t.red)}.</p>`:''}`)};
const irA=(x,y,z,f)=>{if(c.mob())alto('min');c.map.easeTo({center:[x,y],zoom:Math.max(z,c.map.getZoom()),duration:700});c.map.once('moveend',f)};
const alto=a=>{box.dataset.a=a;q('#rgG').setAttribute('aria-expanded',a!=='min');margen()};
const margen=()=>{const m=c.mob();c.map.setPadding(m?{top:q('#rgH').offsetHeight+14,bottom:box.dataset.a==='min'?120:Math.round(innerHeight*.4),left:0,right:0}:{top:70,bottom:20,left:430,right:20})};
const todo=()=>c.map.fitBounds(BB,{padding:8,duration:600});

function arma(){const cs=document.createElement('style');cs.textContent=CSS;document.head.append(cs);box=document.createElement('div');box.id='rg';box.dataset.a='mid';for(const k in IC)IU[k]=img(k);
  box.innerHTML=`<header id="rgH"><button class="btn" id="rgX">← Ciudad</button><h2>Región</h2><button class="btn" id="rgK">Ver toda</button><button class="btn" id="rgY" aria-label="Ubicarme">Ubicarme</button><div id="rgP" role="group" aria-label="Qué mostrar"><button data-c="dan" aria-pressed="true"><img src="${IU.i0}" alt="">Vías y puentes</button><button data-c="act" aria-pressed="true"><img src="${IU.i2}" alt="">Huaicos activos</button><button data-c="rie" aria-pressed="true"><i></i>Huaicos posibles</button><button data-c="rio" aria-pressed="true"><i style="background:#2c8a6f"></i>Ríos</button></div></header>
<aside id="rgZ" aria-label="Detalle de la región"><button id="rgG" aria-label="Ampliar o reducir el panel"></button><p id="rgS" class="lead"></p>
<div class="rgb"><div id="rgV" hidden></div><p class="sm mut" id="rgF"></p><p class="sm"><a href="${SUT}" target="_blank" rel="noopener">Mapa oficial de la Sutran</a>: confirma ahí antes de viajar. Emergencias: <a href="tel:115">115</a> y <a href="tel:116">116</a>.</p>
<h2>No pases por aquí</h2><ul class="rgl" id="rgA"></ul><h2>Paso con restricción</h2><ul class="rgl" id="rgB"></ul>
<h2>Huaicos, quebradas y ríos activos</h2><ul class="rgl" id="rgC"></ul>
<h2>Huaicos y crecidas posibles</h2><p class="sm" id="rgO"></p><div class="rgs" role="group" aria-label="Cuándo"><button data-h="0">Ahora</button><button data-h="1">Próximas 24 h</button><button data-h="2">24 a 48 h</button></div>
<p class="rgn">${[1,2,3].map(k=>`<span><i style="background:${COL[k]}"></i>${NIV[k]}</span>`).join('')}</p><p class="sm mut" id="rgM"></p><div id="rgR"></div>
<h2>Ríos ahora</h2><p class="sm mut" id="rgW"></p><ul class="rgl" id="rgE"></ul><div id="rgL" class="sm"></div>
<section id="rgT" hidden><h2>Últimos titulares</h2><p class="sm mut">Se leen solos de El Tiempo, RPP e Infobae. No están verificados ni puestos en el mapa.</p><ul id="rgU"></ul></section>
<details><summary>Cómo se calcula</summary><div class="sm"><p><b>Activos.</b> Son reportes publicados, con su fecha y su fuente. Si no aparece un corte, no significa que la vía esté libre.</p>
<p><b>Posibles.</b> Con el relieve satelital Copernicus de 30 m salieron ${c.nf(R.c.length)} puntos donde una quebrada cruza una vía o pasa junto a un poblado. Para cada uno se suma la lluvia en su cuenca, medida y prevista, y se compara con la que suele bastar para mover una quebrada (Caine, 1980): 15 mm en 1 hora, 29 en 3, 44 en 6 o 103 en 24. Si llovió mucho los cinco días previos, basta con menos.</p>
<p><b>¿Funciona?</b> Se probó con 17 activaciones reportadas en diciembre de 2026. En 12 marcaba nivel alto o muy alto ese día. También lo marcaba en el 28 % de los demás días sin reporte. Sirve para saber dónde vigilar, no para asegurar que bajará un huaico.</p>
<p><b>Huaico o crecida.</b> Lo indica el relieve: mientras más empinada y corta la cuenca, más piedras y lodo puede traer. Esa parte no se pudo comprobar con los casos de este mes.</p>
<p><b>Lo que no ve.</b> Lluvias muy locales entre pluviómetros, puentes o badenes tapados, ni defensas construidas. El trazo de la quebrada puede estar corrido unos 100 metros.</p></div></details></div></aside>`;
  c.$('app').append(box);
  q('#rgX').onclick=cierra;q('#rgK').onclick=()=>{if(c.mob())alto('min');todo()};q('#rgY').onclick=()=>{if(c.mob())alto('min');c.ubica()};
  q('#rgP').onclick=e=>{const b=e.target.closest('[data-c]');if(!b)return;const k=b.dataset.c;S[k]=!S[k];b.setAttribute('aria-pressed',S[k]);pinta()};
  const g=q('#rgG');let y0=null;g.onpointerdown=e=>{y0=e.clientY;g.setPointerCapture(e.pointerId)};g.onpointerup=e=>{const d=e.clientY-(y0??e.clientY),A=['min','mid','max'],i=A.indexOf(box.dataset.a);y0=null;alto(Math.abs(d)<12?(i?A[0]:A[1]):A[Math.max(0,Math.min(2,i+(d<0?1:-1)))])};g.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();alto(box.dataset.a==='min'?'mid':'min')}};
  q('#rgZ').onclick=e=>{const b=e.target.closest('button');if(!b)return;const d=b.dataset;
    if(d.t){q(d.t).dataset.t=1;listas()}
    else if(d.h){hz=+d.h;S.rie=1;q('[data-c=rie]').setAttribute('aria-pressed',true);riesgo();pinta()}
    else if(d.r){const r=D.r[d.r];S[r.e<2?'dan':'act']=1;q(`[data-c=${r.e<2?'dan':'act'}]`).setAttribute('aria-pressed',true);pinta();irA(r.x,r.y,11,()=>ficha(+d.r))}
    else if(d.e){const a=E(+d.e);irA(a.x,a.y,12.5,()=>fichaQ(+d.e))}
    else if(d.s){const a=est()[d.s];irA(a.x,a.y,11,()=>fichaE(+d.s))}
    else if(d.v){const p=d.v.split(',').map(i=>E(+i)),X=p.map(a=>a.x),Y=p.map(a=>a.y);if(c.mob())alto('min');c.map.fitBounds([[Math.min(...X)-.03,Math.min(...Y)-.03],[Math.max(...X)+.03,Math.max(...Y)+.03]],{padding:20,maxZoom:12.5,duration:700})}};
  c.map.on('click',e=>{if(!ok||!listo)return;const p=e.point,f=c.map.queryRenderedFeatures([[p.x-10,p.y-10],[p.x+10,p.y+10]],{layers:['rg-r','rg-e','rg-c','rg-q'].filter(l=>c.map.getLayer(l))}),o=['rg-r','rg-e','rg-c','rg-q'],a=f.sort((a,b)=>o.indexOf(a.layer.id)-o.indexOf(b.layer.id)||(b.properties.n0||0)-(a.properties.n0||0))[0];if(!a)return;const i=a.properties.i;a.layer.id==='rg-r'?ficha(i):a.layer.id==='rg-e'?fichaE(i):fichaQ(i)});
}
async function trae(){const[a,b]=await Promise.allSettled([js(RAW+'?m='+Math.floor(Date.now()/3e5)),js(OB)]);
  if(a.status==='fulfilled'&&a.value.v===R.id&&a.value.n0?.length===R.c.length)V=a.value;if(b.status==='fulfilled')O=b.value;
  if(!listo)return;datos();const s=est();c.map.getSource('rg-e').setData(c.FC(s.map((e,i)=>c.PT(e.x,e.y,{i,g:'rge'+e.l,n:`${e.n}\n${e.f(e.v)}${e.u}`}))));
  c.map.getSource('rg-sen').setData(c.FC(senamhi().map(z=>({type:'Feature',properties:{l:z.level},geometry:{type:'Polygon',coordinates:[[...z.outline,z.outline[0]]]}}))));riesgo();rios();tit();pinta()}
async function abre(x){c=x;if(ok)return;ok=true;c.$('app').classList.add('reg');
  try{if(!R){[R,D]=await Promise.all([js(x.base+'region.json?v='+x.v),js(x.base+'reportes.json?m='+Math.floor(Date.now()/3e5))]);arma();capas();listo=true;panel();trae()}}catch(e){ok=false;R=null;c.$('app').classList.remove('reg');throw e}
  box.hidden=false;for(const l of idsC)c.vis(l,false);alto(c.quieto()?'min':'mid');pinta();if(!c.quieto())todo();history.replaceState(null,'','#region');clearInterval(tm);tm=setInterval(()=>{if(!document.hidden&&ok)trae()},3e5)}
function cierra(){ok=false;box.hidden=true;clearInterval(tm);c.$('app').classList.remove('reg');for(const l of idsC)c.vis(l,true);c.aplica();pinta();history.replaceState(null,'',location.pathname+location.search);c.vuelve()}
return{abre,cierra,get estado(){return{R,D,V,O,S,hz,ok}}}})();
