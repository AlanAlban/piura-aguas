"""Zonas de la ciudad con agua en las calles, leídas de la prensa.

avisos.py le pasa cada nota una sola vez. Se queda con las frases que juntan una zona conocida de Piura, Castilla o Veintiséis de Octubre
y agua acumulada en ese momento. Descarta lo posible, lo pasado, las preguntas y las cifras de lluvia de la estación Miraflores.
La frase se guarda tal como salió. Las zonas con posición conocida están en zonas.json: [nombre, patrón, lat, lon, radio en metros];
las que la prensa nombra pero no se han podido ubicar van sin posición y la página solo las menciona.
"""
import datetime as dt, json, re

MESES = {m: i + 1 for i, m in enumerate('enero febrero marzo abril mayo junio julio agosto setiembre octubre noviembre diciembre'.split())} | {'septiembre': 9}
AGUA = re.compile(r'\binundad[oa]s?\b|\bse (?:inund|aneg|empoz)\w+|\binund(?:o|aron|aran|ando|arse|a|an)\b|\binundacion(?:es)?\b|\banegad[oa]s?\b|\baniegos?\b|\bempozad[oa]s?\b|\bempozamientos?\b|\bencharcad\w+|'
                  r'\baguas? (?:\w+ )?(?:acumulada|estancada|empozada|retenida)s?\b|\bacumulacion de (?:\w+ )?aguas?\b|\bbajo (?:el )?agua\b|\blagunas?\b|\bagua (?:\w+ )?(?:super|alcanz|lleg|sobrepas|ingres|cubr|permanec)\w+|'
                  r'\b(?:evacuacion|retiro|bombeo|drenaje) del? (?:las )?aguas?\b|\b(?:evacuar|retirar|drenar|bombear) (?:el|las) aguas?\b|\b(?:reclam|pid|exig|solicit|urg)\w+ [^.;]{0,40}?motobombas?\b')
NO = re.compile(r'\?|\bestacion(?:es)? (?:\w+ ){0,3}(?:miraflores|ubicada)|\bmiraflores\b[^.;]{0,90}\bmil[ií]metros|\bmil[ií]metros\b[^.;]{0,90}\bmiraflores\b|\bcentro de salud\b|\bexpuest[oa]s?\b|\brie?sgos?\b|\bevit(?:ar|e|en)\b|\bpreven\w+|\bdias atras\b|'
                r'\bconsecuencias\b|\bperdidas\b|\bvisita\b|\bprotocolo\b|\bproyecto\b|\bperfil\b|\bcamara (?:seca|humeda)\b|\bpodri|\bpueden?\b|\bpueda|\bposib|\ben caso\b|\bsi (?:se|el|la|las|los|llueve)\b|\bsimulacro|\bsupervis|\bque inundo\b|\bestacion(?:es)? de\b|\bpudo\b|\bcuando se registr|\bdeclaro\b|\bsu vivienda\b')
ALTO = re.compile(r'(?P<p>mas de|superi?or(?:es)? a|super\w+|sobrepas\w+|hasta|casi|cerca de|unos|alrededor de|aproximadamente)?\s*(?:los |el |un nivel de )?(?:(?P<n>\d+(?:[.,]\d+)?)\s*(?P<u>metros?|centimetros|cm|m)\b|(?P<un>un metro|el metro|metro)(?P<y> y medio)?\b)(?! (?:cuadrad|cubic|lineal|de (?:manga|tuber|largo|distancia|ancho|via|pista)))')


class Zonas:
    def __init__(self, carpeta):
        self.z = json.loads((carpeta / 'zonas.json').read_text(encoding='utf-8'))
        self.r = [re.compile(r'(?<![\w])(?:' + z[1] + r')(?![\w])') for z in self.z]


def vieja(l, t, dias=4):
    """La frase da una fecha y es de varios días antes de la nota: cuenta lo que pasó, no lo que hay."""
    h = dt.datetime.fromtimestamp(t, dt.timezone(dt.timedelta(hours=-5))).date()
    for d, m in re.findall(r'\b(\d{1,2}) de (' + '|'.join(MESES) + r')\b', l):
        try:
            f = dt.date(h.year, MESES[m], int(d))
        except ValueError:
            continue
        f = f.replace(year=h.year - 1) if f > h + dt.timedelta(2) else f
        if (h - f).days > dias:
            return True
    return False


def altura(l):
    """Metros de agua que dice la frase: [texto, valor]; None si no lo dice."""
    if re.search(r'\ba la (?:altura de la )?cintura\b', l):
        return ['a la cintura', 1.0]
    for m in ALTO.finditer(l):
        v = 1.5 if m['y'] else 1.0 if m['un'] else float(m['n'].replace(',', '.')) / (100 if m['u'][0] == 'c' else 1)
        if .1 <= v <= 3.5 and re.search(r'\bagua|inundacion|altura|nivel|aniego', l[max(0, m.start() - 90):m.end() + 60]):
            p = m['p'] or ''
            p = 'más de ' if re.match(r'mas de|super|sobrepas', p) else 'hasta ' if p == 'hasta' else 'casi ' if p == 'casi' else 'unos ' if p else ''
            return [f'{p}{v:g} m'.replace('.', ','), v]


def lee(o, Z, frases, llano, otras, viejo):
    """[{n, t, m, u, q, h?, v?, y?, x?, r?}] de una nota {m, t, h, u, p}"""
    T, V = llano(o['h']), {}
    if re.search(r'\ben vivo\b|minuto a minuto', T) or otras.search(T) and 'piura' not in T:
        return []
    todo = T + ' ' + llano(' '.join(o['p']))
    if not re.search(r'\bpiura\b|\bcastilla\b|\bveintiseis de octubre\b', todo):
        return []
    for p in [o['h']] + o['p']:
        for s in frases(p):
            l = llano(s)
            if not 20 <= len(s) <= 700 or not AGUA.search(l) or NO.search(l) or viejo.search(l) or otras.search(l):
                continue
            hay = [(z, r) for z, r in zip(Z.z, Z.r) if r.search(l)]
            # «4 de Octubre» o «28 de Julio» son barrios, no fechas
            resto = l
            for _, r in hay:
                resto = r.sub('·', resto)
            if not hay or vieja(resto, o['t']):
                continue
            hay = [z for z, _ in hay]
            h = altura(resto) if len(hay) < 3 else None
            for n, _, la, lo, r in hay:
                a = V.get(n)
                if a and ('v' in a or not h):
                    continue
                V[n] = {'n': n, 't': int(o['t']), 'm': o['m'], 'u': o['u'], 'q': s, **({'h': h[0], 'v': h[1]} if h else {}), **({'y': la, 'x': lo, 'r': r} if la else {})}
    return list(V.values())


def une(M, nuevas, ahora, dias=12):
    """La última de cada zona; guarda aparte la última altura si la nota nueva no la da y la anterior es de los 2 días previos."""
    for z in sorted(nuevas, key=lambda z: z['t']):
        a = M.get(z['n'])
        if a and a['t'] > z['t']:
            continue
        if a and 'v' in a and 'v' not in z and z['t'] - a['t'] < 2 * 86400:
            z = {**z, 'h': a['h'], 'v': a['v'], 'th': a.get('th', a['t'])}
        M[z['n']] = z
    return {n: z for n, z in M.items() if ahora - dias * 86400 < z['t']}
