// Rayos del GLM de GOES-19: de cada archivo (uno cada 20 s, ~250 KB) solo se piden los tres arreglos necesarios, ~3 KB
const GLM={B:'https://noaa-goes19.s3.amazonaws.com/',P:{la:139625,lo:120761,t:103993},
 async rng(k,a,n){const r=await fetch(this.B+k,{headers:{Range:`bytes=${a}-${a+n-1}`},signal:AbortSignal.timeout(15000)});if(!r.ok)throw Error('error '+r.status);return new DataView(await r.arrayBuffer())},
 async list(t){const d=new Date(t),j=Math.floor((Date.UTC(d.getUTCFullYear(),d.getUTCMonth(),d.getUTCDate())-Date.UTC(d.getUTCFullYear(),0,0))/864e5),z=(n,w=2)=>String(n).padStart(w,'0');
  const r=await fetch(`${this.B}?list-type=2&prefix=GLM-L2-LCFA/${d.getUTCFullYear()}/${z(j,3)}/${z(d.getUTCHours())}/&start-after=GLM-L2-LCFA/${d.getUTCFullYear()}/${z(j,3)}/${z(d.getUTCHours())}/OR_GLM-L2-LCFA_G19_s${d.getUTCFullYear()}${z(j,3)}${z(d.getUTCHours())}${z(d.getUTCMinutes())}`,{signal:AbortSignal.timeout(15000)});if(!r.ok)throw Error('error '+r.status);return[...(await r.text()).matchAll(/<Key>([^<]+)</g)].map(m=>m[1])},
 time(k){const m=k.match(/_s(\d{4})(\d{3})(\d\d)(\d\d)(\d\d)/);return Date.UTC(+m[1],0,+m[2],+m[3],+m[4],+m[5])},
 // archivos entre dos instantes (cruza la hora si hace falta)
 async keys(a,z){const L=[await this.list(a)];if(Math.floor(a/36e5)!==Math.floor(z/36e5))L.push(await this.list(Math.floor(z/36e5)*36e5));return L.flat().sort()},
 async arr(k,o,inflate,w){const v=await this.rng(k,o,72);if(v.getUint32(0)!==0x54524545)throw Error('no se pudo leer');const n=v.getUint32(24,true),at=v.getUint32(48,true),c=await this.rng(k,at,n),u=await inflate(new Uint8Array(c.buffer)),N=u.length/w,r=new Uint8Array(u.length);for(let i=0;i<N;i++)for(let b=0;b<w;b++)r[i*w+b]=u[b*N+i];return new DataView(r.buffer)},
 // [ms, lat, lon] de cada destello dentro del recuadro
 async read(k,box,inflate){const[A,O,T]=await Promise.all([[this.P.la,4],[this.P.lo,4],[this.P.t,2]].map(p=>this.arr(k,p[0],inflate,p[1]))),n=Math.min(A.byteLength/4,T.byteLength/2),s=this.time(k),r=[];
  for(let i=0;i<n;i++){const la=A.getFloat32(i*4,true),lo=O.getFloat32(i*4,true);if(la>box[0]&&la<box[1]&&lo>box[2]&&lo<box[3])r.push([Math.round(s+(T.getUint16(i*2,true)*.00038147560553625226-5)*1000),+la.toFixed(3),+lo.toFixed(3)])}return r}};
if(typeof module!=='undefined')module.exports=GLM;
