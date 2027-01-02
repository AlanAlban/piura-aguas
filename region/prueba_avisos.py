"""Frases trampa para avisos.py: python3 region/prueba_avisos.py. Un «reabierto» falso es el peor error posible, por eso casi todas apuntan ahí."""
import json, pathlib, re, sys
sys.dont_write_bytecode = True
import avisos as A

R = pathlib.Path(__file__).parent
rep = json.loads((R / 'reportes.json').read_text(encoding='utf-8'))
base = [{**b, 'i': 'b-' + re.sub(r'\W+', '-', A.llano(b['n']))} for b in rep['r']]
lug = A.Lugares(R)
PAR, SAN, CAC, EGU, BOL = 'b-puente-parinas-talara', 'pu-sanchezcerro', 'pu-caceres', 'pu-eguiguren', 'pu-bolognesi'
# frase, {lugar: (estado, firmeza)}; vacío: no debe sacar nada de ese lugar
CASOS = [
    ('MTC reabre el tránsito en el puente Pariñas tras instalar un puente modular', {PAR: (4, 2)}),
    ('Quedó habilitado el puente modular de Pariñas y los buses ya cruzan hacia Máncora.', {PAR: (4, 2)}),
    ('El MTC restableció el tránsito por el puente Pariñas, que había quedado interrumpido el 29 de diciembre.', {PAR: (4, 2)}),
    ('Habilitan pase provisional para vehículos livianos en el puente Pariñas, en Talara', {PAR: (1, 2)}),
    ('Habilitan un carril en el puente Pariñas de Talara', {PAR: (1, 2)}),
    ('El MTC trabaja para restablecer el tránsito en el puente Pariñas.', {PAR: None}),
    ('El puente Pariñas sería reabierto en 20 días, según el MTC.', {PAR: None}),
    ('Transportistas exigen que se reabra el puente Pariñas.', {PAR: None}),
    ('Alcalde de Talara pide habilitar el puente Pariñas cuanto antes', {PAR: None}),
    ('Aún no se ha habilitado el puente Pariñas y los varados suman cientos.', {PAR: None}),
    ('El puente Pariñas no estará abierto hasta el 20 de enero.', {PAR: None}),
    ('Evalúan habilitar una ruta alterna por el puente Pariñas.', {PAR: None}),
    ('La Marina habilitó un puente marítimo para los varados en Pariñas.', {PAR: None}),
    ('La FAP habilitó el puente aéreo entre Talara y Tumbes tras la caída del puente Pariñas.', {PAR: (0, 1)}),
    ('El colapso del puente Pariñas mantiene interrumpido el tránsito entre Talara y Máncora.', {PAR: (0, 2)}),
    ('El puente Pariñas volvió a quedar interrumpido por la crecida de la quebrada.', {PAR: (0, 2)}),
    ('Nuevamente cierran el puente Pariñas, que había sido habilitado el lunes', {PAR: (0, 2)}),
    ('Reabren el puente Sánchez Cerro tras la baja del caudal del río Piura', {SAN: (4, 2)}),
    ('Los puentes Sánchez Cerro y Cáceres fueron reabiertos al tránsito vehicular esta mañana.', {SAN: (4, 2), CAC: (4, 2)}),
    ('Municipalidad abrió el puente Cáceres solo para vehículos livianos', {CAC: (1, 2)}),
    ('Los puentes Bolognesi y Eguiguren permanecen abiertos.', {BOL: (4, 2), EGU: (4, 2)}),
    ('La municipalidad dispuso el cierre del puente Eguiguren por seguridad.', {EGU: (0, 2)}),
    ('Cierran el puente Bolognesi por la crecida del río Piura', {BOL: (0, 2)}),
    ('Por prevención, el puente Eguiguren fue cerrado a vehículos y peatones.', {EGU: (0, 2)}),
    ('Cierran los puentes Sánchez Cerro y Cáceres; el río marcó 1 670 m³/s a la altura del puente Eguiguren.', {SAN: (0, 2), CAC: (0, 2), EGU: None}),
    ('Senamhi registra 1 670 m³/s en puente Eguiguren y PECHP 2 014 en Sánchez Cerro', {SAN: None, EGU: None}),
    ('El tránsito fue restablecido en la avenida Cáceres, en Piura.', {CAC: None}),
    ('¿Cuándo reabrirán el puente Sánchez Cerro? Esto dice la municipalidad', {SAN: None}),
    ('No hay fecha para reabrir el puente Cáceres.', {CAC: None}),
    ('El puente Sánchez Cerro podría reabrirse mañana si baja el caudal.', {SAN: None}),
    ('En 2017 cerraron el puente Sánchez Cerro durante 15 días.', {SAN: None}),
    ('El puente Sánchez Cerro sigue cerrado y el puente Eguiguren está abierto.', {SAN: (0, 2)}),
    ('La vía Sullana–Tambogrande quedó restablecida, informó el MTC.', {'b-sullana-tambogrande-km-1054': (4, 2)}),
    ('El badén Río Seco, en Buenos Aires, continúa sin paso.', {'b-baden-rio-seco-buenos-aires': (0, 2)}),
]
mal = 0
for s, q in CASOS:
    for como, o in (('título', {'h': s, 'p': []}), ('cuerpo', {'h': 'Lluvias en la región Piura dejan daños en varios distritos', 'p': [s]})):
        V = {v['i']: (v['e'], v['w']) for v in A.lee_nota({'m': 'El Tiempo', 't': 1.8e9, 'u': 'https://eltiempo.pe/x', **o}, base, lug)}
        for i, e in q.items():
            v = V.get(i)
            # un corte con otra firmeza no es grave; un «reabierto» de más o de menos, sí
            if v != e and not (v and e and v[0] == e[0] == 0):
                mal += 1
                print(f'MAL ({como}) {s}\n    {i}: salió {v}, se esperaba {e}')
# el orden de las noticias
ap = lambda e0, *M: A.aplica(e0, 0, [{'e': e, 'w': w, 't': t} for t, (e, w) in enumerate(M, 1)])[0]
for n, v, e in (('se reabre', ap(0, (4, 2)), 4), ('mención de pasada tras reabrir', ap(0, (4, 2), (0, 1)), 4), ('cierre contado de pasada en un puente que estaba abierto', ap(4, (0, 1)), 0), ('se vuelve a cerrar', ap(0, (4, 2), (0, 2)), 0), ('daños no abren un corte', ap(0, (1, 1)), 0),
                ('un carril sí', ap(0, (1, 2)), 1), ('quebrada activa no abre un corte', ap(0, (2, 2)), 0), ('reapertura a medias', ap(0, (4, 2), (1, 1)), 4)):
    if v != e:
        mal += 1
        print('MAL', n, v, e)
# el paso de los meses: se simula un lector que corre cada día durante 120 días
D, T0 = A.DIA, 1798700000
lista = {'rev': '2026-12-31T00:00-05:00', 'pr': '2026-12-31T00:00-05:00', 'puentes': {'caceres': {'estado': 'cerrado', 'fecha': '2026-12-30'}},
         'r': [{'i': 'b-' + n, 'k': k, 'e': e, 'n': n, 'x': -80, 'y': -5, 'f': '2026-12-30', 's': [['x', 'u']]} for n, k, e in (('p1', 'puente', 0), ('p2', 'puente', 0), ('v1', 'via', 0), ('v2', 'via', 1), ('q1', 'quebrada', 2))]}
men = lambda i, e, w, dia, **k: {'i': i, 'e': e, 'w': w, 't': T0 + dia * D, 'q': 'frase', 'u': f'https://rpp.pe/{i}{dia}', 'm': 'RPP', **k}
nuevas = [men('b-p1', 0, 2, d) for d in range(3, 10)] + [men('b-p1', 4, 2, 10), men('b-v1', 4, 2, 12), men('b-v1', 0, 2, 70), men('pu-caceres', 4, 2, 9), men('b-q1', 2, 2, 50), men('n-z', 0, 2, 20, k='puente', n='Puente Z', x=-79.5, y=-4.8, a=1)]
M, ve = [], {}
for dia in range(1, 121):
    ahora = T0 + dia * D + 60
    M = A.resume(M + [m for m in nuevas if m['t'] == T0 + dia * D], ahora)
    r, pu = A.junta(lista, [dict(m) for m in M], ahora)
    ve[dia] = ({x['n']: (x['e'], x['v']) for x in r}, pu.get('caceres', {}).get('estado'))
v = lambda dia, n: ve[dia][0].get(n)
meses = [('puente cortado', v(9, 'p1'), (0, 0)), ('puente reabierto', v(11, 'p1'), (4, 0)), ('reabierto: sale a los 3 días', v(20, 'p1'), None), ('la reapertura no se olvida', v(100, 'p1'), None),
         ('puente sin noticias', v(40, 'p2'), (0, 2)), ('puente olvidado', v(120, 'p2'), None), ('vía sin noticias', v(25, 'v2'), (1, 2)), ('vía que se vuelve a cortar', v(71, 'v1'), (0, 0)), ('vía cortada hace 20 días', v(90, 'v1'), (0, 2)),
         ('quebrada vieja', v(30, 'q1'), None), ('quebrada que se activa otra vez', v(51, 'q1'), (2, 0)), ('puente de la ciudad reabierto', ve[100][1], 'abierto'), ('puente hallado solo', v(21, 'Puente Z'), (0, 0)), ('hallado solo y sin noticias', v(70, 'Puente Z'), None)]
for n, x, e in meses:
    if x != e:
        mal += 1
        print('MAL', n, 'salió', x, 'se esperaba', e)
if len(M) > 14:
    mal += 1
    print('MAL: la memoria crece de más,', len(M))
# zonas de la ciudad con agua
import zonas as Zo
Z, T1 = Zo.Zonas(R), 1798806668  # 1 de enero de 2027
ZC = [
    ('Las urbanizaciones Ignacio Merino, 28 de Julio y Cosío del Pomar permanecían con acumulación de agua.', {'Ignacio Merino': None, '28 de Julio': None, 'Cossío del Pomar': None}),
    ('Familias del asentamiento humano 4 de Octubre siguen inundadas.', {'4 de Octubre': None}),
    ('En la urbanización Ignacio Merino el agua supera el metro y medio de altura.', {'Ignacio Merino': 1.5}),
    ('En El Chilcal el agua llega a 80 centímetros dentro de las casas.', {'El Chilcal': .8}),
    ('El 26 de noviembre se inundó la urbanización Ignacio Merino.', {}),
    ('La estación Miraflores registró 106,6 milímetros de agua acumulada.', {}),
    ('Vecinos de El Chilcal quedarían expuestos a inundaciones.', {}),
    ('Ignacio Merino podría inundarse si llueve más de 60 milímetros.', {}),
    ('¿Por qué se inunda Ignacio Merino?', {}),
    ('La urbanización Santa Rosa, en Castilla, está inundada desde hace cinco días.', {'Santa Rosa (Castilla)': None}),
]
for f, e in ZC:
    x = {z['n']: z.get('v') for z in Zo.lee({'m': 'El Tiempo', 't': T1, 'h': 'Piura: lluvias', 'u': 'https://eltiempo.pe/x', 'p': [f]}, Z, A.frases, A.llano, A.OTRAS, A.VIEJO)}
    if x != e:
        mal += 1
        print('MAL', f, 'salió', x, 'se esperaba', e)
barco = A.lee_nota({'m': 'Ministerio de Defensa', 't': T1, 'h': 'Marina evacuó a 78 personas en Piura', 'u': 'https://www.gob.pe/x', 'p': ['La patrullera Río Locumba trasladó a personas varadas por la interrupción de la carretera Panamericana Norte en Talara.']}, base, lug)
if any('locumba' in m['i'] for m in barco):
    mal += 1
    print('MAL: tomó un barco por un río')
print(len(CASOS) * 2 + 8 + len(meses) + 1 + len(ZC) + 1, 'pruebas,', mal, 'mal')
sys.exit(bool(mal))
