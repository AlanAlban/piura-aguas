# Piura: río y cuencas ciegas en vivo

Mapa del caudal del río Piura, los empozamientos por lluvia en las cuencas ciegas y el recorrido estimado de un desborde.

**No es una fuente oficial.** Las alertas y las órdenes de evacuación las dan el COER Piura, el Senamhi y tu municipalidad. Defensa Civil: 115. Bomberos: 116.

## Cómo funciona

Todo está en `index.html`, un solo archivo sin servidor propio. El navegador consulta cada 10 minutos:

- Caudal por hora del Senamhi, por tres vías: su API pública, el [Observatorio Río Piura](https://observatoriopiura.org/) (CC BY 4.0) y la copia de este en GitHub. Si fallan, queda la última lectura guardada, con su hora.
- Lluvia por hora de tres pluviómetros del Senamhi, vía el Observatorio
- [Radar de lluvia de la Universidad de Piura](https://ecrmm.udep.edu.pe/Radar/lluvia.html), cada 2 minutos mientras la capa está abierta
- Tormentas GOES-19 (NOAA)
- Pronóstico de lluvia de [Open-Meteo](https://open-meteo.com/) y, de respaldo, de [MET Norway](https://api.met.no/) (CC BY 4.0)
- Caudal modelado GloFAS (Copernicus) y agua vista por satélite, NASA GIBS (OPERA, VIIRS, IMERG)

La inundación se calcula en el navegador con un modelo hidráulico 2D sobre una malla de 30 m.

## Qué se puede ajustar

- El caudal que aguanta el cauce: 1 900, 2 170 o 3 000 m³/s, u otro valor por tramo
- Las seis entradas de agua de 2017, una por una
- El caso central o el caso alto del pronóstico
- La lluvia, el caudal y los desbordes que confirme una fuente oficial
- La rapidez con que drena el agua

## Qué tan bien acierta

- Río a 12 horas: error medio de 131 m³/s en crecidas que el ajuste no vio, frente a 200 si se supone que nada cambia. A 24 horas, 177 frente a 292.
- En la crecida del 27 al 30 de diciembre de 2026, mayor que las anteriores, no mejora esa suposición.
- Desborde de 2017: calle Lima 1,7 m (hubo 1,5 en el centro), mercado de Castilla 0,8 (hubo 1,2), UNP 1,1 (hubo 1,2).

## Límites

- El pronóstico del río no cuenta la lluvia que aún no cae.
- El centro de Catacaos sale seco con el caudal de 2017, y tuvo 1,8 m de agua. La Plaza de Armas da 0,5 m, menos que lo real.
- La posición de los muros rotos en 2017 es aproximada.
- El radar se muestra, pero su servidor no permite leer los valores: no entra solo en el cálculo.
- La malla no ve muros, sacos de arena ni motobombas.

## Reconstruir

```
cd src && python3 build.py
```

## Datos y atribución

Relieve Copernicus GLO-30 (ESA). Edificios, calles y barrios de Overture Maps y OpenStreetMap (ODbL). Imágenes Sentinel-2 (Copernicus) y Esri World Imagery. Mapa con MapLibre GL JS (BSD-3-Clause).
