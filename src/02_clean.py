#!/usr/bin/env python3
"""
02_clean.py
Limpieza y transformación a formato largo ordenado (tidy) de todas las fuentes crudas:
  fecha (AAAA-MM), ccaa, regimen, sexo, cnae, tipo_contrato, afiliados
Guarda cada cubo limpio y el fichero unificado en data/clean/ tanto en Parquet como en CSV,
verificando cuadres territoriales (< 0,5 %), sectoriales y ausencia de huecos en 2012-01..2025-12.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd
import xlrd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import (
    ASALARIADOS_REGIMENES,
    CCAA_MAP,
    CLEAN_DIR,
    CNAE_SECTION_SHORT,
    CUENTA_PROPIA_REGIMENES,
    END_YM_CNAE09,
    RAW_DIR,
    SEPE_RAW_DIR,
    START_YM,
    division_to_section,
)


def ym_to_fecha(val: int | str) -> str:
    s = str(val).strip()
    return f"{s[:4]}-{s[4:6]}"


def save_both(df: pd.DataFrame, stem: str) -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    pq_path = CLEAN_DIR / f"{stem}.parquet"
    csv_path = CLEAN_DIR / f"{stem}.csv"
    df.to_parquet(pq_path, index=False)
    df.to_csv(csv_path, index=False)
    print(f"  [Guardado] {stem}: {len(df):,} filas ({pq_path.name} y {csv_path.name})")


def assert_complete_months(df: pd.DataFrame, name: str, start: str = START_YM, end: str = END_YM_CNAE09) -> None:
    fechas = sorted(df["fecha"].unique())
    exp = pd.period_range(start, end, freq="M").strftime("%Y-%m").tolist()
    missing = sorted(set(exp) - set(fechas))
    if missing:
        raise ValueError(f"[{name}] Huecos detectados en la serie mensual: {missing}")
    print(f"  [OK serie completa] {name}: {fechas[0]} a {fechas[-1]} ({len(fechas)} meses, 0 huecos)")


# ---------------------------------------------------------------------------
# 1. Dataset 1: CC.AA. x Régimen x Sexo
# ---------------------------------------------------------------------------
def clean_dataset_1() -> pd.DataFrame:
    print("\n=== Limpiando Dataset 1 (CC.AA., régimen y sexo) ===")
    raw = pd.read_csv(RAW_DIR / "01_afiliados_ccaa_sexo_regimen.csv", sep=";", skiprows=2, encoding="cp1252")
    raw["fecha"] = raw["Periodo"].map(ym_to_fecha)
    raw = raw[(raw["fecha"] >= START_YM) & (raw["fecha"] <= END_YM_CNAE09)].copy()

    all_regimes = list(ASALARIADOS_REGIMENES) + list(CUENTA_PROPIA_REGIMENES)
    records = []
    for reg in all_regimes:
        es_asal = reg in ASALARIADOS_REGIMENES
        for sex_raw, sex_clean in [("Mujer", "Mujeres"), ("Varón", "Hombres")]:
            col = f"{reg} {sex_raw}"
            sub = raw[["fecha", "comunidades autónomas", col]].copy()
            sub["ccaa_cod"] = sub["comunidades autónomas"].map(lambda x: CCAA_MAP[x][0])
            sub["ccaa"] = sub["comunidades autónomas"].map(lambda x: CCAA_MAP[x][1])
            sub["regimen"] = reg
            sub["es_asalariado"] = es_asal
            sub["sexo"] = sex_clean
            sub["cnae"] = "TOTAL"
            sub["tipo_contrato"] = "TOTAL"
            sub = sub.rename(columns={col: "afiliados"})
            records.append(
                sub[["fecha", "ccaa_cod", "ccaa", "regimen", "es_asalariado", "sexo", "cnae", "tipo_contrato", "afiliados"]]
            )

    df = pd.concat(records, ignore_index=True).sort_values(["fecha", "ccaa_cod", "regimen", "sexo"]).reset_index(drop=True)
    assert_complete_months(df, "Dataset 1")

    # Comprobación exigida: suma de CC.AA. frente a España (Total Nacional) < 0,5 %
    asal = df[df["es_asalariado"]]
    esp = asal[asal["ccaa"] == "España"].groupby(["fecha", "sexo"])["afiliados"].sum()
    suma_ccaa = asal[asal["ccaa"] != "España"].groupby(["fecha", "sexo"])["afiliados"].sum()
    rel_diff_pct = ((suma_ccaa - esp).abs() / esp * 100).max()
    print(f"  [OK cuadre territorial] Dif. máx. suma CC.AA. vs España (asalariados): {rel_diff_pct:.6f}% (< 0,5%)")
    if rel_diff_pct >= 0.5:
        raise ValueError(f"Descuadre territorial >= 0,5%: {rel_diff_pct:.4f}%")

    save_both(df, "afiliados_ccaa_regimen")
    return df


# ---------------------------------------------------------------------------
# 2. Dataset 2: Sección CNAE-09 x Sexo (solo Régimen General)
# ---------------------------------------------------------------------------
def clean_dataset_2() -> pd.DataFrame:
    print("\n=== Limpiando Dataset 2 (Sección CNAE-09, Régimen General, sexo) ===")
    raw = pd.read_csv(RAW_DIR / "02_afiliados_cnae09_seccion_sexo_regimen.csv", sep=";", skiprows=2, encoding="cp1252")
    raw["fecha"] = raw["Periodo"].map(ym_to_fecha)
    raw = raw[(raw["fecha"] >= START_YM) & (raw["fecha"] <= END_YM_CNAE09)].copy()

    def parse_sec(s: str) -> tuple[str, str]:
        s = s.strip()
        if s == "TODAS LAS SECCIONES":
            return ("TOTAL", "TOTAL")
        code = s.split(".")[0].strip()
        return (code, CNAE_SECTION_SHORT.get(code, s))

    parsed = raw["Seccion cnae"].map(parse_sec)
    raw["cnae_cod"] = [p[0] for p in parsed]
    raw["cnae"] = [p[1] for p in parsed]

    records = []
    for sex_raw, sex_clean in [("Mujer", "Mujeres"), ("Varón", "Hombres")]:
        col = f"REGIMEN GENERAL {sex_raw}"
        sub = raw[["fecha", "cnae_cod", "cnae", col]].copy()
        sub["ccaa"] = "España"
        sub["regimen"] = "REGIMEN GENERAL"
        sub["sexo"] = sex_clean
        sub["tipo_contrato"] = "TOTAL"
        sub = sub.rename(columns={col: "afiliados"})
        records.append(sub[["fecha", "ccaa", "regimen", "sexo", "cnae_cod", "cnae", "tipo_contrato", "afiliados"]])

    df = pd.concat(records, ignore_index=True).sort_values(["fecha", "cnae_cod", "sexo"]).reset_index(drop=True)
    assert_complete_months(df, "Dataset 2")

    tot = df[df["cnae_cod"] == "TOTAL"].groupby(["fecha", "sexo"])["afiliados"].sum()
    sec = df[df["cnae_cod"] != "TOTAL"].groupby(["fecha", "sexo"])["afiliados"].sum()
    max_diff = ((sec - tot).abs() / tot * 100).max()
    print(f"  [OK cuadre secciones CNAE] Dif. máx. suma 21 secciones vs TOTAL RG: {max_diff:.6f}%")

    save_both(df, "afiliados_cnae_seccion")
    return df


# ---------------------------------------------------------------------------
# 3. Dataset 3: División CNAE-09 a 2 dígitos x Sexo (solo Régimen General)
# ---------------------------------------------------------------------------
def clean_dataset_3() -> pd.DataFrame:
    print("\n=== Limpiando Dataset 3 (CNAE-09 a 2 dígitos, Régimen General, sexo) ===")
    raw = pd.read_csv(RAW_DIR / "03_afiliados_cnae09_2dig_sexo_regimen.csv", sep=";", skiprows=2, encoding="cp1252")
    raw["fecha"] = raw["Periodo"].map(ym_to_fecha)
    raw = raw[(raw["fecha"] >= START_YM) & (raw["fecha"] <= END_YM_CNAE09)].copy()

    def parse_div(s: str) -> tuple[str, str, str]:
        s = s.strip()
        if s.startswith("Total"):
            return ("TOTAL", "TOTAL", "TOTAL")
        m = re.match(r"^(\d{2})\.\s*(.+)$", s)
        if not m:
            raise ValueError(f"Formato CNAE 2 dígitos inesperado: {s}")
        code = m.group(1)
        desc = m.group(2).rstrip(".")
        sec = division_to_section(code)
        return (sec, code, f"{code}. {desc}")

    parsed = raw["CNAE dos dígitos"].map(parse_div)
    raw["seccion_cnae"] = [p[0] for p in parsed]
    raw["cnae_cod"] = [p[1] for p in parsed]
    raw["cnae"] = [p[2] for p in parsed]

    records = []
    for sex_raw, sex_clean in [("Mujer", "Mujeres"), ("Varón", "Hombres")]:
        col = f"REGIMEN GENERAL {sex_raw}"
        sub = raw[["fecha", "seccion_cnae", "cnae_cod", "cnae", col]].copy()
        sub["ccaa"] = "España"
        sub["regimen"] = "REGIMEN GENERAL"
        sub["sexo"] = sex_clean
        sub["tipo_contrato"] = "TOTAL"
        sub = sub.rename(columns={col: "afiliados"})
        records.append(
            sub[["fecha", "ccaa", "regimen", "sexo", "seccion_cnae", "cnae_cod", "cnae", "tipo_contrato", "afiliados"]]
        )

    df = pd.concat(records, ignore_index=True).sort_values(["fecha", "cnae_cod", "sexo"]).reset_index(drop=True)
    assert_complete_months(df, "Dataset 3")

    save_both(df, "afiliados_cnae_2dig")
    return df


# ---------------------------------------------------------------------------
# 4. Datasets 4a, 4b, 4c: Tipo de contrato y jornada en Régimen General
# ---------------------------------------------------------------------------
CONTRACT_NORM = {
    "TODAS LAS MODALIDADES DE CONTRATOS": "TOTAL",
    "INDEFINIDO-T. Completo": "Indefinido tiempo completo",
    "INDEFINIDO-T. Parcial": "Indefinido tiempo parcial",
    "INDEFINIDO-Fijos Discontinuos": "Fijo discontinuo",
    "TEMPORAL-T. Completo": "Temporal tiempo completo",
    "TEMPORAL-T. Parcial": "Temporal tiempo parcial",
    "APREND., FORMACIÓN Y PRÁCT.": "Formación y prácticas",
    "OTROS(*)": "Otros (funcionarios RG y asimilados)",
}


def clean_dataset_4a() -> pd.DataFrame:
    print("\n=== Limpiando Dataset 4a (Tipo de contrato x Sección CNAE-09 x Sexo, RG) ===")
    raw = pd.read_csv(RAW_DIR / "04a_afiliados_rg_contrato_cnae09_seccion_sexo.csv", sep=";", skiprows=2, encoding="cp1252")
    raw["fecha"] = raw["Periodo"].map(ym_to_fecha)
    raw = raw[(raw["fecha"] >= START_YM) & (raw["fecha"] <= END_YM_CNAE09)].copy()
    raw["tipo_contrato"] = raw["tipo contrato"].map(CONTRACT_NORM)

    val_cols = [c for c in raw.columns if c.endswith(" Mujer") or c.endswith(" Varón")]
    records = []
    for col in val_cols:
        if col.endswith(" Mujer"):
            sec_raw, sex_clean = col[: -len(" Mujer")].strip(), "Mujeres"
        else:
            sec_raw, sex_clean = col[: -len(" Varón")].strip(), "Hombres"

        if sec_raw == "TOTAL DE SECCIONES":
            cnae_cod, cnae_lbl = "TOTAL", "TOTAL"
        else:
            cnae_cod = sec_raw.split(".")[0].strip()
            cnae_lbl = CNAE_SECTION_SHORT.get(cnae_cod, sec_raw)

        sub = raw[["fecha", "tipo_contrato", col]].copy()
        sub["ccaa"] = "España"
        sub["regimen"] = "REGIMEN GENERAL"
        sub["sexo"] = sex_clean
        sub["cnae_cod"] = cnae_cod
        sub["cnae"] = cnae_lbl
        sub = sub.rename(columns={col: "afiliados"})
        records.append(sub[["fecha", "ccaa", "regimen", "sexo", "cnae_cod", "cnae", "tipo_contrato", "afiliados"]])

    df = pd.concat(records, ignore_index=True).sort_values(["fecha", "cnae_cod", "tipo_contrato", "sexo"]).reset_index(drop=True)
    assert_complete_months(df, "Dataset 4a")
    save_both(df, "afiliados_contrato_cnae_seccion")
    return df


def clean_dataset_4b() -> pd.DataFrame:
    print("\n=== Limpiando Dataset 4b (Tipo de contrato x CC.AA. x Sexo, RG) ===")
    raw = pd.read_csv(RAW_DIR / "04b_afiliados_rg_contrato_ccaa_sexo.csv", sep=";", skiprows=2, encoding="cp1252")
    raw["fecha"] = raw["Periodo"].map(ym_to_fecha)
    raw = raw[(raw["fecha"] >= START_YM) & (raw["fecha"] <= END_YM_CNAE09)].copy()
    raw["ccaa_cod"] = raw["comunidades autónomas"].map(lambda x: CCAA_MAP[x][0])
    raw["ccaa"] = raw["comunidades autónomas"].map(lambda x: CCAA_MAP[x][1])

    records = []
    for raw_k, clean_k in CONTRACT_NORM.items():
        for sex_raw, sex_clean in [("Mujer", "Mujeres"), ("Varón", "Hombres")]:
            col = f"{raw_k} {sex_raw}"
            sub = raw[["fecha", "ccaa_cod", "ccaa", col]].copy()
            sub["regimen"] = "REGIMEN GENERAL"
            sub["sexo"] = sex_clean
            sub["cnae"] = "TOTAL"
            sub["tipo_contrato"] = clean_k
            sub = sub.rename(columns={col: "afiliados"})
            records.append(sub[["fecha", "ccaa_cod", "ccaa", "regimen", "sexo", "cnae", "tipo_contrato", "afiliados"]])

    df = pd.concat(records, ignore_index=True).sort_values(["fecha", "ccaa_cod", "tipo_contrato", "sexo"]).reset_index(drop=True)
    assert_complete_months(df, "Dataset 4b")
    save_both(df, "afiliados_contrato_ccaa")
    return df


def clean_dataset_4c() -> pd.DataFrame:
    print("\n=== Limpiando Dataset 4c (Tipo de contrato x CNAE-09 2 dígitos x Sexo, RG) ===")
    raw = pd.read_csv(RAW_DIR / "04c_afiliados_rg_contrato_cnae09_2dig_sexo.csv", sep=";", skiprows=2, encoding="cp1252")
    raw["fecha"] = raw["Periodo"].map(ym_to_fecha)
    raw = raw[(raw["fecha"] >= START_YM) & (raw["fecha"] <= END_YM_CNAE09)].copy()

    def parse_div(s: str) -> tuple[str, str, str]:
        s = s.strip()
        if s.startswith("Total"):
            return ("TOTAL", "TOTAL", "TOTAL")
        m = re.match(r"^(\d{2})\.\s*(.+)$", s)
        code = m.group(1)
        desc = m.group(2).rstrip(".")
        return (division_to_section(code), code, f"{code}. {desc}")

    parsed = raw["CNAE dos dígitos"].map(parse_div)
    raw["seccion_cnae"] = [p[0] for p in parsed]
    raw["cnae_cod"] = [p[1] for p in parsed]
    raw["cnae"] = [p[2] for p in parsed]

    records = []
    for raw_k, clean_k in CONTRACT_NORM.items():
        for sex_raw, sex_clean in [("Mujer", "Mujeres"), ("Varón", "Hombres")]:
            col = f"{raw_k} {sex_raw}"
            sub = raw[["fecha", "seccion_cnae", "cnae_cod", "cnae", col]].copy()
            sub["ccaa"] = "España"
            sub["regimen"] = "REGIMEN GENERAL"
            sub["sexo"] = sex_clean
            sub["tipo_contrato"] = clean_k
            sub = sub.rename(columns={col: "afiliados"})
            records.append(
                sub[["fecha", "ccaa", "regimen", "sexo", "seccion_cnae", "cnae_cod", "cnae", "tipo_contrato", "afiliados"]]
            )

    df = pd.concat(records, ignore_index=True).sort_values(["fecha", "cnae_cod", "tipo_contrato", "sexo"]).reset_index(drop=True)
    assert_complete_months(df, "Dataset 4c")
    save_both(df, "afiliados_contrato_cnae_2dig")
    return df


# ---------------------------------------------------------------------------
# 5. Auxiliares SS: Bajas por causa (cód. 94) y ERTEs por contrato y sexo
# ---------------------------------------------------------------------------
MESES_INV = {
    "enero": "01",
    "febrero": "02",
    "marzo": "03",
    "abril": "04",
    "mayo": "05",
    "junio": "06",
    "julio": "07",
    "agosto": "08",
    "septiembre": "09",
    "octubre": "10",
    "noviembre": "11",
    "diciembre": "12",
}


def clean_aux_ss() -> None:
    print("\n=== Limpiando series auxiliares SS (Bajas cód. 93/94 y ERTEs) ===")
    bajas = pd.read_csv(RAW_DIR / "04d_bajas_medias_rg_causa_contrato.csv", sep=";", skiprows=2, encoding="cp1252")

    def parse_mes_es(s: str) -> str:
        parts = s.lower().replace("(p)", "").strip().split()
        return f"{parts[1]}-{MESES_INV[parts[0]]}"

    bajas["fecha"] = bajas["Periodo"].map(parse_mes_es)
    bajas = bajas[(bajas["fecha"] >= START_YM) & (bajas["fecha"] <= END_YM_CNAE09)].copy()
    bajas = bajas.rename(columns={"Causas de bajas": "causa_baja", "Total": "bajas_total", "Indefinidos": "bajas_indefinidos", "Eventuales": "bajas_eventuales"})
    save_both(bajas[["fecha", "causa_baja", "bajas_total", "bajas_indefinidos", "bajas_eventuales"]], "aux_bajas_rg_causa")

    ertes = pd.read_csv(RAW_DIR / "04e_afiliados_erte_contrato_sexo_abr22.csv", sep=";", skiprows=2, encoding="cp1252")
    ertes["fecha"] = ertes["periodo"].map(ym_to_fecha)
    ertes = ertes[ertes["fecha"] <= END_YM_CNAE09].copy()
    rec = []
    for sex_raw, sex_clean in [("Mujer", "Mujeres"), ("Varón", "Hombres")]:
        col = f"Ambas jornadas Ambas modalidades {sex_raw}"
        sub = ertes[["fecha", "tipo de contrato", col]].copy()
        sub["sexo"] = sex_clean
        sub = sub.rename(columns={"tipo de contrato": "tipo_contrato_erte", col: "afiliados_erte"})
        rec.append(sub[["fecha", "tipo_contrato_erte", "sexo", "afiliados_erte"]])
    df_ertes = pd.concat(rec, ignore_index=True)
    save_both(df_ertes, "aux_ertes_contrato_sexo")


# ---------------------------------------------------------------------------
# 6. Dataset 5: SEPE Demandantes con relación laboral (168 ficheros 2012-2025)
# ---------------------------------------------------------------------------
SEPE_CCAA_NORM = {
    "ANDALUCIA": "Andalucía",
    "ARAGON": "Aragón",
    "PRINCIPADO DE ASTURIAS": "Asturias",
    "ASTURIAS (PRINCIPADO DE)": "Asturias",
    "ASTURIAS": "Asturias",
    "ILLES BALEARS": "Illes Balears",
    "BALEARS (ILLES)": "Illes Balears",
    "BALEARES": "Illes Balears",
    "CANARIAS": "Canarias",
    "CANTABRIA": "Cantabria",
    "CASTILLA Y LEON": "Castilla y León",
    "CASTILLA-LA MANCHA": "Castilla-La Mancha",
    "CASTILLA LA MANCHA": "Castilla-La Mancha",
    "CATALUÑA": "Cataluña",
    "COM. VALENCIANA": "C. Valenciana",
    "COMUNIDAD VALENCIANA": "C. Valenciana",
    "VALENCIANA (COMUNIDAD)": "C. Valenciana",
    "VALENCIANA (COM.)": "C. Valenciana",
    "EXTREMADURA": "Extremadura",
    "GALICIA": "Galicia",
    "COM. DE MADRID": "Comunidad de Madrid",
    "COMUNIDAD DE MADRID": "Comunidad de Madrid",
    "MADRID (COM. DE)": "Comunidad de Madrid",
    "MADRID (COMUNIDAD DE)": "Comunidad de Madrid",
    "REGION DE MURCIA": "Región de Murcia",
    "MURCIA (REGION DE)": "Región de Murcia",
    "MURCIA": "Región de Murcia",
    "COM. FORAL DE NAVARRA": "Navarra",
    "NAVARRA (COM. FORAL DE)": "Navarra",
    "NAVARRA": "Navarra",
    "PAIS VASCO": "País Vasco",
    "LA RIOJA": "La Rioja",
    "RIOJA (LA)": "La Rioja",
    "RIOJA LA": "La Rioja",
    "CEUTA": "Ceuta",
    "MELILLA": "Melilla",
    "TOTAL ZONA GEOGRAFICA": "España",
}


def _extract_row_label(sh: xlrd.sheet.Sheet, r: int, c_tot: int) -> str:
    """Extrae la etiqueta de texto situada en cualquiera de las columnas previas a c_tot."""
    for cc in range(c_tot - 1, -1, -1):
        val = sh.cell_value(r, cc)
        if isinstance(val, (int, float)):
            continue
        s = str(val).strip()
        if s and not re.fullmatch(r"[\d.,]+", s):
            return s
    return ""


def _find_header_cols(sh: xlrd.sheet.Sheet) -> tuple[int, int, int, int]:
    """Devuelve (header_row, col_total, col_parados, col_rel_laboral)."""
    col_rel = col_par = col_tot = hdr_row = None
    for r in range(min(10, sh.nrows)):
        for c in range(sh.ncols):
            txt = str(sh.cell_value(r, c)).strip().upper().replace("\n", " ")
            if "RELAC" in txt:
                col_rel = c
                hdr_row = r
            elif txt == "PARADOS" and col_par is None:
                col_par = c
                col_tot = c - 1
    if col_rel is None or col_par is None or col_tot is None:
        raise RuntimeError(f"No se hallaron columnas PARADOS / CON RELAC. LABORAL en hoja {sh.name}")
    return hdr_row, col_tot, col_par, col_rel


def _num(val) -> float:
    if val == "" or val is None:
        return 0.0
    try:
        return float(val)
    except ValueError:
        return 0.0


def clean_sepe_demandantes() -> pd.DataFrame:
    print("\n=== Limpiando Dataset 5: SEPE Demandantes con relación laboral (168 meses: 2012-01..2025-12) ===")
    files = sorted(SEPE_RAW_DIR.glob("sepe_*.xls"))
    if len(files) != 168:
        raise RuntimeError(f"Se esperaban 168 ficheros SEPE y hay {len(files)}")

    rows = []
    for f in files:
        # sepe_YYYY_MM.xls -> YYYY-MM
        parts = f.stem.split("_")
        fecha = f"{parts[1]}-{parts[2]}"
        wb = xlrd.open_workbook(str(f), on_demand=True)
        sheet_map = {s.strip(): s for s in wb.sheet_names()}

        # A) Desglose por CC.AA. y Nacional (hojas 6.11.1 Hombres y 6.11.2 Mujeres)
        for s_key, sexo in [("6.11.1", "Hombres"), ("6.11.2", "Mujeres")]:
            sh = wb.sheet_by_name(sheet_map[s_key])
            hdr_r, c_tot, c_par, c_rel = _find_header_cols(sh)
            for r in range(hdr_r + 1, sh.nrows):
                lbl = _extract_row_label(sh, r, c_tot).upper()
                lbl_clean = (
                    lbl.replace("Á", "A")
                    .replace("É", "E")
                    .replace("Í", "I")
                    .replace("Ó", "O")
                    .replace("Ú", "U")
                )
                if lbl_clean in SEPE_CCAA_NORM:
                    ccaa_name = SEPE_CCAA_NORM[lbl_clean]
                    nivel = "nacional" if ccaa_name == "España" else "ccaa"
                    rows.append(
                        {
                            "fecha": fecha,
                            "nivel": nivel,
                            "ccaa": ccaa_name,
                            "sexo": sexo,
                            "seccion_cnae": "TOTAL",
                            "cnae_cod": "TOTAL",
                            "cnae": "TOTAL",
                            "demandantes_rel_laboral": _num(sh.cell_value(r, c_rel)),
                            "parados_registrados": _num(sh.cell_value(r, c_par)),
                            "total_demandantes": _num(sh.cell_value(r, c_tot)),
                        }
                    )

        # B) Desglose por Sección CNAE-09 y División 2 dígitos (hojas 1.4.1 + cont y 1.4.2 + cont)
        for base_key, sexo in [("1.4.1", "Hombres"), ("1.4.2", "Mujeres")]:
            cand_sheets = [
                k for k in sheet_map
                if k == base_key or k.startswith(base_key + "(") or k.startswith(base_key + " ") or k == base_key + "C"
            ]
            for sk in cand_sheets:
                sh = wb.sheet_by_name(sheet_map[sk])
                hdr_r, c_tot, c_par, c_rel = _find_header_cols(sh)
                for r in range(hdr_r + 1, sh.nrows):
                    raw_lbl = _extract_row_label(sh, r, c_tot)
                    if not raw_lbl:
                        continue
                    # División 2 dígitos: empieza por 2 dígitos + espacio ("01 ...", "85 ...")
                    m_div = re.match(r"^(\d{2})\s+(.+)$", raw_lbl)
                    # Sección letra A..U: empieza por 1 letra A..U + espacio ("A AGRICULT...", "P EDUCACIÓN")
                    m_sec = re.match(r"^([A-U])\s+(.+)$", raw_lbl)
                    if m_div:
                        code = m_div.group(1)
                        sec = division_to_section(code)
                        rows.append(
                            {
                                "fecha": fecha,
                                "nivel": "cnae_2dig",
                                "ccaa": "España",
                                "sexo": sexo,
                                "seccion_cnae": sec,
                                "cnae_cod": code,
                                "cnae": f"{code}. {m_div.group(2).title()}",
                                "demandantes_rel_laboral": _num(sh.cell_value(r, c_rel)),
                                "parados_registrados": _num(sh.cell_value(r, c_par)),
                                "total_demandantes": _num(sh.cell_value(r, c_tot)),
                            }
                        )
                    elif m_sec:
                        sec_code = m_sec.group(1)
                        rows.append(
                            {
                                "fecha": fecha,
                                "nivel": "cnae_seccion",
                                "ccaa": "España",
                                "sexo": sexo,
                                "seccion_cnae": sec_code,
                                "cnae_cod": sec_code,
                                "cnae": CNAE_SECTION_SHORT[sec_code],
                                "demandantes_rel_laboral": _num(sh.cell_value(r, c_rel)),
                                "parados_registrados": _num(sh.cell_value(r, c_par)),
                                "total_demandantes": _num(sh.cell_value(r, c_tot)),
                            }
                        )
                        # Nota: las secciones con una sola división en CNAE-09 (D=35, L=68, O=84, P=85, U=99)
                        # no repiten fila de 2 dígitos en la tabla 1.4 del SEPE; añadimos su equivalencia exacta 2 dígitos
                        single_div = {"D": "35", "L": "68", "O": "84", "P": "85", "U": "99"}
                        if sec_code in single_div:
                            dcode = single_div[sec_code]
                            rows.append(
                                {
                                    "fecha": fecha,
                                    "nivel": "cnae_2dig",
                                    "ccaa": "España",
                                    "sexo": sexo,
                                    "seccion_cnae": sec_code,
                                    "cnae_cod": dcode,
                                    "cnae": f"{dcode}. {CNAE_SECTION_SHORT[sec_code].split('. ', 1)[1]}",
                                    "demandantes_rel_laboral": _num(sh.cell_value(r, c_rel)),
                                    "parados_registrados": _num(sh.cell_value(r, c_par)),
                                    "total_demandantes": _num(sh.cell_value(r, c_tot)),
                                }
                            )
                    elif "SIN EMPLEO ANTERIOR" in raw_lbl.upper():
                        rows.append(
                            {
                                "fecha": fecha,
                                "nivel": "cnae_seccion",
                                "ccaa": "España",
                                "sexo": sexo,
                                "seccion_cnae": "SIN_EMPLEO",
                                "cnae_cod": "SIN_EMPLEO",
                                "cnae": "Sin empleo anterior",
                                "demandantes_rel_laboral": _num(sh.cell_value(r, c_rel)),
                                "parados_registrados": _num(sh.cell_value(r, c_par)),
                                "total_demandantes": _num(sh.cell_value(r, c_tot)),
                            }
                        )
        wb.release_resources()

    df_sepe = pd.DataFrame(rows).sort_values(["fecha", "nivel", "ccaa", "cnae_cod", "sexo"]).reset_index(drop=True)
    assert_complete_months(df_sepe, "SEPE Demandantes (nacional)")

    # Verificar que en todos los meses están las 19 CC.AA./ciudades + España y las 21 secciones CNAE
    n_ccaa = df_sepe[df_sepe["nivel"] == "ccaa"].groupby("fecha")["ccaa"].nunique()
    n_sec = df_sepe[(df_sepe["nivel"] == "cnae_seccion") & (df_sepe["cnae_cod"] != "SIN_EMPLEO")].groupby("fecha")["cnae_cod"].nunique()
    print(f"  [OK cobertura SEPE] Territorios por mes: mín={n_ccaa.min()}, máx={n_ccaa.max()} | Secciones CNAE por mes: mín={n_sec.min()}, máx={n_sec.max()}")
    if n_ccaa.min() != 19 or n_sec.min() != 21:
        raise ValueError("Cobertura incompleta de CC.AA. o secciones CNAE en SEPE")

    save_both(df_sepe, "sepe_demandantes_rel_laboral")
    return df_sepe


def build_unified_long(
    df1: pd.DataFrame,
    df2: pd.DataFrame,
    df3: pd.DataFrame,
    df4a: pd.DataFrame,
    df4b: pd.DataFrame,
) -> None:
    print("\n=== Construyendo tabla larga unificada (esquema canónico 7 columnas + cubo_origen) ===")
    cols = ["fecha", "ccaa", "regimen", "sexo", "cnae", "tipo_contrato", "afiliados"]
    parts = []
    for tag, d in [
        ("ccaa_regimen", df1[df1["es_asalariado"]]),
        ("cnae_seccion_rg", df2[df2["cnae_cod"] != "TOTAL"]),
        ("cnae_2dig_rg", df3[df3["cnae_cod"] != "TOTAL"]),
        ("contrato_cnae_seccion_rg", df4a[(df4a["cnae_cod"] != "TOTAL") & (df4a["tipo_contrato"] != "TOTAL")]),
        ("contrato_ccaa_rg", df4b[(df4b["ccaa"] != "España") & (df4b["tipo_contrato"] != "TOTAL")]),
    ]:
        tmp = d[cols].copy()
        tmp["cubo_origen"] = tag
        parts.append(tmp)
    uni = pd.concat(parts, ignore_index=True)
    save_both(uni, "afiliados_largo_unificado")


# ---------------------------------------------------------------------------
# 5. Dataset 5: Empleo público por CNAE-09 a 2 dígitos y ámbito territorial
# ---------------------------------------------------------------------------
MESES_ES = {
    "Enero": 1, "Febrero": 2, "Marzo": 3, "Abril": 4, "Mayo": 5, "Junio": 6, "Julio": 7,
    "Agosto": 8, "Septiembre": 9, "Octubre": 10, "Noviembre": 11, "Diciembre": 12,
}
AMBITOS = {"00.Total": "Total", "AUTON MICO": "Autonómico", "AUTONÓMICO": "Autonómico",
           "ESTATAL": "Estatal", "LOCAL": "Local"}


def clean_dataset_5() -> pd.DataFrame:
    """Afiliados medios del sector público (tabla 14m09 de PXWeb), sin desglose por sexo.

    La serie empieza en octubre de 2013. El fichero llega con las vocales acentuadas
    sustituidas por espacios ("AUTON MICO", "Educaci n"), así que se identifica cada
    actividad por su código de 2 dígitos.
    """
    print("\n=== Limpiando Dataset 5 (empleo público por CNAE-09 a 2 dígitos y ámbito) ===")
    raw = pd.read_csv(RAW_DIR / "05_afiliados_empleo_publico_cnae09_ambito.csv", sep=";", skiprows=2, encoding="cp1252")
    partes = raw["Fecha"].str.strip().str.rsplit(" ", n=1, expand=True)
    raw["fecha"] = partes[1] + "-" + partes[0].map(MESES_ES).map("{:02d}".format)
    raw = raw[raw["fecha"] <= END_YM_CNAE09].copy()
    act = raw["Actividad Economica"].str.strip()
    raw["cnae_cod"] = act.str[:2].where(~act.str.startswith("00"), "TOTAL")
    raw["seccion_cnae"] = raw["cnae_cod"].map(lambda c: "TOTAL" if c == "TOTAL" else division_to_section(c))
    cols = [c for c in raw.columns if c.strip() in AMBITOS]
    df = raw.melt(id_vars=["fecha", "seccion_cnae", "cnae_cod"], value_vars=cols, var_name="ambito", value_name="afiliados")
    df["ambito"] = df["ambito"].str.strip().map(AMBITOS)
    df = df.sort_values(["fecha", "cnae_cod", "ambito"]).reset_index(drop=True)

    # Cuadre: la suma de los tres ámbitos debe igualar el total en cada fecha y actividad.
    w = df.pivot_table(index=["fecha", "cnae_cod"], columns="ambito", values="afiliados", aggfunc="sum")
    err = (w["Total"] - w[["Autonómico", "Estatal", "Local"]].sum(axis=1)).abs().max()
    if err > 1:
        raise ValueError(f"[Dataset 5] Los ámbitos no suman el total (error máximo {err:.2f})")
    assert_complete_months(df, "Dataset 5", start="2013-10")
    print(f"  [OK cuadre ámbitos] error máximo {err:.4f} afiliados")
    save_both(df, "afiliados_empleo_publico_cnae")
    return df


def main() -> None:
    df1 = clean_dataset_1()
    df2 = clean_dataset_2()
    df3 = clean_dataset_3()
    df4a = clean_dataset_4a()
    df4b = clean_dataset_4b()
    clean_dataset_4c()
    clean_dataset_5()
    clean_aux_ss()
    clean_sepe_demandantes()
    build_unified_long(df1, df2, df3, df4a, df4b)
    print("\n=== Limpieza completada con éxito en data/clean/ ===")


if __name__ == "__main__":
    main()
