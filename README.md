# Piura: río y cuencas ciegas en vivo

Mapa de la lluvia, los rayos, el caudal del río Piura, los empozamientos en las cuencas ciegas y el recorrido estimado de un desborde.

En línea: https://alanalban.github.io/piura-aguas/

**No es una fuente oficial.** Las alertas y las órdenes de evacuación las dan el COER Piura, el Senamhi y tu municipalidad. Defensa Civil: 115. Bomberos: 116.

## Cómo funciona

Todo está en `index.html`, sin servidor propio; las dos imágenes Sentinel-2 están en `img/` y solo se cargan al pedirlas. El navegador consulta cada 10 minutos, y los rayos cada 30 segundos:

- Caudal por hora del Senamhi, por tres vías: su API pública, el [Observatorio Río Piura](https://observatoriopiura.org/) (CC BY 4.0) y la copia de este en GitHub. Si fallan, queda la última lectura guardada, con su hora.
- Lluvia por hora de tres pluviómetros del Senamhi, vía el Observatorio
- Estaciones de lluvia de la Universidad de Piura. La de Piura se descarta sola cuando marca 0 mientras los pluviómetros del Senamhi miden lluvia.
- Rayos del detector GLM de GOES-19 (NOAA)
- [Radar de lluvia de la Universidad de Piura](https://ecrmm.udep.edu.pe/Radar/lluvia.html): es lo primero que se carga al entrar. Se renueva cada 4 minutos, o cada 2 con la capa abierta.
- Avisos oficiales de lluvia del Senamhi, vía el Observatorio
- Tormentas GOES-19 (NOAA)
- Pronóstico para toda la región (`region/clima.py`): IFS y AIFS de [ECMWF](https://www.ecmwf.int/en/forecasts/datasets/open-data) (CC BY 4.0) y GFS de la NOAA. Lluvia, viento, temperatura y humedad por hora.
- De respaldo, el pronóstico de lluvia de [Open-Meteo](https://open-meteo.com/) y el de [MET Norway](https://api.met.no/) (CC BY 4.0)
- Caudal modelado GloFAS (Copernicus) y agua vista por satélite, NASA GIBS (OPERA, VIIRS, IMERG)

La inundación se calcula en el navegador con un modelo hidráulico 2D sobre una malla de 30 m, en WebAssembly (`src/inun.c`). Si el navegador no lo admite, usa la misma versión en JavaScript, más lenta.

La ubicación se pide con permiso, se queda en el dispositivo y no se envía a ningún servidor.

## Caudal en la ciudad

El río se mide en dos puentes y no da lo mismo:

- **COER y PECHP:** puente Sánchez Cerro y presa Los Ejidos. Con esta medida se declara la alerta.
- **Senamhi:** puente Eguiguren, cada hora. En las 31 comparaciones de diciembre de 2026 con más de 600 m³/s marcó 12 % distinto en promedio, 29 veces por debajo.

`vigia/rio.py` busca las cifras oficiales y deja `rio.json` en la rama `datos`. Nadie tiene que escribirlas en su teléfono. Hay dos caminos:

- **Prensa (siempre activo):** El Tiempo y Andina cada 4 minutos, RPP e Infobae cada 12. Solo acepta una cifra si la nota la da con su hora y su lugar.
- **La cuenta del COER en X (opcional):** [@CoerPiuraRegion](https://x.com/CoerPiuraRegion) publica un reporte por hora. Se lee cada 4 minutos por la API oficial de X, que cobra 0,005 dólares por publicación leída. Se activa al guardar la clave de la aplicación (Bearer Token) en Settings > Secrets and variables > Actions, con el nombre `X_BEARER_TOKEN`. Hay un tope propio de 300 publicaciones por día. En `rio.json`, `x.e` es 0 si funciona o el código del error si falla.

Entre una lectura oficial y la siguiente, la página lleva la lectura del Senamhi a la medida del COER. Probado dejando fuera cada día, se aparta 2 % en las primeras 4 horas, 3 % hasta las 12 y 5 % hasta las 26. La alerta es la más grave entre lo estimado ahora, lo último oficial (6 horas) y lo último del Senamhi.

La copia de respaldo que va dentro de la página se renueva con `node src/copia.js` y después `python3 src/build.py`. Al publicar una versión nueva, las páginas abiertas se recargan solas (`version.json`).

## Clases de lluvia

| Clase | mm por hora |
|---|---|
| Ligera | menos de 2,5 |
| Moderada | 2,5 a 7,6 |
| Fuerte | 7,6 a 15 |
| Extrema | más de 15 |

Los cortes son los del mapa de lluvia en tiempo real del Senamhi y los nombres siguen sus avisos a muy corto plazo. La correspondencia entre unos y otros es nuestra: no encontramos una tabla oficial que los una.

## Actualizar los puentes

Los cierres se leen solos cada 10 minutos (ver «Lector de vías, puentes y avisos»). `puentes.json` es la lista de partida y manda si su fecha es más nueva. Para corregir uno a mano, edita ese archivo en GitHub y cambia `revisado`: `estado` admite `cerrado`, `restringido` o `abierto`, y cada puente lleva `fecha`, `fuente` y `url`. La página lo relee cada 10 minutos, sin volver a construirla. El riesgo de cada puente sale del caudal y del agua estimada en los accesos.

## Qué se puede ajustar

- El caudal que aguanta el cauce: 1 900, 2 094 o 3 000 m³/s, u otro valor por tramo
- Las seis entradas de agua de 2017, una por una
- El caso central o el caso alto del pronóstico
- La lluvia y los desbordes que confirme una fuente oficial
- La rapidez con que drena el agua

## Qué tan bien acierta

- Río a 12 horas: error medio de 131 m³/s en crecidas que el ajuste no vio, frente a 200 si se supone que nada cambia. A 24 horas, 177 frente a 292.
- En la crecida del 27 al 30 de diciembre de 2026, mayor que las anteriores, no mejora esa suposición.
- Lluvia por zonas: cada cuenca usa la lluvia de su celda de 1 km. El radar de la UDEP da el reparto y los pluviómetros la cantidad, hora por hora; sin radar se interpolan los tres pluviómetros. Al esconder un pluviómetro y estimarlo con los otros dos, el error cuadrático medio bajó de 12,4 a 6,9 mm por hora, pero son solo 9 comparaciones, de la noche del 30 de diciembre de 2026.
- El agua que rebosa de una cuenca a otra se calcula como si las dos recibieran la misma lluvia, y la lluvia prevista solo distingue cuatro sectores.
- Lluvia de ahora en un punto: es lo que marca el radar de la UDEP en esa celda de 250 m, como rango de su color, sin promediar ni ajustar (`raR` en `src/cielo.js`). Si el radar no ve el punto, la página dice «sin medición». Ninguna cifra de ahora pasa de ese rango.
- Para la cuenta del agua, el radar se corrige según la intensidad (`rS`). Con 380 pares hora a hora de 11 pluviómetros, del 30 de diciembre de 2026 al 1 de enero de 2027, entre 0,1 y 3 mm/h cayó 0,4 veces lo que marcaba y entre 3 y 20, casi lo mismo. Desde 20 cayó 1,57 veces, pero son 4 pares de una tormenta: por eso no se sube. Solo los pluviómetros pueden subir la cuenta, en la hora que midieron.
- Lluvia a 2 horas: el radar movido según el rumbo medido de las tormentas (`src/nubes.js`), mezclado con los modelos. Los pesos salen de 4 tramos de 3 horas del 30 y 31 de diciembre de 2026; son pocos. Desde una hora falla menos que dejar las nubes quietas.
- Lluvia a 6 horas en la ciudad: error medio de 8,9 mm con días no usados en el ajuste (11,3 sin corregir); correlación de 0,66. En el resto de la región, 6,0 mm (8,4 sin corregir), con correlación de solo 0,29.
- Lluvia a 24 horas en la ciudad: error medio de 25 mm con los factores usados, igual que sin corregir, y de 32 con días no usados en el ajuste; la media medida fue de 37. Por eso se muestra un margen. Son 50 casos del 21 al 31 de diciembre de 2026.
- La hora de fin de la lluvia no se ha comprobado aparte con el modelo nuevo.
- Cuencas ciegas, con la imagen Sentinel-2 del 26 de diciembre de 2026 (12 horas después de unos 40 mm; cerca del 40 % de la ciudad estaba bajo nubes): el 82 % de las 51 lagunas de 0,2 ha o más cae donde el modelo marca agua, frente a 24 % al azar. De las cuencas de 1 ha o más, el 24 % tenía agua visible, frente a 10 % al azar; de las menores, 9 % frente a 6 %, y por eso quedan ocultas si nada de este mes las respalda.
- Profundidad: corregida por zona con diez alturas de prensa del 26 de noviembre al 30 de diciembre de 2026 (`aj` en `src/data.json`). Factores: El Chilcal 1,10; 4 de Octubre 1,18; Ignacio Merino 1,10; noroeste 1,75. Hasta el 1 de enero de 2027 eran 1,26 y 1,05 en El Chilcal e Ignacio Merino; se cambiaron al añadir el agua que tarda en irse. Prueba con los factores anteriores y fechas no usadas: El Chilcal, ajustado con el 4 de diciembre, da 2,04 m el 11 (reportaron 2; sin ajuste, 1,60); Ignacio Merino, ajustado con el 26 de noviembre, da 1,79 el 11 de diciembre (1,80) y 1,67 el 23 (2,10). Un factor general para toda la ciudad no mejora los lugares que no usa (24 % de error frente a 27 %), así que fuera de esas zonas no se toca.
- Zonas con agua según la prensa (`region/zonas.py`): cada 10 minutos lee El Tiempo, RPP, Infobae, Andina y los avisos oficiales, y guarda la frase, el medio y la hora. En 173 notas del 26 de noviembre al 1 de enero, las 25 frases que eligió hablaban de agua en esas zonas (revisadas a mano). Se muestran en la cuenca durante 5 días y no cambian la profundidad del modelo. Las que no se han podido ubicar (`zonas.json`, sin coordenadas) solo se nombran.
- Drenaje: vida media de 24 horas; 48 en el noroeste, medida con las imágenes del 26 y 28 de diciembre (5 a 7 lagunas). En las zonas con reportes, el 10 % de la lluvia se queda con vida media de 10 días (`PH` en `src/ui.js`), porque la prensa encontró agua cuando el modelo ya las daba por secas. Con 14 alturas y fechas, el error medio pasa de 21 a 16 cm, pero al dejar fuera cada zona la mejora es mínima (21,4 a 20,6): sirve para no marcar seco lo que sigue anegado, no para afinar la profundidad.
- Desborde del río, comprobado con 2017 porque es la última vez que entró a la ciudad de Piura: calle Lima 1,7 m (hubo 1,5 en el centro), mercado de Castilla 0,8 (hubo 1,2), UNP 1,1 (hubo 1,2).

## Límites

- El pronóstico del río no cuenta la lluvia que aún no cae.
- El centro de Catacaos sale seco con el caudal de 2017, y tuvo 1,8 m de agua. La Plaza de Armas da 0,5 m, menos que lo real.
- La posición de los muros rotos en 2017 es aproximada.
- Los rayos salen de un satélite: margen de unos 5 km, no distingue si tocaron tierra y no los ve todos (la NOAA midió que detecta cerca del 85 %). Cuentan como «en ciudad» los destellos cuya luz llegó a menos de 8 km del centro.
- No hay una fuente oficial en vivo de cierres de puentes: se lee solo lo que publican la prensa y las entidades, con su fecha, y puede tardar.
- No hay una fuente pública en vivo de cortes de luz: se muestran reportes de prensa con su fecha y las marcas que cada quien guarda en su dispositivo.
- El radar de la UDEP lo lee un proceso de GitHub Actions (`vigia/`), que deja las cifras en la rama `datos`. Funciona sin parar: cada turno dura unas 5 horas y media, revisa cada minuto si hay un barrido nuevo y al terminar lanza el siguiente. Cada archivo queda repetido en `a0/` a `a7/` porque GitHub sirve copias de hasta 5 minutos: la página pide una carpeta distinta cada minuto y antes mira `hora.json` para no descargar lo que no cambió. Se apaga solo el 1 de septiembre de 2027, porque el Enfen prevé El Niño costero hasta julio o agosto; para cambiar la fecha, edita `FIN` en `.github/workflows/vigia.yml` y en `region.yml`. GitHub apaga los flujos de un repositorio sin cambios en 60 días: cada turno los vuelve a activar, salvo que alguien los haya desactivado a mano. Para apagarlo antes: Actions, vigia, Disable workflow (se detiene en unos 2 minutos). Si GitHub corta un turno, vuelve a lanzarlo con Run workflow; hay un respaldo cada hora, pero GitHub no garantiza sus tareas programadas.
- La malla no ve muros, sacos de arena ni motobombas.

## Cómo se decide el aviso de lluvia

- Cada hora lleva la intensidad prevista para esa hora. Nunca se junta la hora en que empieza a llover con lo más fuerte de otro momento del día.
- «Puede llegar a fuerte (1 de cada 4)» es la frecuencia medida: con esa cantidad prevista en 6 horas, cuántas veces un pluviómetro marcó 7,6 mm o más en una hora (fuerte) o más de 15 (extrema). Sale de 1 575 casos del 21 al 30 de diciembre de 2026.
- Las próximas 2 horas salen sobre todo del radar de la UDEP y su movimiento; después pesan los modelos. «¿En qué se basa?», en la pestaña Lluvia, dice qué ve el radar y si los modelos coinciden.

## Vista «Región»

Botón «Región» del mapa, o el enlace directo `#region`. Está en `region/` y se descarga solo al abrirla: la ciudad carga y calcula igual que antes.

- `region.js`: la vista. `region.json`: 4 930 puntos donde una quebrada cruza una vía o pasa junto a un poblado, con su cuenca (relieve Copernicus a 90 m), vías y pueblos.
- `reportes.json`: cortes, puentes dañados, huaicos y quebradas activas publicados por la prensa, la Sutran, el MTC y el Senamhi, con fecha y fuente. Es la lista de partida: `avisos.py` la actualiza sola. Para corregir algo a mano, edita el archivo y cambia `rev`; lo publicado antes de `rev` ya no la cambia. En `b` van las formas en que las noticias nombran el lugar. En `avi` van los comunicados del COER revisados a mano; uno de número más alto, leído solo, lo reemplaza, y desaparecen a las 72 horas. En `e`: 0 no pasar, 1 con restricción, 2 quebrada o huaico activo, 3 río desbordado.
- `leer.py`: lo corre GitHub Actions (`region.yml`) cada 10 minutos, lanzado por `vigia`. Baja la lluvia una sola vez para todos, calcula el nivel de cada punto y junta titulares de El Tiempo, RPP e Infobae. Lo deja en la rama `region`. Se detiene el 1 de septiembre de 2027 (`FIN`). GitHub puede atrasar estas tareas; la página avisa si el cálculo tiene más de 3 horas.

**Huaicos posibles.** El índice compara la lluvia en la cuenca con el umbral de Caine (1980): 14,8 mm en 1 h, 28,9 en 3 h, 44,2 en 6 h o 103 en 24 h, y sube hasta 50 % si llovió mucho los cinco días previos. Medio desde 0,4; alto desde 0,7; muy alto desde 1. Se probó con 17 activaciones reportadas en diciembre de 2026: 12 estaban en nivel alto o muy alto ese día, y el 28 % de los demás días sin reporte también. La prueba usa la lluvia que el modelo daba para ese mismo día, así que con pronóstico a 24 o 48 horas acertará menos. El tipo (huaico o crecida) sale de la razón de Melton y no se pudo comprobar.

**La Sutran.** Su mapa de alertas bloquea la lectura automática, así que se enlaza y no se copia.

## Lector de vías, puentes y avisos

`region/avisos.py` corre cada 10 minutos en `region.yml` y deja `avisos.json` en la rama `region` (`avisos0.json` es su memoria). Lee MTC, Provías, Defensa, Indeci y Senamhi en gob.pe, El Tiempo, Andina, RPP e Infobae y, si existe la clave de X, las publicaciones del COER que guarda `vigia/rio.py`.

- Busca frases que nombren un lugar y digan que se cerró, se restringió, se activó o se reabrió. Guarda la frase tal cual, con medio, hora y enlace.
- «Reabierto» exige que la nota lo afirme. Un «podría», un pedido o una pregunta no cambian nada.
- Una noticia caduca: 2 días para quebradas y ríos, 4 para vías, 10 para puentes. Después se marca «puede haber cambiado». Un corte sin noticias en 15 días (30 si es un puente) pasa a «Sin noticias hace semanas» y deja de contarse; sale a los 60 (120). Una reapertura no se olvida nunca: si no, el corte anterior volvería.
- Los comunicados numerados del COER se separan por río (Piura o Chira), con sus distritos y recomendaciones.
- `python3 region/prueba_avisos.py` prueba 34 frases trampa. Córrelo antes de tocar los patrones.
- Se midió con 490 notas reales de diciembre de 2026: no dio ningún «reabierto» falso. Sí se le escapan cortes contados sin nombrar el lugar.

## Zonas que se empozan en los distritos

Mismo método que la ciudad, en 158 zonas pobladas: relieve Copernicus de 30 m sin edificios (1,26 millones, Overture), simulación 2D de 10 a 300 mm y diez curvas de agua por celda.

- `region/z/zonas.json`: las zonas. `region/z/<fila>_<columna>.json`: cuadros de 240 x 240 celdas. Se descargan solo al mirar fuera de la ciudad.
- `leer.py` guarda 7 días de los 33 pluviómetros (`pluvio.json`, sembrado con `region/pluvio0.json`) y publica en `agua.json` los milímetros que aún no se van, cada 6 horas y hasta 3 días atrás. La página les suma lo que mide el radar y lo previsto (`src/distr.js`).
- Contraste con Sentinel-2 del 26 y 28 de diciembre de 2026: 61 de 88 lagunas de 0,2 ha o más caen donde el modelo marca agua (69 %; 21 % al azar). De las zonas de 1 ha o más, 13 % tenía agua visible, frente a 5 % al azar; en las menores no se distingue del azar (6 % y 4 %) y quedan ocultas.
- Casi sin comprobar por las nubes: Bajo Piura (solo 3 lagunas vistas, las 3 acertadas), Paita, Talara y la costa norte. La profundidad no está corregida con alturas reportadas.

## Reconstruir

```
cd src && python3 build.py
# solo si cambias inun.c:
clang --target=wasm32 -O3 -ffast-math -msimd128 -mbulk-memory -fno-builtin-memset -nostdlib -Wl,--no-entry -Wl,-z,stack-size=65536 -o inun.wasm inun.c
```

## Datos y atribución

Relieve Copernicus GLO-30 (ESA). Edificios, calles y barrios de Overture Maps y OpenStreetMap (ODbL). Imágenes Sentinel-2 (Copernicus) y Esri World Imagery. Mapa con MapLibre GL JS (BSD-3-Clause).

## Aviso automático cuando empieza a llover

`src/aviso.js` revisa cada barrido nuevo del radar de la UDEP (se lee cada minuto; se publica unos 5 minutos después de medirse).
Empieza una lluvia con dos barridos seguidos de 0,5 mm/h o más en la media de la ciudad, o con uno de 2,5; termina tras 20 minutos por debajo de 0,3.
Avisa una vez por lluvia, otra si pasa a fuerte y otra si pasa a extrema. El cartel sale siempre; el sonido y la notificación, si la persona
toca la campana. Solo funciona con la página abierta: para avisar con la página cerrada haría falta un servicio de mensajes aparte.

## Reportes del COER

- Automático: notas de prensa que copian sus comunicados, también en forma de lista por estación, y su cuenta de X si existe `X_BEARER_TOKEN`.
- `vigia/coer.json`: lecturas copiadas a mano de sus publicaciones en Facebook. Facebook prohíbe la lectura automática sin permiso escrito.
- La pestaña Río muestra esas publicaciones con el visor oficial de Facebook.
- Una cifra idéntica en el mismo lugar entre 3 y 36 horas después, si viene de la prensa, se descarta: el 31 de diciembre una nota
  republicó a las 21:35 el reporte de las 9:00 como si fuera de las 21:00.
