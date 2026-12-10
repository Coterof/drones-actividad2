"""Lanzador multiplataforma (Windows, macOS, Linux): no necesita `make`.

    python run.py test            # 26 pruebas con pytest
    python run.py quick           # comprobación rápida (~1 min)
    python run.py run             # experimentos completos 4x3x5 + tablas y figuras (~8 min)
    python run.py solve --instance instances/city_N10.json [--algo sa --seed 3]
    python run.py instances | bench | analyze | clean

En Windows usa `python` (o `py`); en macOS/Linux, `python3`.
"""
import glob
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


def sh(*args):
    print("$", " ".join(["python"] + list(args)), flush=True)
    r = subprocess.run([PY, *args], cwd=ROOT)
    if r.returncode != 0:
        sys.exit(r.returncode)


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"
    rest = sys.argv[2:]
    if cmd == "test":
        sh("-m", "pytest", "-q")
    elif cmd == "instances":
        sh(os.path.join("experiments", "gen_instances.py"), "instances")
    elif cmd == "bench":
        sh("-m", "experiments.benchmark", *rest)
    elif cmd == "analyze":
        sh("-m", "experiments.analyze", *rest)
    elif cmd == "run":
        sh(os.path.join("experiments", "gen_instances.py"), "instances")
        sh("-m", "experiments.benchmark", "--reps", "5", "--limit", "20")
        sh("-m", "experiments.analyze")
    elif cmd == "quick":
        sh(os.path.join("experiments", "gen_instances.py"), "instances")
        out = os.path.join("results", "raw_quick.json")
        sh("-m", "experiments.benchmark", "--reps", "2", "--limit", "2", "--out", out)
        # --raw distinto: las figuras de results/ NO se tocan con otro nombre de salida
        sh("-m", "experiments.analyze", "--raw", out, "--tag", "quick")
    elif cmd == "solve":
        sh("run_all.py", *rest)
    elif cmd == "clean":
        for pat in ("results/*.json", "results/*.csv", "results/*.txt", "results/*.log", "figures/*.png"):
            for f in glob.glob(os.path.join(ROOT, pat)):
                os.remove(f)
        for d, dirs, _ in os.walk(ROOT):
            for x in list(dirs):
                if x in ("__pycache__", ".pytest_cache"):
                    shutil.rmtree(os.path.join(d, x), ignore_errors=True)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
