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
print(len(CASOS) * 2 + 8, 'pruebas,', mal, 'mal')
sys.exit(bool(mal))
