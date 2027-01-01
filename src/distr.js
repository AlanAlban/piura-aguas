/* ---------- Agua en los distritos ----------
   El mismo método de la ciudad: relieve de 30 m sin edificios, simulación 2D y diez curvas de agua por celda (region/z/).
   La lluvia que aún no se va la calcula el lector regional con los pluviómetros (agua.json); desde su última hora se suma
   lo que mide el radar y lo previsto, con la misma regla que todo el mapa (llu). Se carga solo al mirar fuera de la ciudad. */
const ZQ=240,ZNU=.025,ZH=24,ZD={m:null,a:null,B:[],T:new Map(),n:new Map(),vk:'',ta:0,tm:0,x:0},zoU={t:0};
const zUrl=f=>new URL('region/z/'+f+'?v=/*ZV*/',location.href).href,zFuera=()=>{const b=map.getBounds(),q=bbox;return b.getWest()<q[0][0]||b.getEast()>q[2][0]||b.getNorth()>q[0][1]||b.getSouth()<q[2][1]};
const zOk=()=>mode==='live'&&!!ZD.a&&now()-ZD.a.h*H<12*H;
async function zAgua(f){if(!ZD.m||!f&&now()-ZD.ta<6e5)return false;ZD.ta=now();try{const j=await rama('region','agua.json',v=>v.t*1e3>now()-5e6,zoU);if(j?.g?.length&&j.h!==ZD.a?.h+0){ZD.a=j;zNod();return true}}catch{}return false}
// carga la lista de zonas una vez y los cuadros que se ven
async function zVe(f){if(!ready||mode!=='live'||!f&&(map.getZoom()<9.5||!zFuera()))return;
  if(!ZD.m){if(now()-ZD.tm<2e4)return;ZD.tm=now();try{const m=await js(zUrl('zonas.json'));ZD.B=m.b.map(b=>({n:b[0],st:b[1],lat:b[2],lon:b[3],d:b[4],h:b[5].map(v=>v/100),a:b[6],zd:1}));ZD.m=m;await zAgua(1)}catch{return}}
  else zAgua();
  if(map.getZoom()>=11){const b=map.getBounds(),r=y=>Math.floor((-3.95-y)*3600/ZQ),c=x=>Math.floor((x+81.4)*3600/ZQ),L=[];for(let y=r(b.getNorth());y<=r(b.getSouth());y++)for(let x=c(b.getWest());x<=c(b.getEast());x++){const k=y+'_'+x;if(ZD.m.t[k]&&!ZD.T.has(k)){ZD.T.set(k,null);L.push(k)}}
    await Promise.all(L.map(async k=>{try{const j=await js(zUrl(k+'.json')),i=await un(j.i,'deflate'),l=await un(j.l,'deflate'),[y,x]=k.split('_').map(Number);const I=new Uint16Array(i.buffer.slice(0));for(let e=j.n;e<l.length;e++)l[e]=l[e]+l[e-j.n];ZD.T.set(k,{k,n:j.n,i:I,l,d:new Float32Array(ZQ*ZQ),la:-3.95-y*ZQ/3600,lo:-81.4+x*ZQ/3600,q:''})}catch{ZD.T.delete(k)}}))}
  zNod();zDraw(1)}
// nudos cada 2,5 km donde se lleva la cuenta de la lluvia que no se ha ido; el tiempo va por fuera porque cada barrido se arma una vez
const zK=(y,x)=>y*1e4+x;
function zNod(mas=[]){if(!zOk())return;const N0=new Map(),pon=(la,lo)=>{const y=Math.floor((la+7)/ZNU),x=Math.floor((lo+82)/ZNU);for(const[a,b]of[[0,0],[0,1],[1,0],[1,1]])N0.set(zK(y+a,x+b),[(y+a)*ZNU-7,(x+b)*ZNU-82])};
  for(const t of ZD.T.values())if(t)for(let i=0;i<=4;i++)for(let j=0;j<=4;j++)pon(t.la-i*ZQ/14400,t.lo+j*ZQ/14400);
  const c=map.getCenter();for(const b of ZD.B)if(Math.abs(b.lat-c.lat)<.22&&Math.abs(b.lon-c.lng)<.22)pon(b.lat,b.lon);
  for(const b of mas)pon(b.lat,b.lon);
  const te=ZD.a.h*H,vk=[ZD.a.h,NUB.t,CLI.d?.t,rf].join(),L=[];if(vk!==ZD.vk){ZD.n.clear();ZD.vk=vk;ZD.x++}
  for(const[k,p]of N0)if(!ZD.n.has(k))L.push([k,p]);if(!L.length)return;
  const n=Math.ceil((T1()-te)/6e5)+2,kd=Math.pow(.5,1/(ZH*6)),S=L.map(([,p])=>{const s=new Float32Array(n);s[0]=zRej(p[0],p[1],0);return s}),A=L.map(()=>0);let hz=-1;
  for(let i=1;i<n;i++){const t=te+(i-.5)*6e5,ho=Math.floor(t/H),fino=t<now()+2*H;if(fino||ho!==hz){hz=ho;const q=fino?t:ho*H+18e5;for(let j=0;j<L.length;j++){const[la,lo]=L[j][1];let v=llu(la,lo,q)?.v;if(v===undefined)v=mode1(la,lo,q);A[j]=v>0?v:0}}
    for(let j=0;j<L.length;j++)S[j][i]=S[j][i-1]*kd+A[j]/6}
  L.forEach(([k],j)=>ZD.n.set(k,S[j]));ZD.x++}
// rejilla de 0,1° del lector regional: medios milímetros, cada 6 horas hacia atrás
function zRej(la,lo,i){const[a,b]=ZD.a.n,g=ZD.a.g[i],y=clamp((-3.95-la)*10,0,a-1.001),x=clamp((lo+81.4)*10,0,b-1.001),r=y|0,c=x|0,f=y-r,e=x-c;return((g[r*b+c]*(1-e)+g[r*b+c+1]*e)*(1-f)+(g[(r+1)*b+c]*(1-e)+g[(r+1)*b+c+1]*e)*f)/2}
function SZ(la,lo,t){if(!zOk())return 0;const te=ZD.a.h*H;if(t<=te){const x=clamp((te-t)/(6*H),0,ZD.a.g.length-1.001),i=x|0;return zRej(la,lo,i)*(1-x+i)+zRej(la,lo,i+1)*(x-i)}
  const y=(la+7)/ZNU,x=(lo+82)/ZNU,r=Math.floor(y),c=Math.floor(x),f=y-r,e=x-c,q=(t-te)/6e5,v=(a,b)=>{const s=ZD.n.get(zK(a,b));if(!s)return NaN;const j=Math.min(q,s.length-1.001),i=j|0;return s[i]+(s[i+1]-s[i])*(j-i)};
  const w=(v(r,c)*(1-e)+v(r,c+1)*e)*(1-f)+(v(r+1,c)*(1-e)+v(r+1,c+1)*e)*f;return w>=0?w:zRej(la,lo,0)*Math.pow(.5,(t-te)/ZH/H)}
function zCua(T){const S=[];for(let i=0;i<=4;i++)for(let j=0;j<=4;j++)S.push(SZ(T.la-i*ZQ/14400,T.lo+j*ZQ/14400,cur));const d=T.d,n=T.n,l=T.l,I=T.i;d.fill(0);
  for(let e=0;e<n;e++){const p=I[e],y=(p/ZQ|0)/60,x=(p%ZQ)/60,r=y|0,c=x|0,f=y-r,g=x-c,o=r*5+c,s=(S[o]*(1-g)+S[o+1]*g)*(1-f)+(S[o+5]*(1-g)+S[o+6]*g)*f;if(s<8)continue;
    let k=1;while(k<10&&s>P[k])k++;const b=l[(k-1)*n+e],a=k>1?l[(k-2)*n+e]:0;d[p]=(a+(b-a)*Math.min(1,(s-P[k-1])/(P[k]-P[k-1])))*.02}T.su=1}
const AGZ={id:'agz',type:'custom',renderingMode:'2d',onAdd(){},render(gl,g){if(!wOn||!zOk()||!AGUA.p||map.getZoom()<11)return;const M=maplibregl.MercatorCoordinate,m=g.defaultProjectionData?.mainMatrix||g,B=map.getBounds();let on=0;
  for(const T of ZD.T.values()){if(!T||T.q===''||T.lo>B.getEast()||T.lo+ZQ/3600<B.getWest()||T.la<B.getSouth()||T.la-ZQ/3600>B.getNorth())continue;
    if(!on){on=1;gl.useProgram(AGUA.p);gl.activeTexture(gl.TEXTURE0);gl.uniform1i(gl.getUniformLocation(AGUA.p,'d'),0);gl.uniform1f(gl.getUniformLocation(AGUA.p,'s'),clamp((map.getZoom()-(mob()?11.7:11))/(mob()?1.6:1.2),.3,1));gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.disable(gl.DEPTH_TEST);gl.disable(gl.STENCIL_TEST);gl.disable(gl.CULL_FACE);gl.bindVertexArray(AGUA.v)}
    if(!T.tx||!gl.isTexture(T.tx)){T.tx=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,T.tx);for(const[k,v]of[[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,k,v);gl.texStorage2D(gl.TEXTURE_2D,1,gl.R16F,ZQ,ZQ);T.su=1}
    gl.bindTexture(gl.TEXTURE_2D,T.tx);if(T.su){T.su=0;gl.pixelStorei(gl.UNPACK_ALIGNMENT,4);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,ZQ,ZQ,gl.RED,gl.FLOAT,T.d)}
    const a=M.fromLngLat([T.lo,T.la]),b=M.fromLngLat([T.lo+ZQ/3600,T.la-ZQ/3600]),w=b.x-a.x,h=b.y-a.y,q=new Float32Array(16);for(let i=0;i<4;i++){q[i]=m[i]*w;q[4+i]=m[4+i]*h;q[8+i]=m[8+i];q[12+i]=m[i]*a.x+m[4+i]*a.y+m[12+i]}
    gl.uniformMatrix4fv(gl.getUniformLocation(AGUA.p,'m'),false,q);gl.drawArrays(gl.TRIANGLE_STRIP,0,4)}if(on)gl.bindVertexArray(null)}};
let zdK='';
function zDraw(f){if(!ready||!ZD.m)return;const s=gs('cz');if(!zOk()){if(zdK!=='-'){zdK='-';s?.setData(FC([]));map.triggerRepaint()}return}if(ZD.vk!==[ZD.a.h,NUB.t,CLI.d?.t,rf].join())zNod();
  const B=map.getBounds(),q=Math.round(cur/3e4)+'|'+ZD.x;let n=0;for(const T of ZD.T.values())if(T&&T.q!==q&&T.lo<B.getEast()&&T.lo+ZQ/3600>B.getWest()&&T.la>B.getSouth()&&T.la-ZQ/3600<B.getNorth()){T.q=q;zCua(T);n++}if(n)map.triggerRepaint();
  const k=q+set.sm+B.toString();if(!f&&k===zdK)return;zdK=k;s?.setData(FC(ZD.B.flatMap((b,i)=>{if((b.a[4]<1&&!set.sm)||b.lon<B.getWest()-.03||b.lon>B.getEast()+.03||b.lat<B.getSouth()-.03||b.lat>B.getNorth()+.03)return[];const h=bh(b),l=nv(h);return[PT(b.lon,b.lat,{i,h:[0,.1,.3,.6,1.2][l],l,doc:false,ok:1})]})))}
function zCapa(){if(map.getLayer('cz'))return;if(!map.getLayer('agz'))map.addLayer(AGZ,'debil');map.addSource('cz',{type:'geojson',data:FC([])});const c=map.getStyle().layers.find(l=>l.id==='cc');map.addLayer({...c,id:'cz',source:'cz',layout:{...c.layout,visibility:'visible'}},'cc');zdK=''}
// profundidad en un punto de los distritos; null si ahí no hay modelo de agua
function zAt(la,lo){if(!zOk())return null;const y=(-3.95-la)*3600,x=(lo+81.4)*3600,T=ZD.T.get(Math.floor(y/ZQ)+'_'+Math.floor(x/ZQ));if(!T||T.q==='')return null;const c=(Math.floor(y)%ZQ)*ZQ+Math.floor(x)%ZQ;return{h:T.d[c]}}
const zTx=(la,lo)=>{const z=zAt(la,lo);if(!z||z.h<.08&&!ZD.B.some(b=>far(la,lo,b.lat,b.lon)<.8))return'';const k=risk(z.h);return`<p><span class="dot" style="background:${k[1]}"></span>${z.h<.08?'Sin agua estimada en este punto':'Unos '+dep(z.h)+' de agua. Riesgo '+k[0].toLowerCase()}</p>`};
// zonas cerca de lo que se mira: null dentro de la ciudad
function zCerca(){if(!map||!zOk())return null;const c=map.getCenter();if(cell(c.lat,c.lng)>=0||map.getZoom()<9.5)return null;const[k,d]=dcer(c.lat,c.lng);if(!d||k>25)return null;return{n:d.n,L:ZD.B.map((b,i)=>({b,i:1e4+i,k:far(c.lat,c.lng,b.lat,b.lon)})).filter(o=>o.k<9&&(set.sm||o.b.a[4]>=1))}}
// fuera de la ciudad y sin datos: hay que decirlo, no mostrar los de la ciudad como si fueran de ahí
const zSin=()=>{if(!map||mode!=='live'||zOk()||map.getZoom()<9.5)return false;const c=map.getCenter();return cell(c.lat,c.lng)<0};
const zToca=p=>{const f=map.getLayer('cz')?map.queryRenderedFeatures([[p.x-12,p.y-12],[p.x+12,p.y+12]],{layers:['cz']}).sort((a,b)=>b.properties.h-a.properties.h)[0]:null;if(!f)return false;openB(ZD.B[f.properties.i],1);return true};
