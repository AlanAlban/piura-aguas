"""Lee las cifras oficiales de caudal en la ciudad de Piura (COER y PECHP), los avisos de evacuación
y los titulares sobre los puentes, y escribe rio.json.

El COER y el PECHP miden en el puente Sánchez Cerro y la presa Los Ejidos, pero no publican sus lecturas en un
formato que se pueda leer solo: salen en comunicados que la prensa copia con hora y lugar. Aquí se leen esas notas.
Una cifra solo se acepta si la nota la da junto con su hora y su lugar; las demás se dejan fuera.
Uso: python rio.py <rio.json anterior o inexistente> <salida> [todo]
Con «todo» lee también RPP e Infobae, que son archivos más pesados. Solo usa la biblioteca estándar.
"""
import datetime as dt, email.utils, html, json, re, sys, time, urllib.request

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


def baja(u, t=25):
    fin, o = time.monotonic() + t, []
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=15) as r:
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
    R = {}
    for f0 in frases(cuerpo):
        # «Proyecto Especial Chira Piura» es quien mide, no el río Chira
        f0 = re.sub(r'(?:Proyecto\s+)?Especial\s+Chira[\s-]+Piura', 'PECHP', f0)
        for f in re.split(r',?\s+mientras (?:que|tanto)\b|;|,\s+en tanto\b', f0):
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


def evacua(titulo, pub, url, medio):
    t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', titulo))).strip()
    if re.search(r'evacu', t, re.I) and re.search(r'piura|castilla|catacaos|la arena|la uni[óo]n|cura mori|tall[áa]n', t, re.I) and not re.search(r'simulacro|clases|escolar', t, re.I):
        return {'t': int(pub.timestamp() * 1000), 'h': t[:160], 'u': url, 'm': medio}


def puente(titulo, pub, url, medio):
    t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', titulo))).strip()
    if re.search(r'puente', t, re.I) and re.search(r'c[áa]ceres|s[áa]nchez cerro|bolognesi|eguiguren|puente rojo|san miguel|independencia|puente grau', t, re.I) and re.search(r'cerr(?!o\b)|cierr|clausur|\babr(?!il)|reabr|habilit|restri|tr[áa]nsito|colaps', t, re.I):
        return {'t': int(pub.timestamp() * 1000), 'h': t[:160], 'u': url, 'm': medio}


def junta(ant, nuevas, ahora):
    """Una lectura por hora y lugar, de los últimos 5 días. Un salto fuera de lo posible espera a que otra nota lo repita."""
    R = {(x['t'], x['l']): x for x in ant if x['t'] > ahora - 120 * 36e5}
    for x in sorted(nuevas, key=lambda x: x['t']):
        k = (x['t'], x['l'])
        if not ahora - 120 * 36e5 < x['t'] <= ahora + 3e5 or k in R:
            continue
        c = min((y for y in R.values() if abs(y['t'] - x['t']) <= 8 * 36e5), key=lambda y: abs(y['t'] - x['t']), default=None)
        if c and not .5 <= x['q'] / c['q'] <= 2 and not any(y['u'] != x['u'] and y['t'] == x['t'] and y['q'] == x['q'] for y in nuevas):
            print('se deja fuera por salto:', x, file=sys.stderr)
            continue
        R[k] = x
    return sorted(R.values(), key=lambda x: x['t'])


def main(ent, sal, todo):
    try:
        A = json.load(open(ent, encoding='utf-8'))
    except (OSError, ValueError):
        A = {}
    ahora, L, E, U, F = time.time() * 1000, [], [], {x['u']: x for x in A.get('pt') or []}, dict(A.get('f') or {})
    P = [('El Tiempo', lambda: tiempo('per_page=40'))]
    if not A.get('l'):
        P.append(('El Tiempo', lambda: tiempo('per_page=60&search=caudal')))
    if todo:
        P += [('RPP', lambda: rss('https://rpp.pe/rss', 'RPP')), ('Infobae', lambda: rss('https://www.infobae.com/arc/outboundfeeds/rss/category/peru/?outputType=xml', 'Infobae'))]
    bien = 0
    for medio, lee in P:
        try:
            for titulo, cuerpo, pub, url, m in lee():
                if not re.match(r'https://(?:[a-z]+\.)?(?:eltiempo|rpp|infobae)\.(?:pe|com)/', url):
                    continue
                L += lecturas(cuerpo, pub, url, m) + tablas(cuerpo, pub, url, m)
                if e := evacua(titulo, pub, url, m):
                    E.append(e)
                if e := puente(titulo, pub, url, m):
                    U[url] = e
            bien, F[medio] = bien + 1, int(ahora)
        except Exception as e:
            print(f'{medio}: {type(e).__name__} {e}', file=sys.stderr)
    if not bien:
        sys.exit(1)
    if A.get('ev'):
        E.append(A['ev'])
    E = sorted((e for e in E if ahora - 24 * 36e5 < e['t'] <= ahora + 3e5), key=lambda e: e['t'])
    json.dump({'v': 1, 'rev': int(ahora), 'f': F, 'l': junta(A.get('l') or [], L, ahora), 'ev': E[-1] if E else None,
               'pt': sorted((x for x in U.values() if ahora - 72 * 36e5 < x['t'] <= ahora + 3e5), key=lambda x: -x['t'])[:3]}, open(sal, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], 'todo' in sys.argv[3:])
