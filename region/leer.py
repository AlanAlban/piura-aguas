"""Calcula el riesgo de quebradas de toda la región Piura y junta titulares recientes. Escribe vivo.json y lluvia.json.

Uso: python leer.py <carpeta con region.json> <carpeta de trabajo (con los archivos anteriores, si hay)>
Solo usa numpy y la biblioteca estándar. Si una fuente falla, sigue con las demás y lo anota en "f".
"""
import datetime as dt, email.utils, html, json, pathlib, re, sys, time, urllib.request
import numpy as np

AQUI, SAL = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
UA = {'User-Agent': 'Mozilla/5.0 (compatible; piura-aguas/1.0)'}
LA, LO = np.round(np.arange(-4.1, -6.4, -.2), 1), np.round(np.arange(-81.2, -79.1, .2), 1)
# lluvia (mm) que suele bastar para mover una quebrada según cuánto dura: Caine, 1980
UMB = {1: 14.8, 3: 28.9, 6: 44.2, 24: 103.}
CORTES = (.4, .7, 1.)
ahora = time.time()
H = int(ahora // 3600)


def baja(u, t=40, espera=15):
    """Descarga con un límite total de t segundos: el de urllib solo cuenta cada espera, y un sitio lento lo alarga sin fin."""
    fin, o = time.monotonic() + t, []
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=espera) as r:
        while b := r.read1(65536):
            o.append(b)
            if time.monotonic() > fin:
                raise TimeoutError
    return b''.join(o)


def medido(n, f, *a):
    t = time.monotonic()
    try:
        return f(*a)
    finally:
        print(f'{n}: {time.monotonic() - t:.1f} s', flush=True)


def lee(n):
    try:
        return json.loads((SAL / n).read_text(encoding='utf-8'))
    except Exception:
        return None


def pronostico(pts, ant):
    """Lluvia horaria de Open-Meteo en la rejilla, 5 días atrás y 3 adelante. Reusa la anterior si es reciente o si falla."""
    if ant and ahora - ant['t'] < 50 * 60 and ant['k'] == pts:
        return ant, None
    try:
        P = []
        for i in range(0, len(pts), 40):
            q = pts[i:i + 40]
            r = json.loads(baja('https://api.open-meteo.com/v1/forecast?latitude=' + ','.join(str(LA[a]) for a, _ in q) + '&longitude=' + ','.join(str(LO[b]) for _, b in q)
                                + '&hourly=precipitation&past_days=5&forecast_days=3&timezone=GMT', 100, 80))  # a veces responde muy lento
            r = r if isinstance(r, list) else [r]
            h0 = int(dt.datetime.fromisoformat(r[0]['hourly']['time'][0] + '+00:00').timestamp() // 3600)
            P += [[round(v or 0, 1) for v in x['hourly']['precipitation']] for x in r]
            time.sleep(1)
        return {'t': int(ahora), 'h0': h0, 'k': pts, 'p': P}, None
    except Exception as e:
        return ant if ant and ant['k'] == pts and ahora - ant['t'] < 30 * 3600 else None, f'{type(e).__name__} {getattr(e, "code", "")}'.strip()


def pluviometros():
    """Pluviómetros del Senamhi que republica el Observatorio Río Piura: (lat, lon, {hora: mm})."""
    d = json.loads(baja('https://observatoriopiura.org/data/latest.json'))
    G = []
    for r in d.get('rain_now', []):
        s = {}
        for t, v in r.get('series_24h') or []:
            if isinstance(v, (int, float)) and 0 <= v <= 250:
                s[int(dt.datetime.fromisoformat(t + ':00-05:00').timestamp() // 3600)] = v
        if s and isinstance(r.get('lat'), (int, float)):
            G.append((r['lat'], r['lon'], s))
    return G


def historia(reg):
    """Suma lo nuevo a lo que ya se había leído de cada pluviómetro y guarda los últimos 7 días: la fuente solo da 24 horas."""
    P = lee('pluvio.json')
    if P is None:
        P = json.loads((AQUI / 'pluvio0.json').read_text(encoding='utf-8'))
    for la, lo, s in reg:
        P.setdefault(f'{la:.4f},{lo:.4f}', {}).update({str(h): v for h, v in s.items()})
    P = {k: {h: v for h, v in s.items() if H - 168 <= int(h) <= H + 1} for k, s in P.items()}
    P = {k: s for k, s in P.items() if s}
    (SAL / 'pluvio.json').write_text(json.dumps(P, separators=(',', ':')))
    return [(*map(float, k.split(',')), {int(h): v for h, v in s.items()}) for k, s in P.items()]


def suma(s, d):
    c = np.concatenate([np.zeros((len(s), 1)), np.cumsum(s, 1)], 1)
    i = np.arange(1, s.shape[1] + 1)
    return c[:, i] - c[:, np.maximum(0, i - d)]


def lluvia_en(x, y, G, reg):
    """Lluvia por hora en cada punto, de 120 horas atrás a 48 adelante: pluviómetros cercanos y, donde no hay, el modelo."""
    h0, n = H - 120, 120 + 49
    O = np.zeros((len(LA), len(LO), n))
    if G:
        for (a, b), p in zip(G['k'], G['p']):
            p = np.array(p)
            i = np.arange(n) + h0 - G['h0']
            k = (i >= 0) & (i < len(p))
            O[a, b, k] = p[i[k]]
    i = np.clip(((LA[0] - y) / .2).astype(int), 0, len(LA) - 2)
    j = np.clip(((x - LO[0]) / .2).astype(int), 0, len(LO) - 2)
    u, v = np.clip((LA[0] - y) / .2 - i, 0, 1)[:, None], np.clip((x - LO[0]) / .2 - j, 0, 1)[:, None]
    s = (1 - u) * ((1 - v) * O[i, j] + v * O[i, j + 1]) + u * ((1 - v) * O[i + 1, j] + v * O[i + 1, j + 1])
    if reg:  # donde hay pluviómetro a menos de 25 km pesa más lo medido que lo calculado
        A = np.full((len(reg), n), np.nan)
        for q, (_, _, z) in enumerate(reg):
            for h, mm in z.items():
                if 0 <= h - h0 < n:
                    A[q, h - h0] = mm
        ok = ~np.isnan(A)
        d = np.hypot(y[:, None] - np.array([g[0] for g in reg]), x[:, None] - np.array([g[1] for g in reg])) * 111
        w = np.where(d < 25, 1 / (d + 3) ** 2, 0)
        W = w @ ok
        m = (w @ np.nan_to_num(A)) / np.maximum(W, 1e-12)
        c = np.minimum(1, W * 13 ** 2)
        s = np.where(W > 0, c * m + (1 - c) * s, s)
    # seguro: con numpy 2.2 sobre Python 3.14 las cuentas salieron mal (lluvias negativas). Si pasa algo así, no se publica
    if not (np.isfinite(s).all() and s.min() >= 0 and s.max() <= 250) or abs(suma(s, 24)[7, 100] - sum(s[7, 77:101].tolist())) > 1e-6:
        sys.exit('cálculo inválido: no se publica')
    return s


def riesgo(E, G, reg):
    """Índice de lluvia por quebrada (1 = umbral) y niveles 0 a 3 para ahora, próximas 24 h y las 24 siguientes."""
    s = lluvia_en(E[:, 5] / 100, E[:, 6] / 100, G, reg)
    r = np.max([suma(s, d) / t for d, t in UMB.items()], 0)
    prev = np.concatenate([np.zeros((len(s), 1)), suma(s, 120)[:, :-1]], 1)
    r = r * (1 + .5 * np.minimum(1, prev / 120))
    k = 120  # hora en curso
    niv = lambda a: ''.join(map(str, np.digitize(a, CORTES)))
    return {'n0': niv(r[:, k - 3:k + 1].max(1)), 'n1': niv(r[:, k + 1:k + 25].max(1)), 'n2': niv(r[:, k + 25:k + 49].max(1)),
            'm0': np.rint(s[:, k - 24:k].sum(1)).astype(int).tolist(), 'm1': np.rint(s[:, k:k + 24].sum(1)).astype(int).tolist()}


def sin_irse(G, reg):
    """Milímetros que cayeron y aún no se van, en una rejilla de 0,1° (la mitad se va cada 24 horas), cada 6 horas y hasta 3 días atrás."""
    n = {}
    for _, _, z in reg:
        for h in z:
            n[h] = n.get(h, 0) + 1
    te = max([h for h, k in n.items() if k >= 8 and h <= H], default=H)
    if H - te > 5:
        te = H
    la, lo = np.round(np.arange(-3.95, -6.46, -.1), 2), np.round(np.arange(-81.4, -79.09, .1), 2)
    y, x = [a.ravel() for a in np.meshgrid(la, lo, indexing='ij')]
    s, k, v, S = lluvia_en(x, y, G, reg), .5 ** (1 / 24), np.zeros(len(x)), []
    for i in range(120 - H + te + 1):
        v = v * k + s[:, i]
        S.append(v)
    return {'h': te, 'n': [len(la), len(lo)], 'g': [np.rint(S[-1 - 6 * q] * 2).astype(int).tolist() for q in range(13)]}  # medios milímetros


DONDE = r'piura|talara|sullana|paita|sechura|morrop|chulucanas|ayabaca|huancabamba|tambo ?grande|m[aá]ncora|catacaos|huarmaca|canchaque|lancones|suyo|las lomas|pari[ñn]as|fr[ií]as|los [oó]rganos|el alto|curumuy|cura mori|sapillica|paimas|r[ií]o seco|quiroz|macar[aá]|bajo piura|chira|poechos|marcavelica|querecotillo|tamarindo|vichayal|amotape|col[aá]n'
QUE = r'puente|carretera|panamericana|\bv[ií]as?\b|huaico|quebrada|desbord|aislad|derrumb|deslizam|socav|colaps|bloquea|interrump|tr[aá]nsito|evacu|inunda|arrastr|alerta roja|umbral|caudal|descarga|crecida|lluvias? .*(?:intens|extrem)'
NO = r'2017|1983|f[uú]tbol|bono|pron[oó]stico del clima'


def titulares():
    V, malas = [], []
    F = [('El Tiempo', 'https://eltiempo.pe/news.xml'), ('Andina', 'https://andina.pe/agencia/news-sitemap.xml'), ('RPP', 'https://rpp.pe/rss'), ('Infobae', 'https://www.infobae.com/arc/outboundfeeds/news-sitemap/category/peru/?outputType=xml')]
    for n, u in F:
        try:
            s = medido(n, baja, u, 20).decode('utf-8', 'ignore')
            for m in re.findall(r'<(?:url|item)>(.*?)</(?:url|item)>', s, re.S):
                g = lambda p: (re.search(p, m, re.S) or [None, ''])[1].strip()
                limpio = lambda z: re.sub(r'\s+', ' ', re.sub('<[^>]+>', '', html.unescape(z.replace('<![CDATA[', '').replace(']]>', '')))).strip()
                t = limpio(g(r'<(?:news:)?title>(.*?)</'))
                l = limpio(g(r'<(?:loc|link)>(.*?)</'))
                f = g(r'<(?:news:publication_date|pubDate)>(.*?)</')
                try:
                    f = dt.datetime.fromisoformat(f.replace('Z', '+00:00')).timestamp()
                except ValueError:
                    f = email.utils.parsedate_to_datetime(f).timestamp()
                b = t.lower()
                if ahora - 48 * 3600 < f < ahora + 3600 and l.startswith('https://') and re.search(DONDE, b) and re.search(QUE, b) and not re.search(NO, b):
                    V.append([int(f), t[:160], l[:400], n])
        except Exception as e:
            malas.append(f'{n}: {type(e).__name__}')
    # un medio a veces repite horas después el mismo comunicado: si da la misma cifra de caudal, queda solo la primera nota
    L, vistas = [], set()
    for x in sorted(V):
        k = {(x[3], re.sub(r'\D', '', n)) for n in re.findall(r'(\d[\d.,  ]*)\s*m[³3]', x[1])}
        if not k or not k <= vistas:
            L.append(x)
        vistas |= k
    return L[::-1][:14], malas


def main():
    R = json.loads((AQUI / 'region.json').read_text(encoding='utf-8'))
    E = np.array(R['e'], float).reshape(-1, 12)
    x, y = E[:, 5] / 100, E[:, 6] / 100
    i, j = np.clip(((LA[0] - y) / .2).astype(int), 0, len(LA) - 2), np.clip(((x - LO[0]) / .2).astype(int), 0, len(LO) - 2)
    pts = sorted({(int(a + p), int(b + q)) for a, b in zip(i, j) for p in (0, 1) for q in (0, 1)})
    pts = [list(p) for p in pts]
    f = {}
    G, e = medido('Open-Meteo', pronostico, pts, lee('lluvia.json'))
    if e:
        f['om'] = e
    try:
        reg = medido('Observatorio', pluviometros)
    except Exception as e:
        reg = []
        f['ob'] = type(e).__name__
    hay = len(reg)
    try:
        reg = historia(reg)
    except Exception as e:
        f['pl'] = type(e).__name__
    V, malas = titulares()
    if malas:
        f['tit'] = malas
    ant = lee('vivo.json')
    if len(malas) == 4 and ant:
        V = ant.get('tit', [])
    if not G and not hay:
        print('sin lluvia de ninguna fuente:', f)
        sys.exit(3)
    o = {'t': int(ahora), 'v': R['id'], 'tl': G and G['t'], 'pl': hay, 'f': f, 'tit': V, **riesgo(E, G, reg)}
    if G:
        (SAL / 'lluvia.json').write_text(json.dumps(G, separators=(',', ':')))
    (SAL / 'agua.json').write_text(json.dumps({'t': int(ahora), **sin_irse(G, reg)}, separators=(',', ':')))
    (SAL / 'vivo.json').write_text(json.dumps(o, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    c = lambda s: [s.count(str(k)) for k in range(4)]
    print(len(pts), 'puntos,', hay, 'pluviómetros,', len(V), 'titulares; niveles ahora', c(o['n0']), '24 h', c(o['n1']), '48 h', c(o['n2']), f)


if __name__ == '__main__':
    main()
