"""Pronóstico del tiempo para las próximas 42 horas en toda la región Piura. Escribe clima.json.

Uso: python clima.py <carpeta de trabajo>          baja y calcula
     python clima.py <carpeta de trabajo> --falta  solo mira si hay una corrida nueva (sale con 0) o no (3); no necesita eccodes

Une tres modelos de libre acceso, bajando solo las variables que hacen falta de cada archivo:
  IFS y AIFS del Centro Europeo (ECMWF Open Data, CC BY 4.0) y GFS de la NOAA.
La lluvia es 0,4 IFS + 0,4 AIFS + 0,2 GFS, corregida según la hora y la zona con los pluviómetros del Senamhi del 21 al 31
de diciembre de 2026. En milímetros sigue fallando mucho; la página muestra el margen que se midió.
"""
import datetime as dt, json, pathlib, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

EC = 'https://storage.googleapis.com/ecmwf-open-data/'
GF = 'https://noaa-gfs-bdp-pds.s3.amazonaws.com/'
LA0, LO0, D, NLA, NLO = -3.5, -82., .25, 15, 13
PESO = {'ifs': .4, 'aifs': .4, 'gfs': .2}
# cuánto se corrige la lluvia prevista en cada tramo de 6 horas (por su hora final en Perú): sierra, costa y ciudad de Piura.
# Las tardes y mañanas se corrigen a medias a propósito: hay pocos casos y es peor quedarse corto.
FAC = {13: (.35, 1., 1.), 19: (.5, .4, .35), 1: (.8, 1.4, 2.), 7: (.5, .5, .5)}
# reparto de la lluvia medida según la hora del día, en Perú: sierra y costa
DIA = ([8.2, 6.1, 4.3, 3.2, 3., 2.7, 2.1, 1.4, 1.1, .9, .9, .9, .9, .9, 1.5, 2.9, 4.3, 4.9, 5.6, 7.1, 8.1, 9., 10., 10.],
       [13.4, 11.2, 7.2, 3.6, 2., 1.3, 1.5, 2.5, 3.1, 2.8, 1.9, 1.2, .8, .6, .6, .6, .8, 1.4, 2.4, 3.1, 4., 7.4, 12.4, 14.3])
# viento a 10 m, ráfagas, temperatura, punto de rocío, energía para tormentas, nubes, y viento a unos 5 km (600 y 500 hPa):
# en los tramos de radar del 30 y 31 de diciembre las tormentas iban hacia donde sopla ese, a la mitad de su velocidad; el del suelo no servía
VAR = {'10u': 'u', '10v': 'v', '10fg': 'g', '2t': 'T', '2d': 'd', 'mucape': 'c', 'tcc': 'n', 'U': 'U', 'V': 'V'}
PIDE = {'tp', '10u', '10v', '10fg', '2t', '2d', 'mucape', 'tcc', 'u600', 'v600', 'u500', 'v500'}
TRAMOS = 8


def baja(u, r=None, intentos=3):
    for k in range(intentos):
        try:
            h = {'User-Agent': 'piura-aguas/1.0', **({'Range': f'bytes={r[0]}-{r[1]}'} if r else {})}
            return urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=30).read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404) or k == intentos - 1:
                raise
        except Exception:
            if k == intentos - 1:
                raise
        time.sleep(1 + k)


def url(m, run, s):
    if m == 'gfs':
        return GF + f'gfs.{run:%Y%m%d}/{run:%H}/atmos/gfs.t{run:%H}z.pgrb2.0p25.f{s:03d}'
    carpeta, corriente = ('ifs', 'oper' if run.hour in (0, 12) else 'scda') if m == 'ifs' else ('aifs-single', 'oper')
    return EC + f'{run:%Y%m%d/%Hz}/{carpeta}/0p25/{corriente}/{run:%Y%m%d%H}0000-{s}h-{corriente}-fc'


def ultima(m, ini):
    """La corrida más nueva que ya tiene publicado el último plazo que se necesita"""
    r, fin = ini, ini + dt.timedelta(hours=6 * TRAMOS)
    for _ in range(7):
        try:
            baja(url(m, r, int((fin - r).total_seconds() // 3600)) + ('.idx' if m == 'gfs' else '.index'), (0, 50), 2)
            return r
        except Exception:
            r -= dt.timedelta(hours=6)
    return None


def recorta(b):
    import eccodes as ec, numpy as np
    h = ec.codes_new_from_message(b)
    v = ec.codes_get_values(h).reshape(ec.codes_get(h, 'Nj'), ec.codes_get(h, 'Ni'))
    a, o = ec.codes_get(h, 'latitudeOfFirstGridPointInDegrees'), ec.codes_get(h, 'longitudeOfFirstGridPointInDegrees')
    ec.codes_release(h)
    i = int(round((a - LA0) / D)) + np.arange(NLA)
    j = (int(round((LO0 - o) / D)) + np.arange(NLO)) % v.shape[1]
    return v[np.ix_(i, j)]


def lee(m, run, s, pide):
    u, o = url(m, run, s), {}
    if m == 'gfs':
        L = [l.split(':') for l in baja(u + '.idx').decode().splitlines()]
        for i, l in enumerate(L[:-1]):
            if l[3] == 'APCP' and l[5].startswith('0-'):  # la acumulada desde el inicio
                o['tp'] = recorta(baja(u, (int(l[1]), int(L[i + 1][1]) - 1)))
        return o
    for l in map(json.loads, baja(u + '.index').decode().splitlines()):
        k = l['param'] + (l.get('levelist', '') if l['levtype'] == 'pl' else '')
        if k in pide:
            o[k] = recorta(baja(u + '.grib2', (l['_offset'], l['_offset'] + l['_length'] - 1)))
    if all(q in o for q in ('u600', 'v600', 'u500', 'v500')):
        o['U'], o['V'] = (o['u600'] + o['u500']) / 2, (o['v600'] + o['v500']) / 2
    if m == 'ifs' and 'tp' in o:
        o['tp'] = o['tp'] * 1000
    return o


def zonas():
    """Peso de sierra, costa y ciudad en cada punto de la rejilla"""
    import numpy as np
    c = np.tile(np.clip((-79.85 - (LO0 + D * np.arange(NLO))) / .5, 0, 1), (NLA, 1))
    p = np.zeros((NLA, NLO))
    p[6:8, 5:7] = 1  # los cuatro puntos que rodean la ciudad: -5,00 y -5,25; -80,75 y -80,50
    return (1 - c) * (1 - p), c * (1 - p), p


def reparte(B, t, e):
    """B: {modelo: mm en un tramo de 6 h}; t: parte que el IFS pone en sus 3 primeras horas; e: hora UTC en que termina.
    Devuelve la lluvia corregida de cada una de las 6 horas."""
    import numpy as np
    F = sum(PESO[m] * np.maximum(0, v) for m, v in B.items()) / sum(PESO[m] for m in B)
    z, fin, o = zonas(), (e - 5) % 24, []
    f = sum(a * b for a, b in zip(z, FAC[fin]))
    for i in range(6):
        s, c = (DIA[k][(fin - 6 + i) % 24] / sum(DIA[k][(fin - 6 + j) % 24] for j in range(6)) for k in (0, 1))
        o.append(F * f * (.5 * (s * z[0] + c * (1 - z[0])) + .5 * (t if i < 3 else 1 - t) / 3))
    return o


def main():
    SAL = pathlib.Path(sys.argv[1])
    ahora = dt.datetime.now(dt.timezone.utc)
    try:
        ant = json.loads((SAL / 'clima.json').read_text())
    except Exception:
        ant = {}
    ini = ahora.replace(hour=ahora.hour // 6 * 6, minute=0, second=0, microsecond=0)
    with ThreadPoolExecutor(3) as ex:
        run = {m: r for m, r in zip(PESO, ex.map(lambda m: ultima(m, ini), PESO)) if r}
    tx = {m: f'{r:%Y%m%d%H}' for m, r in run.items()}
    i0 = int(ini.timestamp() // 3600)
    print('corridas', tx, flush=True)
    igual = not run or (ant.get('run') == tx and i0 - ant.get('h0', 0) < 12)
    if '--falta' in sys.argv:
        sys.exit(3 if igual else 0)
    if igual:
        return print('se conserva el pronóstico anterior')
    import numpy as np
    k = {m: int((ini - r).total_seconds() // 3600) for m, r in run.items()}
    J = [(m, s) for m in run for s in range(k[m], k[m] + 6 * TRAMOS + 1, 3 if m == 'ifs' else 6) if s or m == 'ifs']
    R = {}

    def uno(q):
        m, s = q
        try:
            R[q] = lee(m, run[m], s, PIDE if m == 'ifs' else {'tp'})
        except Exception as e:
            print('falta', m, s, type(e).__name__, getattr(e, 'code', ''))
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(uno, J))
    tp = lambda m, s: np.zeros((NLA, NLO)) if s == 0 else R.get((m, s), {}).get('tp')
    P = []
    for b in range(TRAMOS):
        B = {}
        for m in run:
            x, y = tp(m, k[m] + 6 * b), tp(m, k[m] + 6 * b + 6)
            if x is not None and y is not None:
                B[m] = y - x
        if not B:
            break
        t = np.full((NLA, NLO), .5)
        h = tp('ifs', k['ifs'] + 6 * b + 3) if 'ifs' in B else None
        if h is not None:
            u, v = np.maximum(0, h - tp('ifs', k['ifs'] + 6 * b)), np.maximum(0, tp('ifs', k['ifs'] + 6 * b + 6) - h)
            t = (u + .1) / (u + v + .2)
        P += reparte(B, t, i0 + 6 * b + 6)
    if len(P) < 30:
        sys.exit('pronóstico incompleto: se conserva el anterior')
    P = np.array(P)
    if not np.isfinite(P).all() or P.min() < 0 or P.max() > 200:
        sys.exit('cálculo inválido: no se publica')
    O = {'v': 1, 't': int(time.time()), 'h0': i0, 'run': tx, 'la': LA0, 'lo': LO0, 'd': D, 'nla': NLA, 'nlo': NLO,
         'p': [np.rint(x * 10).astype(int).ravel().tolist() for x in P], 'th': [], 'w': {q: [] for q in VAR.values()}}
    if 'ifs' in run:
        for s in range(k['ifs'], k['ifs'] + 6 * TRAMOS + 1, 3):
            r = R.get(('ifs', s), {})
            if s == 0:
                r = {**R.get(('ifs', 3), {}), **r}  # el análisis inicial no trae ráfagas ni energía de tormenta
            if not all(q in r for q in VAR):
                continue
            O['th'].append(i0 - k['ifs'] + s)
            for q, c in VAR.items():
                a = (r[q] - 273.15) * 10 if c in 'Td' else r[q] * 3.6 if c in 'uvgUV' else r[q] * 100 if c == 'n' else r[q]
                O['w'][c].append(np.rint(a).astype(int).ravel().tolist())
    tmp = SAL / 'clima.tmp'
    tmp.write_text(json.dumps(O, separators=(',', ':')))
    tmp.replace(SAL / 'clima.json')
    print(len(P), 'horas;', len(O['th']), 'horas con viento; lluvia cerca de la ciudad por hora:', [x[6 * NLO + 5] / 10 for x in O['p'][:30]])


if __name__ == '__main__':
    main()
