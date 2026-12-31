// Lector mínimo por rangos HTTP de los netCDF-4 (HDF5) de GOES-19 en AWS: baja ~250 KB en vez de 24 MB
const GOES={B:'https://noaa-goes19.s3.amazonaws.com/',
 async rng(k,a,n){const r=await fetch(this.B+k,{headers:{Range:`bytes=${a}-${a+n-1}`}});if(!r.ok)throw Error('GOES '+r.status);return new DataView(await r.arrayBuffer())},
 async list(d){const j=Math.floor((Date.UTC(d.getUTCFullYear(),d.getUTCMonth(),d.getUTCDate())-Date.UTC(d.getUTCFullYear(),0,0))/864e5);
  const p=`ABI-L2-CMIPF/${d.getUTCFullYear()}/${String(j).padStart(3,'0')}/${String(d.getUTCHours()).padStart(2,'0')}/OR_ABI-L2-CMIPF-M6C13`;
  const r=await fetch(this.B+'?list-type=2&prefix='+p);if(!r.ok)throw Error('GOES '+r.status);const t=await r.text();return [...t.matchAll(/<Key>([^<]+)</g)].map(m=>m[1])},
 time(k){const m=k.match(/_s(\d{4})(\d{3})(\d{2})(\d{2})/);return Date.UTC(+m[1],0,+m[2],+m[3],+m[4])},
 async recent(n,now=Date.now()){const hs=Math.ceil(n/6)+1,L=await Promise.all([...Array(hs)].map((_,i)=>this.list(new Date(now-i*36e5)).catch(()=>[])));return L.flat().sort().slice(-n)},
 // árbol B v1 de fragmentos: clave = tamaño(4) filtro(4) offsets(3x8), hijo(8)
 node(v,o){if(v.getUint32(o)!==0x54524545)throw Error('GOES: formato inesperado');const lv=v.getUint8(o+5),n=v.getUint16(o+6,true),e=[];let p=o+24;
  for(let i=0;i<n;i++,p+=40)e.push({size:v.getUint32(p,true),r:v.getUint32(p+8,true),c:v.getUint32(p+16,true),at:v.getUint32(p+32,true)+v.getUint32(p+36,true)*2**32});return{lv,e}},
 async read(k,r0,r1,c0,c1,inflate){const T=226,W=c1-c0,out=new Float32Array((r1-r0)*W).fill(NaN);
  const hd=await this.rng(k,84000,8000);let root=null;// hay dos árboles raíz: temperatura (CMI) y calidad (DQF); el de temperatura apunta antes en el archivo
  for(let i=0;i<5300;i++)if(hd.getUint32(i)===0x54524545&&hd.getUint8(i+4)===1&&hd.getUint8(i+5)===1){const q=this.node(hd,i);if(!root||q.e[0].at<root.e[0].at)root=q}
  if(!root)throw Error('GOES: índice no hallado');
  const want=[];for(let r=Math.floor(r0/T);r*T<r1;r++)for(let c=Math.floor(c0/T);c*T<c1;c++)want.push([r*T,c*T]);
  const cache={};const leaf=async(r,c)=>{let b=null;for(const e of root.e)if(e.r<r||(e.r===r&&e.c<=c))b=e;const n=await(cache[b.at]??=this.rng(k,b.at,2616).then(v=>this.node(v,0)));return n.e.find(e=>e.r===r&&e.c===c)};
  await Promise.all(want.map(async([R,C])=>{const e=await leaf(R,C);if(!e)return;const v=await this.rng(k,e.at,e.size),u=await inflate(new Uint8Array(v.buffer)),N=T*T;
   for(let i=0;i<T;i++)for(let j=0;j<T;j++){const y=R+i,x=C+j;if(y<r0||y>=r1||x<c0||x>=c1)continue;const q=i*T+j,s=u[q]|u[N+q]<<8;if(s<4095)out[(y-r0)*W+x-c0]=s*.06145332+89.62}}));return out},
 // lat/lon -> fila/columna de la malla fija de 2 km (GOES-Este, 75.2° O nominal 75.0)
 px(lat,lon){const a=6378137,b=6356752.31414,H=35786023+a,l0=-75*Math.PI/180,la=lat*Math.PI/180,lo=lon*Math.PI/180,e2=1-(b/a)**2,pc=Math.atan((b/a)**2*Math.tan(la)),rc=b/Math.sqrt(1-e2*Math.cos(pc)**2),
  sx=H-rc*Math.cos(pc)*Math.cos(lo-l0),sy=-rc*Math.cos(pc)*Math.sin(lo-l0),sz=rc*Math.sin(pc),x=Math.asin(-sy/Math.hypot(sx,sy,sz)),y=Math.atan(sz/sx);return[(y-.151844)/-5.6e-5,(x+.151844)/5.6e-5]},
 // relación IR-lluvia (Vicente et al. 1998, auto-estimator): mm/h
 rain(T){return T>235?0:Math.min(100,1.1183e11*Math.exp(-.036382*Math.pow(T,1.2)))}
};
if(typeof module!=='undefined')module.exports=GOES;
