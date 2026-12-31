// Renueva la copia de respaldo que lleva la página dentro (snap.json): node copia.js
const OBS=require('./obs.js'),fs=require('fs'),R='https://raw.githubusercontent.com/AlanAlban/piura-aguas/datos/rio.json';
const p=async(u,k)=>{const r=await fetch(u);if(!r.ok)throw Error(u+' '+r.status);return r[k]()};
(async()=>{const o=await OBS.load(u=>p(u,'json'),u=>p(u,'text')),d=await p(R+'?t='+Date.now(),'json');delete o.via;o.rio={rev:d.rev,l:d.l,ev:d.ev,pt:d.pt||[]};
  fs.writeFileSync(__dirname+'/snap.json',JSON.stringify(o));console.log(new Date(o.gen).toISOString(),JSON.stringify(o).length,'bytes',o.s.P.at(-1),d.l.at(-1))})();
