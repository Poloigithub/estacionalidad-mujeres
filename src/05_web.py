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


def publica_privada() -> dict:
    m = lee("p4_publica_privada_mensual.csv")
    e = m[m["cnae_cod"] == "85"].sort_values("fecha")
    a = lee("p4_publica_privada_verano_anual.csv")
    a = a[a["cnae_cod"] == "85"].sort_values("ano")
    md = lee("p4_publica_privada_verano_medias.csv")
    md = md[md["periodo"] == "2022-2025"]
    orden = ["85", "56", "88", "93", "86"]
    md = md.set_index("cnae_cod").loc[[c for c in orden if c in set(md["cnae_cod"])]].reset_index()
    return {
        "fechas": list(e["fecha"]),
        "publico": [r(v, 0) for v in e["publico"]],
        "privado": [r(v, 0) for v in e["privado"]],
        "anual": [{"ano": int(f["ano"]), "pub": r(f["d_jun_ago_publico"], 0), "priv": r(f["d_jun_ago_privado"], 0),
                   "ppub": r(f["pct_jun_ago_publico"]), "ppriv": r(f["pct_jun_ago_privado"]),
                   "cuota": r(f["pct_publico_jun"], 1)} for _, f in a.iterrows()],
        "divisiones": [{"cod": f["cnae_cod"], "nombre": f["cnae"], "cuota": r(f["pct_publico_jun"], 1),
                        "pub": r(f["d_jun_ago_publico"], 0), "ppub": r(f["pct_jun_ago_publico"], 1),
                        "priv": r(f["d_jun_ago_privado"], 0), "ppriv": r(f["pct_jun_ago_privado"], 1)}
                       for _, f in md.iterrows()],
    }


def miniatura() -> None:
    """Imagen 1200×630 para compartir el enlace (og:image / twitter:image)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager

    familias = {f.name for f in font_manager.fontManager.ttflist}
    fuente = next((f for f in ["Inter", "Arial", "Helvetica Neue"] if f in familias), "DejaVu Sans")
    plt.rcParams.update({"font.family": fuente})
    FONDO, TEXTO, TEXTO2, LINEA = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e2dc"
    MUJ, HOM, VERANO = "#7b3294", "#1f78b4", "#fbe9e1"

    df = lee("p1_serie_mensual_ccaa.csv")
    es = df[df["ccaa"] == "España"].sort_values("fecha").reset_index(drop=True)
    x = range(len(es))
    m = es["cuota_mujeres_pct"]

    fig = plt.figure(figsize=(12, 6.3), dpi=100, facecolor=FONDO)
    fig.text(0.05, 0.895, "AFILIACIÓN ASALARIADA A LA SEGURIDAD SOCIAL · ESPAÑA · 2012–2025",
             fontsize=13, color=MUJ, weight="bold")
    fig.text(0.05, 0.855, "¿Por qué cada verano baja la cuota\nde mujeres en el empleo asalariado?",
             fontsize=33, color=TEXTO, weight="bold", va="top", linespacing=1.15)

    cifras = [("49,20 %", "mujeres en 2025", MUJ), ("−0,65 pp", "caída media cada verano", TEXTO),
              ("−110.825", "mujeres salen de Educación\nentre junio y agosto", MUJ)]
    for i, (num, etq, col) in enumerate(cifras):
        y = 0.56 - i * 0.165
        fig.text(0.05, y, num, fontsize=31, color=col, weight="bold", va="top")
        fig.text(0.05, y - 0.075, etq, fontsize=13, color=TEXTO2, va="top", linespacing=1.2)

    ax = fig.add_axes([0.40, 0.13, 0.49, 0.44], facecolor=FONDO)
    for i, f in enumerate(es["fecha"]):
        if f.endswith("-07"):
            ax.axvspan(i - 0.5, i + 1.5, color=VERANO, lw=0)
    ax.axhline(50, color=TEXTO, lw=1.1, ls=(0, (4, 3)), alpha=0.6)
    ax.plot(x, 100 - m, color=HOM, lw=2.4)
    ax.plot(x, m, color=MUJ, lw=2.4)
    ax.text(len(es) + 1, (100 - m).iloc[-1], "Hombres", color=HOM, fontsize=14, weight="bold", va="center")
    ax.text(len(es) + 1, m.iloc[-1], "Mujeres", color=MUJ, fontsize=14, weight="bold", va="center")
    ax.text(len(es) + 1, 50, "Paridad", color=TEXTO2, fontsize=12, va="center")
    ax.set_xlim(-1, len(es) - 1)
    ax.set_ylim(47.8, 52.2)
    anos = [i for i, f in enumerate(es["fecha"]) if f.endswith("-01") and int(f[:4]) % 2 == 0]
    ax.set_xticks(anos, [es["fecha"][i][:4] for i in anos])
    ax.set_yticks([48, 49, 50, 51, 52], ["48 %", "49 %", "50 %", "51 %", "52 %"])
    ax.tick_params(colors=TEXTO2, labelsize=12, length=0)
    ax.grid(axis="y", color=LINEA, lw=1)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.text(0.40, 0.62, "Cuota de mujeres y de hombres (%) · franjas: julio y agosto",
             fontsize=12.5, color=TEXTO2)
    fig.text(0.05, 0.045, "poloigithub.github.io/estacionalidad-mujeres  ·  @poloi",
             fontsize=12, color=TEXTO2)
    fig.savefig(DOCS / "miniatura.png", facecolor=FONDO)
    plt.close(fig)
    print("docs/miniatura.png escrito")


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
        "publicaPrivada": publica_privada(),
    }
    js = "/* Generado por src/05_web.py — no editar a mano. */\nwindow.DATOS = " + \
        json.dumps(datos, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (DOCS / "datos.js").write_text(js, encoding="utf-8")
    print(f"docs/datos.js escrito ({len(js) / 1024:.0f} KB)")
    miniatura()


if __name__ == "__main__":
    main()
