"""Lee las cifras oficiales de caudal en la ciudad de Piura (COER y PECHP), los avisos de evacuación
y los titulares sobre los puentes, y escribe rio.json.

El COER y el PECHP miden en el puente Sánchez Cerro y la presa Los Ejidos. Hay dos caminos para leerlos:
1. La cuenta del COER en X (@CoerPiuraRegion), que publica un reporte por hora. Se lee por la API oficial de X y solo
   si existe X_BEARER_TOKEN (secreto del repositorio). Cuesta 0,005 dólares por publicación leída; ver TOPE_X.
2. Las notas de prensa que copian sus comunicados. Una cifra solo se acepta si la nota la da junto con su hora y su
   lugar; las demás se dejan fuera.
3. coer.json: lecturas copiadas a mano de las publicaciones del COER en Facebook. Facebook prohíbe leer sus páginas de forma
   automática sin permiso escrito, así que este programa no lo hace; la página web muestra esas publicaciones con su visor oficial.
Uso: python rio.py <rio.json anterior o inexistente> <salida> [todo]
Con «todo» lee también RPP e Infobae, que son archivos más pesados. Solo usa la biblioteca estándar.
"""
import datetime as dt, email.utils, html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

UA = {'User-Agent': 'Mozilla/5.0 (compatible; piura-aguas/1.0)'}
LIMA = dt.timezone(dt.timedelta(hours=-5))
MES = {m: i + 1 for i, m in enumerate('enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre'.split())} | {'setiembre': 9}
DIA = 'lunes martes miércoles jueves viernes sábado domingo'.split()
NUM = r'(\d{1,2}[.,  ]\d{3}(?:[.,]\d{1,2})?|\d{3,4}(?:[.,]\d{1,2})?)'
Q = re.compile(NUM + r'\s*(?:metros\s+c[úu]bicos|m\s?[³3]\s?/\s?s|m3s)', re.I)
SUF = r'(a\.?\s?m\b|p\.?\s?m\b|horas|de la (?:mañana|tarde|noche|madrugada)|del mediod[ií]a)'
HORA = re.compile(r'\blas?\s+(\d{1,2})(?:[:.](\d\d))?(?!\d|[.,]\d|\s*(?:m[³3]|metros|%))\s*' + SUF + r'?|\b(\d{1,2})[:.](\d\d)\s*' + SUF, re.I)
LUGAR = re.compile(r's[áa]nchez\s+cerro|(?:los\s+)?ejidos', re.I)
OTRO = re.compile(r'tambogrande|chulucanas|[ñn][áa]cara|eguiguren|chira|sullana|poechos|ardilla|alamor|salitral|tumbes|macar[áa]|quiroz|simón rodr[ií]guez|canal', re.I)
# frases que no son una lectura: umbrales, pronósticos, comparaciones con otros años
NO = re.compile(r'podr[ií]a|prev[ée]|pron[óo]stic|se espera|estima|alcanzar[ií]a|llegar[ií]a|a partir de|desde los|establecid[oa] en|valor referencial|2017|2023|1998|1983|hist[óo]ric|capacidad|por encima|por debajo|supera(?:r)? en|diferencia|aument[óo] en|reducci[óo]n', re.I)

UMB = re.compile(r',\s*(?:(?:y|con lo que|por lo que|lo que)\s+)?(?:super|rebas|sobrepas|por encima|por debajo|ubic|a solo|a \d)(?:[^,;]|,(?=\d))*?\bumbral\b(?:[^,;]|,(?=\d))*', re.I)
EST = re.compile(r'(?:estaci[óo]n\s+)?(?:(?:en|puente|pte\.?|presa(?: derivadora)?|r[ií]o piura(?: en)?)\s+)*(s[áa]nchez\s+cerro|(?:los\s+)?ejidos|tambo\s?grande|chulucanas)\s*:?\s*', re.I)


CUENTA, MX, TOPE_X = 'CoerPiuraRegion', 'COER en X', 300  # TOPE_X: publicaciones por día, como mucho 1,50 dólares
MF, OF = 'COER en Facebook', ('COER en X', 'COER en Facebook')  # lo que publica el propio COER


def baja(u, t=25, h=None):
    fin, o = time.monotonic() + t, []
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA | (h or {})), timeout=15) as r:
        while b := r.read1(65536):
            o.append(b)
            if time.monotonic() > fin:
                raise TimeoutError
    return b''.join(o).decode('utf-8', 'ignore')


def numero(s):
    s = re.sub(r'[  ]', '', s)
    m = re.fullmatch(r'(\d{1,2})[.,](\d{3})(?:[.,](\d+))?', s) or re.fullmatch(r'(\d{3,4})()(?:[.,](\d+))?', s)
    return float(m[1] + m[2] + '.' + (m[3] or '0')) if m else None


def frases(cuerpo):
    """Párrafos de la nota, partidos en frases sin romper cifras ni «a. m.»."""
    for p in re.findall(r'<(?:p|li|h2|h3)\b[^>]*>(.*?)</(?:p|li|h2|h3)>', cuerpo, re.S):
        p = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', p))).strip()
        for f in re.split(r'(?<=[a-záéíóúñ)³»”"\d])\.\s+(?=[A-ZÁÉÍÓÚÑ¿¡«“"])', p):
            if f:
                yield f


def lecturas(cuerpo, pub, url, medio):
    """Lecturas con caudal, hora y lugar en la misma frase. pub: fecha de publicación (Lima)."""
    R, FR = {}, list(frases(cuerpo))
    for i, f0 in enumerate(FR):
        # «… alcanzó 1.955 m³/s en Los Ejidos. La medición corresponde a las 9:00 a. m. de este jueves…»
        if i + 1 < len(FR) and not HORA.search(f0) and not Q.search(FR[i + 1]) and re.match(r'(?:La|Esta|Dicha|El|Este|Dicho) (?:medici[óo]n|lectura|cifra|registro|dato|reporte|caudal) (?:corresponde|se registr[óo]|fue \w+) a las? \d', FR[i + 1]):
            f0 += ', ' + FR[i + 1]
        # «Proyecto Especial Chira Piura» es quien mide, no el río Chira
        f0 = re.sub(r'(?:Proyecto\s+)?Especial\s+Chira[\s-]+Piura', 'PECHP', f0, flags=re.I)
        for f in re.split(r',?\s+mientras (?:que|tanto)\b|;|,\s+en tanto\b', f0):
            # «… registró 2,014 m³/s, superando el umbral de alerta roja establecido en 1,900 m³/s»: el umbral se aparta, no anula la lectura
            if NO.search(f) or len(Q.findall(f)) > 1:
                f = UMB.sub('', f)
            q = [(m.start(), m.end(), numero(m[1])) for m in Q.finditer(f)]
            h = [(m.start(), m.end(), int(m[1] or m[4]), int(m[2] or m[5] or 0), (m[3] or m[6] or '').lower().replace(' ', '').replace('.', '')) for m in HORA.finditer(f)]
            h = [x for x in h if x[2] < 24 and x[3] < 60]
            if not q or not h or not LUGAR.search(f) or OTRO.search(f) or NO.search(f):
                continue
            d = {(int(a), b.lower()) for a, b in re.findall(r'\b(\d{1,2}) de (' + '|'.join(MES) + r')\b', f, re.I)}
            w = {i for i, x in enumerate(DIA) if re.search(r'\b' + x + r'\b', f, re.I)}
            if len(d) > 1 or len(w) > 1 or re.search(r'\bayer\b|\bprevio|\banterior', f, re.I):
                continue
            # «pasó de 1.742 a las 06:00 a 1.824 a las 10:00»: cada cifra va con la hora que le sigue
            pega = [(a[2], b) for a in q for b in h if 0 <= b[0] - a[1] <= 14 and re.fullmatch(r'[\s)(m³/s,]*(?:a|de)?\s*', f[a[1]:b[0]])]
            if len({x[2] for x in q}) == 1 and len({x[2:4] for x in h}) == 1:
                pares = [(q[0][2], h[0])]
            elif len({x[2] for x in q}) == 1 and pega:
                pares = pega[:1]
            elif len(pega) == len(q):
                pares = pega
            else:
                continue  # no se sabe qué cifra va con qué hora
            for v, (_, _, H, M, z) in pares:
                if v is None or not 20 <= v <= 6000:
                    continue
                if z in ('pm', 'delatarde', 'delanoche') and H < 12:
                    H += 12
                elif z in ('am', 'delamadrugada', 'delamañana') and H == 12:
                    H = 0
                if d:
                    dd, mm = next(iter(d))
                    try:
                        t = dt.datetime(pub.year - (MES[mm] > pub.month), MES[mm], dd, H, M, tzinfo=LIMA)
                    except ValueError:
                        continue
                else:
                    t = pub.replace(hour=H, minute=M, second=0, microsecond=0)
                    if w:
                        t -= dt.timedelta(days=(t.weekday() - next(iter(w))) % 7)
                    elif t > pub:
                        t -= dt.timedelta(days=1)
                if not z and H < 13 and pub - t > dt.timedelta(hours=10):
                    continue  # «a las 4:00» sin decir si fue mañana o tarde
                if not dt.timedelta(minutes=-5) <= pub - t <= dt.timedelta(hours=36):
                    continue
                k = int(t.timestamp() * 1000)
                R.setdefault(k, {'t': k, 'q': round(v, 1), 'l': 'puente Sánchez Cerro' if re.search(r'cerro', f, re.I) else 'presa Los Ejidos',
                                 'o': 'COER' if re.search(r'\bCOER\b|Operaciones de Emergencia', f) else 'PECHP' if 'PECHP' in f else 'COER' if re.search(r'\bCOER\b', cuerpo) else 'PECHP', 'u': url, 'm': medio})
    return list(R.values())


def listas(cuerpo, pub, url, medio):
    """«…registraron incrementos a las 10:00 de la mañana. Chulucanas: 1,103.0 m³/s. Tambogrande: … Puente Sánchez Cerro: …».
    La hora es la última que se dijo antes de la lista, en una frase que habla de las estaciones o del reporte."""
    R, h, sitio = [], None, None
    for f in frases(cuerpo):
        m = EST.match(f)
        v = re.match(NUM + r'\s*m\s?[³3]\s?/\s?s', f[m.end():] if m else f, re.I)
        if m and (v or m.end() == len(f)):
            sitio = m[1].lower()
        elif not v:
            H = {(int(a or c), int(b or d or 0), (e or g or '').lower().replace(' ', '').replace('.', '')) for a, b, e, c, d, g in HORA.findall(f)}
            # otra hora en medio («en comparación con el reporte de las 8:00») ya no corresponde a la lista
            if H:
                h = next(iter(H)) if len(H) == 1 and re.search(r'estaciones|reporte|valores|monitoreo', f, re.I) and not re.search(r'ayer|anterior|comparaci|previo', f, re.I) else None
            sitio = None
            continue
        if v and sitio and h:
            H, M, z = h
            H = H + 12 if z in ('pm', 'delatarde', 'delanoche') and H < 12 else 0 if z in ('am', 'delamadrugada', 'delamañana') and H == 12 else H
            q = numero(v[1])
            if H < 24 and M < 60 and q and 20 <= q <= 6000:
                t = pub.replace(hour=H, minute=M, second=0, microsecond=0)
                if t > pub + dt.timedelta(minutes=5):
                    t -= dt.timedelta(days=1)
                if pub - t <= dt.timedelta(hours=10):
                    R.append({'t': int(t.timestamp() * 1000), 'q': round(q, 1), 'l': 'puente Sánchez Cerro' if 'cerro' in sitio else 'presa Los Ejidos' if 'ejidos' in sitio else 'Tambogrande' if 'tambo' in sitio else 'Chulucanas',
                              'o': 'COER' if re.search(r'\bCOER\b', cuerpo) else 'PECHP', 'u': url, 'm': medio})
            sitio = None
    return R


def tablas(cuerpo, pub, url, medio):
    """Tablas con una columna de fecha y hora («30/12 – 2:00 a. m.») y otra del puente Sánchez Cerro o Los Ejidos."""
    R = []
    tx = lambda c: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', c))).strip()
    for T in re.findall(r'<table\b.*?</table>', cuerpo, re.S):
        F = [[tx(c) for c in re.findall(r'<t[hd]\b[^>]*>(.*?)</t[hd]>', f, re.S)] for f in re.findall(r'<tr\b.*?</tr>', T, re.S)]
        k = [i for i, c in enumerate(F[0]) if LUGAR.search(c)] if F else []
        if len(k) != 1 or not re.search(r'fecha|hora', F[0][0], re.I):
            continue
        for f in F[1:]:
            m = re.fullmatch(r'(?:(\d{1,2})/(\d{1,2})(?:/\d{2,4})?\W+)?(\d{1,2})[:.](\d\d)\s*(a\.?\s?m\.?|p\.?\s?m\.?|horas|h)?', f[0], re.I) if len(f) == len(F[0]) else None
            v = re.fullmatch(NUM + r'(?:\s*m[³3]/s)?', f[k[0]]) if m else None
            if not v:
                continue
            H, z = int(m[3]), (m[5] or '').lower()[:1]
            H = H + 12 if z == 'p' and H < 12 else 0 if z == 'a' and H == 12 else H
            try:  # sin fecha es el día de la nota; «24:00» es la medianoche en que termina ese día
                d = dt.datetime(pub.year - (int(m[2]) > pub.month), int(m[2]), int(m[1]), tzinfo=LIMA) if m[1] else pub.replace(hour=0, minute=0, second=0, microsecond=0)
                t = d + dt.timedelta(hours=H, minutes=int(m[4]))
            except ValueError:
                continue
            if H > 24:
                continue
            q = numero(v[1])
            if q and 20 <= q <= 6000 and dt.timedelta(minutes=-5) <= pub - t <= dt.timedelta(hours=60):
                R.append({'t': int(t.timestamp() * 1000), 'q': round(q, 1), 'l': 'puente Sánchez Cerro' if re.search('cerro', F[0][k[0]], re.I) else 'presa Los Ejidos',
                          'o': 'COER' if re.search(r'\bCOER\b', cuerpo) else 'PECHP', 'u': url, 'm': medio})
    return R


def tiempo(c):
    for p in json.loads(baja('https://eltiempo.pe/wp-json/wp/v2/posts?_fields=date,link,title,content&orderby=date&order=desc&' + c)):
        yield p['title']['rendered'], p['content']['rendered'], dt.datetime.fromisoformat(p['date']).replace(tzinfo=LIMA), p['link'], 'El Tiempo'


def rss(u, medio):
    g = lambda i, k: (re.findall(r'<%s>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</%s>' % (k, k), i, re.S) or [''])[0]
    for i in re.findall(r'<item>(.*?)</item>', baja(u, 40), re.S):
        yield g(i, 'title'), g(i, 'content:encoded'), email.utils.parsedate_to_datetime(g(i, 'pubDate')).astimezone(LIMA), g(i, 'link').split('?')[0], medio


def andina(vistas):
    """Notas de Andina sobre el río o Piura que aún no se han leído, a partir de su índice de noticias."""
    n = 0
    for loc, cuando, tit in re.findall(r'<loc>([^<]+)</loc>.*?<news:publication_date>([^<]+)</news:publication_date><news:title>([^<]*)', baja('https://andina.pe/agencia/news-sitemap.xml'), re.S):
        tit, pub, k = html.unescape(tit).strip(), dt.datetime.fromisoformat(cuando).astimezone(LIMA), re.search(r'-(\d+)\.aspx$', loc)
        if not k or int(k[1]) in vistas or n >= 5 or time.time() - pub.timestamp() > 36 * 3600 or not re.search(r'piura', tit, re.I) or not re.search(r'r[ií]o|caudal|umbral|evacu|puente|inunda|desbord', tit, re.I):
            continue
        n, url = n + 1, urllib.parse.quote(html.unescape(loc), safe=':/%-')
        s = re.sub(r'<!--.*?-->|<script\b.*?</script>', lambda m: '\x00' if ' DESCRIPCION ' in m[0] else '', baja(url), flags=re.S)
        s = s.split('\x00', 1)[-1].split('(FIN)', 1)[0]
        vistas.append(int(k[1]))
        yield tit, ''.join(f'<p>{x}</p>' for x in re.split(r'</?(?:div|p|br|h2|h3|li|ul|blockquote)\b[^>]*>', s)), pub, url, 'Andina'


def reporte(texto, pub, url):
    """Reporte horario del COER en X: «Día: 26/12/2026 / Hora: 18:00 hrs / Puente Sánchez Cerro: 1310.0 m3/s ⬆️»."""
    d = {tuple(map(int, x)) for x in re.findall(r'\b(\d{1,2})[/.-](\d{1,2})[/.-](20\d\d)\b', texto)}
    h = set(re.findall(r'\b(\d{1,2}):(\d\d)(?:\s*([ap])\.?\s?m\b)?', texto, re.I))
    if len(d) != 1 or len(h) != 1:
        return []
    (dd, mm, aa), (H, M, z) = next(iter(d)), next(iter(h))
    H = int(H) + 12 if z.lower() == 'p' and int(H) < 12 else 0 if z.lower() == 'a' and int(H) == 12 else int(H)
    try:
        t = dt.datetime(aa, mm, dd, tzinfo=LIMA) + dt.timedelta(hours=H, minutes=int(M))
    except ValueError:
        return []
    if H > 24 or not dt.timedelta(minutes=-15) <= pub - t <= dt.timedelta(hours=12):
        return []  # fecha u hora mal escritas, o un reporte viejo vuelto a publicar
    R = []
    for l, n, v in re.findall(r'((?:puente|pte\.?|presa|r[ií]o)?[^\n:\d]*?(s[áa]nchez\s+cerro|ejidos|tambo\s?grande|chulucanas)[^\n:\d]*)[:\s]\s*([\d.,]*\d)\s*m\s?[³3]', re.sub(r'(\d)\. (\d\s*m)', r'\1.\2', re.sub(r':\s*[-–]\s*(?=(?:Los\s+)?Ejidos)', ' ', texto)), texto and re.I):
        q = numero(v) or (float(v.replace(',', '.')) if re.fullmatch(r'\d{1,2}(?:[.,]\d{1,2})?', v) else None)
        if q is not None and 1 <= q <= 6000:
            n = n.lower()
            R.append({'t': int(t.timestamp() * 1000), 'q': round(q, 1), 'l': 'puente Sánchez Cerro' if 'cerro' in n else 'presa Los Ejidos' if 'ejidos' in n else 'Tambogrande' if 'tambo' in n else 'Chulucanas', 'o': 'COER', 'u': url, 'm': MX})
    return R


def equis(x, clave, ahora):
    """Publicaciones nuevas del COER por la API oficial de X. x guarda el id de la cuenta, la última leída y el gasto del día."""
    api = lambda r: json.loads(baja('https://api.x.com/2/' + r, 20, {'Authorization': 'Bearer ' + clave}))
    hoy = dt.datetime.fromtimestamp(ahora / 1000, LIMA).strftime('%m-%d')
    if x.get('d') != hoy:
        x.update(d=hoy, n=0)
    if x['n'] >= TOPE_X:
        return
    if not x.get('id'):
        x['id'] = str(int(api('users/by/username/' + CUENTA)['data']['id']))
    p = {'max_results': 100, 'exclude': 'retweets', 'post.fields': 'created_at,note_post'}
    p |= {'since_id': x['s']} if x.get('s') else {'start_time': dt.datetime.fromtimestamp(ahora / 1000 - 86400, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}
    P = api(f"users/{x['id']}/tweets?" + urllib.parse.urlencode(p, safe=',:')).get('data') or []
    x['n'] += len(P)
    for y in P:
        i = str(int(y['id']))
        x['s'] = max(x.get('s') or '0', i, key=int)
        yield html.unescape((y.get('note_post') or {}).get('text') or y['text']), dt.datetime.fromisoformat(y['created_at'].replace('Z', '+00:00')).astimezone(LIMA), f'https://x.com/{CUENTA}/status/{i}'


def a_mano():
    for x in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'coer.json'), encoding='utf-8'))['l']:
        yield {'t': int(dt.datetime.fromisoformat(x['t']).replace(tzinfo=LIMA).timestamp() * 1000), 'q': float(x['q']), 'l': x['l'], 'o': 'COER', 'u': 'https://www.facebook.com/coerpiura', 'm': MF}


def evacua(titulo, pub, url, medio):
    t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', titulo))).strip()
    if re.search(r'evacu', t, re.I) and re.search(r'piura|castilla|catacaos|la arena|la uni[óo]n|cura mori|tall[áa]n', t, re.I) and not re.search(r'simulacro|clases|escolar', t, re.I):
        return {'t': int(pub.timestamp() * 1000), 'h': t[:160], 'u': url, 'm': medio}


def puente(titulo, pub, url, medio):
    t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', titulo))).strip()
    if re.search(r'puente', t, re.I) and re.search(r'c[áa]ceres|s[áa]nchez cerro|bolognesi|eguiguren|puente rojo|san miguel|independencia|puente grau', t, re.I) and re.search(r'cerr(?!o\b)|cierr|clausur|\babr(?!il)|reabr|habilit|restri|tr[áa]nsito|colaps', t, re.I):
        return {'t': int(pub.timestamp() * 1000), 'h': t[:160], 'u': url, 'm': medio}


def repetida(x, L):
    """La prensa a veces vuelve a publicar un comunicado con otra hora: el 31 de diciembre Andina dio a las 21:35 las tres cifras
    del reporte de las 9:00 como si fueran de las 21:00. Una cifra idéntica en el mismo lugar entre 3 y 36 horas después no se toma como nueva,
    salvo que la dé el propio COER en su cuenta."""
    return x['m'] not in OF and next((y for y in L if y['l'] == x['l'] and y['q'] == x['q'] and 3 * 36e5 <= x['t'] - y['t'] <= 36 * 36e5), None)


def junta(ant, nuevas, ahora):
    """Una lectura por hora y lugar, de los últimos 5 días. Un salto fuera de lo posible espera a que otra nota lo repita."""
    R = {(x['t'], x['l']): x for x in ant if x['t'] > ahora - 120 * 36e5}
    for x in sorted(nuevas, key=lambda x: x['t']):
        k = (x['t'], x['l'])
        # lo que publica el propio COER manda sobre la copia de la prensa
        if not ahora - 120 * 36e5 < x['t'] <= ahora + 3e5 or k in R and not (x['m'] in OF and R[k]['m'] not in OF):
            continue
        c = min((y for y in R.values() if y is not R.get(k) and abs(y['t'] - x['t']) <= 8 * 36e5), key=lambda y: abs(y['t'] - x['t']), default=None)
        if c and not .5 <= x['q'] / c['q'] <= 2 and not any(y['u'] != x['u'] and y['t'] == x['t'] and y['q'] == x['q'] for y in nuevas):
            print('se deja fuera por salto:', x, file=sys.stderr)
            continue
        R[k] = x
    T = sorted(R.values(), key=lambda x: x['t'])
    for x in T:
        if y := repetida(x, T):
            print('se deja fuera por repetida:', x, 'igual a', y['u'], file=sys.stderr)
    return [x for x in T if not repetida(x, T)]


def main(ent, sal, todo):
    try:
        A = json.load(open(ent, encoding='utf-8'))
    except (OSError, ValueError):
        A = {}
    ahora, L, C, E, U, F = time.time() * 1000, [], [], [], {x['u']: x for x in A.get('pt') or []}, dict(A.get('f') or {})
    vistas, O = list(A.get('an') or []), {y['u']: y for y in A.get('co') or []}
    P = [('El Tiempo', lambda: tiempo('per_page=40')), ('Andina', lambda: andina(vistas))]
    if not A.get('l'):
        P.append(('El Tiempo', lambda: tiempo('per_page=60&search=caudal')))
    if todo:
        P += [('RPP', lambda: rss('https://rpp.pe/rss', 'RPP')), ('Infobae', lambda: rss('https://www.infobae.com/arc/outboundfeeds/rss/category/peru/?outputType=xml', 'Infobae'))]
    bien = 0
    for medio, lee in P:
        try:
            for titulo, cuerpo, pub, url, m in lee():
                if not re.match(r'https://(?:[a-z]+\.)?(?:eltiempo|rpp|infobae|andina)\.(?:pe|com)/', url):
                    continue
                L += lecturas(cuerpo, pub, url, m) + tablas(cuerpo, pub, url, m)
                for y in listas(cuerpo, pub, url, m):
                    (L if LUGAR.search(y['l']) else C).append(y)
                if e := evacua(titulo, pub, url, m):
                    E.append(e)
                if e := puente(titulo, pub, url, m):
                    U[url] = e
            bien, F[medio] = bien + 1, int(ahora)
        except Exception as e:
            print(f'{medio}: {type(e).__name__} {e}', file=sys.stderr)
    x = dict(A.get('x') or {})
    if clave := os.environ.get('X_BEARER_TOKEN', '').strip():
        try:
            for texto, pub, url in equis(x, clave, ahora):
                O[url] = {'t': int(pub.timestamp() * 1000), 'h': texto[:1500], 'u': url}  # lo lee region/avisos.py
                r = reporte(texto, pub, url)
                L += [y for y in r if LUGAR.search(y['l'])]
                C += [y for y in r if not LUGAR.search(y['l'])]
                if not r:  # «COER Piura» firma todo: no basta para decir que habla de la ciudad
                    corto = re.sub(r'https?://\S+|#', '', texto)
                    corto = re.sub(r'COER\s*[-–]?\s*Piura(?:\s+informa)?|(?:Gobierno\s+)?Regi(?:[óo]n|onal)(?:\s+de)?\s+Piura', 'COER', corto, flags=re.I)
                    corto = re.sub(r'^\W*COER\s*[:.,|-]+\s*|\s*\bCOER\W*$', '', re.sub(r'\s+', ' ', corto).strip())
                    if e := evacua(corto, pub, url, MX):
                        E.append(e)
                    if e := puente(corto, pub, url, MX):
                        U[url] = e
            x['e'], bien, F[MX] = 0, bien + 1, int(ahora)
        except Exception as e:
            x['e'] = getattr(e, 'code', None) or type(e).__name__
            print(f'{MX}: {x["e"]}', file=sys.stderr)
    if not bien:
        sys.exit(1)
    try:
        for y in a_mano():
            (L if LUGAR.search(y['l']) else C).append(y)
    except (OSError, ValueError, KeyError) as e:
        print(f'coer.json: {type(e).__name__} {e}', file=sys.stderr)
    if A.get('ev'):
        E.append(A['ev'])
    E = sorted((e for e in E if ahora - 24 * 36e5 < e['t'] <= ahora + 3e5), key=lambda e: e['t'])
    arriba = {(y['t'], y['l']): y for y in (A.get('a') or []) + C if y['t'] > ahora - 30 * 36e5}
    json.dump({'v': 1, 'rev': int(ahora), 'f': F, 'an': vistas[-40:], 'x': x, 'co': sorted((y for y in O.values() if y['t'] > ahora - 48 * 36e5), key=lambda y: y['t'])[-25:], 'a': sorted(arriba.values(), key=lambda y: y['t']), 'l': junta(A.get('l') or [], L, ahora), 'ev': E[-1] if E else None,
               'pt': sorted((x for x in U.values() if ahora - 72 * 36e5 < x['t'] <= ahora + 3e5), key=lambda x: -x['t'])[:3]}, open(sal, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], 'todo' in sys.argv[3:])
