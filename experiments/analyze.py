"""Calcula hipervolumen y diversidad, genera tablas (results/summary.json) y figuras.

uso: python -m experiments.analyze [--raw results/raw.json]
"""
import argparse
import json
import os
import statistics as st
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from common.pareto import (diversity, hypervolume3d, non_dominated,  # noqa: E402
                           normalize, normalizer)
from common.problem import load_problem  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALGOS = [("bb", "Branch & Bound"), ("geo", "Geométrico"), ("sa", "Recocido simulado")]
COLORS = {"bb": "#1f4e79", "geo": "#c0504d", "sa": "#2e8b57"}
REF = (1.1, 1.1, 1.1)


def ms(xs):
    return (st.mean(xs), st.pstdev(xs) if len(xs) > 1 else 0.0)


def summarize(raw):
    rows = raw["rows"]
    Ns = sorted({r["N"] for r in rows})
    summary = {}
    for N in Ns:
        tr = [r for r in rows if r["N"] == N and r["mode"] == "time"]
        fronts = [tuple(map(tuple, r["front"])) for r in tr]
        ideal, nadir = normalizer([list(f) for f in fronts])
        union = non_dominated([p for f in fronts for p in f])
        hv_union = hypervolume3d(normalize(union, ideal, nadir), REF)
        entry = {"ideal": ideal, "nadir": nadir, "union_size": len(union), "hv_union": hv_union}
        for a, _ in ALGOS:
            rs = [r for r in tr if r["algo"] == a]
            hv = [hypervolume3d(normalize([tuple(p) for p in r["front"]], ideal, nadir), REF) for r in rs]
            dv = [diversity(normalize([tuple(p) for p in r["front"]], ideal, nadir)) for r in rs]
            mem = [r["peak_mb"] for r in rows if r["N"] == N and r["algo"] == a and r["mode"] == "mem"]
            entry[a] = {
                "time": ms([r["time"] for r in rs]),
                "hv": ms(hv), "hv_rel": ms([h / hv_union for h in hv]),
                "div": ms(dv),
                "front_size": ms([len(r["front"]) for r in rs]),
                "mem_mb": mem[0] if mem else None,
                "complete": all(r["complete"] for r in rs),
                "nodes": ms([r["nodes"] for r in rs]),
                "t_prep": ms([r["t_prep"] for r in rs]),
                "in_union": len({tuple(p) for r in rs for p in r["front"]} & set(union)),
            }
        summary[N] = entry
    return summary


def write_csv(summary, path):
    """Tabla de la memoria en CSV (se abre en Excel) para copiar los números."""
    names = dict(ALGOS)
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        fh.write("N;enfoque;tiempo_s;tiempo_sd;n_soluciones;hv_rel;hv_rel_sd;diversidad;diversidad_sd;mem_MB;completo\n")
        for N, e in summary.items():
            for a, _ in ALGOS:
                x = e[a]
                row = [N, names[a], x["time"][0], x["time"][1], x["front_size"][0], x["hv_rel"][0],
                       x["hv_rel"][1], x["div"][0], x["div"][1], x["mem_mb"], x["complete"]]
                fh.write(";".join(f"{v:.4f}".replace(".", ",") if isinstance(v, float) else str(v) for v in row) + "\n")


def style():
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.alpha": 0.3, "figure.dpi": 150})


def fig_metrics(summary, path):
    style()
    Ns = sorted(summary)
    fig, ax = plt.subplots(1, 3, figsize=(10.5, 3.1))
    for a, label in ALGOS:
        m = [summary[n][a]["time"][0] for n in Ns]
        s = [summary[n][a]["time"][1] for n in Ns]
        ax[0].errorbar(Ns, m, yerr=s, marker="o", color=COLORS[a], label=label, capsize=2)
    ax[0].set_yscale("log"); ax[0].set_xlabel("N (destinos)"); ax[0].set_ylabel("tiempo (s)")
    ax[0].set_xticks(Ns); ax[0].set_title("Tiempo vs. N (escala log)")
    ax[0].axhline(20, color="grey", ls=":", lw=1); ax[0].text(10.2, 24, "límite B&B 20 s", fontsize=7, color="grey")
    w = 0.26
    for k, key, tt, yl in ((1, "hv_rel", "Hipervolumen relativo", "HV / HV(unión)"),
                           (2, "div", "Diversidad del frente", "dist. media entre soluciones")):
        for i, (a, label) in enumerate(ALGOS):
            xs = [j + (i - 1) * w for j in range(len(Ns))]
            ax[k].bar(xs, [summary[n][a][key][0] for n in Ns], w,
                      yerr=[summary[n][a][key][1] for n in Ns], color=COLORS[a], capsize=2, label=label)
        ax[k].set_xticks(range(len(Ns))); ax[k].set_xticklabels(Ns)
        ax[k].set_xlabel("N (destinos)"); ax[k].set_ylabel(yl); ax[k].set_title(tt)
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(path, bbox_inches="tight"); plt.close(fig)


def fig_fronts_map(raw, path, map_inst="city_N15", front_insts=("city_N10", "city_N25")):
    style()
    rows = [r for r in raw["rows"] if r["mode"] == "time"]
    fig = plt.figure(figsize=(10.5, 3.4))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.0, 1.0])
    # mapa con una ruta de compromiso por algoritmo
    ax = fig.add_subplot(gs[0, 0])
    pb = load_problem(os.path.join(ROOT, "instances", map_inst + ".json"))
    for poly in pb.polygons:
        ax.fill(*zip(*poly), color="#d9534f", alpha=0.35, lw=0)
    for z in pb.sensitive:
        ax.add_patch(plt.Circle(z["c"], 1.2 * z["sigma"], color="#f0ad4e", alpha=0.25, lw=0))
    ds = [pb.key_points[v] for v in pb.dests]
    ax.scatter(*zip(*ds), s=12, c="k", zorder=3)
    ax.scatter(*zip(*[pb.key_points[s] for s in pb.stations]), marker="^", s=40, c="#2e8b57", zorder=3)
    ax.scatter(*pb.key_points[0], marker="s", s=50, c="#1f4e79", zorder=4)
    for a, label in ALGOS:
        r = next(r for r in rows if r["instance"] == map_inst and r["algo"] == a)
        # solución de compromiso: menor suma de objetivos normalizados
        fr = [tuple(p) for p in r["front"]]
        lo = [min(p[k] for p in fr) for k in range(3)]
        hi = [max(p[k] for p in fr) for k in range(3)]
        sc = lambda p: sum((p[k] - lo[k]) / ((hi[k] - lo[k]) or 1) for k in range(3))
        j = min(range(len(fr)), key=lambda i: sc(fr[i]))
        pts = pb.expand_route(r["tours"][j])
        ax.plot(*zip(*pts), color=COLORS[a], lw=1.2, alpha=0.85, label=label)
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.set_aspect("equal")
    ax.set_title("Rutas de compromiso, N=15 (B&B y SA coinciden)", fontsize=8.5); ax.legend(frameon=False, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=3, handlelength=1.2, columnspacing=0.8)
    for k, name in enumerate(front_insts, start=1):
        ax = fig.add_subplot(gs[0, k])
        for a, label in ALGOS:
            rr = [r for r in rows if r["instance"] == name and r["algo"] == a]
            pts = non_dominated([tuple(p) for r in rr for p in r["front"]])
            ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=14 + 6 * 0,
                       color=COLORS[a], label=label, alpha=0.8,
                       marker={"bb": "o", "geo": "s", "sa": "^"}[a])
        ax.set_xlabel("distancia"); ax.set_ylabel("riesgo")
        ax.set_title(f"Frentes (proyección D–R), N={name.split('N')[-1]}")
        ax.legend(frameon=False, fontsize=7)
    fig.tight_layout(); fig.savefig(path, bbox_inches="tight"); plt.close(fig)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=os.path.join(ROOT, "results", "raw.json"))
    ap.add_argument("--tag", default="", help="sufijo de los ficheros de salida (p. ej. quick)")
    a = ap.parse_args()
    sfx = "_" + a.tag if a.tag else ""
    with open(a.raw, encoding="utf-8") as fh:
        raw = json.load(fh)
    summary = summarize(raw)
    os.makedirs(os.path.join(ROOT, "figures"), exist_ok=True)
    with open(os.path.join(ROOT, "results", f"summary{sfx}.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1)
    write_csv(summary, os.path.join(ROOT, "results", f"tabla_resultados{sfx}.csv"))
    fig_metrics(summary, os.path.join(ROOT, "figures", f"fig_metricas{sfx}.png"))
    fig_fronts_map(raw, os.path.join(ROOT, "figures", f"fig_frentes_mapa{sfx}.png"))
    for N, e in summary.items():
        print(f"N={N}  |unión|={e['union_size']}")
        for k, _ in ALGOS:
            x = e[k]
            print(f"  {k:>3} t={x['time'][0]:.3f}±{x['time'][1]:.3f}s HVrel={x['hv_rel'][0]:.3f}±{x['hv_rel'][1]:.3f} "
                  f"div={x['div'][0]:.3f} |F|={x['front_size'][0]:.1f} mem={x['mem_mb']:.3f}MB "
                  f"complete={x['complete']} en_unión={x['in_union']}")


if __name__ == "__main__":
    main()
