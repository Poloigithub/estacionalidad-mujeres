#!/usr/bin/env python3
"""
run.py
Orquestador reproducible del pipeline completo:
  1. src/01_download.py   (descarga a data/raw/ sin modificar, con caché local)
  2. src/01b_inspect.py   (verificación estructural y cuadres de datos crudos)
  3. src/02_clean.py      (limpieza a formato largo en Parquet y CSV en data/clean/)
  4. src/03_indicators.py (indicadores, descomposiciones < 1e-9 y tablas CSV en output/tablas/)
  5. src/04_charts.py     (gráficos en PNG 200 dpi y SVG en output/)
  6. src/05_web.py        (datos de la web estática en docs/datos.js)

Uso:
  .venv/bin/python run.py           # Ejecuta todo el pipeline (reutiliza data/raw/ si ya existe)
  .venv/bin/python run.py --force   # Fuerza la redescarga completa desde PXWeb y SEPE
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"

STEPS = [
    ("01_download.py", True),
    ("01b_inspect.py", False),
    ("02_clean.py", False),
    ("03_indicators.py", False),
    ("04_charts.py", False),
    ("05_web.py", False),
]


def main() -> None:
    extra_args = sys.argv[1:]
    t0 = time.time()
    print("=================================================================")
    print(" EJECUTANDO PIPELINE COMPLETO: CUOTA DE MUJERES EN AFILIACIÓN SS ")
    print("=================================================================")
    for script, pass_args in STEPS:
        cmd = [sys.executable, str(SRC / script)] + (extra_args if pass_args else [])
        print(f"\n>>> Ejecutando {script} ...")
        st = time.time()
        subprocess.run(cmd, check=True, cwd=str(ROOT))
        print(f"<<< {script} completado en {time.time() - st:.1f}s")
    print(f"\n=================================================================")
    print(f" PIPELINE COMPLETADO EN {time.time() - t0:.1f}s")
    print("=================================================================")


if __name__ == "__main__":
    main()
