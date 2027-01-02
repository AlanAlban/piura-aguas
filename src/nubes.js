/* Nubes de lluvia y pronóstico.
   NUB: radar de la UDEP leído por el proceso «vigia» (nubes.json). Sabe cuánto llueve en cada punto a menos de 68 km de la
   universidad, cuánto llovió, y proyecta las tormentas moviéndolas con la velocidad medida en los últimos barridos.
   CLI: pronóstico de tres modelos corregido con los pluviómetros (clima.json, proceso «region»), para toda la región.
   Las dos se unen con un peso que baja con el plazo: PES. Sale de comparar 4 tramos de 3 horas del 30 y 31 de diciembre
   de 2026 con lo que mostró después el radar. Con 60 minutos, mover las tormentas falló 13 % menos que dejarlas quietas
   en zonas de 4 km de la ciudad, y con 90 minutos, 19 % menos. */
const NUB=(()=>{const N=127,NN=N*N,W=-81.273,NO=-4.5358,F=508,MN=6e4,MM=[0,.32,2.2,7.1,14.1,31.6,70.7,141.4],PES=[1,.96,.9,.81,.73,.66,.6,.57,.53,.5,.46,.44,.42],FIN=180;
  let d=null,fut=[],now=null,dy,dx;
  const bin=async(s,un)=>un(s,'deflate'),mm=b=>(b/20)**2;
  // un campo es {v: mm/h, q: 1 donde el radar ve y 0 donde no}
  const campo=b=>{const v=new Float32Array(NN),q=new Float32Array(NN);for(let i=0;i<NN;i++)if(b[i]!==255){v[i]=mm(b[i]);q[i]=1}return{v,q}};
  async function set(j,un){if(!(j?.t>0)||!Array.isArray(j.c)||!j.c.length)throw Error('sin datos');if(d&&j.t<=d.t)return false;
    const c=await Promise.all(j.c.map(async([t,b])=>{const a=await bin(b,un);if(a.length!==NN)throw Error('no se pudo leer');return{t,...campo(a)}})),f=j.f?await bin(j.f,un):null,a=await Promise.all((j.a||[]).map(async([h,t,b])=>({h,t,b:await bin(b,un)})));
    if(f&&f.length!==F*F)throw Error('no se pudo leer');d={t:j.t,c,f,a,m:Array.isArray(j.m)&&j.m[0]?.length===81?j.m:null,g:j.g,k:j.k===1};
    // lo que hoy no se ve y sí se vio hace un rato (clases 16 y más) entra en la proyección con medio peso
    now={v:c.at(-1).v.slice(),q:c.at(-1).q.slice()};if(f)for(let r=0;r<N;r++)for(let k=0;k<N;k++){const i=r*N+k,b=f[(r*4+1)*F+k*4+1];if(!now.q[i]&&b>=16){now.v[i]=MM[b-16];now.q[i]=.5}}
    // movimiento en celdas por minuto, desde la malla gruesa de 9 x 9
    dy=new Float32Array(NN);dx=new Float32Array(NN);if(d.m)for(let r=0;r<N;r++)for(let k=0;k<N;k++){const y=Math.max(0,Math.min(7.999,(r-7)/14)),x=Math.max(0,Math.min(7.999,(k-7)/14)),i=y|0,h=x|0,p=y-i,q=x-h,z=i*9+h,l=(1-p)*(1-q),u=(1-p)*q,w=p*(1-q),o=p*q,e=r*N+k;dy[e]=(d.m[0][z]*l+d.m[0][z+1]*u+d.m[0][z+9]*w+d.m[0][z+10]*o)/600;dx[e]=(d.m[1][z]*l+d.m[1][z+1]*u+d.m[1][z+9]*w+d.m[1][z+10]*o)/600}
    fut=[];return true}
  // de dónde viene lo que estará en cada celda dentro de m minutos (m negativo: hacia atrás)
  function lleva(c,m){const v=new Float32Array(NN),q=new Float32Array(NN),n=Math.max(1,Math.ceil(Math.abs(m)/10)),s=m/n;
    for(let r=0;r<N;r++)for(let k=0;k<N;k++){let y=r,x=k;for(let i=0;i<n;i++){const e=Math.max(0,Math.min(126,Math.round(y)))*N+Math.max(0,Math.min(126,Math.round(x)));y-=dy[e]*s;x-=dx[e]*s}
      const i=Math.floor(y),h=Math.floor(x);if(i<0||h<0||i>125||h>125)continue;const p=y-i,g=x-h,z=i*N+h,l=(1-p)*(1-g),u=(1-p)*g,w=p*(1-g),o=p*g,Q=c.q,V=c.v,e=r*N+k;
      q[e]=Q[z]*l+Q[z+1]*u+Q[z+N]*w+Q[z+N+1]*o;v[e]=V[z]*Q[z]*l+V[z+1]*Q[z+1]*u+V[z+N]*Q[z+N]*w+V[z+N+1]*Q[z+N+1]*o}
    return{v,q}} // v ya viene multiplicado por q
  // desenfoque: con el plazo se pierde el detalle, y repartirlo falla menos que afirmarlo
  function difu(a,s){const n=Math.ceil(s*2.4),k=[];let t=0;for(let i=-n;i<=n;i++){const e=Math.exp(-i*i/2/s/s);k.push(e);t+=e}const b=new Float32Array(NN),c=new Float32Array(NN);
    for(let r=0;r<N;r++)for(let x=0;x<N;x++){let u=0;for(let i=-n;i<=n;i++){const h=x+i;if(h>=0&&h<N)u+=k[i+n]*a[r*N+h]}b[r*N+x]=u/t}
    for(let r=0;r<N;r++)for(let x=0;x<N;x++){let u=0;for(let i=-n;i<=n;i++){const h=r+i;if(h>=0&&h<N)u+=k[i+n]*b[h*N+x]}c[r*N+x]=u/t}return c}
  // proyección a m minutos del último barrido, cada 5 minutos: {v: mm/h, q: peso del radar entre 0 y 1}
  function proy(k){if(fut[k])return fut[k];const m=k*5;if(!k)return fut[0]={v:now.v,q:now.q};const a=lleva(now,m),s=.6+m*.05,v=difu(a.v,s),q=difu(a.q,s),p=Math.min(12,m/10),i=Math.floor(p),w=m<=120?PES[i]+((PES[i+1]??PES[i])-PES[i])*(p-i):PES[12]*(FIN-m)/(FIN-120);
    for(let e=0;e<NN;e++){v[e]=q[e]>.02?v[e]/q[e]:0;q[e]=Math.min(1,q[e]*1.02)*w}return fut[k]={v,q}}
  // la proyección va de 5 en 5 minutos; así todos los que preguntan por la misma hora reciben lo mismo
  const futuro=t=>proy(Math.max(1,Math.min(FIN/5,Math.round((t-d.t)/3e5))));
  // calcula las proyecciones por partes, para no trabar la página
  async function prep(){const a=d;for(let k=0;k<=FIN/5&&d===a;k++)if(!fut[k]){proy(k);await new Promise(r=>setTimeout(r))}}
  // barrido a una hora pasada: entre dos leídos se mueve la lluvia de uno hacia el otro
  function pasado(t){const c=d.c;if(t<c[0].t-6e5)return null;let i=c.length-1;while(i>0&&c[i].t>t)i--;const a=c[i],b=c[i+1];if(!b||Math.abs(t-a.t)<MN)return a;const L=(b.t-a.t)/MN;if(L>40)return t-a.t<12e5?a:b.t-t<12e5?b:null;if(b.t-t<MN)return b;const f=(t-a.t)/MN/L,A=lleva(a,f*L),B=lleva(b,(f-1)*L),v=new Float32Array(NN),q=new Float32Array(NN);for(let e=0;e<NN;e++){q[e]=A.q[e]*(1-f)+B.q[e]*f;v[e]=q[e]>.02?(A.v[e]*(1-f)+B.v[e]*f)/q[e]:0}return{v,q}}
  let kT=NaN,kD=null,kC=null;
  function en(t){if(!d)return null;if(kD===d&&kT===t)return kC;kD=d;kT=t;return kC=t>d.t+6e4?futuro(t):pasado(t)}
  const cel=(la,lo)=>{const r=Math.floor((NO-la)*100),k=Math.floor((lo-W)*100);return r>0&&k>0&&r<126&&k<126?r*N+k:-1};
  // en un punto: media de la celda y sus vecinas (unos 3 km); null si está fuera del alcance o no se ve
  function pt(la,lo,t){const e=cel(la,lo),c=e<0?null:en(t);if(!c)return null;let v=0,q=0;for(let i=-1;i<2;i++)for(let j=-1;j<2;j++){const z=e+i*N+j,p=c.q[z]*(i||j?.5:1);v+=c.v[z]*p;q+=p}return q/5>(t>d.t?.03:.4)?{v:v/q,q:Math.min(1,q/5)}:null}
  // mm acumulados en un punto y desde cuándo hay lectura
  function acu(la,lo,h){const a=d?.a.find(a=>a.h===h),e=cel(la,lo);if(!a||e<0)return null;let v=0,n=0;for(let i=-1;i<2;i++)for(let j=-1;j<2;j++){const b=a.b[e+i*N+j];if(b!==255){v+=(b/12)**2;n++}}return n>3?{v:v/n,t:a.t,k:d.k}:null}
  return{set,prep,en,pt,acu,cel,mueve:e=>d.m&&[dy[e]*66.6,dx[e]*66.4],N,F,W,NO,MM,FIN,get d(){return d},get t(){return d?.t||0},ok:n=>!!d&&n-d.t<25*MN,mov:()=>d?.g||null}})();

const CLI=(()=>{const H=36e5;let d=null;
  function set(j){if(!(j?.h0>0)||!Array.isArray(j.p)||j.p.length<24||j.p[0].length!==j.nla*j.nlo)throw Error('no se pudo leer');d=j;return d}
  const pos=(la,lo)=>{const y=(d.la-la)/d.d,x=(lo-d.lo)/d.d;if(y<0||x<0||y>d.nla-1||x>d.nlo-1)return null;const i=Math.min(d.nla-2,y|0),j=Math.min(d.nlo-2,x|0),f=y-i,g=x-j,z=i*d.nlo+j;return[z,(1-f)*(1-g),(1-f)*g,f*(1-g),f*g]};
  const bi=(a,b)=>a[b[0]]*b[1]+a[b[0]+1]*b[2]+a[b[0]+d.nlo]*b[3]+a[b[0]+d.nlo+1]*b[4];
  const hora=t=>Math.floor(t/H)-d.h0,cubre=t=>!!d&&hora(t)>=0&&hora(t)<d.p.length;
  // lluvia prevista en mm/h; suave: sin escalones de una hora a otra, solo para dibujar
  function p(la,lo,t,suave){if(!cubre(t))return NaN;const b=pos(la,lo);return b?campo(b,t,suave):NaN}
  function campo(b,t,suave){const h=hora(t);if(!suave)return bi(d.p[h],b)/10;const x=t/H-d.h0-.5,i=Math.max(0,Math.min(d.p.length-2,Math.floor(x))),f=Math.max(0,Math.min(1,x-i));return(bi(d.p[i],b)*(1-f)+bi(d.p[i+1],b)*f)/10}
  // viento, temperatura y demás a la hora t, entre las dos horas del modelo
  function w(la,lo,t){if(!d?.th?.length)return null;const b=pos(la,lo),x=t/H,T=d.th;if(!b||x<T[0]-1.5||x>T.at(-1)+1.5)return null;let i=0;while(i<T.length-2&&T[i+1]<=x)i++;const f=T.length>1?Math.max(0,Math.min(1,(x-T[i])/(T[i+1]-T[i]))):0,o={};for(const k in d.w){const A=d.w[k],u=bi(A[i],b);o[k]=A.length>1?u*(1-f)+bi(A[i+1],b)*f:u}
    o.T/=10;o.d/=10;o.v10=Math.hypot(o.u,o.v);o.de=(Math.atan2(-o.u,-o.v)*180/Math.PI+360)%360;o.g=Math.max(o.g,o.v10);o.hr=Math.min(100,100*Math.exp(17.625*o.d/(243.04+o.d)-17.625*o.T/(243.04+o.T)));o.arr=(Math.atan2(o.U,o.V)*180/Math.PI+360)%360;o.vt=Math.hypot(o.U,o.V)/2;return o}
  return{set,p,pos,campo,w,cubre,get d(){return d},ok:n=>!!d&&n-d.h0*H<30*H&&cubre(n)&&cubre(n+12*H)}})();

/* Lo que de verdad cayó cuando el pronóstico corregido daba cierta cantidad: 1 545 tramos de 6 horas y 282 días por estación,
   del 21 al 31 de diciembre de 2026. Con esto se dan probabilidades y márgenes, en vez de una sola cifra. */
const PRO=(()=>{const I=(X,Y,v)=>{if(!(v>X[0]))return Y[0];for(let i=1;i<X.length;i++)if(v<=X[i])return Y[i-1]+(Y[i]-Y[i-1])*(v-X[i-1])/(X[i]-X[i-1]);return Y.at(-1)},
  S=[0,1,2.2,4.4,8,13,22,43,90],SM=[0,.5,1.6,3.3,6.2,10.5,17,31,60],D=[0,5,8,15,27,44,70];
  return{llueve:v=>I(S,[.05,.16,.24,.41,.55,.61,.65,.72,.95],v),fuerte:v=>I(S,[0,.01,.02,.04,.13,.2,.28,.45,.95],v),
    // de cada 100 veces que se previó esa cantidad en 6 horas, cuántas hubo una hora de 7,6 mm o más (fuerte) o de más de 15 (extrema).
    // Medido con 1 575 casos del 21 al 30 de diciembre de 2026 en los pluviómetros de la región
    hf:v=>I(SM,[0,.01,.02,.06,.13,.2,.26,.44,.67],v),hx:v=>I(SM,[0,0,0,.01,.06,.1,.17,.27,.53],v),bajo:v=>I(D,[0,0,.5,1,4,4,8],v),alto:v=>I(D,[0,8,19,31,70,102,112],v)+Math.max(0,v-70)}})();
// índice de calor de la NOAA. Su fórmula simple y la completa no empalman cerca de 27 °C: ahí se pasa de una a otra poco a poco
function sensa(T,h){const f=T*1.8+32,s=.5*(f+61+(f-68)*1.2+h*.094);const m=(s+f)/2;let r=m;if(m>76){r=-42.379+2.04901523*f+10.14333127*h-.22475541*f*h-.00683783*f*f-.05481717*h*h+.00122874*f*f*h+.00085282*f*h*h-.00000199*f*f*h*h;if(h>85&&f<87)r+=(h-85)/10*(87-f)/5;const p=Math.min(1,(m-76)/7);r=m+(Math.max(r,m)-m)*p}return(r-32)/1.8}
if(typeof module!=='undefined')module.exports={NUB,CLI,PRO,sensa};
