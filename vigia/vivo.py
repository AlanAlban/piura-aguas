"""Lee el radar de lluvia de la Universidad de Piura y escribe vivo.json, nubes.json y acum.json.

El radar solo se publica como imagen: aquí cada color se convierte en mm/h según su propia leyenda.
Uso: python vivo.py <vivo.json anterior o inexistente> <salida>
nubes.json y acum.json (el movimiento de las tormentas, nubes.py) se actualizan en la misma carpeta que el primero.
Sale con 3, sin escribir nada, si no hay un barrido más nuevo que el anterior.
"""
import base64, datetime as dt, email.utils, io, json, os, sys, time, traceback, urllib.request
import numpy as np
from PIL import Image, ImageSequence

UDEP = 'https://ecrmm.udep.edu.pe/Radar/src/'
# marco del mapa en la imagen de 3000 px de ancho, y sus coordenadas
W, E, N, S = -81.273, -80.0052, -4.5358, -5.8047
X0, X1, Y0, Y1 = 178, 2332, 149, 2305
G, NX, NY = .01, 127, 127
# colores de la leyenda y el valor central (geométrico) de su intervalo, en mm/h
COL = np.array([[255, 255, 255], [135, 206, 250], [0, 0, 255], [0, 255, 0], [255, 255, 0], [255, 165, 0], [255, 0, 0], [128, 0, 128]], float)
MM = np.array([0, .32, 2.2, 7.1, 14.1, 31.6, 70.7, 141.4])
ESQ = [(-5.14, -80.69), (-5.14, -80.59), (-5.26, -80.69), (-5.26, -80.59)]  # cuatro puntos alrededor de la ciudad
PLU = [(-5.19323, -80.62098), (-5.17528, -80.61654), (-5.24619, -80.68425)]  # pluviómetros del Senamhi
CIUDAD = (-5.195, -80.632)
# cuadrícula de 1 km sobre la ciudad: primera fila y columna, y tamaño
R0, C0, NR, NC = 57, 55, 19, 18
IM = []  # imagen del último barrido
BAR = []  # barridos digitalizados en esta vuelta, para nubes.py


def get(u, n=0):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'piura-aguas/1.0', **({'Range': f'bytes=0-{n}'} if n else {})}), timeout=40)
    return r.read(), r.headers


def animacion():
    """Los cuadros de la animación de 3 horas, uno de cada dos: [(ms, imagen)]"""
    b, h = get(UDEP + 'lluvia_3h/3h.gif')
    im = Image.open(io.BytesIO(b)); n = im.n_frames; t = hora(h, 240)
    for i, f in enumerate(ImageSequence.Iterator(im)):
        if i % 2 == (n - 1) % 2:
            yield t - (n - 1 - i) * 12e4, f


def digitaliza(im):
    """Imagen -> mm/h por celda de 0,01°, y fracción de la celda rayada como «no observado»."""
    a = np.asarray(im.convert('RGB'), np.float32)
    k = a.shape[1] / 3000
    a = a[int(Y0 * k) + 2:int(Y1 * k) - 1, int(X0 * k) + 2:int(X1 * k) - 1]
    h, w = a.shape[:2]
    r = np.minimum(((np.arange(h) + .5) / h * (N - S) / G).astype(int), NY - 1)
    c = np.minimum(((np.arange(w) + .5) / w * (E - W) / G).astype(int), NX - 1)
    q = (r[:, None] * NX + c[None]).ravel()
    p = a.reshape(-1, 3)
    sat = p.max(1) - p.min(1)
    med = p.mean(1)
    ll = sat > 60
    cl = ((p[ll][:, None] - COL[None]) ** 2).sum(2).argmin(1)
    n = np.bincount(q, minlength=NX * NY)
    suma = np.bincount(q[ll], weights=MM[cl], minlength=NX * NY)
    nr = np.bincount(q[ll], minlength=NX * NY)
    seco = np.bincount(q[~ll & (sat < 25) & (med > 235)], minlength=NX * NY)
    raya = np.bincount(q[~ll & (sat < 25) & (med > 95) & (med < 152)], minlength=NX * NY)  # tono del rayado; la cuadrícula y los nombres son más claros
    v = suma / np.maximum(nr + seco, 1)
    return v.reshape(NY, NX), (raya / np.maximum(n, 1)).reshape(NY, NX)


def disco(v, la, lo, k):
    r, c = int((N - la) / G), int((lo - W) / G)
    y, x = np.mgrid[-k:k + 1, -k:k + 1]
    return float(v[r - k:r + k + 1, c - k:c + k + 1][y * y + x * x <= k * k + .5].mean())


def fila(t, v, o):
    """[hora, 4 puntos, 3 pluviómetros, media a 4, 8 y 20 km de la ciudad, máximo en la ciudad, % no observado]"""
    r, c = int((N - CIUDAD[0]) / G), int((CIUDAD[1] - W) / G)
    u = lambda x: round(x, 1)
    return [int(t), [u(disco(v, *p, 4)) for p in ESQ], [u(disco(v, *p, 1)) for p in PLU], [u(disco(v, *CIUDAD, k)) for k in (4, 8, 18)],
            u(float(v[r - 6:r + 9, c - 6:c + 5].max())), round(100 * float((o[r - 6:r + 9, c - 6:c + 5] > .05).mean()))]


def ciudad(v):
    """Celdas de la ciudad, cada una promediada con sus cuatro vecinas"""
    a = v[R0 - 1:R0 + NR + 1, C0 - 1:C0 + NC + 1]
    return (a[1:-1, 1:-1] + a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]) / 5


# un byte por celda: 20 veces la raíz de los mm/h (error menor de 0,3 mm/h con 30 mm/h)
cod = lambda g: base64.b64encode(np.clip(np.rint(20 * np.sqrt(g)), 0, 255).astype(np.uint8).tobytes()).decode()
dec = lambda b: (np.frombuffer(base64.b64decode(b), np.uint8).reshape(NR, NC) / 20.) ** 2


def suma(hs, t, g):
    """Añade un barrido a la media de su hora: {fin de la hora: ([minutos leídos], media)}"""
    e = int(-(-t // 36e5) * 36e5); m = int((t - e + 36e5) // 6e4); k, a = hs.get(e, ([], 0))
    if m not in k:
        hs[e] = (k + [m], (a * len(k) + g) / (len(k) + 1))


def hueco(k):
    k = [0] + sorted(k) + [60]
    return max(b - a for a, b in zip(k, k[1:]))


def hora(h, atraso):
    return (email.utils.parsedate_to_datetime(h['Last-Modified']).timestamp() - atraso) // 60 * 60000


def radar(ant):
    ant = ant or {}
    u = ant['ser'][-1][0] if ant.get('ser') and ant.get('h') else 0
    # primero se pide solo la hora de la imagen (2 bytes); se descarga si es nueva
    if u and hora(get(UDEP + 'live/radar.webp', 1)[1], 210) <= u:
        return None
    b, h = get(UDEP + 'live/radar.webp')
    t = hora(h, 210)  # la imagen se publica unos 3,5 min después del barrido
    ser = [x for x in ant.get('ser', []) if x[0] > t - 8 * 36e5]
    hs = {int(e): (k, dec(b)) for e, k, b in ant.get('h', []) if e > t - 72 * 36e5}
    # tras un hueco, o si a una hora ya cerrada le faltan barridos, se recupera con la animación de 3 horas (cuadros de 2 min)
    e0 = t // 36e5 * 36e5
    falta = [e for e in (e0, e0 - 36e5) if e < t - 5 * 6e4 and e - 36e5 > t - 172 * 6e4 and hueco(hs.get(int(e), ([],))[0]) > 14]
    gif = ant.get('gif', 0)
    if not ser or t - ser[-1][0] > 45 * 6e4 or (falta and t - gif > 25 * 6e4):
        try:
            u = ser[-1][0] if ser else 0; nuevo = {}
            for ti, f in animacion():
                v, o = digitaliza(f); BAR.append((ti, v, o)); suma(nuevo, ti, ciudad(v))
                if u < ti < t:
                    ser.append(fila(ti, v, o))
            for e, x in nuevo.items():
                if hueco(x[0]) < hueco(hs.get(e, ([],))[0]):
                    hs[e] = x
            gif = t
        except Exception as e:
            print('animación:', e)
    IM[:] = [Image.open(io.BytesIO(b))]; v, o = digitaliza(IM[0]); BAR.append((t, v, o))
    g = ciudad(v)
    if not ser or ser[-1][0] < t:
        ser.append(fila(t, v, o)); suma(hs, t, g)
    return {'t': int(t), 'ser': ser, 'gif': int(gif), 'la': round(N - (R0 + .5) * G, 4), 'lo': round(W + (C0 + .5) * G, 4), 'nr': NR, 'nc': NC,
            'u': cod(g), 'h': [[e, sorted(hs[e][0]), cod(hs[e][1])] for e in sorted(hs)]}


def tormentas(carpeta):
    import nubes
    f = [os.path.join(carpeta, n) for n in ('nubes.json', 'acum.json')]
    try:
        A, B = [json.load(open(n)) for n in f]
    except Exception:
        A, B = {}, {}
    # sin barridos recientes no hay movimiento que medir: se toman de la animación de 3 horas
    if (not A.get('c') or BAR[-1][0] - A['t'] > 14 * 6e4) and len(BAR) < 5:
        BAR.extend((t, *digitaliza(q)) for t, q in animacion())
    for n, r in zip(f, nubes.calcula(A, B, BAR, IM[0], (X0, X1, Y0, Y1, (E - W) / G, (N - S) / G), COL)):
        json.dump(r, open(n + '.tmp', 'w'), separators=(',', ':')); os.replace(n + '.tmp', n)
        if 'g' in r:
            print('tormentas: km/h, hacia, km²', r['g'], 'barridos', len(r['c']))


if __name__ == '__main__':
    try:
        A = json.load(open(sys.argv[1]))
    except Exception:
        A = {}
    r = radar(A.get('radar'))
    if not r:
        sys.exit(3)
    R = {'v': 1, 't': int(time.time() * 1000), 'radar': r}
    json.dump(R, open(sys.argv[2], 'w'), separators=(',', ':'))
    print('radar', dt.datetime.fromtimestamp(r['t'] / 1000 - 18000, dt.timezone.utc).strftime('%d %H:%M'), r['ser'][-1], 'filas', len(r['ser']), 'horas', [(dt.datetime.fromtimestamp(x[0] / 1000 - 18000, dt.timezone.utc).hour, len(x[1])) for x in r['h']])
    try:
        tormentas(os.path.dirname(os.path.abspath(sys.argv[1])))
    except Exception:
        traceback.print_exc()  # lo principal ya quedó escrito
