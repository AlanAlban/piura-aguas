# Índice del buscador: barrios, poblados, calles y servicios de toda la región Piura.
# Datos abiertos de Overture Maps (incluye OpenStreetMap). Uso: python3 lugares.py <carpeta con place/segment/division/division_area.parquet>
import sys,re,json,math,struct,unicodedata,collections,pathlib
import pyarrow.parquet as pq,shapely
A=pathlib.Path(sys.argv[1]);R=pathlib.Path(__file__).resolve().parent
nz=lambda s:re.sub(r'[^a-z0-9ñ ]+',' ',unicodedata.normalize('NFD',s.lower().replace('ñ','\1')).encode('ascii','ignore').decode().replace('\1','ñ')).strip()
km=lambda a,b,c,d:math.hypot((a-c)*110.6,(b-d)*110.9)
leer=lambda f,c:pq.read_table(A/f,columns=c).to_pylist()
reg=next(shapely.from_wkb(x['geometry']) for x in leer('division_area.parquet',['names','subtype','geometry']) if x['subtype']=='region' and x['names']['primary']=='Piura')
pr=shapely.prepared.prep(reg) if hasattr(shapely,'prepared') else reg;dentro=lambda la,lo:shapely.contains_xy(reg,lo,la)
# distrito: el de la zona conocida más cercana (ciudad y distritos); si no hay, lo calcula la página por distancia
Z=[(b['lat'],b['lon'],b['d']) for b in json.load(open(R.parent/'src'/'data.json'))['basins']]+[(b[2],b[3],b[4]) for b in json.load(open(R/'z'/'zonas.json'))['b']]
DN=sorted({z[2] for z in Z});G=collections.defaultdict(list)
for z in Z:G[int(z[0]*50),int(z[1]*50)].append(z)
def dist(la,lo):
    i,j=int(la*50),int(lo*50);b=min(((km(la,lo,z[0],z[1]),z[2]) for a in(-1,0,1) for c in(-1,0,1) for z in G.get((i+a,j+c),())),default=(9,0));return DN.index(b[1]) if b[0]<1.5 else -1
L=[];visto=collections.defaultdict(list)
def mete(n,k,la,lo,r=.4):
    n=re.sub(r'\s+',' ',n or '').strip(' .,-|"');n=n.title() if n.isupper() and len(n)>5 else n
    if not 3<=len(n)<=70 or '|' in n or not dentro(la,lo):return
    q=(nz(n),k)
    if not q[0] or any(km(la,lo,*p)<r for p in visto[q]):return
    visto[q].append((la,lo));L.append((n,k,dist(la,lo),round(la*1e4),round(lo*1e4)))
# 1 barrio, 2 poblado
for x in leer('division.parquet',['names','subtype','class','geometry']):
    w=x['geometry'];e='<' if w[0]==1 else '>';lo,la=struct.unpack(e+'2d',w[5:21])
    if x['subtype'] in('neighborhood','microhood','macrohood'):mete(x['names']['primary'],1,la,lo,.6)
    elif x['subtype']=='locality':mete(x['names']['primary'],2,la,lo,1)
# servicios: 4 salud, 5 enseñanza, 6 bomberos y policía, 7 municipio y Estado, 8 iglesia, 9 mercado o centro comercial, 10 parque o plaza, 11 estadio, 12 terminal o aeropuerto, 13 grifo
RX=[(6,r'\b(bomberos|comisaria|serenazgo)\b',.5),(4,r'\b(hospital|centro de salud|puesto de salud|posta medica|clinica|policlinico|cesamica|essalud|establecimiento de salud|cruz roja)\b',.6),(7,r'\b(municipalidad|palacio municipal|gobierno regional|coer|indeci|defensa civil|fiscalia|poder judicial|reniec|ugel|prefectura)\b',.6),
 (5,r'\b(colegio|institucion educativa|i e|ie|i e p|iep|universidad|instituto|senati|jardin|cetpro|liceo|escuela)\b',.7),(12,r'\b(aeropuerto|terminal|terrapuerto|paradero)\b',.7),(11,r'\b(estadio|coliseo|complejo deportivo|polideportivo)\b',.6),(9,r'\b(mercado|mall|mallplaza|real plaza|open plaza|ejidos plaza|centro comercial|plaza vea|tottus|sodimac|promart|maestro|metro|makro)\b',.7),
 (10,r'\b(parque|plaza de armas|plazuela|plaza|ovalo|malecon)\b',.6),(8,r'\b(iglesia|parroquia|catedral|capilla|santuario|basilica)\b',.7),(13,r'\b(grifo|estacion de servicio|primax|repsol|petroperu)\b',.7)]
NO=re.compile(r'jorge chavez|dental|veterinari|odonto|restaurant|polleria|hotel|hostal|ceviche|academia|asesor|inmobiliaria|masaje|estetic|belleza|lenceria|boutique|fans|promo|lima\b|tumbes|chiclayo|lambayeque|guayaquil')
DI=[(nz(a),float(b),float(c)) for a,b,c in re.findall(r"\['([^']+)','[^']+',(-[\d.]+),(-[\d.]+)\]",(R.parent/'src'/'cielo.js').read_text(encoding='utf-8'))]
# un servicio que nombra a otro distrito está mal ubicado en la fuente: se descarta
mal=lambda q,la,lo:any(re.search(r'\b'+d+r'\b',q) and km(la,lo,a,b)>15 for d,a,b in DI) or 'euroandino' in q and lo>-81
for x in sorted(leer('place.parquet',['names','confidence','bbox']),key=lambda x:-x['confidence']):
    n=x['names']['primary'] or '';q=nz(n)
    if NO.search(q) or len(q)>60:continue
    for k,r,c in RX:
        if re.search(r,q):
            la,lo=x['bbox']['ymin'],x['bbox']['xmin']
            if 'aeropuerto' in q:n=re.sub(r'^.*$', 'Aeropuerto de Piura' if 'concha' in q else 'Aeropuerto de Talara' if 'montes' in q else '',n)
            if x['confidence']>=c and n and not mal(q,la,lo):mete(n,k,la,lo,20 if k in(4,6,7,12) else .35)
            break
# 3 calle: una entrada por nombre y sector
C=collections.defaultdict(list)
for x in leer('segment.parquet',['names','class','bbox']):
    b=x['bbox'];la,lo=(b['ymin']+b['ymax'])/2,(b['xmin']+b['xmax'])/2;n=x['names']['primary']
    if dentro(la,lo):C[n].append((la,lo))
for n,P in C.items():
    while P:
        a=P[0];g=[p for p in P if km(*a,*p)<4];la,lo=(sum(p[i] for p in g)/len(g) for i in(0,1));m=min(g,key=lambda p:km(la,lo,*p));mete(n,3,*m,2.5);P=[p for p in P if km(*a,*p)>=4]
L.sort(key=lambda a:(a[1],nz(a[0])));o={'v':1,'d':DN,'l':'\n'.join('|'.join(map(str,a)) for a in L)}
(R/'lugares.json').write_text(json.dumps(o,ensure_ascii=False,separators=(',',':')),encoding='utf-8');print(len(L),collections.Counter(a[1] for a in L))
