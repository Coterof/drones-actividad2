"""Lanza todos los experimentos: 4 instancias x 3 algoritmos x 5 réplicas.

Cada medición corre en un proceso nuevo. Resultados en results/raw.json.
uso: python -m experiments.benchmark [--reps 5] [--limit 20] [--out results/raw.json]
"""
import argparse
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def measure(inst, algo, seed, mode, limit):
    cmd = [sys.executable, "-m", "experiments.worker", inst, algo, str(seed), mode, str(limit)]
    out = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return json.loads(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--limit", type=float, default=20.0, help="límite de tiempo de B&B (s)")
    ap.add_argument("--instances", default=os.path.join(ROOT, "instances", "city_N*.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "raw.json"))
    a = ap.parse_args()
    files = sorted(glob.glob(a.instances), key=lambda p: int(p.split("_N")[-1].split(".")[0]))
    rows = []
    for f in files:
        for algo in ("geo", "sa", "bb"):
            for rep in range(a.reps):
                r = measure(f, algo, rep, "time", a.limit)
                rows.append(r)
                print(f"{r['instance']:>10} {algo:>3} rep{rep} t={r['time']:.3f}s "
                      f"|front|={len(r['front'])} complete={r['complete']}", flush=True)
            m = measure(f, algo, 0, "mem", a.limit)
            rows.append(m)
            print(f"{m['instance']:>10} {algo:>3} MEM peak={m['peak_mb']:.3f} MB", flush=True)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump({"reps": a.reps, "limit": a.limit, "rows": rows}, fh)


if __name__ == "__main__":
    main()
