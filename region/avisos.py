"""Lee solo los avisos oficiales y la prensa: vías cortadas, puentes dañados o reabiertos, quebradas activas y comunicados del COER.

Uso: python avisos.py <carpeta con region.json, lugares.json y reportes.json> <carpeta de trabajo (con avisos.json anterior y rio.json, si hay)>
Escribe avisos.json. Solo usa la biblioteca estándar. Si una fuente falla, sigue con las demás y lo anota en "f".

Cómo decide, en orden:
1. Parte cada nota en frases y descarta las que hablan de algo posible, pedido o pasado («podría», «exigen», «en 2017»).
2. De las que quedan, acepta las que juntan un lugar de la región y un estado claro: sin paso, con restricción, reabierto, activa o desbordado.
3. Manda la nota más nueva, con dos cautelas: «tras la caída del puente» no vuelve a cerrar lo que ya se reabrió, y «daños» no abre lo que estaba cortado.
4. Guarda la frase tal como salió, con su medio, su hora y su enlace. No redacta nada por su cuenta.
reportes.json es la lista de partida, revisada a mano; lo leído aquí la actualiza, y una revisión a mano más nueva vuelve a mandar.
"""
import concurrent.futures, datetime as dt, email.utils, html, json, math, pathlib, re, sys, time, unicodedata, urllib.parse, urllib.request

import zonas

UA = {'User-Agent': 'Mozilla/5.0 (compatible; piura-aguas/1.0)'}
LIMA = dt.timezone(dt.timedelta(hours=-5))
DIA = 86400
HOST = r'https://(?:[a-z]+\.)?(?:eltiempo\.pe|rpp\.pe|infobae\.com|andina\.pe|gob\.pe|x\.com)/'
GOB = {'mtc': 'MTC', 'pvn': 'Provías Nacional', 'mindef': 'Ministerio de Defensa', 'indeci': 'Indeci', 'senamhi': 'Senamhi'}
OFICIAL = set(GOB.values()) | {'COER Piura (X)'}


def llano(s):
    """Minúsculas sin tildes, con el mismo largo que el original para poder volver a él."""
    # «Cerro» con mayúscula es un nombre (Sánchez Cerro, Cerro Colorado), no «cerró»: se escribe «cerr0»
    return re.sub(r'(?<=[a-z.,] )Cerro\b|^Cerro (?=[A-Z])', lambda m: m[0][:-1].lower() + '0', ''.join(unicodedata.normalize('NFD', c)[0] for c in s)).lower()


def texto(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


MAS = re.compile(r'(?:▶|►|•)?\s*(?:puedes|puede|tambi[eé]n puedes|te puede|lea|lee|leer|mira|ver|m[aá]s informaci[oó]n|lo m[aá]s le[ií]do)\b[^.]{0,30}(?:leer|tambi[eé]n|interesar|m[aá]s|aqu[ií]|►|:)', re.I)  # enlaces a otras notas


def parrafos(h):
    h = re.sub(r'<(script|style|figure|noscript)\b.*?</\1>', ' ', h, flags=re.S)
    return [x for x in map(texto, re.split(r'</?(?:p|div|li|h[1-6]|br|ul|ol|tr|blockquote|section)\b[^>]*>', h)) if x and not MAS.match(x)]


def frases(p):
    return [x.strip() for x in re.split(r'(?<!\bN\.)(?<!\bS\.)(?<!\bkm\.)(?<!\bDr\.)(?<!\bSr\.)(?<!\bIng\.)(?<=[.!?…»”])\s+(?=[¡¿«“"(]?[A-ZÁÉÍÓÚÑ])', p) if x.strip()]


# ---------- qué dice la frase ----------
VIA = r'(?:transito|trafico|vias?|carreteras?|pase|paso|accesos?|puentes?|panamericana|pistas?|ruta|trocha|calzada|plataforma|tramos?|carril|baden|badenes|corredor)'
HIPO = re.compile(r'\bpodri|\bpueden?\b|\bpueda|\bposib|\brie?sgos? de|\ben caso|\bevit(?:e|en|ar|ando)\b|\brecom(?:ienda|end)|\bsi (?:se|el|la|las|los|llueve)\b|\bpreven?\b|\btemen?\b|\bamenaza con|\bseria\b|\bserian\b|\bprevenir|\beventual|\bhabria|\bsimulacro|\bpronostic|\bvulnerab|\bpropens|\bsuelen?\b|\bcuando una?\b|\bante la falta|\bde ocurrir|\bquedarian?\b|\bfalso\b|\bdesmient|\bdescart|\bestudio|\bexpediente|\blicitaci|\binvertir|\bmillones')
# años que ya son historia: hasta mediados de marzo, el anterior todavía cuenta como reciente
PASADOS = '|'.join(str(a) for a in range(2000, dt.datetime.fromtimestamp(time.time() - 75 * DIA, LIMA).year))
VIEJO = re.compile(rf'\b(?:19\d\d|{PASADOS})\b|\bhace (?:\w+ ){1,2}(?:anos|meses)\b|\bel ano pasado\b|\bhistoric')
# algo que se quiere o se prepara, pero aún no ocurre
PIDE = r'(?:para|busca\w*|permit\w+|a fin de|objetivo de|podr\w+|hasta|antes de|trabaj\w+|pid\w+|piden|exig\w+|solicit\w+|evalu\w+|proyecta\w*|preve\w*|acciones|labores|esper\w+|debe\w*|urg\w+|coordina\w*|demora\w*|tardar\w*|no se|no han?|sin|aun no|todavia no|lograr?|intenta\w*)'
ABRE = re.compile(r'\b(?:reabr(?:e|en|io|ieron|ira)|reabiert[oa]s?|reapertura(?:ron)?|restablec(?:e|en|io|ieron)|restablecid[oa]s?|rehabilit(?:o|aron|an)|reinici(?:o|a) (?:el|la) (?:transito|pase|paso)|liber(?:o|aron|an) (?:el|la|las|los) (?:\w+ )?(?:via|carretera|transito|pase|paso|tramo)|'
                  r'habilit(?:o|a|an|aron)|habilitad[oa]s?|recuper(?:o|aron) (?:el|la) (?:transito|pase|paso|transitabilidad|conectividad)|(?:ya )?(?:es|esta|estan|quedo|quedaron) (?:transitables?|abiert[oa]s?|operativ[oa]s?)|(?:siguen?|continuan?|permanecen?|se mantienen?) (?:abiert[oa]s?|operativ[oa]s?|habilitad[oa]s?)|ya hay (?:paso|pase)|abren|abrieron|abrio)\b')
RESTR = re.compile(r'\b(?:un (?:solo |unico )?carril|restringid[oa]s?|restriccion(?:es)?|(?:pase|paso|transito) (?:\w+ )?(?:alternado|alterno|provisional|controlado|restringido|parcial)|por turnos|solo (?:para )?(?:vehiculos|unidades) (?:livian|menor|liger|pesad)\w+|vehiculos (?:livianos|menores|ligeros)|parcialmente|una sola via|de manera controlada)\b')
DANO = re.compile(r'\b(?:danos?|danad[oa]s?|erosion(?:o|ada|ado)?|socav\w+|hundi(?:o|miento|da|do)|deslizamientos?|perdida de (?:parte de )?(?:la )?plataforma|deteriorad[oa]s?|agriet\w+|afect(?:o|a|ada|adas|ado|ados) (?:la |el |las |los |parte de |un |varios )*(?:via|carretera|puente|plataforma|tramos?)|inundad[oa]s?|bajo el agua|anegad[oa]s?)\b')
CAE = r'(?:colaps(?:o|a|an|aron|ado|ada|ados|adas)|cay(?:o|eron)|desplom(?:o|a|aron|ado|ada)|destru(?:yo|ye|yeron|ido|ida|idos)|derrumb(?:o|a|aron|ado)|arras(?:o|ado|ada|aron)|arrastr(?:o|ado|ada)|se (?:lo |la )?llev(?:o|aron)|cedi(?:o|eron)|partio)'
NCAE = r'(?:caida|colapso|derrumbe|interrupcion|cierre|bloqueo|corte|desplome|destruccion|clausura)'
CIERRA = r'(?:cierran?|cerr(?:o|aron|ado|ada|ados|adas)|clausur(?:o|an|aron|ado|ada|ados)|bloque(?:o|an|aron|ado|ada|ados|adas)|interrump(?:e|en|io|ieron|ido|ida|idos|idas|iendo)|cort(?:o|an|aron|ado|ada)|suspend(?:en|io|ido))'
CORTA = re.compile(rf'\b(?:{CIERRA}\b[^.;:]{{0,70}}?\b{VIA}|{VIA}\b[^.;:]{{0,80}}?\b{CIERRA}|{CAE}\b[^.;:]{{0,70}}?\b{VIA}|{VIA}\b[^.;:]{{0,60}}?\b{CAE}|sin (?:paso|pase|transito|acceso)|intransitables?|inaccesibles?|no hay (?:paso|pase)|(?:aislad|incomunicad)[oa]s?)\b')
NCORTA = re.compile(rf'\b{NCAE}\b[^.;:]{{0,70}}?\b{VIA}\b')
OTRAVEZ = re.compile(r'\b(?:nuevamente|otra vez|volvi(?:o|eron) a|de nuevo)\b')
ACTIVA = re.compile(r'\b(?:se activ(?:o|a|an|aron)|activ(?:o|aron) (?:la|las|una|varias)|(?:figuran?|aparecen?|reportad[oa]s?|siguen?|continuan?|permanecen?|estan?|encuentran?) (?:tambien )?(?:como )?(?:muy )?activ(?:a|as|ada|adas)|activacion de (?:la |las |una )?(?:\w+ )?quebradas?|quebradas? (?:\S+ ){0,4}?(?:activadas?|activas?))\b')
HUAICO = re.compile(r'\b(?:huaicos?|huaycos?|alud|aluvion)\b')
DESBORDA = re.compile(r'\b(?:se desbord(?:o|a|aron|an)|desbordad[oa]s?|desbordamiento|(?:por|tras|con) (?:el|un) desborde|desborde (?:del|de la|en)|sali(?:o|eron) de su cauce|supero? su cauce)\b')
NOES = re.compile(r'puentes? (?:aere|maritim|humanitari|festiv|de navidad|ferroviari)\w*')  # «puente aéreo» no es un puente
LISTA = r'(?:,? (?:y |e |del? |el |la |los |as[ií] como (?:el |del )?|adem[aá]s del? )*(?:puentes? )?(?:andres avelino |viejo |nuevo )?[a-z]+(?: [a-z]+)?){0,3}'


def clausulas(l):
    """«El puente A sigue cerrado y el puente B está abierto»: se leen por separado."""
    if len(re.findall(r'\bpuentes?\b', l)) < 2 or not (ABRE.search(l) and (CORTA.search(l) or RESTR.search(l))):
        return [l]
    return re.split(r'(?:;|,? (?:y|mientras(?: que)?|pero|aunque|en tanto)) (?=(?:que )?(?:el|los) puentes?\b)', l)


def vigente(l, patron):
    """True si el patrón aparece como hecho consumado, no como algo que se pide, se busca o se prepara."""
    for m in patron.finditer(l):
        if not re.search(rf'\b{PIDE}(?: \w+){{0,4}} ?$', l[max(0, m.start() - 48):m.start()]):
            return m
    return None


def estado(l):
    """Estado que da una frase en minúsculas sin tildes: (código, firmeza). 0 sin paso, 1 restricción, 2 activa, 3 desborde, 4 reabierto.
    Firmeza 2: lo afirma; 1: lo menciona de pasada («tras la caída del puente»)."""
    if HIPO.search(l) or VIEJO.search(l):
        return []
    via, R = re.search(rf'\b{VIA}\b', l), []
    a, c = vigente(l, ABRE) if via else None, CORTA.search(l) or NCORTA.search(l)
    if via and re.search(r'\bno (?:hay|se ha|esta|han|cuenta)\b[^.]{0,30}(?:habilit|abiert|restablec)', l):
        a = None
    r = via and vigente(l, RESTR)
    if c and OTRAVEZ.search(l[max(0, c.start() - 25):c.end() + 25]):
        R.append((0, 2, c))
    elif r:
        R.append((1, 2, r))
    elif a and re.search(rf'\b{VIA}\b', l[a.start():a.end() + 60]) or a and re.search(rf'\b{VIA}\b', l[max(0, a.start() - 60):a.start()]) and re.search(r'quedo|esta|siguen|permanec|manten|continua|reabier|habilitad|restablecid|fue', l[max(0, a.start() - 20):a.end()]):
        R.append((1 if re.search(r'temporal|provisional|un carril|ruta alterna|desvio', l) else 4, 2, a))
    elif c:
        flojo = re.search(rf'\b(?:tras|luego de|despues de|debido a|a causa de|por|ante|varad[oa]s? (?:en|por))\b[^.;]{{0,40}}(?:{NCAE}|{CAE}|{CIERRA})', l)
        R.append((1 if re.search(r'\bparte de (?:la|una|su|el)\b', c[0]) and 'puente' not in c[0] and not re.search(CIERRA, c[0]) else 0, 1 if flojo else 2, c))
    elif via and DANO.search(l):
        R.append((1, 1, DANO.search(l)))
    if 'quebrada' in l and (m := vigente(l, ACTIVA)):
        R.append((2, 2, m))
    if HUAICO.search(l) and re.search(r'\b(?:afect|sepult|arras|cay|registr|descend|descien|dej|bloque|destru|sorprend|ocurr|report|baj)(?:o|aron|ado|ada|eron|io|ieron|a|an)\b', l):
        R.append((2, 2, HUAICO.search(l)))
    if re.search(r'\brio\b|\bquebrada\b', l) and (m := vigente(l, DESBORDA)):
        R.append((3, 2, m))
    return R


# ---------- dónde ----------
OTRAS = re.compile(r'\b(?:arequipa|tumbes|lambayeque|chiclayo|olmos|ancash|chimbote|huaraz|la libertad|trujillo|lima|canete|chosica|huarochiri|cajatambo|huaura|junin|chanchamayo|tacna|moquegua|ilo|puno|cusco|cajamarca|jaen|san martin|huanuco|ucayali|loreto|amazonas|ica|nazca|ayacucho|apurimac|huancavelica|pasco|ecuador|loja|guayaquil|zarumilla|cancas|zorritos|ocona|atico|matarani|mollendo|reque|bagua|carretera central|panamericana sur)\b')
NP = r'((?:(?:de|del|la|las|los|el|San|Santa|Santo)\s+)*[A-ZÁÉÍÓÚÑ][\wáéíóúñü]+(?:\s+(?:(?:de|del|la|las|los|el)\s+)*[A-ZÁÉÍÓÚÑ][\wáéíóúñü]+){0,3})'
CIUDAD = {'caceres': r'caceres|avelino caceres', 'eguiguren': r'eguiguren|puente rojo', 'sanchezcerro': r's(?:anchez|\.) cerr[o0]', 'sanmiguel': r'(?:puente|peatonal) san miguel', 'bolognesi': r'bolognesi', 'grau': r'puente (?:miguel )?grau', 'independencia': r'puente independencia'}
NOMBRE = {'caceres': 'Cáceres', 'eguiguren': 'Eguiguren', 'sanchezcerro': 'Sánchez Cerro', 'sanmiguel': 'San Miguel', 'bolognesi': 'Bolognesi', 'grau': 'Grau', 'independencia': 'Independencia'}
SUJETO = rf'(?:{CAE}|{NCAE}|{CIERRA}|reabr\w+|reabiert\w+|reapertura|restablec\w+|habilit\w+|restring\w+|abr(?:en|io|ieron)|clausura\w*|llevo)'


def km(a, b, c, d):
    return math.hypot((a - c) * 110.6, (b - d) * 110.9)


class Lugares:
    """Nombres de la región con su posición: puentes, cauces que cruzan vías, poblados y distritos."""

    def __init__(self, c):
        R, L = (json.loads((c / n).read_text(encoding='utf-8')) for n in ('region.json', 'lugares.json'))
        self.puentes, self.cauces, self.pueblos = {}, {}, {}
        for x in L['l'].split('\n'):
            n, k, _, la, lo = x.split('|')
            q, p = llano(n), (int(la) / 1e4, int(lo) / 1e4)
            if q.startswith('puente ') and q != 'puente':
                self.puentes.setdefault(q[7:], p)
            if k in '12':
                self.pueblos.setdefault(re.sub(r'^(?:caserio|centro poblado|c\.?p\.?|aa\.?hh\.?) ', '', q), []).append(p)
        for n, lo, la, *_ in R['t']:
            self.pueblos.setdefault(llano(n), []).insert(0, (la, lo))
        e, K = R['e'], 12
        for i in range(0, len(e), K):
            q = llano(R['n'][e[i + 10]])
            if q:  # de cada cauce, el cruce más importante primero: vía principal y cuenca grande
                self.cauces.setdefault(re.sub(r'^(?:quebrada|rio|q\.) (?:de |del |la )*', '', q), []).append((e[i + 7] > 1, -e[i + 2], e[i + 1] / 1e4, e[i] / 1e4))
        for v in self.cauces.values():
            v.sort()
        D = json.loads((c / 'distritos.json').read_text(encoding='utf-8'))  # [nombre, lat, lon, provincia]
        self.dis = [(n, llano(n), la, lo, pr) for n, la, lo, pr in D]
        # «Piura», «La Unión», «Salitral»… también nombran otras cosas: para ubicar se piden con «distrito de», «en» o «de» delante
        self.rd = re.compile(r'\b(?:' + '|'.join(sorted((re.escape(d[1]) for d in self.dis), key=len, reverse=True)) + r')\b')
        self.prov = re.compile(r'\b(?:piura|talara|sullana|paita|sechura|morropon|ayabaca|huancabamba)\b')

    def distritos(self, l):
        v = []
        for m in self.rd.finditer(l):
            d = next(x for x in self.dis if x[1] == m[0])
            if d not in v:
                v.append(d)
        return v

    def busca(self, tipo, nombre, cerca):
        """Posición de un nombre propio: [lat, lon, aproximada]. Si se repite en la región, el más próximo a los distritos que nombra la nota."""
        q = re.sub(r'^(?:de |del |la |el |los |las )+', '', llano(nombre))
        C = []
        if tipo == 'puente' and q in self.puentes:
            C = [(*self.puentes[q], 0)]
        elif tipo != 'sector' or q not in self.pueblos:
            C = [(la, lo, 1) for _, _, la, lo in self.cauces.get(q, [])]
        if not C:
            C = [(la, lo, 1) for la, lo in self.pueblos.get(q, [])]
        if not C:
            return None
        # «Piura» suele ser la región; los demás nombres de provincia abarcan más que su capital
        cerca = [d for d in cerca if d[0] != 'Piura']
        if cerca:
            C2 = [c for c in C if min(km(c[0], c[1], d[2], d[3]) / (2 if d[0] == d[4] else 1) for d in cerca) < 30]
            if not C2:
                return None
            return min(C2, key=lambda c: C.index(c)) if tipo != 'sector' else min(C2, key=lambda c: min(km(c[0], c[1], d[2], d[3]) for d in cerca))
        return C[0] if len(C) == 1 or tipo in ('puente', 'quebrada', 'río') and max(km(c[0], c[1], C[0][0], C[0][1]) for c in C) < 25 else None


def objeto(l, patron):
    """El puente es lo que se cierra, cae o abre, y no el lugar donde se midió el río («a la altura del puente Eguiguren»)."""
    for m in re.finditer(patron, l):
        antes, tras = l[max(0, m.start() - 90):m.start()], l[m.end():m.end() + 90]
        if not re.search(r'\bpuentes?\b(?![^.;]*\b(?:avenidas?|av|calles?|jiron|urbanizacion)\b)[^.;]{0,55}$', antes) and not m[0].startswith('puente'):
            continue  # la avenida Cáceres no es el puente Cáceres
        if re.search(r'(?:a la altura|altura|estacion|caudal|en el sector|cerca|aguas \w+|hacia|hasta|desde|registr\w+|medi\w+|ubicad\w+|por)(?: \w+)? (?:del?|el|en el|al) (?:puente )?$', antes) and not re.search(r'(?:transito|pase|paso)[^.;]{0,30}$', antes):
            continue
        if re.search(rf'\b{SUJETO}\b[^.;]{{0,75}}$', antes) or re.match(rf'[^.;]{{0,70}}?\b{SUJETO}\b', tras) or re.match(r'[^.;]{0,60}?\b(?:abiert|operativ|transitable)', tras):
            return True
    return False


PROTESTA = re.compile(r'\b(?:protesta|manifestantes|manifestacion|para exigir|exigen|exigiendo|en demanda|huelga|paro|plantones?)\b')


def lee_nota(o, base, lug):
    """Menciones de una nota: [{id, e, w, t, q, u, m, …}]. o = {m, t (epoch), h (título), u, p: [párrafos]}"""
    local, T = o['m'] in ('El Tiempo', 'COER Piura (X)'), llano(o['h'])
    envivo = re.search(r'\ben vivo\b|minuto a minuto', T)  # se reescribe por días: lo de dentro no tiene hora
    piura = local or bool(lug.prov.search(T)) or any(re.search(b['b'], T) for b in base if b.get('b'))
    otra = bool(OTRAS.search(T)) and not lug.prov.search(T)
    V = {}

    def anota(i, e, w, q, **k):
        a = V.get(i)
        # en una misma nota, «habilitó un carril» vale más que «quedó interrumpido tras la crecida»
        nivel = lambda x: (x[1] == 2 and x[0] in (1, 4), x[1], -x[0] if x[0] in (1, 4) else 0)
        if a and nivel((a['e'], a['w'])) >= nivel((e, w)):
            return
        V[i] = {'i': i, 'e': e, 'w': w, 't': int(o['t']), 'q': q, 'u': o['u'], 'm': o['m'], **k}

    P = [o['h']] + ([] if envivo else o['p'])
    dtit, ant = lug.distritos(T), ''
    for np, p in enumerate(P):
        S = frases(p)
        for ns, s, l in ((k, x, NOES.sub(lambda m: '·' * len(m[0]), c)) for k, x in enumerate(S) if 20 <= len(x) <= 700 for c in clausulas(llano(x))):
            E = estado(l)
            if not E:
                continue
            # si la frase no nombra el lugar, vale el de las dos anteriores del mismo párrafo o el subtítulo
            previo = llano(' '.join(S[max(0, ns - 2):ns]) or (P[np - 1] if np > 1 and len(P[np - 1]) < 90 else ''))
            fuera = OTRAS.search(l) or not lug.prov.search(l) and OTRAS.search(previo)
            aqui = lug.distritos(l)
            cerca = aqui or lug.distritos(previo) or dtit
            prot = bool(PROTESTA.search(l + ' ' + (T if np else ''))) and 'bloque' in l
            for e, w, m in E:
                dicho = False
                # 1. lugares que ya están en la lista
                for b in () if prot else base:
                    if not b.get('b') or (b['k'] == 'rio') != (e == 3) or e == 2 and b['k'] not in ('quebrada', 'huaico') or b['k'] == 'huaico' and e != 2:
                        continue
                    hay = re.search(b['b'], l) or (not aqui and w == 2 and re.search(b['b'], previo) and not re.search(NP_SITIO, s))
                    if not hay or b['k'] == 'puente' and re.search(b['b'], l) and not objeto(l, b['b']):
                        continue
                    anota(b['i'], e, w, s)
                    dicho = True
                # 2. puentes de la ciudad
                if e in (0, 1, 4) and 'puente' in l:
                    for k, r in CIUDAD.items():
                        if re.search(r'\bpuentes?\b', l) and objeto(l, rf'(?:{r})\b'):
                            anota('pu-' + k, e, w, s)
                            dicho = True
                if dicho or fuera or otra or not (piura or aqui or lug.prov.search(previo)) or w < 2 and e != 0:
                    continue
                # 3. lugares nuevos, con nombre propio
                for tipo, r in SITIO:
                    if (tipo == 'quebrada') != (e == 2 and not HUAICO.search(l)) and tipo in ('quebrada', 'río') and not (tipo == 'quebrada' and e in (0, 2)) and not (tipo == 'río' and e == 3):
                        continue
                    if e in (2, 3) and tipo in ('puente', 'badén'):
                        continue
                    for x in re.finditer(r, s):
                        n = re.sub(r'\s+', ' ', x[1]).strip()
                        if re.search(r'(?:patrullera|buque|b\.?a\.?p\.?|naves?|lancha|motonave|barco|fragata|corbeta)\s+["“«]?$', llano(s[max(0, x.start() - 20):x.start()])):
                            continue  # «patrullera Río Locumba» es un barco
                        if llano(n) in GENERICO or len(n) < 4 or OTRAS.search(llano(n)) or tipo == 'puente' and (not objeto(l, re.escape(llano(n))) or any(re.search(z, 'puente ' + llano(n)) for z in CIUDAD.values())):
                            continue
                        if tipo in ('quebrada', 'río') and any(b.get('b') and b['k'] != 'rio' and re.search(b['b'], f'{tipo} {llano(n)}') for b in base):
                            continue  # ya está en la lista como puente, vía o badén
                        pos = lug.busca(tipo, n, cerca)
                        if not pos and tipo == 'sector' and not any(d[0] != d[4] for d in cerca):
                            continue  # sin posición ni distrito no ayuda a nadie
                        if not pos and not aqui and not lug.prov.search(l + ' ' + previo) and not local:
                            continue
                        clave = re.sub(r'\W+', '-', llano(f'{tipo} {n}'))
                        anota('n-' + clave, e, w, s, n=f'{tipo[0].upper() + tipo[1:]} {n}' if tipo != 'sector' else n, k='puente' if tipo == 'puente' else 'huaico' if HUAICO.search(l) else 'quebrada' if e == 2 else 'rio' if e == 3 else 'via',
                              x=pos and round(pos[1], 4), y=pos and round(pos[0], 4), a=1 if not pos or pos[2] else 0, d=next((d[0] for d in cerca if d[0] != 'Piura'), ''), **({'pr': 1} if prot else {}))
                        dicho = True
                        break
                    if dicho:
                        break
    return list(V.values())


SITIO = [('puente', re.compile(r'\b[Pp]uente (?:peatonal |modular |vehicular |carrozable |colgante )?["“«]?' + NP)), ('badén', re.compile(r'\b[Bb]ad[eé]n (?:de |del |en |ubicado en )?["“«]?' + NP)),
         ('quebrada', re.compile(r'\b[Qq]uebradas? (?:de |denominada |conocida como )?["“«]?' + NP)), ('río', re.compile(r'\b[Rr][ií]o ["“«]?' + NP)),
         ('sector', re.compile(r'(?:sector(?:es)?|caser[ií]os?|centros? poblados?|localidad|poblado|comunidad|distrito|altura) (?:de |del |denominado )?["“«]?' + NP))]
NP_SITIO = re.compile(r'(?:[Pp]uente|[Qq]uebrada|[Bb]ad[eé]n|sector|caser[ií]o|centro poblado|[Kk]m|kil[oó]metro)\b')
GENERICO = {'nino', 'el nino', 'norte', 'sur', 'peru', 'piura', 'region piura', 'chira', 'chira piura', 'modular', 'san', 'santa', 'bajo piura', 'panamericana', 'panamericana norte', 'rio', 'senamhi', 'coer', 'mtc', 'estado', 'gobierno'}


# ---------- comunicados del COER ----------
COM = re.compile(r'comunicado(?: oficial)?[^;\d]{0,14}?0*(\d{1,3}) ?[-–] ?(20\d\d)')


def comunicado(o, lug):
    """El primer comunicado numerado del COER que cita la nota, con sus distritos y sus recomendaciones textuales."""
    P = [o['h']] + o['p']
    for p in P:
        l = llano(p)
        for m in COM.finditer(l):
            if not re.search(r'\bcoer\b|centro de operaciones de emergencia regional', l[max(0, m.start() - 200):m.end() + 200]):
                continue
            cab = re.sub(r'proyecto especial chira[ -]*piura|pechp', '', llano(' '.join(P[:4])))
            k = 'chira' if len(re.findall(r'\bchira\b|poechos|presa sullana', cab)) > len(re.findall(r'rio piura|bajo piura|sanchez cerro|ejidos', cab)) else 'piura'
            D, R, modo = [], [], ''
            for q in o['p']:
                z = llano(q)
                if len(q) > 170:
                    modo = 'd' if 'distrito' in z else 'r' if re.search(r'recomend|medidas', z) else modo
                cap = lambda v: [d for d in v if d[0] != d[4] or len(q) < 70 or re.search(rf'(?:distritos? de|,| y) {d[1]}(?:,| y) ', z) and not re.search(rf'provincias?[^.]{{0,60}}{d[1]}', z)]
                if re.search(r'distrito', z) and not re.search(r'senamhi|pluviom', z):
                    modo = 'd'
                    D += cap(lug.distritos(z)) if len(lug.distritos(z)) > 2 else []
                elif re.search(r'(?:recomendacion|recomienda|exhort|pide|medidas)', z) and len(q) < 200:
                    modo = 'r'
                elif modo == 'd' and len(q) < 70 and lug.distritos(z):
                    D += lug.distritos(z)
                elif modo == 'r' and 18 < len(q) < 150 and re.match(r'(?:no |evit|alej|retir|manten|evacu|traslad|segu|inform|prepar|ubic|permanec|suspend)\w*', z):
                    R.append(q.rstrip('.'))
            D = [d[0] for i, d in enumerate(D) if d not in D[:i]]
            h = None
            for z in frases(' '.join(o['p'][:14])):
                y = llano(z)
                if (x := re.search(r'a las (\d{1,2}):(\d\d)(?: horas?)?(?: de la (manana|tarde|noche)| ?([ap])\.? ?m)?', y)) and re.search(r'comunicado|reporte|coer|registr|descarg', y):
                    H = int(x[1]) + (12 if (x[3] in ('tarde', 'noche') or x[4] == 'p') and int(x[1]) < 12 else 0)
                    c = dt.datetime.fromtimestamp(o['t'], LIMA).replace(hour=min(H, 23), minute=int(x[2]), second=0)
                    if 0 <= o['t'] - c.timestamp() < 12 * 3600:
                        h = int(c.timestamp())
                    break
            n = re.sub(r'^\W*COER\W*Piura(?: informa)?\W*', '', o['h'], flags=re.I) if o['m'] in OFICIAL else o['h']
            if (x := COM.search(llano(n))) and len(n) - x.end() < 40:  # el título es solo el número: vale la primera frase
                n = corta(next((y for y in frases(' '.join(o['p'])) if len(y) > 30 and not COM.search(llano(y))), n), 150)
            z = llano(o['h'])
            return {'c': int(m[2]) * 1000 + int(m[1]), 'k': k, 'n': n, 'o': f'Comunicado {int(m[1]):02d}-{m[2]} del COER Piura', 't': h or int(o['t']), 'p': int(o['t']), 'd': D[:20], 'r': R[:3],
                    'l': 0 if re.search(r'\b(?:levant|disminu|desciend|baj[oa] a|sale de|normaliz|fin de)', z) else 1, 's': [o['m'], o['u']]}
    return None


# ---------- descargas ----------
def baja(u, t=25, tope=4_000_000):
    fin, o, n = time.monotonic() + t, [], 0
    with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u, safe=':/?=&%#,+@'), headers=UA), timeout=12) as r:
        while b := r.read1(65536):
            o.append(b)
            n += len(b)
            if time.monotonic() > fin or n > tope:
                raise TimeoutError
    return b''.join(o).decode('utf-8', 'replace')


def fecha(f):
    f = f.strip()
    try:
        d = dt.datetime.fromisoformat(f.replace('Z', '+00:00'))
    except ValueError:
        d = email.utils.parsedate_to_datetime(f)
    return (d if d.tzinfo else d.replace(tzinfo=LIMA)).timestamp()


def cuerpo(m, h):
    """Solo el texto de la nota, sin menús ni notas relacionadas."""
    if m == 'Andina':
        h = re.sub(r'<!--.*?-->|<script\b.*?</script>', lambda x: '\x00' if ' DESCRIPCION ' in x[0] else '', h, flags=re.S)
        return parrafos(h.split('\x00', 1)[-1].split('(FIN)', 1)[0]) if '\x00' in h else []
    if m in ('Infobae', 'RPP') and (x := re.search(r'"articleBody"\s*:\s*"((?:[^"\\]|\\.)*)"', h)):
        return frases(texto(json.loads('"' + x[1] + '"', strict=False)))
    if m in OFICIAL:
        i = h.find('<h1')
        h = h[i:] if i >= 0 else ''
        h = h.split('</h1>', 1)[-1]
        return [p for p in parrafos(re.split(r'<footer\b|Sobre el Estado Peruano|aria-label="Compartir|>\s*Imprimir\s*<', h)[0]) if len(p) > 30]
    return parrafos(h)


def gob(i):
    L = []
    for b in baja(f'https://www.gob.pe/institucion/{i}/noticias').split('<li class="scrollable__item')[1:]:
        a, d = re.search(r'<h3[^>]*>\s*<a[^>]*href="(/institucion/[\w-]+/noticias/\d+[^"]*)"[^>]*>(.*?)</a>', b, re.S), re.search(r'datetime="([^"]+)"', b)
        if a and d:
            L.append({'m': GOB[i], 't': fecha(d[1][:19]), 'h': texto(a[2]), 'u': 'https://www.gob.pe' + a[1]})
    return L


def mapa(m, u):
    L = []
    for b in re.findall(r'<(?:url|item)>(.*?)</(?:url|item)>', baja(u), re.S):
        g = lambda r: texto((re.search(r, b, re.S) or [0, ''])[1].replace('<![CDATA[', '').replace(']]>', ''))
        try:
            L.append({'m': m, 't': fecha(g(r'<(?:news:publication_date|pubDate)>(.*?)</')), 'h': g(r'<(?:news:)?title>(.*?)</'), 'u': g(r'<(?:loc|link)>(.*?)</').split('?')[0]})
        except (ValueError, TypeError):
            pass
    return L


def tiempo():
    R = json.loads(baja('https://eltiempo.pe/wp-json/wp/v2/posts?_fields=date,link,title,content&orderby=date&order=desc&per_page=40'))
    return [{'m': 'El Tiempo', 't': fecha(x['date']), 'h': texto(x['title']['rendered']), 'u': x['link'], 'p': parrafos(x['content']['rendered'])} for x in R]


TITULO = re.compile(r'piura|talara|sullana|paita|sechura|morropon|chulucanas|ayabaca|huancabamba|tambo ?grande|mancora|catacaos|huarmaca|canchaque|lancones|\bsuyo\b|las lomas|parinas|\bfrias\b|los organos|el alto|curumuy|cura mori|sapillica|paimas|quiroz|macara|chira|poechos|marcavelica|querecotillo|tamarindo|vichayal|amotape|colan|'
                    r'(?:vias|carreteras)\b.*(?:interrump|bloque|restring|norte)|emergencias? vial|panamericana norte|puentes? (?:modular|colaps)')


# ---------- unión con la lista de partida ----------
def cuando(b):
    return dt.datetime.fromisoformat(f"{b['f']}T{b.get('h', '12:00')}:00-05:00").timestamp()


def corta(s, n=260):
    s = s.strip(' «»"“”')
    return s if len(s) <= n else re.sub(r'[\s,;:]+\S*$', '', s[:n]) + '…'


def aplica(e0, t0, M, rev=0):
    """Estado final de un lugar tras leer sus menciones en orden. Devuelve (estado, mención que lo fijó, última mención).
    t0: fecha del dato de partida. rev: cuándo se revisó a mano la lista; lo publicado antes ya se tuvo en cuenta y solo puede confirmar."""
    e, fija, ult, cerrado = e0, None, None, e0 == 0
    for m in sorted(M, key=lambda m: (m['t'], m['w'])):
        if m['t'] <= t0:
            continue
        if m['e'] == e or e is None:
            fija = fija or (m if e is None else None)
            e, ult = m['e'], m
            continue
        if m['t'] <= rev:
            continue
        if m['e'] in (2, 3) and e in (0, 1):
            ult = m  # la quebrada sigue activa: confirma el corte, no lo cambia
            continue
        # «tras el cierre del puente» puede referirse al corte de antes: no vuelve a cerrar lo que ya se reabrió
        if m['w'] < 2 and not (m['e'] == 0 and not cerrado):
            continue
        if e == 4 and m['e'] == 1 and m['w'] < 2:
            continue
        e, fija, ult, cerrado = m['e'], m, m, cerrado or m['e'] == 0
    return e, fija, ult


def resume(M, ahora):
    """Lo que hay que recordar. Las menciones de lugares fijos se guardan siempre: si se olvidara una reapertura, el corte anterior volvería al mapa.
    De las de más de 12 días basta la primera y la última de cada racha igual. Las de lugares nuevos se olvidan a los 50 días."""
    S, por = [], {}
    for m in sorted(M, key=lambda m: (m['t'], m['w'])):
        por.setdefault(m['i'], []).append(m)
    for i, ms in por.items():
        v = [m for m in ms if m['t'] <= ahora - 12 * DIA]
        k = lambda j: (v[j]['e'], v[j]['w']) if 0 <= j < len(v) else None
        v = [m for j, m in enumerate(v) if k(j - 1) != k(j) or k(j + 1) != k(j)]
        S += [m for m in v if not i.startswith('n-') or ahora - 50 * DIA < m['t']] + ms[len(ms) - sum(m['t'] > ahora - 12 * DIA for m in ms):]
    return S


def junta(rep, M, ahora):
    porid, S, rev = {}, [], dt.datetime.fromisoformat(rep['rev']).timestamp()
    for m in M:
        porid.setdefault(m['i'], []).append(m)
    fh = lambda t: dt.datetime.fromtimestamp(t, LIMA)
    fuente = lambda m: [f"{m['m']}, {fh(m['t']).day} {'ene feb mar abr may jun jul ago set oct nov dic'.split()[fh(m['t']).month - 1]}.", m['u']]

    def sale(b, e, fija, ult, auto):
        r = {k: v for k, v in b.items() if k not in ('b', 'i')}
        r['e'] = e
        u = ult or fija
        if u:
            r['f'], r['h'] = fh(u['t']).strftime('%Y-%m-%d'), fh(u['t']).strftime('%H:%M')
            r['s'] = [fuente(u)] + [x for x in b.get('s', []) if x[1] != u['u']][:1]
        if fija or auto:
            z = fija or u
            r['t'], r['q'] = '«' + corta(z['q']) + '»', 1
            if b.get('e') is not None and b['e'] != e and not auto:
                r['de'] = b['e']
        elif u:
            r['c'] = corta(u['q'], 180)
        edad = (ahora - (u['t'] if u else cuando(b))) / DIA
        # cuánto dura la noticia: una quebrada cambia en horas; un puente caído, no
        puente = b['k'] == 'puente'
        r['v'] = int(edad > (2 if e in (2, 3) or b['k'] == 'quebrada' else 10 if puente else 4))
        # semanas sin noticias: un corte no se borra enseguida, pero deja de contarse como vigente
        if e in (0, 1) and edad > (30 if puente else 15):
            r['v'] = 2
        # cuándo sale de la lista. Una quebrada activa o un desborde duran días; lo hallado solo, menos que lo revisado a mano
        tope = 3 if e == 4 else 1 if auto and (fija or u).get('pr') else (4 if auto else 7) if e in (2, 3) else (45 if puente else 20) if auto else 120 if puente else 60
        return None if edad > tope else r

    for b in rep['r']:
        e, fija, ult = aplica(b['e'], cuando(b), porid.pop(b['i'], []), rev)
        if r := sale(b, e, fija, ult, False):
            S.append(r)
    for i, ms in porid.items():
        if not i.startswith('n-'):
            continue
        e, fija, ult = aplica(None, 0, ms)
        m = next((x for x in reversed(sorted(ms, key=lambda x: x['t'])) if x.get('x') is not None), ms[-1])
        b = {'k': m['k'], 'e': None, 'n': m['n'] + (f", {m['d']}" if m.get('d') and llano(m['d']) not in llano(m['n']) else ''), 'x': m['x'], 'y': m['y'], 'a': m['a'], 's': []}
        # el mismo sitio con otro nombre: a menos de 1,2 km de uno de la lista y del mismo tipo
        if m['x'] is not None and any(z.get('x') is not None and z['k'] == b['k'] and km(z['y'], z['x'], m['y'], m['x']) < 1.2 for z in S):
            continue
        if r := sale(b, e, fija, ult, True):
            S.append(r)
    C = {}
    for k in CIUDAD:
        b = (rep.get('puentes') or {}).get(k)
        e0 = {'cerrado': 0, 'restringido': 1, 'abierto': 4}.get(b['estado']) if b else None
        t0 = dt.datetime.fromisoformat(b['fecha'] if len(b['fecha']) > 10 else b['fecha'] + 'T12:00-05:00').timestamp() if b else 0
        e, fija, ult = aplica(e0, t0, porid.get('pu-' + k, []), dt.datetime.fromisoformat(rep['pr']).timestamp())
        if (u := fija or ult) and e in (0, 1, 4):
            u = ult or u
            C[k] = {'estado': {0: 'cerrado', 1: 'restringido', 4: 'abierto'}[e], 'para': '' if fija or not b else b.get('para', ''), 'fecha': fh(u['t']).strftime('%Y-%m-%dT%H:%M-05:00'), 'fuente': u['m'], 'url': u['u'], 'q': corta((fija or u)['q'], 200)}
    return S, C


def main():
    AQUI, SAL = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    ahora = time.time()
    rep = json.loads((AQUI / 'reportes.json').read_text(encoding='utf-8'))
    pj = json.loads((AQUI.parent / 'puentes.json').read_text(encoding='utf-8'))
    rep['puentes'], rep['pr'] = pj['puentes'], pj['revisado']
    base = rep['r'] = [{**b, 'i': 'b-' + re.sub(r'\W+', '-', llano(b['n']))} for b in rep['r']]
    lug, ZN = Lugares(AQUI), zonas.Zonas(AQUI)
    try:
        A = {f: json.loads((SAL / f).read_text(encoding='utf-8')) for f in ('avisos0.json', 'avisos.json')}
        A = {**A['avisos0.json'], **A['avisos.json']}
    except (OSError, ValueError):
        A = {}
    L, F, mal = [], dict(A.get('f') or {}), []
    fuentes = {'El Tiempo': tiempo, 'Andina': lambda: mapa('Andina', 'https://andina.pe/agencia/news-sitemap.xml'), 'RPP': lambda: mapa('RPP', 'https://rpp.pe/rss'),
               'Infobae': lambda: mapa('Infobae', 'https://www.infobae.com/arc/outboundfeeds/news-sitemap/category/peru/?outputType=xml'), **{n: (lambda i=i: gob(i)) for i, n in GOB.items()}}
    with concurrent.futures.ThreadPoolExecutor(5) as ex:
        H = {n: ex.submit(f) for n, f in fuentes.items()}
        for n, h in H.items():
            try:
                x = h.result()
                if not x:
                    raise ValueError('vacía')
                L += x
                F[n] = int(ahora)
            except Exception as e:
                mal.append(f'{n}: {type(e).__name__}')
        # publicaciones del COER en X: las trae «vigia» cuando hay clave
        try:
            r = json.loads((SAL / 'rio.json').read_text(encoding='utf-8'))
            X = [{'m': 'COER Piura (X)', 't': x['t'] / 1000, 'h': x['h'].split('\n')[0][:160], 'u': x['u'], 'p': [y for y in x['h'].split('\n') if y.strip()]} for x in r.get('co') or []]
            if X:
                L += X
                F['COER Piura (X)'] = int(ahora)
        except (OSError, ValueError, KeyError):
            pass
        # se leen una sola vez: las que faltan, primero las nuevas, con un tope por vuelta
        ya, ver = dict(A.get('n') or {}), 'avisos-2'
        if A.get('ver') != ver:
            ya = {}
        L = list({o['u']: o for o in L if ahora - 5 * DIA < o['t'] < ahora + 1800 and re.match(HOST, o['u']) and o['h']}.values())
        N = sorted((o for o in L if o['u'] not in ya and ('p' in o or TITULO.search(llano(o['h'])))), key=lambda o: -o['t'])
        N = [o for o in N if 'p' in o] + [o for o in N if 'p' not in o][:30]

        def completa(o):
            if 'p' not in o:
                o['p'] = cuerpo(o['m'], baja(o['u']))
            return o
        listas = []
        for o, h in [(o, ex.submit(completa, o)) for o in N]:
            try:
                listas.append(h.result())
            except Exception as e:
                mal.append(f"{o['m']}, nota: {type(e).__name__}")
    # si cambia «ver» se vuelven a leer los últimos 5 días; lo anterior se conserva
    M, C = [m for m in A.get('m') or [] if A.get('ver') == ver or m['t'] < ahora - 5 * DIA], {c['c']: c for c in (A.get('com') or [])}
    zi = {z['n']: z for z in A.get('zi') or []}
    for o in sorted(listas, key=lambda o: o['t']):
        ya[o['u']] = int(o['t'])
        try:
            zi = zonas.une(zi, zonas.lee(o, ZN, frases, llano, OTRAS, VIEJO), ahora)
        except Exception as e:
            mal.append(f"zonas, {o['m']}: {type(e).__name__}")
        M += lee_nota(o, base, lug)
        if (c := comunicado(o, lug)) and (c['c'] not in C or c['p'] < C[c['c']]['p']):
            C[c['c']] = c
    ya = {u: t for u, t in ya.items() if ahora - 6 * DIA < t}
    M = resume(M, ahora)
    r, pu = junta(rep, M, ahora)
    ofi = sorted(([int(o['t']), o['h'][:160], o['u'], o['m']] for o in L if o['m'] in OFICIAL and ahora - 2 * DIA < o['t'] and TITULO.search(llano(o['h'])) and re.search(r'puente|\bvias?\b|transito|carril|pase|carretera|rio|caudal|lluvia|evacu|quebrada|emergencia', llano(o['h']))), reverse=True)
    sal = {'v': 1, 't': int(ahora), 'rev': rep['rev'], 'f': F, 'mal': mal, 'r': r, 'pu': pu, 'com': sorted(C.values(), key=lambda c: -c['c'])[:12], 'tit': ofi[:8],
           'zi': sorted(({**z, 'q': corta(z['q'])} for z in zonas.une(zi, [], ahora).values()), key=lambda z: -z['t'])}
    if len(mal) >= len(fuentes) and A.get('r'):
        print('ninguna fuente respondió; se conserva lo anterior', mal)
        sys.exit(3)
    (SAL / 'avisos.json').write_text(json.dumps(sal, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    (SAL / 'avisos0.json').write_text(json.dumps({'ver': ver, 'n': ya, 'm': M}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f"{len(L)} notas recientes, {len(listas)} leídas ahora, {len(M)} menciones; {len(r)} puntos ({sum(x.get('q', 0) for x in r)} leídos solos), puentes {({k: v['estado'] for k, v in pu.items()})}, comunicados {[c['o'] for c in sal['com'][:3]]}", mal)


if __name__ == '__main__':
    main()
