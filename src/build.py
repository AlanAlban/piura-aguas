# Une todo en un solo archivo: python3 build.py -> ../index.html
import re,sys,pathlib,base64
s=pathlib.Path(__file__).parent;r=lambda p:(s/p).read_text(encoding='utf-8');js=lambda t:re.sub(r'</(script)',r'<\\/\1',t,flags=re.I)
h=r('index.src.html')
for k,v in{'/*MLCSS*/':r('vendor/maplibre-gl.css'),'/*CSS*/':r('style.css'),'/*DATA*/':r('data.json').replace('</','<\\/'),'/*PUE*/':(s.parent/'puentes.json').read_text(encoding='utf-8').replace('</','<\\/'),'/*SNAP*/':r('snap.json').replace('</','<\\/'),'/*FC*/':r('fc.json'),'/*OBS*/':js(r('obs.js')),'/*ML*/':js(r('vendor/maplibre-gl.js')),'/*ENGINE*/':js(r('engine.js')),'/*GOES*/':js(r('goes.js')),'/*GLM*/':js(r('glm.js')),'/*WASM*/':base64.b64encode((s/'inun.wasm').read_bytes()).decode(),'/*NUBES*/':js(r('nubes.js')),'/*UI*/':js(r('ui.js').replace('/*CIELO*/',r('cielo.js')+r('distr.js')+r('aviso.js')+r('busca.js')))}.items():
    assert h.count(k)==1,k;h=h.replace(k,v)
import hashlib;R=s.parent/'region';h=h.replace('/*RV*/',hashlib.sha1((R/'region.js').read_bytes()+(R/'region.json').read_bytes()).hexdigest()[:8])
h=h.replace('/*ZV*/',hashlib.sha1((R/'z'/'zonas.json').read_bytes()+b''.join(p.read_bytes() for p in sorted((R/'z').glob('*_*.json')))).hexdigest()[:8])
h=h.replace('/*LV*/',hashlib.sha1((R/'lugares.json').read_bytes()).hexdigest()[:8])
v=hashlib.sha1(h.encode()).hexdigest()[:8];assert h.count('/*VER*/')==1;h=h.replace('/*VER*/',v);(s.parent/'version.json').write_text('{"v":"%s"}\n'%v)
(s.parent/'index.html').write_text(h,encoding='utf-8');print(len(h)//1024,'KB')
