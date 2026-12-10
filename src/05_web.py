#!/usr/bin/env python3
"""
05_web.py
Genera docs/datos.js (window.DATOS) para la web estática de GitHub Pages
a partir de las tablas de output/tablas/ producidas por 03_indicators.py.

Uso:
  .venv/bin/python src/05_web.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TAB = ROOT / "output" / "tablas"
DOCS = ROOT / "docs"


def r(x, d=2):
    """Redondea y convierte NaN en None (JSON null)."""
    if x is None:
        return None
    try:
        if isinstance(x, float) and math.isnan(x):
            return None
    except TypeError:
        pass
    if pd.isna(x):
        return None
    return round(float(x), d)


def lee(nombre: str) -> pd.DataFrame:
    return pd.read_csv(TAB / nombre, dtype={"ccaa_cod": str, "cnae_cod": str})


def serie_ccaa() -> dict:
    df = lee("p1_serie_mensual_ccaa.csv")
    fechas = sorted(df["fecha"].unique())
    out = {"fechas": fechas, "series": {}, "ma12": {}}
    for ccaa, g in df.groupby("ccaa"):
        g = g.set_index("fecha").reindex(fechas)
        out["series"][ccaa] = [r(v) for v in g["cuota_mujeres_pct"]]
        out["ma12"][ccaa] = [r(v) for v in g["ma12_centrada_pct"]]
    return out


def ranking() -> list:
    rk = lee("p1_ranking_ccaa_2025.csv")
    amp = lee("p1_amplitud_estacional_matriz.csv").set_index("ccaa")
    filas = []
    for _, f in rk.iterrows():
        filas.append({
            "ccaa": f["ccaa"],
            "c2012": r(f["cuota_2012_pct"]),
            "c2025": r(f["cuota_media_anual_pct"]),
            "dif": r(f["dif_espana_media_pp"]),
            "cambio": r(f["cambio_2012_2025_pp"]),
            "amplitud": r(amp.loc[f["ccaa"], "media_2012_2025"]) if f["ccaa"] in amp.index else None,
            "afiliados": int(round(f["afiliados_medios"])),
        })
    return filas


def amplitud() -> dict:
    m = lee("p1_amplitud_estacional_matriz.csv")
    anos = [c for c in m.columns if c.isdigit()]
    m = m.sort_values("media_2012_2025", ascending=False)
    return {
        "anos": anos,
        "filas": [{"ccaa": f["ccaa"], "valores": [r(f[a]) for a in anos],
                   "media": r(f["media_2012_2025"]), "pre": r(f["media_2012_2021"]),
                   "post": r(f["media_2022_2025"])} for _, f in m.iterrows()],
    }


def sectores(nombre: str) -> list:
    s = lee(nombre)
    return [{
        "cod": f["cnae_cod"], "nombre": f["cnae"], "fem": r(f["feminizacion_pct"], 1),
        "pm": r(f["var_pct_mujeres"]), "ph": r(f["var_pct_hombres"]),
        "am": int(round(f["var_abs_mujeres"])), "ah": int(round(f["var_abs_hombres"])),
        "aport": r(f["aport_cuota_pp"], 3), "comp": r(f["efecto_composicion_pct"], 3),
        "intra": r(f["efecto_intrasectorial_pct"], 3),
        "afil": int(round(f["afiliados_medios"])),
    } for _, f in s.iterrows()]


def divisiones() -> list:
    d = lee("p2_divisiones_2dig_jun_ago_media_2012_2025.csv")
    d = d.sort_values("aport_cuota_pp")
    sel = pd.concat([d.head(12), d.tail(4)])
    return [{
        "seccion": f["seccion_cnae"], "nombre": f["cnae"], "fem": r(f["feminizacion_pct"], 1),
        "pm": r(f["var_pct_mujeres"]), "ph": r(f["var_pct_hombres"]),
        "am": int(round(f["var_abs_mujeres"])), "ah": int(round(f["var_abs_hombres"])),
        "aport": r(f["aport_cuota_pp"], 3),
    } for _, f in sel.iterrows()]


def descomposicion(nombre: str) -> list:
    d = lee(nombre)
    return [{
        "ano": int(f["ano"]), "gM": r(f["g_M_pct"]), "gH": r(f["g_H_pct"]),
        "brecha": r(f["diff_gM_gH_pct"]), "comp": r(f["efecto_composicion_pct"]),
        "intra": r(f["efecto_intrasectorial_pct"]), "dcuota": r(f["delta_cuota_pp"], 3),
    } for _, f in d.iterrows()]


def contrato_mensual() -> dict:
    c = lee("p3_contrato_mensual_nacional_sexo.csv")
    fechas = sorted(c["fecha"].unique())
    out = {"fechas": fechas}
    for (grupo, sexo), g in c.groupby(["grupo_contrato", "sexo"]):
        g = g.set_index("fecha").reindex(fechas)
        out[f"{grupo}|{sexo}"] = [r(v, 0) for v in g["afiliados"]]
    return out


def pre_post() -> list:
    p = lee("p3_contrato_caida_verano_pre_vs_post.csv")
    return [{
        "etapa": "2012–2021" if f["etapa"].startswith("2012") else "2022–2025",
        "sexo": f["sexo"], "contrato": f["grupo_contrato"],
        "abs": int(round(f["var_abs_jun_ago_media"])), "pct": r(f["var_pct_jun_ago_media"]),
    } for _, f in p.iterrows()]


def bajas() -> list:
    b = lee("p3_aux_bajas_cod93_vs_cod94_verano.csv")
    b["cod"] = b["causa_baja"].str[:2]
    w = b.pivot(index="ano", columns="cod", values="suma_bajas_medias_jun_jul_ago").reset_index()
    return [{"ano": int(f["ano"]), "c93": int(round(f["93"])), "c94": int(round(f["94"]))}
            for _, f in w.iterrows()]


def sepe_mensual() -> dict:
    s = lee("p3_series_y_variaciones_mensuales_afiliacion_sepe.csv")
    s = s[s["fecha"] >= "2021-06"]
    out = {}
    for sexo, g in s.groupby("sexo"):
        g = g.sort_values("fecha")
        out[sexo] = {
            "fechas": list(g["fecha"]),
            "afil": [r(v, 0) for v in g["d1m_afiliados_asalariados"]],
            "fd": [r(v, 0) for v in g["d1m_afiliados_rg_fijo_disc"]],
            "sepe": [r(v, 0) for v in g["d1m_demandantes_rel_laboral"]],
        }
    return out


def verano_anual() -> list:
    v = lee("p3_verano_afiliacion_vs_sepe_anual.csv")
    return [{
        "ano": int(f["ano"]), "sexo": f["sexo"],
        "pct": r(f["pct_jun_ago_asalariados"]), "afil": r(f["d_jun_ago_asalariados"], 0),
        "fd": r(f["d_jun_ago_rg_fijo_disc"], 0), "temp": r(f["d_jun_ago_rg_temporal"], 0),
        "sepe": r(f["d_jun_ago_sepe_rel_laboral"], 0),
    } for _, f in v.iterrows()]


def sepe_sectores() -> list:
    s = lee("p3_sepe_inactivos_sectores_feminizacion_2022_2025.csv")
    s = s.sort_values("subida_sepe_rel_lab_total", ascending=False)
    return [{
        "cod": f["cnae_cod"], "nombre": f["cnae"], "fem": r(f["feminizacion_2022_2025_pct"], 1),
        "m": int(round(f["subida_sepe_rel_lab_mujeres"])), "h": int(round(f["subida_sepe_rel_lab_hombres"])),
    } for _, f in s.iterrows()]


def main() -> None:
    DOCS.mkdir(exist_ok=True)
    datos = {
        "serie": serie_ccaa(),
        "ranking": ranking(),
        "amplitud": amplitud(),
        "secJunAgo": sectores("p2_secciones_jun_ago_media_2012_2025.csv"),
        "secAgoSep": sectores("p2_secciones_ago_sep_media_2012_2025.csv"),
        "divisiones": divisiones(),
        "descJunAgo": descomposicion("p2_descomposicion_gM_gH_y_cuota_anual_jun_ago.csv"),
        "descAgoSep": descomposicion("p2_descomposicion_gM_gH_y_cuota_anual_ago_sep.csv"),
        "contrato": contrato_mensual(),
        "prePost": pre_post(),
        "bajas": bajas(),
        "sepeMensual": sepe_mensual(),
        "veranoAnual": verano_anual(),
        "sepeSectores": sepe_sectores(),
    }
    js = "/* Generado por src/05_web.py — no editar a mano. */\nwindow.DATOS = " + \
        json.dumps(datos, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (DOCS / "datos.js").write_text(js, encoding="utf-8")
    print(f"docs/datos.js escrito ({len(js) / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
