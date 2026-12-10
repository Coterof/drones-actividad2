# Planificación multiobjetivo de rutas de drones en entornos urbanos

Diseño avanzado de algoritmos – Actividad 2 (César Otero Fernández).

Un dron sale del hub, visita **N destinos una sola vez**, vuelve al hub y evita
**zonas no-fly** (polígonos convexos). Se minimizan a la vez **distancia**,
**riesgo** acumulado y **nº de paradas de recarga** (batería limitada, el
consumo depende del viento y por tanto del sentido). La salida es una
aproximación de la **frontera de Pareto**, no una única ruta.

Tres enfoques, uno por carpeta:

| carpeta | técnica | resultado |
|---|---|---|
| `exact_bb/` | Branch & Bound multiobjetivo, poda por cotas (mínima arista saliente) y archivo en escalera 2D | frontera exacta si termina; "anytime" con `--time-limit` |
| `geo_heuristic/` | grafo de visibilidad + envolvente convexa + inserción más barata + 2-opt/Or-opt con barrido de pesos | rápida y determinista |
| `metaheuristic/` | recocido simulado multicadena con archivo de Pareto (truncado por crowding, como NSGA-II) | estocástica (semilla) |

`common/` contiene lo compartido: geometría del tema 7 (`geometry.py`:
orientación, intersección de segmentos, punto en polígono, hull, grafo de
visibilidad), modelo y decodificador (`problem.py`) y Pareto/hipervolumen
(`pareto.py`).

## Ejecución (Windows, macOS y Linux)

Requisitos: **Python 3.10 o superior** (probado con 3.13). Solo se usa la
biblioteca estándar; `matplotlib` (gráficas) y `pytest` (pruebas) son las
únicas dependencias. No hace falta `make`.

```bash
# Linux / macOS                       # Windows (PowerShell o CMD)
python3 -m venv .venv                 py -m venv .venv
source .venv/bin/activate             .venv\Scripts\activate
pip install -r requirements.txt       pip install -r requirements.txt

python run.py test      # 26 pruebas (pytest)
python run.py quick     # comprobación rápida de todo el pipeline (~1 min)
python run.py run       # experimentos completos 4x3x5 + tablas y figuras (~8 min)
python run.py solve --instance instances/city_N10.json            # una instancia
python run.py solve --instance mi_instancia.json --algo sa --seed 3
```

En Linux/macOS también valen los atajos `make run`, `make quick`, `make test`
y `make solve INSTANCE=instances/city_N10.json`.

Resultados en `results/`: `raw.json` (mediciones), `summary.json`,
`tabla_resultados.csv` (se abre en Excel); las gráficas van aparte, en `figures/*.png`. Los tiempos son
de reloj (`time.perf_counter`) de un proceso aislado y monohilo, así que
dependen del equipo; el orden relativo entre enfoques no.

## Formato de instancia (.json)

```json
{"name": "x", "hub": [5,5], "destinations": [[x,y], ...], "stations": [[x,y], ...],
 "polygons": [[[x,y], ...], ...],           // convexos, >= 3
 "sensitive": [{"c": [x,y], "w": 8.0, "sigma": 0.7}, ...],   // densidad de riesgo
 "wind": [1.0, 0.4], "k_wind": 0.3, "battery": 20.0}
```

`instances/` trae `city_N10/15/20/25.json` (mismo mapa: 4 polígonos no-fly,
5 focos de riesgo, 3 estaciones; cambia el nº de destinos). Se regeneran con
`python experiments/gen_instances.py` (semilla fija).

## Modelo en una frase

Los tramos entre puntos clave son caminos más cortos del grafo de visibilidad,
así que **ninguna ruta cruza un polígono**; cada tramo tiene
w = ⟨distancia, riesgo, consumo⟩. Una ruta es una permutación de destinos y un
decodificador "perezoso" inserta una parada de recarga solo cuando la batería
no alcanza el siguiente destino con reserva para llegar a una estación.

## Experimentos

Por instancia y algoritmo: 5 réplicas (semillas 0–4 para SA), cada una en un
proceso nuevo; tiempo de reloj (`time.perf_counter`); pico de memoria con
`tracemalloc` en una ejecución aparte. B&B con límite de 20 s. Métricas
de calidad: hipervolumen y diversidad en el espacio normalizado con
ideal/nadir de la unión de todos los frentes de la instancia y punto de
referencia (1.1, 1.1, 1.1).
