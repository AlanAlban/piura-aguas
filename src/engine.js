// Motor 2D de inundación (esquema inercial local, Bates et al. 2010). Malla ~30.8 m.
// Se usa igual en el navegador (worker) y en las pruebas con node.
function FloodEngine(o){
  const {R,C,z,nman,idx,river}=o,N=R*C,DX=30.8,G=9.81;
  const h=new Float32Array(N),qx=new Float32Array(N),qy=new Float32Array(N),arr=new Float32Array(N).fill(-1),hmax=new Float32Array(N);
  const n2=new Float32Array(N);for(let i=0;i<N;i++)n2[i]=(nman[i]/1000)**2;
  const nst=river.Z.length,stage=new Float32Array(nst),QS=river.Q;
  const corr=[];for(let i=0;i<N;i++)if(idx[i]>=0)corr.push(i);
  const S={t:0,Q:0,out:0,vol:0,lost:0},spill=new Float32Array(nst),loss=new Float32Array(nst);
  function interpZ(s,q){const Z=river.Z[s];if(q<=QS[0])return Z[0]-(QS[0]-q)*.004;for(let k=1;k<QS.length;k++)if(q<=QS[k])return Z[k-1]+(Z[k]-Z[k-1])*(q-QS[k-1])/(QS[k]-QS[k-1]);return Z[QS.length-1]}
  // capU: capacidad tramo Ejidos-Bolognesi; capB: aguas abajo de Bolognesi
  function setRiver(Q,capU,capB){S.Q=Q;S.capU=capU;S.capB=capB;
    restage()}
  // lámina de cada tramo con el caudal que le queda: Q menos lo que ya se salió aguas arriba
  function restage(){for(let s=0;s<nst;s++)stage[s]=zAt(s,S.Q-loss[s])}
  const src=[];// rotura/desborde confirmado: {cell,q}
  function setBreaches(list){src.length=0;for(const b of list)src.push({c:b.cell,q:b.q});for(const b of list)fixed[((b.cell/C|0)/TS|0)*TC+((b.cell%C)/TS|0)]=1;cnt=0}
  // Entradas documentadas (compuertas, puente, diques). Vertedero ancho q=1,7·L·d^1,5: d es la lámina del río
  // sobre la que tenía con el caudal q0 en que se abre; un dique, además, se erosiona e metros en una hora
  // y queda abierto aunque el río baje. {c:celda, s:estación, q0, L, e}
  let ent=[];function setEntries(list){ent=list.map(x=>({...x,on:x.on||0,q:0}));for(const x of ent)fixed[((x.c/C|0)/TS|0)*TC+((x.c%C)/TS|0)]=1;cnt=0}
  const zAt=(s,q)=>{const w=Math.min(1,Math.max(0,(river.km[s]-12.8)/1));return interpZ(s,q*((1-w)*o.baseU/S.capU+w*o.baseB/S.capB))};
  // teselas activas de 16x16: solo se calcula donde hay agua o puede llegar pronto
  const TS=16,TR=Math.ceil(R/TS),TC=Math.ceil(C/TS),wet=new Uint8Array(TR*TC),fixed=new Uint8Array(TR*TC);let act=[],cnt=0;
  for(const c of corr)fixed[((c/C|0)/TS|0)*TC+((c%C)/TS|0)]=1;
  const P73=new Float32Array(4096);for(let i=0;i<4096;i++)P73[i]=Math.pow((i+.5)*.005,-7/3); // hf^(-7/3), paso 5 mm
  function retile(){act=[];for(let r=0;r<TR;r++)for(let c=0;c<TC;c++){let on=0;for(let i=-1;i<2&&!on;i++)for(let j=-1;j<2;j++){const a=r+i,b=c+j;if(a>=0&&b>=0&&a<TR&&b<TC&&(wet[a*TC+b]||fixed[a*TC+b])){on=1;break}}if(on)act.push(r*TC+c)}}
  let mxH=1;S.ent=()=>ent.map(x=>x.q);
  function flux(q,i,j,gd){const hi=h[i],hj=h[j];if((hi<1e-3&&hj<1e-3)||(idx[i]>=0&&idx[j]>=0))return 0;
    const zi=z[i],zj=z[j],a=zi+hi,d=zj+hj,hf=(a>d?a:d)-(zi>zj?zi:zj);if(hf<1e-3)return 0;
    const k=hf*200|0;q=(q+gd*hf*(a-d)/DX)/(1+gd*n2[i]*(q<0?-q:q)*P73[k>4095?4095:k]);const m=2.1932*hf*Math.sqrt(hf);return q>m?m:q<-m?-m:q}
  function step(maxdt){
    if(cnt++%8==0){retile();if(S.t)restage()}
    for(let k=0;k<corr.length;k++){const c=corr[k],v=stage[idx[c]]-z[c];h[c]=v>0?v:0}
    const dt=Math.min(maxdt,.6*DX/Math.sqrt(G*Math.max(mxH,.6)),12),gd=G*dt;
    for(const t of act){const tr=(t/TC|0)*TS,tc=(t%TC)*TS,re=Math.min(R,tr+TS),ce=Math.min(C,tc+TS);
      for(let r=tr;r<re;r++)for(let k=tc,i=r*C+tc;k<ce;k++,i++){if(k<C-1)qx[i]=flux(qx[i],i,i+1,gd);if(r<R-1)qy[i]=flux(qy[i],i,i+C,gd)}}
    spill.fill(0);let out=0;for(let k=0;k<corr.length;k++){const i=corr[k];let v=0;if(idx[i+1]<0)v+=qx[i];if(idx[i-1]<0)v-=qx[i-1];if(i+C<N&&idx[i+C]<0)v+=qy[i];if(i>=C&&idx[i-C]<0)v-=qy[i-C];if(v)spill[idx[i]]+=v*DX}
    for(const x of ent)spill[x.s]+=x.q;
    const kr=Math.min(1,dt/900),mxl=.8*S.Q;for(let s=0;s<nst;s++){out+=spill[s];const v=out<0?0:out>mxl?mxl:out;loss[s]+=(v-loss[s])*kr}S.out=out;
    const f=dt/DX;let vol=0,mx=0;
    for(const t of act){const tr=(t/TC|0)*TS,tc=(t%TC)*TS,re=Math.min(R,tr+TS),ce=Math.min(C,tc+TS);let w=0;
      for(let r=tr;r<re;r++)for(let k=tc,i=r*C+tc;k<ce;k++,i++){if(idx[i]>=0)continue;
        let d=-qx[i]-qy[i];if(k>0)d+=qx[i-1];if(r>0)d+=qy[i-C];
        let v=h[i]+f*d;if(v<0)v=0;if(r==0||r==R-1||k==0||k==C-1){S.lost+=v*DX*DX;v=0}
        h[i]=v;if(v>1e-3){w=1;vol+=v;if(v>mx)mx=v;if(v>hmax[i])hmax[i]=v;if(v>.1&&arr[i]<0)arr[i]=S.t}}
      wet[t]=w}
    for(const x of ent){if(!x.on&&S.Q-loss[x.s]>x.q0)x.on=1e-9;let d=0;if(x.on){x.on=Math.min(1,x.on+dt/3600);const zr=stage[x.s],si=zAt(x.s,x.q0)-x.e*x.on;d=Math.min(zr-si,zr-z[x.c]-h[x.c])}
      x.q=d>0?Math.min(.15*S.Q,1.7*x.L*d*Math.sqrt(d)):0;if(x.q){h[x.c]+=x.q*dt/DX/DX;S.vent=(S.vent||0)+x.q*dt;wet[((x.c/C|0)/TS|0)*TC+((x.c%C)/TS|0)]=1;if(h[x.c]>mx)mx=h[x.c]}}
    for(const s of src){h[s.c]+=s.q*dt/DX/DX;wet[((s.c/C|0)/TS|0)*TC+((s.c%C)/TS|0)]=1;if(h[s.c]>mx)mx=h[s.c]}
    mxH=mx;S.vol=vol*DX*DX;S.t+=dt;return dt;
  }
  function advance(sec){let t=0,n=0;while(t<sec-1e-6){t+=step(sec-t);n++}return n}
  function dry(){h.fill(0);qx.fill(0);qy.fill(0);arr.fill(-1);hmax.fill(0);S.t=0;loss.fill(0);S.lost=0;S.vol=0;S.vent=0;ent.forEach(x=>{x.on=0;x.q=0});wet.fill(0);cnt=0;mxH=1}
  return {S,h,arr,hmax,setRiver,setBreaches,setEntries,loss,advance,dry,stage,idx,z,R,C};
}
if(typeof module!=='undefined')module.exports=FloodEngine;
