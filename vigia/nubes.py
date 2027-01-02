"""Movimiento de las tormentas en el radar de la UDEP. Mantiene nubes.json, que usa el mapa para mostrarlas y proyectarlas 2 horas.

nubes.json: "c" barridos recientes (uno cada 10 min durante 3 horas y el último), "m" campo de movimiento,
"g" su promedio [km/h, hacia dónde en grados, km² con lluvia], "a" lluvia acumulada en 1, 3 y 24 horas,
corregida según la intensidad (suelo(); "k": 1 lo indica).
"f" el último barrido en detalle (508 x 508 celdas de 0,0025°, ver detalle()).
Cada malla tiene 127 x 127 celdas de 0,01°, un byte por celda: 20 veces la raíz de los mm/h; 255 = el radar no ve ahí.
acum.json guarda las sumas por hora con que se calculan los acumulados.

El movimiento busca, por ventanas de unos 15 km, el desplazamiento que mejor lleva un barrido sobre el siguiente.
Comprobado con cuatro tramos de 3 horas del 30 y 31 de diciembre de 2026.
"""
import base64, zlib
import numpy as np

NY = NX = 127
KM = 1.11  # lado de la celda
y, x = np.mgrid[:NY, :NX].astype(np.float32)
# la imagen lleva dibujado el borde del alcance del radar: se descarta todo desde ahí hacia afuera
DENTRO = np.hypot(x - 63.4, y - 63.4) < 61.3
MUDO = 255


def _nucleo(s, _k={}):
    if s not in _k:
        d = np.arange(NY)[:, None] - np.arange(NY)[None]
        _k[s] = np.exp(-d * d / (2 * s * s)).astype(np.float32)
    return _k[s]


def suave(a, s, w=None):
    k = _nucleo(round(float(s), 2))
    w = np.ones_like(a) if w is None else w
    return (k @ (a * w) @ k.T) / np.maximum(k @ w @ k.T, 1e-6)


def bilineal(a, Y, X):
    Y, X = np.clip(Y, 0, NY - 1.001), np.clip(X, 0, NX - 1.001)
    i, j = Y.astype(int), X.astype(int)
    f, g = Y - i, X - j
    return (a[i, j] * (1 - g) + a[i, j + 1] * g) * (1 - f) + (a[i + 1, j] * (1 - g) + a[i + 1, j + 1] * g) * f


def flujo(pares, sm=1.5, sv=15, lam=3, it=5):
    """pares: (antes, después, minutos, dónde se ve). Devuelve el movimiento en celdas por minuto, hacia el sur y hacia el este."""
    U = np.zeros((2, NY, NX), np.float32)
    lg = lambda v: np.log2(1 + v / .3)
    Q = [(suave(lg(a), sm), suave(lg(b), sm), dt, w.astype(np.float32)) for a, b, dt, w in pares]
    for _ in range(it):
        A = np.zeros((5, NY, NX), np.float32)
        for a, b, dt, w in Q:
            aw = bilineal(a, y - U[0] * dt / 2, x - U[1] * dt / 2)
            bw = bilineal(b, y + U[0] * dt / 2, x + U[1] * dt / 2)
            gy, gx = np.gradient((aw + bw) / 2)
            gy, gx, e = gy * dt, gx * dt, bw - aw
            for k, q in enumerate((gy * gy, gx * gx, gy * gx, gy * e, gx * e)):
                A[k] += q * w
        G = A[:, DENTRO].sum(1)
        d = G[0] * G[1] - G[2] ** 2 + 1e-6
        g0 = -(G[1] * G[3] - G[2] * G[4]) / d, -(G[0] * G[4] - G[2] * G[3]) / d
        S = np.stack([suave(k, sv) for k in A])
        r = lam * (S[0] + S[1]).mean() + 1e-4  # donde hay poca lluvia que seguir manda el movimiento general
        a, b, c, p, q = S[0] + r, S[1] + r, S[2], -S[3] + r * g0[0], -S[4] + r * g0[1]
        d = a * b - c * c
        U = U + np.clip(np.stack([(b * p - c * q) / d, (a * q - c * p) / d]), -.5, .5)
    return np.clip(U, -1.5, 1.5)


def limpia(v, o):
    """Barrido digitalizado -> bytes, con lo no observado marcado"""
    mudo = suave(((o > .05) & DENTRO).astype(np.float32), 2.) > .3
    b = np.minimum(np.rint(5 * np.sqrt(v)) * 4, 252)
    return np.where(DENTRO & ~mudo, b, MUDO).astype(np.uint8)


FN = 508
_c = (np.arange(FN) + .5) / 4 - .5
FD = np.hypot(_c[None] - 63.4, _c[:, None] - 63.4) < 61.3


def detalle(im, marco, col):
    """Clase de lluvia (0 seco, 1 a 7 según la leyenda) por celda de 0,0025°, 8 si no se ve.

    La imagen trae encima una cuadrícula gris y nombres de lugares que tapan la lluvia: esos píxeles se
    descartan y cada celda toma el color de los más cercanos que sí son del radar."""
    X0, X1, Y0, Y1, an, al = marco  # an y al: celdas de 0,01° que abarca el marco de la imagen
    a = np.asarray(im.convert('RGB'), np.int16)
    k = a.shape[1] / 3000
    # varios puntos por celda para que una línea fina no la decida
    n = 3
    fy = np.clip((Y0 + (np.arange(FN * n) + .5) / (FN * n) * 127 / al * (Y1 - Y0)) * k, Y0 * k + 3, Y1 * k - 3).astype(int)
    fx = np.clip((X0 + (np.arange(FN * n) + .5) / (FN * n) * 127 / an * (X1 - X0)) * k, X0 * k + 3, X1 * k - 3).astype(int)
    p = a[fy[:, None], fx[None]]
    sat = p.max(2) - p.min(2)
    med = p.mean(2)
    color = sat > 60
    cl = np.zeros(sat.shape, np.uint8)
    cl[color] = ((p[color][:, None] - col[None]) ** 2).sum(2).argmin(1)
    seco = ~color & (med > 215)
    vale = color | seco
    # votos por celda: gana la clase con más puntos válidos
    V = np.stack([((cl == c) & vale).reshape(FN, n, FN, n).sum((1, 3)) for c in range(8)]).astype(np.float32)
    # las que la cuadrícula tapa por completo o casi se completan con los votos de alrededor, cada vez desde más lejos
    for r in (1, 2, 3):
        falta = V.sum(0) < 3
        if not falta.any():
            break
        W = np.pad(V, ((0, 0), (r, r), (r, r)))
        s = sum(W[:, r + i:r + i + FN, r + j:r + j + FN] for i in range(-r, r + 1) for j in range(-r, r + 1) if i or j)
        V[:, falta] = s[:, falta]
    return np.where(V.sum(0) > 0, V.argmax(0), 0).astype(np.uint8)


def completa(D, C, T, U, mm):
    """Sectores que el radar no ve en el último barrido: se llenan con el más reciente que sí los vio (hasta 40 min), llevado por el movimiento.
    Salen como 16 + clase para dibujarlos más tenues; lo que ni así se conoce queda en 8."""
    G = lambda a: np.kron(a, np.ones((4, 4), a.dtype))
    mudo = C[T] == MUDO
    R = np.where(FD & ~G(mudo), D, 8).astype(np.uint8)
    if not (mudo & DENTRO).any():
        return R
    v, listo = np.zeros((NY, NX), np.float32), ~mudo
    for t in sorted((t for t in C if T - 40 * 6e4 <= t < T), reverse=True):
        m = (T - t) / 6e4 if U is not None else 0
        Y, X = (y - U[0] * m, x - U[1] * m) if m else (y, x)
        ve = bilineal((C[t] != MUDO).astype(np.float32), Y, X) > .9
        q = ve & ~listo & DENTRO
        v[q] = bilineal(mmh(C[t]), Y, X)[q]
        listo |= q
    cl = np.searchsorted(mm, v, side='right').astype(np.uint8)
    return np.where(G(mudo & listo & DENTRO), 16 + G(cl), R).astype(np.uint8)


z = lambda b: base64.b64encode(zlib.compress(np.asarray(b, np.uint8).tobytes(), 9)).decode()
unz = lambda s: np.frombuffer(zlib.decompress(base64.b64decode(s)), np.uint8).reshape(NY, NX)
mmh = lambda b: np.where(b == MUDO, 0, (b / 20.) ** 2).astype(np.float32)


def acumula(ac, BAR):
    """ac: {fin de la hora: [[minutos leídos], media en mm/h, barridos con dato por celda]}"""
    for t, b in BAR:
        e = int(-(-t // 36e5) * 36e5)
        m = int((t - e + 36e5) // 6e4)
        k, a, n = ac.get(e, ([], np.zeros((NY, NX), np.float32), np.zeros((NY, NX), np.float32)))
        if m in k:
            continue
        ve = (b != MUDO)
        ac[e] = (sorted(k + [m]), np.where(ve, (a * n + mmh(b)) / (n + 1), a), n + ve)
    return ac


def suelo(v):
    """mm/h del radar -> lluvia en el suelo, según la intensidad. La misma curva que rS en src/ui.js: solo baja la llovizna, nunca sube lo que marca el radar."""
    v = np.maximum(v, 0)
    return np.minimum(v, .44 * v ** 1.35)


def total(ac, t, h):
    """mm caídos en las h horas anteriores a t y desde cuándo hay datos continuos"""
    s, d, desde = np.zeros((NY, NX), np.float32), np.zeros((NY, NX), np.float32), t
    e, roto = int(-(-t // 36e5) * 36e5), False
    while e > t - h * 36e5:
        k = ac.get(e)
        if k:
            ini = e - 36e5 + (k[0][0] - 1 if k[0][0] > 12 else 0) * 6e4  # si la lectura empezó tarde, no se inventa lo anterior
            f = max(0, min(e, t) - max(ini, t - h * 36e5)) / 36e5  # parte de esa hora dentro del plazo
            s += suelo(k[1]) * f
            d += np.where(k[2] >= .5 * k[2].max(), f, 0)
            if not roto:
                desde = max(ini, t - h * 36e5)
                roto = k[0][0] > 12
        else:
            roto = True
        e -= 3600000
    return s, d, int(desde)


def calcula(ant, aca, BAR, im=None, marco=None, col=None):
    """ant y aca: nubes.json y acum.json anteriores (o {}). BAR: barridos nuevos [(ms, mm/h, fracción rayada)], en cualquier orden. im: imagen del último."""
    BAR = sorted(((int(t), limpia(v, o)) for t, v, o in BAR), key=lambda q: q[0])
    C = {int(t): unz(b) for t, b in ant.get('c', [])}
    C.update({t: b for t, b in BAR})
    T = max(C)
    ac = {int(e): (k, (unz(a) / 20.).astype(np.float32) ** 2, unz(n).astype(np.float32)) for e, k, a, n in aca.get('h', []) if e > T - 25.5 * 36e5}
    ac = acumula(ac, BAR)
    # un barrido por cada tramo de 10 minutos, más el último
    q = {}
    for t in sorted(C):
        if T - 182 * 6e4 <= t < T:
            q.setdefault(t // 600000, t)
    ts = sorted(q.values()) + [T]
    if len(ts) > 1 and T - ts[-2] < 2 * 6e4:
        ts.pop(-2)
    # pares para medir el movimiento: tramos de 6 a 20 minutos dentro de la última media hora
    p, b = [], T
    for a in reversed(ts[:-1]):
        if b - a >= 6 * 6e4:
            if b - a > 20 * 6e4 or T - a > 42 * 6e4 or len(p) == 3:
                break
            p.append((mmh(C[a]), mmh(C[b]), (b - a) / 6e4, (C[a] != MUDO) & (C[b] != MUDO)))
            b = a
    v = mmh(C[T])
    ve = C[T] != MUDO
    llu = float((v[ve] >= 1).sum() * KM * KM)
    R = {'v': 1, 'k': 1, 't': T, 'c': [[t, z(C[t])] for t in ts], 'm': None, 'g': None}
    U = None
    if p and llu >= 25:
        U = flujo(p) * .8  # se queda algo corto a propósito: así falló menos
        w = np.log2(1 + v / .3) * ve
        u = (U * w).sum((1, 2)) / w.sum()
        i = np.arange(7, NY, 14)
        R['m'] = [np.rint(k[np.ix_(i, i)] * 600).astype(int).ravel().tolist() for k in U]  # décimas de celda por hora
        R['g'] = [round(float(np.hypot(*u)) * 60 * KM, 1), round(float(np.degrees(np.arctan2(u[1], -u[0])) % 360)), round(llu)]
    if im is not None:
        try:
            R['f'] = z(completa(detalle(im, marco, col), C, T, U, [.1, 1, 5, 10, 20, 50, 100]))
        except Exception as e:
            print('detalle:', type(e).__name__, e)
    R['a'] = []
    for h in (1, 3, 24):
        s, d, desde = total(ac, T, h)
        cub = d / max(1e-6, d.max())
        R['a'].append([h, desde, z(np.where(DENTRO & (cub > .5), np.minimum(np.rint(12 * np.sqrt(s)), 254), MUDO))])  # 12 x raíz de los mm
    A = {'v': 1, 'h': [[e, k, z(np.minimum(np.rint(20 * np.sqrt(a)), 255)), z(np.minimum(n, 255))] for e, (k, a, n) in sorted(ac.items())]}
    return R, A
