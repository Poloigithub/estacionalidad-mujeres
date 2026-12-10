#!/usr/bin/env python3
"""
03_indicators.py
Calcula todos los indicadores, descomposiciones exactas (verificadas con tolerancia < 1e-9)
y tablas intermedias en CSV (output/tablas/) para las Partes 1, 2 y 3.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import CLEAN_DIR, CNAE_SECTION_SHORT, TABLES_DIR

TOL = 1e-9


def save_table(df: pd.DataFrame, fname: str) -> None:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    out = TABLES_DIR / fname
    df.to_csv(out, index=False)
    print(f"  [Tabla CSV] {fname} ({len(df):,} filas)")


# ===========================================================================
# PARTE 1: Cuota de mujeres asalariadas por comunidad autónoma (2012-2025)
# ===========================================================================
def run_parte1() -> dict[str, pd.DataFrame]:
    print("\n=== PARTE 1: Indicadores de cuota de mujeres por CC.AA. ===")
    df1 = pd.read_parquet(CLEAN_DIR / "afiliados_ccaa_regimen.parquet")
    asal = df1[df1["es_asalariado"]].copy()

    piv = (
        asal.groupby(["fecha", "ccaa_cod", "ccaa", "sexo"], as_index=False)["afiliados"]
        .sum()
        .pivot(index=["fecha", "ccaa_cod", "ccaa"], columns="sexo", values="afiliados")
        .reset_index()
    )
    piv = piv.rename(columns={"Mujeres": "mujeres", "Hombres": "hombres"})
    piv["total"] = piv["mujeres"] + piv["hombres"]
    piv["cuota_mujeres_pct"] = piv["mujeres"] / piv["total"] * 100.0
    piv["ano"] = piv["fecha"].str.slice(0, 4).astype(int)
    piv["mes"] = piv["fecha"].str.slice(5, 7).astype(int)
    piv = piv.sort_values(["ccaa_cod", "fecha"]).reset_index(drop=True)

    # Media móvil centrada simétrica 2x12 (elimina estacionalidad anual sin desfase de medio mes)
    def centered_ma12(s: pd.Series) -> pd.Series:
        ma1 = s.rolling(12, min_periods=12).mean()
        ma2 = ma1.rolling(2, min_periods=2).mean().shift(-6)
        return ma2

    piv["ma12_centrada_pct"] = piv.groupby("ccaa_cod")["cuota_mujeres_pct"].transform(centered_ma12)

    # Diferencial respecto a España en puntos porcentuales
    esp_map = piv[piv["ccaa"] == "España"].set_index("fecha")["cuota_mujeres_pct"]
    piv["cuota_espana_pct"] = piv["fecha"].map(esp_map)
    piv["dif_espana_pp"] = piv["cuota_mujeres_pct"] - piv["cuota_espana_pct"]

    save_table(piv, "p1_serie_mensual_ccaa.csv")

    # Ranking en el último año completo (2025) + comparativa 2012 -> 2025
    anual = (
        piv.groupby(["ccaa_cod", "ccaa", "ano"], as_index=False)
        .agg(
            cuota_media_anual_pct=("cuota_mujeres_pct", "mean"),
            dif_espana_media_pp=("dif_espana_pp", "mean"),
            afiliados_medios=("total", "mean"),
            mujeres_medias=("mujeres", "mean"),
            hombres_medios=("hombres", "mean"),
        )
    )
    r2025 = anual[anual["ano"] == 2025].copy()
    r2012 = anual[anual["ano"] == 2012].set_index("ccaa")["cuota_media_anual_pct"]
    r2021 = anual[anual["ano"] == 2021].set_index("ccaa")["cuota_media_anual_pct"]
    r2025["cuota_2012_pct"] = r2025["ccaa"].map(r2012)
    r2025["cuota_2021_pct"] = r2025["ccaa"].map(r2021)
    r2025["cambio_2012_2025_pp"] = r2025["cuota_media_anual_pct"] - r2025["cuota_2012_pct"]
    r2025 = r2025.sort_values("dif_espana_media_pp", ascending=False).reset_index(drop=True)
    save_table(r2025, "p1_ranking_ccaa_2025.csv")

    # Amplitud estacional por año y CC.AA.: máximo del año menos mínimo de julio-agosto
    amp_rows = []
    for (ccaa_cod, ccaa, ano), g in piv.groupby(["ccaa_cod", "ccaa", "ano"]):
        idx_max = g["cuota_mujeres_pct"].idxmax()
        max_ano = float(g.loc[idx_max, "cuota_mujeres_pct"])
        mes_max = int(g.loc[idx_max, "mes"])

        g_ja = g[g["mes"].isin([7, 8])]
        idx_ja = g_ja["cuota_mujeres_pct"].idxmin()
        min_ja = float(g_ja.loc[idx_ja, "cuota_mujeres_pct"])
        mes_min_ja = int(g_ja.loc[idx_ja, "mes"])

        min_anual = float(g["cuota_mujeres_pct"].min())
        mes_min_anual = int(g.loc[g["cuota_mujeres_pct"].idxmin(), "mes"])

        amp_rows.append(
            {
                "ccaa_cod": ccaa_cod,
                "ccaa": ccaa,
                "ano": ano,
                "max_anual_pct": max_ano,
                "mes_max": mes_max,
                "min_jul_ago_pct": min_ja,
                "mes_min_jul_ago": mes_min_ja,
                "min_anual_pct": min_anual,
                "mes_min_anual": mes_min_anual,
                "amplitud_estacional_pp": max_ano - min_ja,
                "amplitud_max_min_anual_pp": max_ano - min_anual,
            }
        )
    df_amp = pd.DataFrame(amp_rows).sort_values(["ccaa_cod", "ano"]).reset_index(drop=True)
    save_table(df_amp, "p1_amplitud_estacional_ccaa_ano.csv")

    mat_amp = df_amp.pivot(index="ccaa", columns="ano", values="amplitud_estacional_pp")
    mat_amp["media_2012_2025"] = mat_amp.mean(axis=1)
    mat_amp["media_2012_2021"] = mat_amp[[y for y in range(2012, 2022)]].mean(axis=1)
    mat_amp["media_2022_2025"] = mat_amp[[y for y in range(2022, 2026)]].mean(axis=1)
    mat_amp = mat_amp.sort_values("media_2012_2025", ascending=False).reset_index()
    save_table(mat_amp, "p1_amplitud_estacional_matriz.csv")

    esp_25 = r2025[r2025["ccaa"] == "España"].iloc[0]
    print(
        f"  [Resumen P1] España cuota media 2012={esp_25['cuota_2012_pct']:.2f}% -> 2025={esp_25['cuota_media_anual_pct']:.2f}% "
        f"(+{esp_25['cambio_2012_2025_pp']:.2f} pp)"
    )
    return {"mensual": piv, "ranking_2025": r2025, "amplitud": df_amp, "amplitud_matriz": mat_amp}


# ===========================================================================
# PARTE 2: Efecto verano (jun->ago) y recuperación (ago->sep) por sector y sexo
# ===========================================================================
def compute_sector_transition(
    df_long: pd.DataFrame,
    m0: int,
    m1: int,
    tag: str,
    has_parent_section: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Calcula para cada sector i y año t (2012..2025):
    - feminización media anual del sector
    - variación % y absoluta m0 -> m1 por sexo y total
    - peso en la caída/variación neta y bruta de mujeres y hombres
    - descomposición exacta de (g_M - g_H) = composición + intrasectorial (verificada < 1e-9)
    - aportación exacta a Δcuota = Σ (ΔM_i - s0*ΔT_i)/T1 (verificada < 1e-9)
    """
    d = df_long[df_long["cnae_cod"] != "TOTAL"].copy()
    d["ano"] = d["fecha"].str.slice(0, 4).astype(int)
    d["mes"] = d["fecha"].str.slice(5, 7).astype(int)

    group_cols = ["ano", "mes", "cnae_cod", "cnae"]
    if has_parent_section:
        group_cols = ["ano", "mes", "seccion_cnae", "cnae_cod", "cnae"]

    piv = d.pivot_table(index=group_cols, columns="sexo", values="afiliados", aggfunc="sum").reset_index()
    piv = piv.rename(columns={"Mujeres": "M", "Hombres": "H"})
    piv["T"] = piv["M"] + piv["H"]

    id_cols = ["cnae_cod", "cnae"] if not has_parent_section else ["seccion_cnae", "cnae_cod", "cnae"]

    # Media anual del sector por año (afiliados y feminización)
    ann_sec = (
        piv.groupby(["ano"] + id_cols, as_index=False)
        .agg(M_anual=("M", "mean"), H_anual=("H", "mean"), T_anual=("T", "mean"))
    )
    ann_sec["feminizacion_pct"] = np.where(ann_sec["T_anual"] > 0, ann_sec["M_anual"] / ann_sec["T_anual"] * 100.0, 0.0)

    p0 = piv[piv["mes"] == m0].set_index(["ano"] + id_cols)[["M", "H", "T"]].rename(columns={"M": "M0", "H": "H0", "T": "T0"})
    p1 = piv[piv["mes"] == m1].set_index(["ano"] + id_cols)[["M", "H", "T"]].rename(columns={"M": "M1", "H": "H1", "T": "T1"})
    merged = ann_sec.set_index(["ano"] + id_cols).join(p0).join(p1).reset_index()

    annual_rows = []
    decomp_year_rows = []

    for ano, g in merged.groupby("ano"):
        g = g.copy()
        M0_tot = g["M0"].sum()
        H0_tot = g["H0"].sum()
        T0_tot = g["T0"].sum()
        M1_tot = g["M1"].sum()
        H1_tot = g["H1"].sum()
        T1_tot = g["T1"].sum()

        dM_tot = M1_tot - M0_tot
        dH_tot = H1_tot - H0_tot
        dT_tot = T1_tot - T0_tot

        g_M = (dM_tot / M0_tot) * 100.0
        g_H = (dH_tot / H0_tot) * 100.0
        g_T = (dT_tot / T0_tot) * 100.0

        s0 = M0_tot / T0_tot
        s1 = M1_tot / T1_tot
        delta_s_prop = s1 - s0
        delta_s_pp = delta_s_prop * 100.0

        g["dM"] = g["M1"] - g["M0"]
        g["dH"] = g["H1"] - g["H0"]
        g["dT"] = g["T1"] - g["T0"]

        g["g_Mi_pct"] = np.where(g["M0"] > 0, g["dM"] / g["M0"] * 100.0, 0.0)
        g["g_Hi_pct"] = np.where(g["H0"] > 0, g["dH"] / g["H0"] * 100.0, 0.0)
        g["g_Ti_pct"] = np.where(g["T0"] > 0, g["dT"] / g["T0"] * 100.0, 0.0)

        g["m_i"] = g["M0"] / M0_tot
        g["h_i"] = g["H0"] / H0_tot

        # Para evitar 0/0 si algún subsector minúsculo a 2 dígitos tuviese M0=0 y M1>0:
        # m_i * g_Mi = (M0_i / M0_tot) * (dM_i / M0_i * 100) == (dM_i / M0_tot) * 100
        m_x_gM = (g["dM"] / M0_tot) * 100.0
        h_x_gH = (g["dH"] / H0_tot) * 100.0

        g["comp_i_pct"] = (g["m_i"] - g["h_i"]) * g["g_Ti_pct"]
        g["intra_i_pct"] = (m_x_gM - g["m_i"] * g["g_Ti_pct"]) - (h_x_gH - g["h_i"] * g["g_Ti_pct"])
        g["total_diff_i_pct"] = g["comp_i_pct"] + g["intra_i_pct"]

        # Verificación identidad 1: g_M - g_H = Σ comp_i + Σ intra_i (tolerancia < 1e-9)
        lhs_g = g_M - g_H
        rhs_g = float(g["comp_i_pct"].sum() + g["intra_i_pct"].sum())
        err_g = abs(lhs_g - rhs_g)
        if err_g >= TOL:
            raise AssertionError(f"[{tag} {ano}] Fallo identidad g_M - g_H: err={err_g:.3e} >= {TOL}")

        # Aportación exacta a Δcuota: (ΔM_i - s0 * ΔT_i) / T1
        g["aport_cuota_prop"] = (g["dM"] - s0 * g["dT"]) / T1_tot
        g["aport_cuota_pp"] = g["aport_cuota_prop"] * 100.0

        # Verificación identidad 2: Δcuota = Σ aport_cuota_i (tolerancia < 1e-9)
        err_s = abs(delta_s_prop - float(g["aport_cuota_prop"].sum()))
        err_s_pp = abs(delta_s_pp - float(g["aport_cuota_pp"].sum()))
        if err_s >= TOL or err_s_pp >= TOL:
            raise AssertionError(f"[{tag} {ano}] Fallo identidad Δcuota: err_prop={err_s:.3e}, err_pp={err_s_pp:.3e}")

        # Peso en variación neta y en caída bruta (sectores con variación negativa)
        g["peso_var_neta_mujeres_pct"] = g["dM"] / dM_tot * 100.0 if abs(dM_tot) > 1e-6 else np.nan
        g["peso_var_neta_hombres_pct"] = g["dH"] / dH_tot * 100.0 if abs(dH_tot) > 1e-6 else np.nan

        bruta_m = g.loc[g["dM"] < 0, "dM"].sum()
        bruta_h = g.loc[g["dH"] < 0, "dH"].sum()
        g["peso_caida_bruta_mujeres_pct"] = np.where(g["dM"] < 0, g["dM"] / bruta_m * 100.0, 0.0) if bruta_m < 0 else 0.0
        g["peso_caida_bruta_hombres_pct"] = np.where(g["dH"] < 0, g["dH"] / bruta_h * 100.0, 0.0) if bruta_h < 0 else 0.0

        annual_rows.append(g)
        decomp_year_rows.append(
            {
                "ano": ano,
                "M0": M0_tot,
                "M1": M1_tot,
                "dM": dM_tot,
                "H0": H0_tot,
                "H1": H1_tot,
                "dH": dH_tot,
                "T0": T0_tot,
                "T1": T1_tot,
                "dT": dT_tot,
                "g_M_pct": g_M,
                "g_H_pct": g_H,
                "g_T_pct": g_T,
                "diff_gM_gH_pct": lhs_g,
                "efecto_composicion_pct": float(g["comp_i_pct"].sum()),
                "efecto_intrasectorial_pct": float(g["intra_i_pct"].sum()),
                "error_identidad_g": err_g,
                "cuota_m0_pct": s0 * 100.0,
                "cuota_m1_pct": s1 * 100.0,
                "delta_cuota_pp": delta_s_pp,
                "suma_aport_cuota_pp": float(g["aport_cuota_pp"].sum()),
                "error_identidad_cuota_pp": err_s_pp,
            }
        )

    df_ann = pd.concat(annual_rows, ignore_index=True)
    df_dec = pd.DataFrame(decomp_year_rows)
    print(
        f"  [OK identidades {tag}] Máx. error g_M-g_H = {df_dec['error_identidad_g'].max():.2e} | "
        f"Máx. error Δcuota (pp) = {df_dec['error_identidad_cuota_pp'].max():.2e}"
    )

    # Tabla media 2012-2025 por sector
    mean_sec = (
        df_ann.groupby(id_cols, as_index=False)
        .agg(
            afiliados_medios=("T_anual", "mean"),
            mujeres_medias=("M_anual", "mean"),
            hombres_medios=("H_anual", "mean"),
            feminizacion_pct=("feminizacion_pct", "mean"),
            var_pct_total=("g_Ti_pct", "mean"),
            var_pct_mujeres=("g_Mi_pct", "mean"),
            var_pct_hombres=("g_Hi_pct", "mean"),
            var_abs_total=("dT", "mean"),
            var_abs_mujeres=("dM", "mean"),
            var_abs_hombres=("dH", "mean"),
            efecto_composicion_pct=("comp_i_pct", "mean"),
            efecto_intrasectorial_pct=("intra_i_pct", "mean"),
            efecto_total_diff_pct=("total_diff_i_pct", "mean"),
            aport_cuota_pp=("aport_cuota_pp", "mean"),
        )
    )
    tot_dM_mean = mean_sec["var_abs_mujeres"].sum()
    tot_dH_mean = mean_sec["var_abs_hombres"].sum()
    bruta_m_mean = mean_sec.loc[mean_sec["var_abs_mujeres"] < 0, "var_abs_mujeres"].sum()
    bruta_h_mean = mean_sec.loc[mean_sec["var_abs_hombres"] < 0, "var_abs_hombres"].sum()

    mean_sec["peso_var_neta_mujeres_pct"] = mean_sec["var_abs_mujeres"] / tot_dM_mean * 100.0
    mean_sec["peso_var_neta_hombres_pct"] = mean_sec["var_abs_hombres"] / tot_dH_mean * 100.0
    mean_sec["peso_caida_bruta_mujeres_pct"] = np.where(
        mean_sec["var_abs_mujeres"] < 0, mean_sec["var_abs_mujeres"] / bruta_m_mean * 100.0, 0.0
    )
    mean_sec["peso_caida_bruta_hombres_pct"] = np.where(
        mean_sec["var_abs_hombres"] < 0, mean_sec["var_abs_hombres"] / bruta_h_mean * 100.0, 0.0
    )
    mean_sec = mean_sec.sort_values("aport_cuota_pp", ascending=True).reset_index(drop=True)

    return df_ann, df_dec, mean_sec


def run_parte2() -> dict[str, pd.DataFrame]:
    print("\n=== PARTE 2: Efecto verano (jun->ago) y recuperación (ago->sep) por sector CNAE-09 ===")
    df_sec = pd.read_parquet(CLEAN_DIR / "afiliados_cnae_seccion.parquet")
    df_2d = pd.read_parquet(CLEAN_DIR / "afiliados_cnae_2dig.parquet")

    # 1-6. Secciones CNAE-09: junio -> agosto
    ann_sec_ja, dec_sec_ja, mean_sec_ja = compute_sector_transition(df_sec, 6, 8, "Secciones jun->ago", has_parent_section=False)
    save_table(ann_sec_ja, "p2_secciones_jun_ago_anual.csv")
    save_table(dec_sec_ja, "p2_descomposicion_gM_gH_y_cuota_anual_jun_ago.csv")
    save_table(mean_sec_ja, "p2_secciones_jun_ago_media_2012_2025.csv")

    # 7. Divisiones CNAE-09 a 2 dígitos: junio -> agosto
    ann_2d_ja, dec_2d_ja, mean_2d_ja = compute_sector_transition(df_2d, 6, 8, "Divisiones 2d jun->ago", has_parent_section=True)
    save_table(ann_2d_ja, "p2_divisiones_2dig_jun_ago_anual.csv")
    save_table(mean_2d_ja, "p2_divisiones_2dig_jun_ago_media_2012_2025.csv")

    # Selección punto 7: Sección P (Educación) + las 3 secciones con más peso (tanto en empleo total RG como en la caída femenina / impacto verano)
    top3_empleo = mean_sec_ja.sort_values("afiliados_medios", ascending=False)["cnae_cod"].head(3).tolist()
    top3_caida_m = (
        mean_sec_ja[mean_sec_ja["cnae_cod"] != "P"].sort_values("var_abs_mujeres", ascending=True)["cnae_cod"].head(3).tolist()
    )
    foco_secs = list(dict.fromkeys(["P"] + top3_caida_m + top3_empleo))
    print(f"  [Punto 7 - 2 dígitos] P + Top 3 caída mujeres {top3_caida_m} + Top 3 empleo total {top3_empleo} -> secciones foco: {foco_secs}")
    foco_2d = mean_2d_ja[mean_2d_ja["seccion_cnae"].isin(foco_secs)].copy()
    foco_2d["seccion_nombre"] = foco_2d["seccion_cnae"].map(CNAE_SECTION_SHORT)
    foco_2d = foco_2d.sort_values(["seccion_cnae", "var_abs_mujeres"]).reset_index(drop=True)
    save_table(foco_2d, "p2_foco_2dig_educacion_y_top_secciones.csv")

    # 8. Recuperación: septiembre frente a agosto (08 -> 09)
    ann_sec_as, dec_sec_as, mean_sec_as = compute_sector_transition(df_sec, 8, 9, "Secciones ago->sep", has_parent_section=False)
    save_table(ann_sec_as, "p2_secciones_ago_sep_anual.csv")
    save_table(dec_sec_as, "p2_descomposicion_gM_gH_y_cuota_anual_ago_sep.csv")
    save_table(mean_sec_as, "p2_secciones_ago_sep_media_2012_2025.csv")

    _, _, mean_2d_as = compute_sector_transition(df_2d, 8, 9, "Divisiones 2d ago->sep", has_parent_section=True)
    save_table(mean_2d_as, "p2_divisiones_2dig_ago_sep_media_2012_2025.csv")

    # Auxiliar: qué ocurre en verano con S.E. Agrario y S.E. Empleados de Hogar (fuera del RG estricto de CNAE)
    df1 = pd.read_parquet(CLEAN_DIR / "afiliados_ccaa_regimen.parquet")
    esp_reg = df1[(df1["ccaa"] == "España") & (df1["es_asalariado"])].copy()
    esp_reg["ano"] = esp_reg["fecha"].str.slice(0, 4).astype(int)
    esp_reg["mes"] = esp_reg["fecha"].str.slice(5, 7).astype(int)
    piv_r = esp_reg.pivot_table(index=["ano", "regimen", " sexo".strip()], columns="mes", values="afiliados").reset_index()
    piv_r["d_jun_ago"] = piv_r[8] - piv_r[6]
    piv_r["pct_jun_ago"] = (piv_r[8] - piv_r[6]) / piv_r[6] * 100.0
    res_reg = (
        piv_r.groupby(["regimen", "sexo"], as_index=False)
        .agg(jun_medio=(6, "mean"), ago_medio=(8, "mean"), var_abs_jun_ago=("d_jun_ago", "mean"), var_pct_jun_ago=("pct_jun_ago", "mean"))
    )
    save_table(res_reg, "p2_aux_regimenes_asalariados_verano.csv")

    print(
        f"  [Resumen P2 media 2012-2025 jun->ago] g_M={dec_sec_ja['g_M_pct'].mean():.2f}%, g_H={dec_sec_ja['g_H_pct'].mean():.2f}%, "
        f"g_M-g_H={dec_sec_ja['diff_gM_gH_pct'].mean():.2f} pp (composición={dec_sec_ja['efecto_composicion_pct'].mean():.2f} pp, "
        f"intrasectorial={dec_sec_ja['efecto_intrasectorial_pct'].mean():.2f} pp) | Δcuota={dec_sec_ja['delta_cuota_pp'].mean():.2f} pp"
    )
    return {
        "ann_sec_ja": ann_sec_ja,
        "dec_sec_ja": dec_sec_ja,
        "mean_sec_ja": mean_sec_ja,
        "mean_2d_ja": mean_2d_ja,
        "foco_2d": foco_2d,
        "dec_sec_as": dec_sec_as,
        "mean_sec_as": mean_sec_as,
    }


# ===========================================================================
# PARTE 3: Fijos discontinuos y reforma laboral de 2022
# ===========================================================================
CONTRACT_GROUP_4 = {
    "Indefinido tiempo completo": "Indefinido T. Completo",
    "Indefinido tiempo parcial": "Indefinido T. Parcial",
    "Fijo discontinuo": "Fijo discontinuo",
    "Temporal tiempo completo": "Temporal",
    "Temporal tiempo parcial": "Temporal",
    "Formación y prácticas": "Temporal",
    "Otros (funcionarios RG y asimilados)": "Otros (funcionarios RG/asim.)",
}


def run_parte3() -> dict[str, pd.DataFrame]:
    print("\n=== PARTE 3: Contratos fijos discontinuos y demandantes con relación laboral (SEPE) ===")
    df4a = pd.read_parquet(CLEAN_DIR / "afiliados_contrato_cnae_seccion.parquet")
    df_sepe = pd.read_parquet(CLEAN_DIR / "sepe_demandantes_rel_laboral.parquet")
    df_bajas = pd.read_parquet(CLEAN_DIR / "aux_bajas_rg_causa.parquet")
    df_ertes = pd.read_parquet(CLEAN_DIR / "aux_ertes_contrato_sexo.parquet")

    # 1. Serie mensual nacional RG por tipo de contrato agrupado y sexo
    nac4 = df4a[(df4a["cnae_cod"] == "TOTAL") & (df4a["tipo_contrato"] != "TOTAL")].copy()
    nac4["grupo_contrato"] = nac4["tipo_contrato"].map(CONTRACT_GROUP_4)
    m_cont = (
        nac4.groupby(["fecha", "grupo_contrato", "sexo"], as_index=False)["afiliados"]
        .sum()
        .sort_values(["fecha", "grupo_contrato", "sexo"])
    )
    m_cont["ano"] = m_cont["fecha"].str.slice(0, 4).astype(int)
    m_cont["mes"] = m_cont["fecha"].str.slice(5, 7).astype(int)
    save_table(m_cont, "p3_contrato_mensual_nacional_sexo.csv")

    # Caída junio -> agosto por tipo de contrato y sexo, cada año 2012-2025
    piv_c = m_cont.pivot_table(index=["ano", "grupo_contrato", "sexo"], columns="mes", values="afiliados").reset_index()
    piv_c["jun"] = piv_c[6]
    piv_c["ago"] = piv_c[8]
    piv_c["sep"] = piv_c[9]
    piv_c["var_abs_jun_ago"] = piv_c["ago"] - piv_c["jun"]
    piv_c["var_pct_jun_ago"] = np.where(piv_c["jun"] > 0, (piv_c["ago"] - piv_c["jun"]) / piv_c["jun"] * 100.0, 0.0)
    piv_c["var_abs_ago_sep"] = piv_c["sep"] - piv_c["ago"]
    piv_c["etapa"] = np.where(piv_c["ano"] <= 2021, "2012-2021 (Pre-reforma)", "2022-2025 (Post-reforma)")
    cols_c = ["ano", "etapa", "grupo_contrato", "sexo", "jun", "ago", "sep", "var_abs_jun_ago", "var_pct_jun_ago", "var_abs_ago_sep"]
    save_table(piv_c[cols_c], "p3_contrato_caida_verano_anual.csv")

    res_cont_etapa = (
        piv_c.groupby(["etapa", "sexo", "grupo_contrato"], as_index=False)
        .agg(
            jun_medio=("jun", "mean"),
            ago_medio=("ago", "mean"),
            var_abs_jun_ago_media=("var_abs_jun_ago", "mean"),
            var_pct_jun_ago_media=("var_pct_jun_ago", "mean"),
            var_abs_ago_sep_media=("var_abs_ago_sep", "mean"),
        )
    )
    save_table(res_cont_etapa, "p3_contrato_caida_verano_pre_vs_post.csv")

    # 2. Comparación de variaciones mensuales y variaciones jun->ago: Afiliación vs SEPE CON RELAC. LABORAL
    # (NUNCA comparamos niveles entre afiliación media en alta y demandantes a fin de mes; solo variaciones Δ)
    df1 = pd.read_parquet(CLEAN_DIR / "afiliados_ccaa_regimen.parquet")
    asal_nac = (
        df1[(df1["ccaa"] == "España") & (df1["es_asalariado"])]
        .groupby(["fecha", "sexo"], as_index=False)["afiliados"]
        .sum()
        .rename(columns={"afiliados": "afiliados_asalariados"})
    )
    rg_nac = (
        nac4.groupby(["fecha", "sexo"], as_index=False)["afiliados"]
        .sum()
        .rename(columns={"afiliados": "afiliados_rg"})
    )
    fd_nac = (
        m_cont[m_cont["grupo_contrato"] == "Fijo discontinuo"][["fecha", "sexo", "afiliados"]]
        .rename(columns={"afiliados": "afiliados_rg_fijo_disc"})
    )
    temp_nac = (
        m_cont[m_cont["grupo_contrato"] == "Temporal"][["fecha", "sexo", "afiliados"]]
        .rename(columns={"afiliados": "afiliados_rg_temporal"})
    )
    sepe_nac = (
        df_sepe[df_sepe["nivel"] == "nacional"][["fecha", "sexo", "demandantes_rel_laboral", "parados_registrados"]]
        .copy()
    )
    ertes_nac = (
        df_ertes.groupby(["fecha", "sexo"], as_index=False)["afiliados_erte"].sum()
    )

    comp_m = (
        asal_nac.merge(rg_nac, on=["fecha", "sexo"])
        .merge(fd_nac, on=["fecha", "sexo"])
        .merge(temp_nac, on=["fecha", "sexo"])
        .merge(sepe_nac, on=["fecha", "sexo"])
        .merge(ertes_nac, on=["fecha", "sexo"], how="left")
        .sort_values(["sexo", "fecha"])
        .reset_index(drop=True)
    )
    for col in ["afiliados_asalariados", "afiliados_rg", "afiliados_rg_fijo_disc", "afiliados_rg_temporal", "demandantes_rel_laboral", "parados_registrados"]:
        comp_m[f"d1m_{col}"] = comp_m.groupby("sexo")[col].diff()

    comp_m["ano"] = comp_m["fecha"].str.slice(0, 4).astype(int)
    comp_m["mes"] = comp_m["fecha"].str.slice(5, 7).astype(int)
    save_table(comp_m, "p3_series_y_variaciones_mensuales_afiliacion_sepe.csv")

    # Variación estival junio -> agosto año a año (2012..2025) de afiliación vs inactivos SEPE
    c_jun = comp_m[comp_m["mes"] == 6].set_index(["ano", "sexo"])
    c_ago = comp_m[comp_m["mes"] == 8].set_index(["ano", "sexo"])
    c_sep = comp_m[comp_m["mes"] == 9].set_index(["ano", "sexo"])

    ver_rows = []
    for idx in c_jun.index:
        ano, sexo = idx
        ver_rows.append(
            {
                "ano": ano,
                "etapa": "2012-2021 (Pre-reforma)" if ano <= 2021 else "2022-2025 (Post-reforma)",
                "sexo": sexo,
                "d_jun_ago_asalariados": c_ago.loc[idx, "afiliados_asalariados"] - c_jun.loc[idx, "afiliados_asalariados"],
                "pct_jun_ago_asalariados": (c_ago.loc[idx, "afiliados_asalariados"] - c_jun.loc[idx, "afiliados_asalariados"]) / c_jun.loc[idx, "afiliados_asalariados"] * 100.0,
                "d_jun_ago_rg_total": c_ago.loc[idx, "afiliados_rg"] - c_jun.loc[idx, "afiliados_rg"],
                "pct_jun_ago_rg_total": (c_ago.loc[idx, "afiliados_rg"] - c_jun.loc[idx, "afiliados_rg"]) / c_jun.loc[idx, "afiliados_rg"] * 100.0,
                "d_jun_ago_rg_fijo_disc": c_ago.loc[idx, "afiliados_rg_fijo_disc"] - c_jun.loc[idx, "afiliados_rg_fijo_disc"],
                "d_jun_ago_rg_temporal": c_ago.loc[idx, "afiliados_rg_temporal"] - c_jun.loc[idx, "afiliados_rg_temporal"],
                "d_jun_ago_sepe_rel_laboral": c_ago.loc[idx, "demandantes_rel_laboral"] - c_jun.loc[idx, "demandantes_rel_laboral"],
                "d_jun_ago_sepe_parados": c_ago.loc[idx, "parados_registrados"] - c_jun.loc[idx, "parados_registrados"],
                "d_jun_ago_ertes": (c_ago.loc[idx, "afiliados_erte"] - c_jun.loc[idx, "afiliados_erte"]) if pd.notna(c_ago.loc[idx, "afiliados_erte"]) and pd.notna(c_jun.loc[idx, "afiliados_erte"]) else np.nan,
                "d_ago_sep_asalariados": c_sep.loc[idx, "afiliados_asalariados"] - c_ago.loc[idx, "afiliados_asalariados"],
                "d_ago_sep_rg_fijo_disc": c_sep.loc[idx, "afiliados_rg_fijo_disc"] - c_ago.loc[idx, "afiliados_rg_fijo_disc"],
                "d_ago_sep_sepe_rel_laboral": c_sep.loc[idx, "demandantes_rel_laboral"] - c_ago.loc[idx, "demandantes_rel_laboral"],
            }
        )
    df_ver_sepe = pd.DataFrame(ver_rows).sort_values(["ano", "sexo"]).reset_index(drop=True)
    save_table(df_ver_sepe, "p3_verano_afiliacion_vs_sepe_anual.csv")

    # Bajas medias RG código 93 (fin contrato temporal) vs código 94 (pase a inactividad fijos discontinuos) en jun+jul
    b_sub = df_bajas[df_bajas["causa_baja"].str.startswith(("93 ", "94 "))].copy()
    b_sub["ano"] = b_sub["fecha"].str.slice(0, 4).astype(int)
    b_sub["mes"] = b_sub["fecha"].str.slice(5, 7).astype(int)
    b_ver = (
        b_sub[b_sub["mes"].isin([6, 7, 8])]
        .groupby(["ano", "causa_baja"], as_index=False)["bajas_total"]
        .sum()
        .rename(columns={"bajas_total": "suma_bajas_medias_jun_jul_ago"})
    )
    save_table(b_ver, "p3_aux_bajas_cod93_vs_cod94_verano.csv")

    # 3. Comparación de amplitud de caída de verano 2012-2021 (y 2012-2019 sin COVID) frente a 2022-2025 por sexo y sector
    sec4 = df4a[(df4a["cnae_cod"] != "TOTAL") & (df4a["tipo_contrato"] != "TOTAL")].copy()
    sec4["grupo_contrato"] = sec4["tipo_contrato"].map(CONTRACT_GROUP_4)
    sec4["ano"] = sec4["fecha"].str.slice(0, 4).astype(int)
    sec4["mes"] = sec4["fecha"].str.slice(5, 7).astype(int)

    # Total por sección y sexo + desglose contrato dentro de cada sección
    sec_tot = (
        sec4.groupby(["ano", "mes", "cnae_cod", "cnae", "sexo"], as_index=False)["afiliados"].sum()
    )
    p_s = sec_tot.pivot_table(index=["ano", "cnae_cod", "cnae", "sexo"], columns="mes", values="afiliados").reset_index()
    p_s["var_abs_jun_ago"] = p_s[8] - p_s[6]
    p_s["var_pct_jun_ago"] = np.where(p_s[6] > 0, (p_s[8] - p_s[6]) / p_s[6] * 100.0, 0.0)

    # Añadir cuánto de esa variación en cada sección sale de Fijo discontinuo vs Temporal
    sec_cg = (
        sec4[sec4["grupo_contrato"].isin(["Fijo discontinuo", "Temporal"])]
        .pivot_table(index=["ano", "cnae_cod", "sexo", "grupo_contrato"], columns="mes", values="afiliados", aggfunc="sum")
        .reset_index()
    )
    sec_cg["d_ja"] = sec_cg[8] - sec_cg[6]
    cg_piv = sec_cg.pivot(index=["ano", "cnae_cod", "sexo"], columns="grupo_contrato", values="d_ja").reset_index()
    cg_piv = cg_piv.rename(columns={"Fijo discontinuo": "d_ja_fijo_disc", "Temporal": "d_ja_temporal"})
    p_s = p_s.merge(cg_piv, on=["ano", "cnae_cod", "sexo"], how="left")

    def summarize_period(df_in: pd.DataFrame, y0: int, y1: int, label: str) -> pd.DataFrame:
        sub = df_in[(df_in["ano"] >= y0) & (df_in["ano"] <= y1)]
        out = (
            sub.groupby(["cnae_cod", "cnae", "sexo"], as_index=False)
            .agg(
                jun_medio=(6, "mean"),
                ago_medio=(8, "mean"),
                var_abs_jun_ago=("var_abs_jun_ago", "mean"),
                var_pct_jun_ago=("var_pct_jun_ago", "mean"),
                var_abs_fijo_disc=("d_ja_fijo_disc", "mean"),
                var_abs_temporal=("d_ja_temporal", "mean"),
            )
        )
        out["periodo"] = label
        return out

    pre_all = summarize_period(p_s, 2012, 2021, "2012-2021")
    pre_nocovid = summarize_period(p_s, 2012, 2019, "2012-2019 (sin COVID)")
    post_ref = summarize_period(p_s, 2022, 2025, "2022-2025")
    comp_sec_ref = pd.concat([pre_all, pre_nocovid, post_ref], ignore_index=True)
    save_table(comp_sec_ref, "p3_comparacion_pre_post_reforma_sectores.csv")

    # 4. Cruce sectorial de subida de inactivos SEPE (CON RELAC. LABORAL, jun->ago 2022-2025) con feminización del sector
    sepe_sec = df_sepe[(df_sepe["nivel"] == "cnae_seccion") & (df_sepe["cnae_cod"] != "SIN_EMPLEO")].copy()
    sepe_sec["ano"] = sepe_sec["fecha"].str.slice(0, 4).astype(int)
    sepe_sec["mes"] = sepe_sec["fecha"].str.slice(5, 7).astype(int)
    sepe_post = sepe_sec[(sepe_sec["ano"] >= 2022) & (sepe_sec["ano"] <= 2025)]

    sp_piv = sepe_post.pivot_table(
        index=["ano", "cnae_cod", "cnae", "sexo"], columns="mes", values="demandantes_rel_laboral"
    ).reset_index()
    sp_piv["d_sepe_jun_ago"] = sp_piv[8] - sp_piv[6]

    sp_sex = (
        sp_piv.groupby(["cnae_cod", "cnae", "sexo"], as_index=False)["d_sepe_jun_ago"]
        .mean()
        .pivot(index=["cnae_cod", "cnae"], columns="sexo", values="d_sepe_jun_ago")
        .reset_index()
        .rename(columns={"Mujeres": "subida_sepe_rel_lab_mujeres", "Hombres": "subida_sepe_rel_lab_hombres"})
    )
    sp_sex["subida_sepe_rel_lab_total"] = sp_sex["subida_sepe_rel_lab_mujeres"] + sp_sex["subida_sepe_rel_lab_hombres"]

    # Unir con afiliación RG media 2022-2025, feminización y caída de fijos discontinuos RG 2022-2025
    rg_post = p_s[(p_s["ano"] >= 2022) & (p_s["ano"] <= 2025)].copy()
    rg_post_tot = (
        rg_post.groupby(["cnae_cod", "sexo"], as_index=False)
        .agg(jun_rg=(6, "mean"), d_rg=("var_abs_jun_ago", "mean"), d_fd=("d_ja_fijo_disc", "mean"))
    )
    rg_w = rg_post_tot.pivot(index="cnae_cod", columns="sexo", values=["jun_rg", "d_rg", "d_fd"])
    rg_w.columns = [f"{a}_{b.lower()}" for a, b in rg_w.columns]
    rg_w = rg_w.reset_index()
    rg_w["jun_rg_total"] = rg_w["jun_rg_mujeres"] + rg_w["jun_rg_hombres"]
    rg_w["feminizacion_2022_2025_pct"] = rg_w["jun_rg_mujeres"] / rg_w["jun_rg_total"] * 100.0
    rg_w["caida_rg_total_jun_ago"] = rg_w["d_rg_mujeres"] + rg_w["d_rg_hombres"]
    rg_w["caida_fd_total_jun_ago"] = rg_w["d_fd_mujeres"] + rg_w["d_fd_hombres"]

    cruce_sepe = sp_sex.merge(rg_w, on="cnae_cod")
    cruce_sepe["subida_sepe_pct_sobre_afiliados_jun"] = (
        cruce_sepe["subida_sepe_rel_lab_total"] / cruce_sepe["jun_rg_total"] * 100.0
    )
    cruce_sepe["subida_sepe_muj_pct_sobre_afiliadas_jun"] = (
        cruce_sepe["subida_sepe_rel_lab_mujeres"] / cruce_sepe["jun_rg_mujeres"] * 100.0
    )
    cruce_sepe = cruce_sepe.sort_values("subida_sepe_rel_lab_total", ascending=False).reset_index(drop=True)
    save_table(cruce_sepe, "p3_sepe_inactivos_sectores_feminizacion_2022_2025.csv")

    post_m = df_ver_sepe[(df_ver_sepe["ano"] >= 2022) & (df_ver_sepe["sexo"] == "Mujeres")]
    post_h = df_ver_sepe[(df_ver_sepe["ano"] >= 2022) & (df_ver_sepe["sexo"] == "Hombres")]
    print(
        f"  [Resumen P3 2022-2025 jun->ago] Mujeres: ΔAsalariadas={post_m['d_jun_ago_asalariados'].mean():,.0f}, "
        f"ΔFD_alta={post_m['d_jun_ago_rg_fijo_disc'].mean():,.0f}, ΔSEPE_rel_lab=+{post_m['d_jun_ago_sepe_rel_laboral'].mean():,.0f} | "
        f"Hombres: ΔAsalariados={post_h['d_jun_ago_asalariados'].mean():,.0f}, "
        f"ΔFD_alta={post_h['d_jun_ago_rg_fijo_disc'].mean():,.0f}, ΔSEPE_rel_lab=+{post_h['d_jun_ago_sepe_rel_laboral'].mean():,.0f}"
    )

    return {
        "m_cont": m_cont,
        "res_cont_etapa": res_cont_etapa,
        "comp_m": comp_m,
        "ver_sepe": df_ver_sepe,
        "comp_sec_ref": comp_sec_ref,
        "cruce_sepe": cruce_sepe,
    }


# ===========================================================================
# PARTE 4: Educación pública frente a privada (oct-2013 a dic-2025)
# ===========================================================================
DIVISIONES_P4 = {
    "85": "85. Educación",
    "56": "56. Servicios de comidas y bebidas",
    "88": "88. Servicios sociales sin alojamiento",
    "93": "93. Act. deportivas, recreativas y de entretenimiento",
    "86": "86. Actividades sanitarias",
}


def run_parte4() -> dict[str, pd.DataFrame]:
    """Separa el empleo de cada división en público (tabla 14m09) y privado (Régimen General − público).

    La tabla de empleo público no tiene desglose por sexo: lo público/privado se mide para ambos
    sexos juntos. La enseñanza concertada es privada (el empleador es el titular del centro).
    """
    print("\n=== PARTE 4: Empleo público y privado por división (foco en 85. Educación) ===")
    pub = pd.read_parquet(CLEAN_DIR / "afiliados_empleo_publico_cnae.parquet")
    rg = pd.read_parquet(CLEAN_DIR / "afiliados_cnae_2dig.parquet")
    rg = rg[rg["cnae_cod"].isin(DIVISIONES_P4)]
    rg = rg.pivot_table(index=["fecha", "cnae_cod"], columns="sexo", values="afiliados", aggfunc="sum").reset_index()
    rg = rg.rename(columns={"Mujeres": "mujeres_rg", "Hombres": "hombres_rg"})
    rg["total_rg"] = rg["mujeres_rg"] + rg["hombres_rg"]

    pw = pub[pub["cnae_cod"].isin(DIVISIONES_P4)].pivot_table(
        index=["fecha", "cnae_cod"], columns="ambito", values="afiliados", aggfunc="sum").reset_index()
    pw = pw.rename(columns={"Total": "publico", "Autonómico": "publico_autonomico",
                            "Estatal": "publico_estatal", "Local": "publico_local"})
    m = pw.merge(rg, on=["fecha", "cnae_cod"], how="inner")
    m["privado"] = m["total_rg"] - m["publico"]
    m["pct_publico"] = m["publico"] / m["total_rg"] * 100.0
    m["cnae"] = m["cnae_cod"].map(DIVISIONES_P4)
    m["ano"] = m["fecha"].str.slice(0, 4).astype(int)
    m["mes"] = m["fecha"].str.slice(5, 7).astype(int)
    if (m["privado"] < 0).any():
        raise ValueError("[Parte 4] El empleo público supera al total del Régimen General en alguna división")
    save_table(m.sort_values(["cnae_cod", "fecha"]), "p4_publica_privada_mensual.csv")

    # Variación de verano (junio -> agosto) y septiembre (agosto -> septiembre), año a año, desde 2014.
    cols = ["publico", "publico_autonomico", "publico_estatal", "publico_local", "privado",
            "total_rg", "mujeres_rg", "hombres_rg"]
    filas = []
    for (cod, ano), g in m[m["ano"] >= 2014].groupby(["cnae_cod", "ano"]):
        g = g.set_index("mes")
        if not {6, 8, 9}.issubset(g.index):
            continue
        f = {"cnae_cod": cod, "cnae": DIVISIONES_P4[cod], "ano": ano,
             "etapa": "2022-2025 (Post-reforma)" if ano >= 2022 else "2014-2021 (Pre-reforma)",
             "pct_publico_jun": g.loc[6, "pct_publico"]}
        for c in cols:
            f[f"{c}_jun"] = g.loc[6, c]
            f[f"d_jun_ago_{c}"] = g.loc[8, c] - g.loc[6, c]
            f[f"pct_jun_ago_{c}"] = (g.loc[8, c] / g.loc[6, c] - 1) * 100.0 if g.loc[6, c] else np.nan
            f[f"d_ago_sep_{c}"] = g.loc[9, c] - g.loc[8, c]
        # Comprobación: público + privado = total del Régimen General.
        err = abs(f["d_jun_ago_publico"] + f["d_jun_ago_privado"] - f["d_jun_ago_total_rg"])
        if err > TOL * 1e6:
            raise ValueError(f"[Parte 4] Descuadre público+privado en {cod} {ano}: {err}")
        f["peso_publico_en_caida_pct"] = f["d_jun_ago_publico"] / f["d_jun_ago_total_rg"] * 100.0
        filas.append(f)
    anual = pd.DataFrame(filas)
    save_table(anual, "p4_publica_privada_verano_anual.csv")

    # Medias por periodo
    def medias(df: pd.DataFrame, etiqueta: str) -> pd.DataFrame:
        num = df.drop(columns=["cnae", "etapa", "ano"]).groupby("cnae_cod").mean().reset_index()
        num["cnae"] = num["cnae_cod"].map(DIVISIONES_P4)
        num["periodo"] = etiqueta
        # Porcentajes recalculados sobre las medias (no media de porcentajes)
        for c in cols:
            num[f"pct_jun_ago_{c}"] = num[f"d_jun_ago_{c}"] / num[f"{c}_jun"] * 100.0
        num["peso_publico_en_caida_pct"] = num["d_jun_ago_publico"] / num["d_jun_ago_total_rg"] * 100.0
        return num

    resumen = pd.concat([
        medias(anual[(anual["ano"] >= 2014) & (anual["ano"] <= 2019)], "2014-2019"),
        medias(anual[(anual["ano"] >= 2022)], "2022-2025"),
        medias(anual, "2014-2025"),
    ], ignore_index=True)
    save_table(resumen, "p4_publica_privada_verano_medias.csv")

    e = resumen[(resumen["cnae_cod"] == "85") & (resumen["periodo"] == "2022-2025")].iloc[0]
    print(f"  85. Educación 2022-2025, junio→agosto: público {e['d_jun_ago_publico']:+,.0f} "
          f"({e['pct_jun_ago_publico']:+.1f} %), privado {e['d_jun_ago_privado']:+,.0f} "
          f"({e['pct_jun_ago_privado']:+.1f} %); peso público en la caída {e['peso_publico_en_caida_pct']:.1f} %")
    return {"mensual": m, "anual": anual, "medias": resumen}


def main() -> None:
    run_parte1()
    run_parte2()
    run_parte3()
    run_parte4()
    print("\n=== Todos los indicadores y tablas intermedias generados en output/tablas/ ===")


if __name__ == "__main__":
    main()
