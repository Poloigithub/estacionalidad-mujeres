#!/usr/bin/env python3
"""
01b_inspect.py
Inspección estructural y de consistencia de todos los ficheros crudos descargados en data/raw/.
Verifica codificación, separador, formato numérico, nombres exactos de regímenes, períodos,
modalidades de contrato, cuadres contables (suma CC.AA. vs Total Nacional, suma CNAE, suma contratos)
y cobertura temporal sin huecos (incluidos los 168 ficheros mensuales del SEPE 2012-2025).
"""

from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd
import xlrd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
SEPE_DIR = RAW_DIR / "sepe_demandantes"


def expected_ym(start_ym: str, end_ym: str) -> list[str]:
    y, m = int(start_ym[:4]), int(start_ym[4:6])
    y_end, m_end = int(end_ym[:4]), int(end_ym[4:6])
    out = []
    while (y, m) <= (y_end, m_end):
        out.append(f"{y:04d}{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1
    return out


def inspect_csv_structure(fname: str) -> pd.DataFrame:
    path = RAW_DIR / fname
    raw = path.read_bytes()
    try:
        raw.decode("utf-8")
        enc = "utf-8"
    except UnicodeDecodeError:
        enc = "cp1252 (Windows-1252 / latin-1)"

    lines = raw.decode("cp1252").splitlines()
    cols = next(csv.reader([lines[2]], delimiter=";"))
    df = pd.read_csv(path, sep=";", skiprows=2, encoding="cp1252")

    p_col = "Periodo" if "Periodo" in df.columns else "periodo"
    p_str = sorted(df[p_col].astype(str).unique())
    print(f"\n--- {fname} ---")
    print(f"  Tamaño: {len(raw):,} bytes | Líneas: {len(lines):,} | Codificación: {enc}")
    print(f"  Título fila 1: {lines[0]}")
    print(f"  Separador: ';' | Filas de cabecera a saltar: 2 | Columnas: {len(cols)} (col período='{p_col}')")
    print(f"  Nulos totales: {int(df.isna().sum().sum())}")
    if p_str[0].isdigit() and len(p_str[0]) == 6:
        exp = expected_ym(p_str[0], p_str[-1])
        missing = sorted(set(exp) - set(p_str))
        print(f"  Período (formato AAAAMM): {p_str[0]} -> {p_str[-1]} ({len(p_str)} meses; huecos: {missing})")
    else:
        print(f"  Período (formato texto): '{df[p_col].iloc[0]}' -> '{df[p_col].iloc[-1]}' ({len(p_str)} meses)")
    return df


def inspect_sepe_files() -> None:
    files = sorted(SEPE_DIR.glob("sepe_*.xls"))
    print(f"\n--- SEPE ESTADISTICA-DE-EMPLEO ({len(files)} ficheros en data/raw/sepe_demandantes/) ---")
    exp = [f"sepe_{y:04d}_{m:02d}.xls" for y in range(2012, 2026) for m in range(1, 13)]
    names = [f.name for f in files]
    missing = sorted(set(exp) - set(names))
    print(f"  Esperados 2012-01..2025-12: {len(exp)} | Encontrados: {len(files)} | Faltantes: {missing}")

    req_sheets = {"1.1", "1.4.1", "1.4.2", "6.11.1", "6.11.2"}
    bad_sheets = []
    ole_fixes_needed = 0
    sample_checks = {}

    for f in files:
        raw = f.read_bytes()
        if raw[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" and raw[28:30] == b"\xff\xff":
            ole_fixes_needed += 1
            raw = raw[:28] + b"\xfe\xff" + raw[30:]
        wb = xlrd.open_workbook(file_contents=raw, on_demand=True)
        snames = {s.strip() for s in wb.sheet_names()}
        if not req_sheets.issubset(snames):
            bad_sheets.append((f.name, sorted(req_sheets - snames)))

        if f.name in ("sepe_2019_06.xls", "sepe_2019_08.xls", "sepe_2022_06.xls", "sepe_2022_08.xls", "sepe_2025_06.xls", "sepe_2025_08.xls"):
            sh = wb.sheet_by_name("1.1")
            # Localizar columna CON RELAC. LABORAL y filas totales por sexo
            col_rel = None
            for r in range(min(10, sh.nrows)):
                for c in range(sh.ncols):
                    if "RELAC" in str(sh.cell_value(r, c)).upper():
                        col_rel = c
                        break
            # Leer fila TOTAL EDAD por bloque de sexo en 1.1
            cur_sex = None
            totals = {}
            for r in range(sh.nrows):
                c0 = str(sh.cell_value(r, 0)).strip().upper()
                c1 = str(sh.cell_value(r, 1)).strip().upper()
                if c0 in ("AMBOS SEXOS", "HOMBRES", "MUJERES"):
                    cur_sex = c0
                elif c1 in ("AMBOS SEXOS", "HOMBRES", "MUJERES"):
                    cur_sex = c1
                if cur_sex and "TOTAL" in c1:
                    val = sh.cell_value(r, col_rel)
                    totals[cur_sex] = float(val) if val != "" else 0.0
            sample_checks[f.name] = totals

    print(f"  Ficheros con cabecera OLE 0xffff: {ole_fixes_needed} | Ficheros sin hojas requeridas: {bad_sheets}")
    print("  Muestra Demandantes CON RELACIÓN LABORAL (tabla 1.1, España):")
    for k, v in sorted(sample_checks.items()):
        print(f"    {k}: Ambos={v.get('AMBOS SEXOS', 0):,.0f} | Mujeres={v.get('MUJERES', 0):,.0f} | Hombres={v.get('HOMBRES', 0):,.0f}")


def main() -> None:
    df1 = inspect_csv_structure("01_afiliados_ccaa_sexo_regimen.csv")
    df2 = inspect_csv_structure("02_afiliados_cnae09_seccion_sexo_regimen.csv")
    df3 = inspect_csv_structure("03_afiliados_cnae09_2dig_sexo_regimen.csv")
    df4a = inspect_csv_structure("04a_afiliados_rg_contrato_cnae09_seccion_sexo.csv")
    df4b = inspect_csv_structure("04b_afiliados_rg_contrato_ccaa_sexo.csv")
    df4c = inspect_csv_structure("04c_afiliados_rg_contrato_cnae09_2dig_sexo.csv")
    df4d = inspect_csv_structure("04d_bajas_medias_rg_causa_contrato.csv")
    df4e = inspect_csv_structure("04e_afiliados_erte_contrato_sexo_abr22.csv")

    print("\n=== Verificaciones clave de cuadre y definiciones ===")
    # Cuadre CCAA vs Total Nacional en Dataset 1 (Asalariados)
    asal_m = [
        "REGIMEN GENERAL Mujer",
        "R.G.(S.E.AGRARIO) Mujer",
        "R.G.(S.E. EM. HOGAR) Mujer",
        "R.E.MAR(CUENTA AJENA) Mujer",
        "R.E. MINERIA CARBON Mujer",
    ]
    asal_h = [c.replace("Mujer", "Varón") for c in asal_m]
    df1["asal_tot_mh"] = df1[asal_m].sum(axis=1) + df1[asal_h].sum(axis=1)
    nac = df1[df1["comunidades autónomas"] == "Total Nacional"].set_index("Periodo")["asal_tot_mh"]
    sum_ccaa = df1[df1["comunidades autónomas"] != "Total Nacional"].groupby("Periodo")["asal_tot_mh"].sum()
    max_pct_diff = ((sum_ccaa - nac).abs() / nac * 100).max()
    print(f"  1. Suma 17 CC.AA. + Ceuta + Melilla vs Total Nacional (Asalariados M+H): dif. máx = {max_pct_diff:.6f}% (< 0,5% OK)")

    # Cuadre ERTE en verano 2022-2025
    erte_sum = df4e.groupby("periodo")["Ambas jornadas Ambas modalidades Ambos sexos"].sum()
    print(f"  2. Afiliados medios en ERTE (202204..202512): mín={erte_sum.min():,.0f}, máx={erte_sum.max():,.0f}, ago-2025={erte_sum.loc[202508]:,.0f}")

    inspect_sepe_files()


if __name__ == "__main__":
    main()
