"""Genera docs/Memoria_Actividad2.docx con los números de results/summary.json.

    python docs/build_memoria_docx.py
Tras repetir los experimentos en otro ordenador, vuelve a ejecutarlo y las
tablas y cifras citadas se actualizan; después revisa a mano la discusión.
"""
import json
import math
import os
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = {int(k): v for k, v in json.load(open(os.path.join(ROOT, "results", "summary.json"), encoding="utf-8")).items()}
NAMES = {"bb": "B&B", "geo": "Geométrico", "sa": "Recocido"}
ENTORNO = os.environ.get("ENTORNO", "Python 3.13, Intel Xeon a 2,3 GHz con 2 vCPU, Linux")


def c(x, d=3):
    """Número con coma decimal."""
    return f"{x:.{d}f}".replace(".", ",")


def thou(n):
    return f"{int(round(n)):,}".replace(",", ".")


def m(N, a, k, i=0):
    return S[N][a][k][i]


doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.2)
sec.top_margin = sec.bottom_margin = Cm(2.0)
st = doc.styles["Normal"]
st.font.name = "Calibri"; st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
st.paragraph_format.space_after = Pt(4)
for h, sz in (("Heading 1", 14), ("Heading 2", 12)):
    doc.styles[h].font.name = "Calibri"; doc.styles[h].font.size = Pt(sz)
    doc.styles[h].font.color.rgb = None


def P(text="", bold_lead=None, align=None, italic=False, size=None):
    p = doc.add_paragraph()
    if bold_lead:
        r = p.add_run(bold_lead); r.bold = True
    r = p.add_run(text); r.italic = italic
    if size:
        for x in p.runs: x.font.size = Pt(size)
    if align: p.alignment = align
    return p


def bullet(text):
    p = doc.add_paragraph(style="List Bullet"); p.add_run(text); return p


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:fill"), color); tcPr.append(sh)


def table(rows, header, widths, font=9.5, caption=None):
    t = doc.add_table(rows=1, cols=len(header)); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(header):
        cell = t.rows[0].cells[i]; cell.text = ""; r = cell.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(font)
        shade(cell, "D9E2F3")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""; r = cells[i].paragraphs[0].add_run(str(v)); r.font.size = Pt(font)
            if i >= 2: cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    for row in t.rows:
        for i, w in enumerate(widths): row.cells[i].width = Cm(w)
    if caption:
        P(caption, italic=True, size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
    return t


def figure(path, caption, width=16.6):
    doc.add_picture(os.path.join(ROOT, "figures", path), width=Cm(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    P(caption, italic=True, size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)


# ---------------------------------------------------------------- portada
p = P("Diseño avanzado de algoritmos – Actividad 2", size=18); p.runs[0].bold = True
p = P("Planificación multiobjetivo de rutas de drones en entornos urbanos", size=13); p.runs[0].bold = True
table([["Nombre y apellidos", "César Otero Fernández"], ["Fecha de entrega", "09/12/2026"],
       ["Repositorio", "https://github.com/Coterof/drones-actividad2.git"]], ["", ""], [4.5, 12], font=10.5)
doc.tables[0]._tbl.remove(doc.tables[0].rows[0]._tr)   # sin fila de cabecera

# ---------------------------------------------------------------- 1
doc.add_heading("1. Introducción", 1)
P("Un dron parte del hub central, debe visitar N puntos de entrega una sola vez y volver, sin entrar en zonas no-fly, con batería limitada. No existe una ruta «mejor»: acortar distancia suele aumentar el riesgo sobre zonas sensibles, y evitar recargas obliga a tramos más largos. Por eso el problema se plantea como optimización multiobjetivo y la solución es una aproximación de la frontera de Pareto.")
P("Se implementan y comparan tres enfoques (carpetas exact_bb/, geo_heuristic/ y metaheuristic/): un Branch & Bound con poda por cotas, una heurística geométrica basada en visibilidad e intersección de segmentos (tema 7) y un recocido simulado con archivo de Pareto. Se evalúan tiempo, memoria, hipervolumen, diversidad y robustez estocástica con N ∈ {10, 15, 20, 25}. Todo se ejecuta con un comando (python run.py run, o make run) en Windows, macOS y Linux, y acepta instancias .json.")

# ---------------------------------------------------------------- 2
doc.add_heading("2. Modelado formal", 1)
P("Sea V = {h} ∪ D ∪ T (hub, N destinos, |T| = 3 estaciones de recarga) y P₁,…,Pₘ (m = 4) polígonos convexos no-fly. Cada par ordenado (u,v) tiene un peso vectorial w(u,v) = ⟨d, r, e⟩ (distancia, riesgo, consumo). El grafo es dirigido: el consumo depende del sentido.", "Grafo. ")
P("Se construye el grafo de visibilidad cuyos nodos son los puntos de V y los vértices de los polígonos (alejados 0,05 del polígono); hay arista si el segmento no corta el interior de ningún Pⱼ. El test usa orientaciones (dos segmentos se cruzan si los extremos de cada uno quedan a lados opuestos del otro; orient(a,b,c) = (b−a)×(c−a)) y punto en polígono por rayo para segmentos totalmente interiores. El tramo u→v es el camino más corto (Dijkstra) en ese grafo, así que ninguna ruta cruza un polígono; d es su longitud, y r y e se suman a lo largo de él.", "Evitar no-fly. ")
P("r(p,q) = ∫ ρ(x) dx a lo largo del segmento, aproximada con 8 puntos medios, con ρ(x) = Σₖ wₖ·exp(−‖x−cₖ‖² / 2σₖ²) (5 focos de población). El consumo es e(p,q) = ‖q−p‖·(1 − κ·cos θ), con θ el ángulo entre el rumbo y el viento y κ = 0,3: volar contra el viento cuesta más.", "Riesgo y consumo. ")
P("Una solución es una permutación π de D; la ruta es h → π₁ → … → π_N → h. La batería parte de Q = 20. Una regla «perezosa» decide las recargas: se va directo de u a v si b ≥ e(u,v) + ϱ(v), con reserva ϱ(v) = min_{t∈T} e(v,t); si no, se desvía por la estación t de menor distancia alcanzable (b ≥ e(u,t)) y se recarga hasta Q. Cada ruta tiene f(π) = (D, R, S): distancia total, riesgo total y paradas de recarga, todos a minimizar.", "Solución y decodificador. ")
P("π domina a π' si f(π) ≤ f(π') en las tres componentes y es menor en alguna. Se busca el conjunto de rutas no dominadas (frente de Pareto). Con un solo objetivo y sin batería es el TSP, NP-difícil. La optimalidad «exacta» del B&B lo es respecto a este modelo y decodificador.", "Objetivo. ")
P("Se normaliza f con el ideal y el nadir de la unión de todos los frentes de la instancia. Hipervolumen (HV): volumen dominado respecto a (1,1; 1,1; 1,1), calculado exactamente en 3D por rodajas en S; se da relativo al HV de la unión. Diversidad: distancia euclídea media entre pares de soluciones del frente normalizado.", "Métricas de calidad. ")

# ---------------------------------------------------------------- 3
doc.add_heading("3. Descripción de los algoritmos", 1)
P("Búsqueda en profundidad sobre prefijos de ruta, con hijos ordenados por coste escalarizado (más prometedor primero). Cota inferior de cualquier completación desde el nodo actual c con nodos pendientes U:", "3.1 Branch & Bound (exact_bb/). ")
P("LB_X = min_{w∈U} ℓ_X(c,w) + Σ_{v∈U} min_{w∈(U∪{h})∖{v}} ℓ_X(v,w),     X ∈ {D, R}", align=WD_ALIGN_PARAGRAPH.CENTER, italic=True)
P("pues cada nodo pendiente sale exactamente una vez por una arista no menor que su mínima saliente. Para D, ℓ_D = d (un desvío nunca acorta por la desigualdad triangular); para R se usa una cota ℓ_R que incluye los posibles desvíos por estación (podrían reducir riesgo), y para S se toma 0. Se poda un nodo si algún punto del archivo domina débilmente a (acumulado + LB). El archivo guarda una escalera 2D (distancia creciente, riesgo decreciente) por nivel de recargas, con consulta en O(niveles·log|A|). Es anytime: con límite de tiempo devuelve la mejor aproximación y marca si no terminó.")
P("Para cada peso λ ∈ {0, 1/8, …, 1} y cada penalización de recarga μ ∈ {0; 0,3; 0,8} (27 combinaciones): (i) envolvente convexa de los destinos (cadena monótona de Andrew); (ii) inserción más barata de los destinos interiores con coste λ·d̃ + (1−λ)·r̃; (iii) mejora con 2-opt y Or-opt sobre el escalar λ·D̃ + (1−λ)·R̃ + μ·S̃. El conjunto de rutas no dominadas es la frontera. Es determinista.", "3.2 Heurística geométrica (geo_heuristic/). ")
P("Diez cadenas, cada una con pesos (λ, 1−λ, μ), λ repartido en [0,1] y μ ~ U(0; 0,4). Vecindad: inversión 2-opt (40 %), intercambio (30 %) e inserción (30 %); enfriamiento geométrico de T₀ = 0,15 a 0,002; 1000·N iteraciones por cadena. Toda solución aceptada se ofrece a un archivo no dominado de tamaño ≤ 300, truncado por distancia de crowding como en NSGA-II (no se implementa NSGA-II completo). Depende de la semilla.", "3.3 Recocido simulado (metaheuristic/). ")
P("Sea K = N + |T| + 1. El preproceso común (grafo de visibilidad y K Dijkstra) cuesta O(V²·m·c + K·V²) con V = K + Σⱼ|Pⱼ| y c lados por polígono, y O(K²) en memoria; se mide aparte (unos 8–27 ms). Evaluar una ruta cuesta O(N·|T|).", "3.4 Complejidad. ")
table([["B&B", "O(N!·N²) en el peor caso; la poda lo reduce mucho", "O(N + |A|)"],
       ["Geométrico", "O(N³) por combinación + 2-opt/Or-opt O(N³·|T|) por pasada", "O(N)"],
       ["Recocido", "O(C·c·N·N·|T|), C cadenas, c iteraciones por nodo", "O(N + |A|)"]],
      ["Enfoque", "Tiempo (sin preproceso)", "Memoria propia"], [3, 10.5, 3.2],
      caption="Tabla 1. Resumen teórico. |A| ≤ 300 es el tamaño del archivo de Pareto.")

# ---------------------------------------------------------------- 4
doc.add_heading("4. Setup experimental", 1)
P("Cuatro (city_N10/15/20/25.json), mapa 10×10 con m = 4 polígonos no-fly, 3 estaciones, 5 focos de riesgo, hub en el centro y N destinos aleatorios (semilla fija) fuera de los polígonos; Q = 20 y se valida que 300 permutaciones aleatorias sean factibles.", "Instancias. ")
P("Cinco por algoritmo e instancia (semillas 0–4 para el recocido), cada una en un proceso nuevo; se da media ± desviación típica.", "Réplicas. ")
P("reloj (time.perf_counter) del algoritmo en un proceso aislado y monohilo, sin contar el preproceso. B&B con límite de 20 s.", "Tiempo: ")
P("pico de tracemalloc en una ejecución aparte, solo del algoritmo (la matriz de tramos, común, queda fuera).", "Memoria: ")
pe = P(ENTORNO + "; matplotlib solo para gráficas, sin librerías de optimización.", "Entorno: ")
for r in pe.runs[1:]:
    r.font.highlight_color = 7   # amarillo: revisar si se repiten las pruebas en otro equipo
P("26 pruebas pytest, entre ellas B&B frente a fuerza bruta (frentes idénticos con N = 5, 6, 7), hipervolumen con casos calculados a mano, y las 640 rutas de los experimentos sin ningún tramo que cruce un polígono.", "Validación: ")

# ---------------------------------------------------------------- 5
doc.add_heading("5. Resultados", 1)
P("La Tabla 2 reúne las 60 mediciones de tiempo (4 instancias × 3 enfoques × 5 réplicas) y las 12 de memoria. La Figura 1 muestra las gráficas pedidas (tiempo frente a N en escala logarítmica, hipervolumen y diversidad) y la Figura 2 un ejemplo de rutas y de frentes.")
rows = []
for N in sorted(S):
    for a in ("bb", "geo", "sa"):
        label = NAMES[a] + ((" (completo)" if S[N][a]["complete"] else " (límite)") if a == "bb" else "")
        rows.append([N if a == "bb" else "", label,
                     f"{c(m(N,a,'time'))} ± {c(m(N,a,'time',1))}", c(m(N, a, "front_size"), 1) if a == "sa" else int(m(N, a, "front_size")),
                     f"{c(m(N,a,'hv_rel'))} ± {c(m(N,a,'hv_rel',1))}", f"{c(m(N,a,'div'))} ± {c(m(N,a,'div',1))}", c(S[N][a]["mem_mb"])])
table(rows, ["N", "Enfoque", "Tiempo (s)", "|F|", "HV rel.", "Diversidad", "Mem (MB)"], [1.0, 3.3, 3.2, 1.2, 3.0, 3.0, 1.9], font=9,
      caption="Tabla 2. Resultados (5 réplicas). |F|: soluciones del frente. HV relativo al HV de la unión de frentes de la instancia (por eso un 1,000 no prueba optimalidad cuando B&B no termina).")
figure("fig_metricas.png", "Figura 1. Tiempo frente a N (escala log), hipervolumen relativo y diversidad del frente. Barras de error: una desviación típica.")
figure("fig_frentes_mapa.png", "Figura 2. Izquierda: rutas de compromiso con N = 15 (rojo: no-fly; círculos: focos de riesgo; triángulos: estaciones; cuadrado: hub). Centro y derecha: frentes (proyección distancia–riesgo) con N = 10 y N = 25.")

# ---------------------------------------------------------------- 6
doc.add_heading("6. Discusión", 1)
n10 = m(10, "bb", "nodes"); full10 = sum(math.factorial(10) // math.factorial(10 - k) for k in range(11))
rates = [m(N, "bb", "nodes") / m(N, "bb", "time") for N in (15, 20, 25)]
exp_geo = math.log(m(25, "geo", "time") / m(10, "geo", "time")) / math.log(2.5)
exp_sa = math.log(m(25, "sa", "time") / m(10, "sa", "time")) / math.log(2.5)
P(f"Con N = 10 termina en {c(m(10,'bb','time'),2)} s y {thou(n10)} nodos, el {c(100*n10/full10,1)} % de los ≈ {c(full10/1e6,1)}·10⁶ de la enumeración completa (Σₖ 10!/(10−k)!): la poda por cotas es eficaz. Entrega {int(m(10,'bb','front_size'))} soluciones, el frente exacto que sirve de referencia. Con N ≥ 15 agota los 20 s sin terminar ({c(min(m(N,'bb','nodes') for N in (15,20,25))/1e6,1)}–{c(max(m(N,'bb','nodes') for N in (15,20,25))/1e6,1)} millones de nodos, entre {c(min(rates)/1e4,0)} y {c(max(rates)/1e4,0)}·10⁴ nodos/s), frente a ≈ 3,6·10¹² nodos que tiene el árbol con N = 15. Como es en profundidad, solo explora el entorno de la primera rama: con N = 15 aún coincide con el mejor frente, pero con N = 20 y 25 su hipervolumen cae a {c(m(20,'bb','hv_rel'),2)} y {c(m(25,'bb','hv_rel'),2)} pese a devolver {int(m(20,'bb','front_size'))} y {int(m(25,'bb','front_size'))} soluciones (muchas, pero dominadas): la cantidad de puntos y la diversidad no miden calidad.", "B&B: exacto solo hasta N ≈ 10–12. ")
P(f"Es la más rápida ({c(m(10,'geo','time'),3)}–{c(m(25,'geo','time'),3)} s; exponente empírico ≈ N^{c(exp_geo,1)}, coherente con el O(N³) teórico) y con el menor consumo de memoria, pero su calidad no es monótona en N: HV relativo {', '.join(c(m(N,'geo','hv_rel'),2) for N in (10,15,20))} y {c(m(25,'geo','hv_rel'),2)}. Con N = 15 todas sus rutas hacen 2 recargas mientras que el frente de referencia tiene rutas con 1, porque construcción más mejora local quedan en óptimos locales que no cruzan ese umbral; con N = 25, en cambio, es la mejor. Solo produce 2–4 soluciones, lo que explica su baja diversidad con N = 25 ({c(m(25,'geo','div'),3)}). Con N = 10 solo una de sus 4 soluciones pertenece al frente exacto.", "Geométrica: la más rápida, calidad irregular. ")
P(f"Con N = 10 alcanza HV {c(m(10,'sa','hv_rel'),3)} y entre las cinco réplicas encuentra los 14 puntos exactos; con N = 15 iguala al B&B. Su tiempo crece ≈ N^{c(exp_sa,1)} ({c(m(10,'sa','time'),2)} a {c(m(25,'sa','time'),2)} s) y es estable (desviación ≤ {c(max(m(N,'sa','time',1) for N in S),3)} s). La robustez estocástica en calidad empeora con N: la desviación del HV pasa de {c(m(10,'sa','hv_rel',1),3)} (N = 10) a {c(m(25,'sa','hv_rel',1),3)} (N = 25), porque con presupuesto de 1000·N iteraciones por cadena el espacio crece más rápido que la búsqueda; con N = 25 queda por detrás de la geométrica ({c(m(25,'sa','hv_rel'),3)} frente a {c(m(25,'geo','hv_rel'),3)}).", "Recocido: el más equilibrado, con variabilidad creciente. ")
P(f"Todas usan muy poca ({c(min(S[N][a]['mem_mb'] for N in S for a in NAMES),3)}–{c(max(S[N][a]['mem_mb'] for N in S for a in NAMES),3)} MB sin contar la matriz de tramos): B&B crece con N (pila y archivo de hasta 39 puntos), las otras dos se mantienen en ≈ 0,01 MB. El límite práctico es el tiempo, no la memoria.", "Memoria. ")
P("Exactitud con garantía solo es viable para instancias pequeñas; para N ≥ 15 el recocido da la mejor relación calidad/tiempo, y la geométrica es útil cuando se necesita una respuesta casi instantánea (replanificación en vuelo) o como semilla. Un diseño híbrido (sembrar el archivo del B&B con la geométrica para podar desde el principio, y refinar con recocido) no se ha implementado y es la extensión natural.", "Trade-offs. ")
P("(1) Una sola instancia por N: el comportamiento no monótono de la geométrica podría depender del mapa y se necesitarían varias instancias por tamaño. (2) HV y diversidad son relativos a la unión de frentes de los tres métodos y cambian si se añade otro. (3) El B&B es exacto respecto al decodificador perezoso; una política de recarga distinta podría dar rutas mejores. (4) Los tramos se eligen por distancia mínima, no por Pareto a nivel de camino. (5) tracemalloc cuenta solo objetos de Python; los tiempos dependen del equipo, aunque el orden relativo no. (6) Polígonos convexos y 2D.", "Limitaciones. ")

# ---------------------------------------------------------------- 7
doc.add_heading("7. Conclusiones", 1)
bullet("Los tres enfoques generan rutas factibles que visitan todos los destinos una vez y no cruzan ninguna zona no-fly (640 rutas comprobadas; 26 pruebas).")
bullet(f"B&B con cotas por mínima arista saliente resuelve N = 10 de forma exacta en {c(m(10,'bb','time'),2)} s podando el {c(100-100*n10/full10,1)} % del árbol, pero no escala: con N ≥ 15 solo es una aproximación y puede ser peor que las heurísticas.")
bullet(f"La heurística geométrica ofrece respuestas en milisegundos ({c(m(25,'geo','time'),2)} s con N = 25) con calidad dependiente de la instancia; el recocido es el más robusto en calidad hasta N = 20 a un coste de 1–2 s.")
bullet("La calidad de un frente se compara con hipervolumen y diversidad, no con el número de soluciones; y con frentes pequeños (2–4 puntos) ambas métricas son sensibles a una sola solución.")
bullet("Aprendizaje principal: las cotas permiten resolver exacto lo pequeño, la geometría computacional garantiza factibilidad y rapidez, y la aleatorización aporta robustez; combinarlas es el siguiente paso.")

doc.add_heading("Referencias", 1)
for r in ["Material de la asignatura Diseño avanzado de algoritmos: temas 4–8 (backtracking y ramificación y poda, geometría computacional, algoritmos aleatorizados).",
          "Deb, K., Pratap, A., Agarwal, S. y Meyarivan, T. (2002). A fast and elitist multiobjective genetic algorithm: NSGA-II. IEEE Trans. Evolutionary Computation, 6(2), 182–197.",
          "Kirkpatrick, S., Gelatt, C. D. y Vecchi, M. P. (1983). Optimization by simulated annealing. Science, 220, 671–680.",
          "Zitzler, E. y Thiele, L. (1999). Multiobjective evolutionary algorithms: a comparative case study and the strength Pareto approach. IEEE Trans. Evolutionary Computation, 3(4), 257–271.",
          "de Berg, M., Cheong, O., van Kreveld, M. y Overmars, M. Computational Geometry: Algorithms and Applications. Springer."]:
    P(r, size=9.5)

out = os.path.join(ROOT, "docs", "Memoria_Actividad2.docx")
doc.save(out)
print("guardado", out)
