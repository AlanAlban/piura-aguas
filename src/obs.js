// Observatorio Río Piura (observatoriopiura.org): republica cada hora las estaciones del Senamhi.
// Datos CC BY 4.0, código MIT, lectura abierta (CORS). Aquí solo se empaqueta lo que usa el mapa.
const OBS=(()=>{const H=36e5,DH=486,/* horas de historial: 20 días */B='https://observatoriopiura.org/data/',ID={P:'210503',T:'47E0522C',N:'47E0415A'};
  const T=s=>Date.parse(s.length<=16?s+':00-05:00':s),ok=(v,m)=>typeof v==='number'&&v>=0&&v<=m,tx=(s,n=60)=>String(s??'').slice(0,n);
  const GC={'105134':[-5.19323,-80.62098],'105112':[-5.17528,-80.61654],'105143':[-5.24619,-80.68425]};
  // historial horario de los pluviómetros de la ciudad (CSV): solo hora y milímetros
  const csv=s=>{const L=s.trim().split('\n'),h=L[0].split(','),i=h.indexOf('time_utc'),j=h.indexOf('value');if(i<0||j<0)return[];return L.slice(1).map(l=>{const c=l.split(',');return[Date.parse(c[i]),c[j]===''?NaN:+c[j]]}).filter(a=>a[0]>0&&ok(a[1],250))};
  function pack(d,dd,hi={}){const o={gen:T(d.generated_at_utc),s:{},g:[],up:[],lv:null,av:[]};if(!(o.gen>0))throw Error('formato desconocido');
    for(const k in ID){const s=(d.stations||[]).find(x=>x.code===ID[k]);o.s[k]=(s?.series_72h||[]).filter(a=>ok(a[1],12000)).map(a=>[T(a[0]),Math.round(a[1]*10)/10])}
    if(!o.s.P.length)throw Error('sin caudal en la ciudad');
    for(const r of d.rain_now||[]){if(!ok(-r.lat,5.7)||r.lat>-4.8||typeof r.lon!=='number')continue;
      if(r.zone==='ciudad'){const id=`P${r.lat.toFixed(4)}_${r.lon.toFixed(4)}`,day=[];for(const x of dd?.days||[]){const v=x.stations?.[id];if(ok(v,500))day.push([T(x.date+'T07:00'),v])}
        const p=new Map(),c=Object.keys(GC).find(k=>Math.abs(GC[k][0]-r.lat)+Math.abs(GC[k][1]-r.lon)<.002);for(const a of hi[c]||[])if(a[0]>o.gen-DH*H)p.set(a[0],a[1]);for(const a of r.series_24h||[])if(ok(a[1],250))p.set(T(a[0]),a[1]);
        o.g.push({n:tx(r.name),d:tx(r.district),la:r.lat,lo:r.lon,p:[...p].sort((a,b)=>a[0]-b[0]),day})}
      else if(ok(r.sum_24h_mm,700)&&r.basin==='Piura')o.up.push([tx(r.name),r.lat,r.lon,r.sum_24h_mm])}
    // todos los pluviómetros: n nombre, d distrito, h última hora, t su hora, s suma de 24 h (-1 si faltan más de 4 horas)
    o.pl=(d.rain_now||[]).map(r=>{const L=(r.series_24h||[]).filter(a=>ok(a[1],250)),u=L.at(-1);return u&&typeof r.lat==='number'&&typeof r.lon==='number'?{n:tx(r.name),d:tx(r.district),la:r.lat,lo:r.lon,h:u[1],t:T(u[0]),s:L.length>=20&&ok(r.sum_24h_mm,700)?r.sum_24h_mm:-1}:null}).filter(p=>p&&p.t>0);
    const a=(d.rain_warning_areas||[]).find(x=>x.places);if(a){const v=Math.max(+a.places.piura||0,+a.places.castilla||0);if(v>0&&v<5)o.lv=[v,tx(a.date,10)]}
    const MS=['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre'],fe=t=>{const m=/(\d{1,2}) de ([a-zñ]+) de (\d{4}) a las (\d\d):(\d\d)/i.exec(t||''),k=m?MS.indexOf(m[2].toLowerCase().replace('setiembre','septiembre')):-1;return k<0?NaN:Date.UTC(+m[3],k,+m[1],+m[4]+5,+m[5])};
    for(const w of d.weather_warnings||[])if(/PRECIPIT|LLUVIA/i.test(w.title||'')&&[2,3,4].includes(w.level_code)&&Number.isInteger(w.number)){const a=fe(w.start),b=fe(w.end);if(b>a&&(!o.sl||w.level_code>o.sl[1]))o.sl=[w.number,w.level_code,a,b]}
    for(const w of d.hydro_warnings||[])if(/EGUIGUREN|TAMBOGRANDE|ÑACARA|ÑÁCARA/i.test(w.station||'')&&/^(amarillo|naranja|rojo)$/.test(w.level))o.av.push([/EGUI/i.test(w.station)?'la ciudad':/TAMBO/i.test(w.station)?'Tambogrande':'Ñácara',w.level]);
    const pe=(d.pechp?.rows||[]).find(r=>/S[aá]nchez Cerro/.test(r.label||''));if(pe&&ok(pe.at_07h,12000)&&/^\d{4}-\d\d-\d\d$/.test(d.pechp.date))o.pe=[T(d.pechp.date+'T07:00'),pe.at_07h];
    return o}
  // si el sitio no responde, se lee la misma copia en su repositorio de GitHub
  const G='https://raw.githubusercontent.com/LuisEduardoValverdeRamos/observatorio-rio-piura/main/data/';
  async function load(js,tx){const get=async b=>{const m=t=>new Date(t-5*H).toISOString().slice(0,7),n=Date.now(),ms=[...new Set([m(n-DH*H),m(n)])],hi={};
    const[d,dd]=await Promise.all([js(b+'latest.json'),js(b+'rain_days.json').catch(()=>null),...Object.keys(GC).flatMap(c=>ms.map(async q=>{try{const L=csv(await tx(`${b}history/${q}/${c}.csv`));hi[c]=[...(hi[c]||[]),...L]}catch{}}))]);return pack(d,dd,hi)};try{return await get(B)}catch(e){try{return{...await get(G),via:'GitHub'}}catch{throw e}}}
  return{pack,load,csv,ID,GC}})();
if(typeof module!=='undefined')module.exports=OBS;
