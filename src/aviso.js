/* ---------- Aviso propio: empieza a llover ----------
   Sale de la serie del radar de la UDEP, barrido a barrido, así que la hora de inicio es la misma para todos, también para quien entra después.
   Empieza con dos barridos seguidos de 0,5 mm/h o más en la media de la ciudad, o con uno de 2,5 en la media o sobre uno de sus tres pluviómetros,
   y termina tras 20 minutos con la media por debajo de 0,3. El radar se lee cada 2 minutos y se publica unos 5 minutos después del barrido. */
const AV_Z=['el norte','el centro','Veintiséis de Octubre','Castilla','el sur','Catacaos'],AV_V=20*6e4;
function llEp(){const S=st.vr?.ser;if(!S)return null;let e=null,p=0,pt=0,u=0;
  for(const x of S){const c=x[3][0]*rf,v=Math.max(c,Math.max(...x[2])*rf);if(c>=.3||v>=2.5)u=x[0];if(e&&x[0]-u>AV_V)e=null;
    if(!e&&(v>=2.5||c>=.5&&p>=.5&&x[0]-pt<15*6e4))e={t:p>=.5&&x[0]-pt<15*6e4?pt:x[0],k:0,f:0,v:0};
    if(e){const k=rk(v);if(k>=3&&k>e.k){e.k=k;e.f=x[0];e.v=v}e.u=u}p=c;pt=x[0]}
  return e&&now()-u<AV_V+10*6e4?e:null}
const avL=a=>a.length<2?a[0]||'':a.slice(0,-1).join(', ')+' y '+a.at(-1);
function avDon(k=.5){const z=ZN.map((z,i)=>[AV_Z[i],aqui(z[1],z[2])]).filter(x=>x[1]?.r&&x[1].v>=k).map(x=>x[0]);return z.length>3?'la ciudad':avL(z)||'parte de la ciudad'}
let avOn=!!LS.get('avl',0),avC=null,avQ=0,avM=LS.get('avm',{}),avS=0,avF=0;
const avNot=()=>'Notification'in self?Notification.permission:'no';
// revisa cada lectura nueva del radar y avisa una sola vez por lluvia, otra si pasa a fuerte y otra si pasa a extrema
let avK=0;
function avChk(){if(mode!=='live'||!st.vr)return;if(avK!==st.vr.t){avK=st.vr.t;calcS()}const n=now(),e=llEp(),q=nowRain(),M=avM,fr=n-st.vr.t<25*6e4,A=[];
  let yv=null;if(yo&&fr){const a=aqui(yo.la,yo.lo),r=a?null:llu(yo.la,yo.lo,Math.min(n,NUB.t||0));yv=a?.r?a.v:r?.r?r.v:null}
  const enY=yv!==null&&yv>=.5,nY=enY&&avS&&n-avS<25*6e4&&!(M.y>n-45*6e4);
  if(e&&fr){if(!(M.u>=e.t)){if(n-e.t<40*6e4)A.push([`Empezó a llover en ${avDon()}${nY?', también donde estás':''}`,`Desde las ${hm(e.t)}.${q?` Ahora, ${m1(q.v)} mm por hora en promedio: ${min1(Math.max(1,rk(q.v)))}.`:''}`,Math.max(1,rk(q?.v||0))]);M.k=n-e.t<40*6e4?0:e.k}
    if(e.k>(M.k||0)&&n-e.f<25*6e4)A.push([`Lluvia ${min1(e.k)} en ${avDon(e.k>3?15:7.6)}`,`Hasta ${m1(e.v)} mm por hora a las ${hm(e.f)}. No cruces calles con agua ni bajes a sótanos.`,e.k]);
    M.k=Math.max(M.k||0,e.k);M.u=e.u}
  if(nY&&!A.length)A.push(['Empezó a llover donde estás',`Unos ${m1(yv)} mm por hora: ${min1(rk(yv))}.`,rk(yv)]);
  if(yv!==null){if(yv<.3)avS=n;else M.y=n}
  LS.set('avm',M);if(A.length)avDa(A.at(-1));else if(avC&&n-avQ>15*6e4)avCie();avTx(e)}
function avDa([a,b,k]){avC=[a,b,k];avQ=now();$('tA').className='k'+k;$('tAt').innerHTML=`<b>${esc(a)}</b> <span>${esc(b)}</span>`;$('tAs').hidden=avOn;$('tA').hidden=false;if(!as.classList.contains('open'))pad();
  if(!avOn)return;avSon(k);try{navigator.vibrate?.(k>2?[500,150,500,150,500]:[300,150,300])}catch{}
  if(avNot()==='granted')navigator.serviceWorker?.ready.then(r=>r.showNotification(a,{body:b,tag:'lluvia',renotify:true,icon:'img/gota.png',badge:'img/gota.png',lang:'es',vibrate:[300,150,300]})).catch(()=>{})}
function avCie(){avC=null;$('tA').hidden=true;pad()}
let avX=null;
function avSon(k){if(!avX||avX.state!=='running')return;const t=avX.currentTime;for(let i=0;i<(k>2?6:3);i++){const o=avX.createOscillator(),g=avX.createGain(),s=t+i*.32;o.frequency.value=i%2?660:880;g.gain.setValueAtTime(0,s);g.gain.linearRampToValueAtTime(.35,s+.02);g.gain.linearRampToValueAtTime(0,s+.26);o.connect(g).connect(avX.destination);o.start(s);o.stop(s+.28)}}
// el navegador solo deja sonar después de un toque en la página
const avDes=()=>{try{avX??=new(self.AudioContext||self.webkitAudioContext)();avX.resume()}catch{}};
const avSW=()=>'serviceWorker'in navigator?navigator.serviceWorker.register('sw.js').catch(()=>{}):0;
async function avPon(){avOn=!avOn;LS.set('avl',avOn?1:0);if(avOn){avDes();if(avNot()==='default')try{await Notification.requestPermission()}catch{}if(avNot()==='granted')avSW();setTimeout(()=>avSon(1),150);try{navigator.vibrate?.(200)}catch{}$('tAs').hidden=true;
    aviso(avNot()==='granted'?'Avisos activados: sonará y llegará una notificación cuando empiece a llover. Deja la página abierta.':'Avisos activados: sonará cuando empiece a llover. Deja la página abierta y a la vista.')}
  else aviso('Sonido y notificaciones apagados. El aviso seguirá saliendo en la pantalla.');avTx(llEp())}
function avTx(e){const n=now(),b=$('tB'),v=st.vr;b.classList.toggle('on',avOn);b.setAttribute('aria-pressed',avOn);b.setAttribute('aria-label',avOn?'Apagar el sonido y la notificación de lluvia':'Avisarme con sonido cuando empiece a llover');$('avI').checked=avOn;
  const ok=v&&n-v.t<25*6e4;$('avE').textContent=!ok&&!ya?'Leyendo el radar…':!ok?'El radar no está enviando datos ahora: el aviso puede no llegar.':e?`Llueve en la ciudad o en parte de ella desde las ${hm(e.t)}.`:`Sin lluvia en la ciudad según el radar de las ${hm(v.t)}. En cuanto empiece, saldrá el aviso.`;
  $('avN').textContent=avNot()==='denied'?'Tu navegador tiene bloqueadas las notificaciones de esta página; solo sonará.':avNot()==='no'?'Este navegador no permite notificaciones; solo sonará con la página a la vista.':'Solo funciona con la página abierta. Si la cierras o el teléfono la duerme, no llegará.'}
function avIni(){$('tB').onclick=$('tAs').onclick=avPon;$('avI').onchange=avPon;$('tAx').onclick=avCie;if(avOn){avSW();addEventListener('pointerdown',avDes,{once:true})}avTx(null)}
