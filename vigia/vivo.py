"""Lee el radar de lluvia de la Universidad de Piura y escribe vivo.json.

El radar solo se publica como imagen: aquí cada color se convierte en mm/h según su propia leyenda.
Uso: python vivo.py <vivo.json anterior o inexistente> <salida>
"""
import datetime as dt, email.utils, io, json, sys, time, urllib.request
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


def get(u, n=0):
    r = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'piura-aguas/1.0', **({'Range': f'bytes=0-{n}'} if n else {})}), timeout=40)
    return r.read(), r.headers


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
    raya = np.bincount(q[~ll & (sat < 25) & (med < 200)], minlength=NX * NY)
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
            u(float(v[r - 6:r + 9, c - 6:c + 5].max())), round(100 * float((o[r - 6:r + 9, c - 6:c + 5] > .12).mean()))]


def hora(h, atraso):
    return (email.utils.parsedate_to_datetime(h['Last-Modified']).timestamp() - atraso) // 60 * 60000


def radar(ant):
    b, h = get(UDEP + 'live/radar.webp')
    t = hora(h, 210)  # la imagen se publica unos 3,5 min después del barrido
    ser = [x for x in (ant or {}).get('ser', []) if x[0] > t - 8 * 36e5]
    if ser and ser[-1][0] >= t:
        return ant
    if not ser or t - ser[-1][0] > 45 * 6e4:  # tras un hueco, se recupera con la animación de 3 horas (cuadros de 2 min)
        try:
            b3, h3 = get(UDEP + 'lluvia_3h/3h.gif')
            im = Image.open(io.BytesIO(b3)); n = im.n_frames; t3 = hora(h3, 240); u = ser[-1][0] if ser else 0
            for i, f in enumerate(ImageSequence.Iterator(im)):
                ti = t3 - (n - 1 - i) * 12e4
                if i % 3 == (n - 1) % 3 and u < ti < t:
                    ser.append(fila(ti, *digitaliza(f)))
        except Exception as e:
            print('animación:', e)
    v, o = digitaliza(Image.open(io.BytesIO(b)))
    ser.append(fila(t, v, o))
    return {'t': int(t), 'ser': ser}


if __name__ == '__main__':
    try:
        A = json.load(open(sys.argv[1]))
    except Exception:
        A = {}
    R = {'v': 1, 't': int(time.time() * 1000), 'radar': radar(A.get('radar'))}
    json.dump(R, open(sys.argv[2], 'w'), separators=(',', ':'))
    r = R['radar']
    print('radar', dt.datetime.fromtimestamp(r['t'] / 1000 - 18000, dt.timezone.utc).strftime('%d %H:%M'), r['ser'][-1], 'filas', len(r['ser']))
