#!/usr/bin/env python3
"""
04_charts.py
Genera todos los gráficos de las Partes 1, 2 y 3 con matplotlib en PNG (200 dpi) y SVG en output/.
Paleta sobria y accesible, etiquetas y formato numérico en castellano, y fuente citada al pie.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import OUTPUT_DIR, PALETTE, TABLES_DIR

# Configuración tipográfica y estética global sobria
mpl.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 12.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 10.5,
        "axes.edgecolor": "#444444",
        "axes.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.labelsize": 9.5,
        "ytick.labelsize": 9.5,
        "grid.color": "#E2E2E2",
        "grid.linestyle": "-",
        "grid.linewidth": 0.6,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
    }
)

FUENTE_SS = "Fuente: Seguridad Social, afiliación media mensual (2012–2025). Elaboración propia."
FUENTE_SS_RG = "Fuente: Seguridad Social, afiliación media mensual en el Régimen General (CNAE-09, 2012–2025). Elaboración propia."
FUENTE_SS_SEPE = (
    "Fuente: Seguridad Social (afiliación media mensual) y SEPE (estadística mensual de demandantes de empleo con relación laboral). Elaboración propia."
)

MESES_CORTOS_ES = {
    1: "ene",
    2: "feb",
    3: "mar",
    4: "abr",
    5: "may",
    6: "jun",
    7: "jul",
    8: "ago",
    9: "sep",
    10: "oct",
    11: "nov",
    12: "dic",
}


def fmt_es(val: float, dec: int = 1, plus: bool = False) -> str:
    sign = "+" if (plus and val > 0) else ""
    s = f"{val:,.{dec}f}"
    s = s.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{sign}{s}"


def pct_formatter(dec: int = 1) -> mticker.FuncFormatter:
    return mticker.FuncFormatter(lambda x, _: f"{fmt_es(x, dec)} %")


def pp_formatter(dec: int = 1, plus: bool = True) -> mticker.FuncFormatter:
    return mticker.FuncFormatter(lambda x, _: f"{fmt_es(x, dec, plus=plus)} pp")


def es_month_year_formatter() -> mticker.FuncFormatter:
    def _fmt(x, _):
        dt = mdates.num2date(x)
        return f"{MESES_CORTOS_ES[dt.month]}-{str(dt.year)[2:]}"

    return mticker.FuncFormatter(_fmt)


def add_footer(fig: plt.Figure, text: str, y: float = 0.01) -> None:
    fig.text(0.015, y, text, fontsize=8.5, color="#555555", style="italic", ha="left", va="bottom")


def save_fig(fig: plt.Figure, stem: str) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    png_path = OUTPUT_DIR / f"{stem}.png"
    svg_path = OUTPUT_DIR / f"{stem}.svg"
    fig.savefig(png_path, dpi=200, bbox_inches="tight", pad_inches=0.18)
    fig.savefig(svg_path, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    print(f"  [Gráfico] {stem}.png (200 dpi) y {stem}.svg")


# ===========================================================================
# PARTE 1: Gráficos 1 a 4
# ===========================================================================
def plot_p1_espana(piv: pd.DataFrame) -> None:
    esp = piv[piv["ccaa"] == "España"].copy()
    esp["dt"] = pd.to_datetime(esp["fecha"] + "-01")

    fig, ax = plt.subplots(figsize=(11.5, 5.4))

    for yr in range(2012, 2026):
        ax.axvspan(
            pd.Timestamp(f"{yr}-07-01"),
            pd.Timestamp(f"{yr}-08-31"),
            color="#FDE0C5",
            alpha=0.55,
            zorder=1,
            label="Meses de verano (jul–ago)" if yr == 2012 else None,
        )

    ax.plot(
        esp["dt"],
        esp["cuota_mujeres_pct"],
        color=PALETTE["mujeres"],
        linewidth=1.5,
        alpha=0.85,
        zorder=3,
        label="Serie mensual (% mujeres)",
    )
    ax.plot(
        esp["dt"],
        esp["ma12_centrada_pct"],
        color=PALETTE["espana"],
        linewidth=2.5,
        zorder=4,
        label="Media móvil centrada 12 meses",
    )

    agos = esp[esp["mes"] == 8]
    ax.scatter(agos["dt"], agos["cuota_mujeres_pct"], color=PALETTE["acento_verano"], s=18, zorder=5, label="Mínimo estival (agosto)")

    v_ini = esp.iloc[0]["cuota_mujeres_pct"]
    v_fin = esp.iloc[-1]["cuota_mujeres_pct"]
    ax.annotate(
        f"Ene-2012: {fmt_es(v_ini, 2)} %",
        xy=(esp.iloc[0]["dt"], v_ini),
        xytext=(pd.Timestamp("2012-03-01"), 48.03),
        fontsize=9,
        fontweight="bold",
        color=PALETTE["mujeres"],
        arrowprops=dict(arrowstyle="->", color=PALETTE["mujeres"], lw=0.8),
    )
    ax.annotate(
        f"Dic-2025: {fmt_es(v_fin, 2)} %",
        xy=(esp.iloc[-1]["dt"], v_fin),
        xytext=(pd.Timestamp("2023-08-01"), 49.62),
        fontsize=9,
        fontweight="bold",
        color=PALETTE["mujeres"],
        arrowprops=dict(arrowstyle="->", color=PALETTE["mujeres"], lw=0.8),
    )

    ax.axhline(50.0, color="#888888", linestyle="--", linewidth=0.9, zorder=2, label="Paridad (50 %)")
    ax.set_ylim(47.8, 50.2)
    ax.yaxis.set_major_formatter(pct_formatter(1))
    ax.xaxis.set_major_locator(mdates.YearLocator(1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.grid(True, axis="y")
    ax.set_ylabel("% de mujeres asalariadas")
    ax.set_title(
        "% de mujeres sobre el total de afiliados asalariados en España (2012–2025)",
        pad=22,
        loc="left",
    )
    ax.text(
        0.0,
        1.02,
        "Incluye Régimen General, S.E. Agrario, S.E. Empleados de Hogar, Mar (cuenta ajena) y Minería del Carbón. Caídas recurrentes cada julio–agosto.",
        transform=ax.transAxes,
        fontsize=9.5,
        color="#555555",
    )
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CCCCCC", ncol=2, fontsize=9)
    fig.subplots_adjust(bottom=0.14)
    add_footer(fig, FUENTE_SS, y=0.01)
    save_fig(fig, "p1_01_espana_cuota_mujeres")


def plot_p1_pequenos_multiplos(piv: pd.DataFrame, r2025: pd.DataFrame) -> None:
    piv = piv.copy()
    piv["dt"] = pd.to_datetime(piv["fecha"] + "-01")
    esp = piv[piv["ccaa"] == "España"].sort_values("dt")

    order_ccaa = [c for c in r2025["ccaa"].tolist() if c != "España"]

    fig, axes = plt.subplots(4, 5, figsize=(16.5, 11.8), sharex=True, sharey=True)
    axes_flat = axes.flatten()

    for idx, ccaa_name in enumerate(order_ccaa):
        ax = axes_flat[idx]
        sub = piv[piv["ccaa"] == ccaa_name].sort_values("dt")
        m25 = float(r2025.loc[r2025["ccaa"] == ccaa_name, "cuota_media_anual_pct"].iloc[0])

        ax.axhline(50.0, color="#D0D0D0", linestyle=":", linewidth=0.8, zorder=1)
        ax.plot(esp["dt"], esp["cuota_mujeres_pct"], color=PALETTE["gris_fondo"], linewidth=1.0, alpha=0.75, zorder=2)
        color_line = "#B2182B" if ccaa_name == "Cataluña" else PALETTE["mujeres"]
        ax.plot(sub["dt"], sub["cuota_mujeres_pct"], color=color_line, linewidth=1.35, zorder=3)
        ax.plot(sub["dt"], sub["ma12_centrada_pct"], color="#222222", linewidth=1.0, alpha=0.75, linestyle="--", zorder=4)

        ax.set_title(f"{ccaa_name} ({fmt_es(m25, 1)} %)", fontsize=9.8, fontweight="bold", loc="left", pad=4)
        ax.set_ylim(42.0, 54.5)
        ax.grid(True, axis="y", alpha=0.6)
        ax.xaxis.set_major_locator(mdates.YearLocator(4))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("'%y"))
        if idx % 5 == 0:
            ax.yaxis.set_major_formatter(pct_formatter(0))

    ax_leg = axes_flat[19]
    ax_leg.axis("off")
    handles = [
        mpl.lines.Line2D([0], [0], color=PALETTE["mujeres"], lw=1.8, label="CC.AA. (serie mensual)"),
        mpl.lines.Line2D([0], [0], color="#B2182B", lw=1.8, label="Cataluña (referencia)"),
        mpl.lines.Line2D([0], [0], color="#222222", lw=1.2, ls="--", label="CC.AA. (media móvil 12m)"),
        mpl.lines.Line2D([0], [0], color=PALETTE["gris_fondo"], lw=1.4, label="España (fondo gris)"),
        mpl.lines.Line2D([0], [0], color="#B0B0B0", lw=1.0, ls=":", label="Paridad (50 %)"),
    ]
    ax_leg.legend(
        handles=handles,
        loc="upper left",
        bbox_to_anchor=(0.0, 1.02),
        frameon=True,
        facecolor="#FAFAFA",
        edgecolor="#CCCCCC",
        fontsize=8.8,
        title="Leyenda",
        title_fontsize=9.5,
    )
    ax_leg.text(
        0.02,
        0.02,
        "Ordenadas por cuota media en 2025.\nMismo eje Y (42 % – 54,5 %).",
        fontsize=8.3,
        color="#555555",
        transform=ax_leg.transAxes,
    )

    fig.suptitle(
        "Cuota de mujeres asalariadas por comunidad y ciudad autónoma frente a España (2012–2025)",
        fontsize=14,
        fontweight="bold",
        x=0.015,
        ha="left",
        y=0.985,
    )
    fig.text(
        0.015,
        0.952,
        "% de mujeres sobre el total de afiliados asalariados mensuales. Casi todas las comunidades sufren caídas cada verano; Illes Balears presenta el patrón inverso por el turismo.",
        fontsize=10,
        color="#555555",
    )
    fig.subplots_adjust(top=0.91, bottom=0.07, hspace=0.34, wspace=0.14)
    add_footer(fig, FUENTE_SS, y=0.01)
    save_fig(fig, "p1_02_ccaa_pequenos_multiplos")


def plot_p1_ranking_2025(r2025: pd.DataFrame) -> None:
    sub = r2025[r2025["ccaa"] != "España"].sort_values("dif_espana_media_pp", ascending=True).copy()
    esp_val = float(r2025.loc[r2025["ccaa"] == "España", "cuota_media_anual_pct"].iloc[0])

    fig, ax = plt.subplots(figsize=(11.0, 7.2))
    colors = [PALETTE["positivo"] if v >= 0 else PALETTE["negativo"] for v in sub["dif_espana_media_pp"]]
    bars = ax.barh(sub["ccaa"], sub["dif_espana_media_pp"], color=colors, height=0.68, alpha=0.88)
    ax.axvline(0, color="#333333", linewidth=1.0)
    ax.grid(True, axis="x")

    for bar, (_, row) in zip(bars, sub.iterrows()):
        val = row["dif_espana_media_pp"]
        cuota = row["cuota_media_anual_pct"]
        lbl = f" {fmt_es(val, 2, plus=True)} pp ({fmt_es(cuota, 1)} %) "
        if val >= 0:
            ax.text(val + 0.05, bar.get_y() + bar.get_height() / 2, lbl, va="center", ha="left", fontsize=8.8, color="#222222")
        else:
            ax.text(val - 0.05, bar.get_y() + bar.get_height() / 2, lbl, va="center", ha="right", fontsize=8.8, color="#222222")

    ax.set_xlim(-5.1, 6.2)
    ax.xaxis.set_major_formatter(pp_formatter(1, plus=True))
    ax.set_xlabel("Diferencial respecto a la media de España en 2025 (puntos porcentuales)")
    ax.set_title(
        f"Diferencial de cuota de mujeres asalariadas respecto a España en 2025 (España = {fmt_es(esp_val, 2)} %)",
        loc="left",
        pad=20,
    )
    ax.text(
        0.0,
        1.015,
        "Media anual de las 12 cuotas mensuales de 2025. Entre paréntesis, cuota media anual de mujeres en cada territorio.",
        transform=ax.transAxes,
        fontsize=9.5,
        color="#555555",
    )
    fig.subplots_adjust(bottom=0.11)
    add_footer(fig, FUENTE_SS, y=0.01)
    save_fig(fig, "p1_03_ranking_diferencial_ccaa_2025")


def plot_p1_heatmap_amplitud(mat_amp: pd.DataFrame) -> None:
    years = [str(y) if str(y) in mat_amp.columns else y for y in range(2012, 2026)]
    df_h = mat_amp.copy()
    labels_y = [
        f"{r['ccaa']}  (media: {fmt_es(r['media_2012_2025'], 2)} pp)"
        if r["ccaa"] != "España"
        else f"ESPAÑA  (media: {fmt_es(r['media_2012_2025'], 2)} pp)"
        for _, r in df_h.iterrows()
    ]
    data = df_h[years].to_numpy(dtype=float)

    fig, ax = plt.subplots(figsize=(13.0, 8.2))
    im = ax.imshow(data, cmap="YlOrRd", aspect="auto", vmin=0.0, vmax=2.2)

    ax.set_xticks(np.arange(len(years)))
    ax.set_xticklabels([str(y) for y in range(2012, 2026)], fontsize=9.5)
    ax.set_yticks(np.arange(len(labels_y)))
    ax.set_yticklabels(labels_y, fontsize=9.3)

    esp_idx = int(df_h.index[df_h["ccaa"] == "España"][0])
    ax.get_yticklabels()[esp_idx].set_fontweight("bold")
    ax.axhline(esp_idx - 0.5, color="#222222", linewidth=1.4)
    ax.axhline(esp_idx + 0.5, color="#222222", linewidth=1.4)

    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            v = data[i, j]
            txt_color = "white" if v >= 1.35 else "#222222"
            weight = "bold" if i == esp_idx else "normal"
            ax.text(j, i, fmt_es(v, 2), ha="center", va="center", fontsize=8.0, color=txt_color, fontweight=weight)

    for s in ["top", "right", "left", "bottom"]:
        ax.spines[s].set_visible(True)
        ax.spines[s].set_color("#888888")

    cbar = fig.colorbar(im, ax=ax, fraction=0.022, pad=0.02)
    cbar.set_label("Amplitud estacional (pp = máx. anual − mín. jul–ago)", fontsize=9.5)
    cbar.ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: fmt_es(x, 1)))

    ax.set_title(
        "Amplitud estacional de la cuota de mujeres asalariadas por comunidad y año (2012–2025)",
        loc="left",
        pad=22,
    )
    ax.text(
        0.0,
        1.015,
        "Definida como máximo anual de la cuota femenina menos mínimo de julio–agosto (en puntos porcentuales). Ordenadas de mayor a menor media 2012–2025.",
        transform=ax.transAxes,
        fontsize=9.3,
        color="#555555",
    )
    fig.subplots_adjust(bottom=0.09)
    add_footer(fig, FUENTE_SS, y=0.01)
    save_fig(fig, "p1_04_heatmap_amplitud_estacional")


# ===========================================================================
# PARTE 2: Gráficos A, B, C, Descomposición, Aportación Δcuota, 2 dígitos y Sep
# ===========================================================================
def plot_p2_grafico_A(mean_sec: pd.DataFrame) -> None:
    df = mean_sec.copy()
    x = df["feminizacion_pct"].to_numpy()
    y = df["var_pct_total"].to_numpy()
    w = df["afiliados_medios"].to_numpy()

    w_norm = w / w.sum()
    x_bar = np.sum(w_norm * x)
    y_bar = np.sum(w_norm * y)
    slope = np.sum(w_norm * (x - x_bar) * (y - y_bar)) / np.sum(w_norm * (x - x_bar) ** 2)
    intercept = y_bar - slope * x_bar
    y_hat = intercept + slope * x
    ss_tot = np.sum(w_norm * (y - y_bar) ** 2)
    ss_res = np.sum(w_norm * (y - y_hat) ** 2)
    r2_w = 1.0 - ss_res / ss_tot

    mask_no_p = df["cnae_cod"] != "P"
    w2 = w[mask_no_p] / w[mask_no_p].sum()
    xb2 = np.sum(w2 * x[mask_no_p])
    yb2 = np.sum(w2 * y[mask_no_p])
    slope_no_p = np.sum(w2 * (x[mask_no_p] - xb2) * (y[mask_no_p] - yb2)) / np.sum(w2 * (x[mask_no_p] - xb2) ** 2)

    fig, ax = plt.subplots(figsize=(11.8, 7.0))
    ax.axhline(0, color="#555555", linewidth=0.9, linestyle="--", zorder=1)
    ax.axvline(50, color="#BBBBBB", linewidth=0.8, linestyle=":", zorder=1)

    sizes = (w / 1_000.0) * 0.46 + 28.0
    colors = [PALETTE["negativo"] if v < 0 else PALETTE["hombres_alt"] for v in y]
    ax.scatter(x, y, s=sizes, c=colors, alpha=0.72, edgecolors="#222222", linewidth=0.9, zorder=3)

    xx = np.linspace(8, 82, 100)
    ax.plot(
        xx,
        intercept + slope * xx,
        color=PALETTE["mujeres"],
        linewidth=2.0,
        linestyle="-",
        zorder=2,
        label=f"Regresión ponderada WLS ({fmt_es(slope * 10, 2, plus=True)} pp / +10 pp fem.; R² = {fmt_es(r2_w, 2)})",
    )

    # Coordenadas explícitas limpias para evitar cualquier cruce de textos
    label_pos = {
        "P": (63.5, -14.8),
        "Q": (67.5, 6.4),
        "I": (55.5, 5.8),
        "G": (33.5, 3.6),
        "N": (58.2, 2.5),
        "O": (33.0, -3.4),
        "C": (18.5, -5.8),
        "F": (13.8, -3.3),
        "M": (54.5, -3.7),
        "S": (64.8, -2.8),
        "R": (35.5, -5.0),
        "H": (24.2, 1.8),
        "E": (21.2, 5.0),
        "T": (32.5, 9.2),
        "J": (35.2, 1.8),
        "K": (51.0, -1.8),
        "L": (60.2, 1.1),
    }
    for _, r in df.iterrows():
        cod = r["cnae_cod"]
        if cod in label_pos:
            tx, ty = label_pos[cod]
            short_lbl = r["cnae"] if cod in ("P", "Q", "I", "G", "C", "F", "N", "O", "T", "S", "R", "M") else cod
            ax.annotate(
                short_lbl,
                xy=(r["feminizacion_pct"], r["var_pct_total"]),
                xytext=(tx, ty),
                fontsize=8.5,
                fontweight="bold" if cod in ("P", "Q", "I", "N", "O") else "normal",
                color="#222222",
                arrowprops=dict(arrowstyle="-", color="#999999", lw=0.6),
            )

    for ref_af, lbl_af in [(250_000, "250 mil"), (1_000_000, "1,0 M"), (2_000_000, "2,0 M")]:
        ax.scatter([], [], s=(ref_af / 1_000.0) * 0.46 + 28.0, c="#CCCCCC", edgecolors="#444444", label=f"Tamaño burbuja: {lbl_af} afiliados")

    ax.set_xlim(8, 84)
    ax.set_ylim(-20.5, 11.8)
    ax.xaxis.set_major_formatter(pct_formatter(0))
    ax.yaxis.set_major_formatter(pct_formatter(0))
    ax.grid(True)
    ax.set_xlabel("Feminización media del sector (% de mujeres en el sector, media 2012–2025)")
    ax.set_ylabel("Variación media junio → agosto del total del sector (%)")
    ax.set_title("Gráfico A. ¿Los sectores más feminizados caen más en verano? (España, RG, media 2012–2025)", loc="left", pad=22)
    ax.text(
        0.0,
        1.015,
        f"La pendiente negativa la domina P. Educación (−17,4 %, 66,6 % mujeres); excluyendo Educación, Q. Sanidad (+4,3 %, 77,3 % mujeres) invierte la pendiente ({fmt_es(slope_no_p*10, 2, plus=True)} pp/10 pp).",
        transform=ax.transAxes,
        fontsize=9.1,
        color="#555555",
    )
    ax.legend(
        loc="lower left",
        frameon=True,
        facecolor="white",
        edgecolor="#CCCCCC",
        fontsize=8.5,
        ncol=1,
        labelspacing=1.15,
        borderpad=0.8,
    )
    fig.subplots_adjust(bottom=0.12)
    add_footer(fig, FUENTE_SS_RG, y=0.01)
    save_fig(fig, "p2_05_grafico_A_feminizacion_vs_caida")


def plot_p2_grafico_B(mean_sec: pd.DataFrame) -> None:
    df = mean_sec.sort_values("feminizacion_pct", ascending=True).copy()
    y_pos = np.arange(len(df))
    y_labels = [f"{r['cnae']}  [{fmt_es(r['feminizacion_pct'], 1)} % muj.]" for _, r in df.iterrows()]

    m_k = df["var_abs_mujeres"].to_numpy() / 1_000.0
    h_k = df["var_abs_hombres"].to_numpy() / 1_000.0

    fig, (ax_l, ax_r) = plt.subplots(1, 2, figsize=(14.4, 8.6), sharey=True)

    col_m = [PALETTE["mujeres"] if v < 0 else "#C7B8D6" for v in m_k]
    col_h = [PALETTE["negativo"] if v < 0 else PALETTE["hombres_alt"] for v in h_k]

    ax_l.barh(y_pos, m_k, color=col_m, height=0.68, edgecolor="none")
    ax_r.barh(y_pos, h_k, color=col_h, height=0.68, edgecolor="none")

    ax_l.axvline(0, color="#333333", linewidth=1.0)
    ax_r.axvline(0, color="#333333", linewidth=1.0)
    ax_l.grid(True, axis="x")
    ax_r.grid(True, axis="x")

    ax_l.set_yticks(y_pos)
    ax_l.set_yticklabels(y_labels, fontsize=9.0)
    ax_l.set_xlim(-146, 74)
    ax_r.set_xlim(-66, 66)

    for i, (vm, vh) in enumerate(zip(m_k, h_k)):
        if abs(vm) >= 1.0:
            ha_m = "right" if vm < 0 else "left"
            off_m = -1.8 if vm < 0 else 1.8
            ax_l.text(vm + off_m, i, f"{fmt_es(vm, 1, plus=True)} mil", va="center", ha=ha_m, fontsize=8.1, fontweight="bold" if vm < -4 else "normal")
        if abs(vh) >= 1.0:
            ha_h = "right" if vh < 0 else "left"
            off_h = -1.3 if vh < 0 else 1.3
            ax_r.text(vh + off_h, i, f"{fmt_es(vh, 1, plus=True)} mil", va="center", ha=ha_h, fontsize=8.1, fontweight="bold" if abs(vh) > 10 else "normal")

    ax_l.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{fmt_es(x, 0)} mil"))
    ax_r.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{fmt_es(x, 0)} mil"))
    ax_l.set_title(f"MUJERES (saldo neto RG: {fmt_es(m_k.sum(), 1, plus=True)} mil)", fontsize=11, color=PALETTE["mujeres"])
    ax_r.set_title(f"HOMBRES (saldo neto RG: {fmt_es(h_k.sum(), 1, plus=True)} mil)", fontsize=11, color="#1A5276")
    ax_l.set_xlabel("Variación media junio → agosto (miles de afiliadas)")
    ax_r.set_xlabel("Variación media junio → agosto (miles de afiliados)")

    fig.suptitle(
        "Gráfico B. Variación estival (junio → agosto) de mujeres y hombres por sección CNAE ordenada por feminización",
        fontsize=13,
        fontweight="bold",
        x=0.015,
        ha="left",
        y=0.98,
    )
    fig.text(
        0.015,
        0.942,
        "Media 2012–2025 en Régimen General. Tono oscuro = sectores que destruyen afiliación en verano; tono claro/azul = sectores que crean empleo estival.",
        fontsize=9.5,
        color="#555555",
    )
    fig.subplots_adjust(top=0.89, bottom=0.09, wspace=0.07)
    add_footer(fig, FUENTE_SS_RG, y=0.01)
    save_fig(fig, "p2_06_grafico_B_aportacion_caida_sexo")


def plot_p2_grafico_C(mean_sec: pd.DataFrame) -> None:
    df = mean_sec.copy()
    xh = df["var_pct_hombres"].to_numpy()
    ym = df["var_pct_mujeres"].to_numpy()
    w = df["afiliados_medios"].to_numpy()

    fig, ax = plt.subplots(figsize=(10.5, 7.6))
    xlims = [-21.0, 16.5]
    ylims = [-21.0, 11.8]
    diag = [-21.0, 11.8]
    ax.plot(diag, diag, color="#444444", linestyle="--", linewidth=1.2, zorder=2, label="Diagonal y = x (misma variación % en ambos sexos)")
    ax.fill_between([-21.0, 16.5], [-25.0, -25.0], [-21.0, 16.5], color="#F9EBF8", alpha=0.45, zorder=0, label="Zona y < x: las mujeres caen más (o crecen menos) que los hombres")
    ax.axhline(0, color="#BBBBBB", linewidth=0.8, zorder=1)
    ax.axvline(0, color="#BBBBBB", linewidth=0.8, zorder=1)

    sizes = (w / 1_000.0) * 0.48 + 30.0
    below = ym < xh
    cols = [PALETTE["mujeres"] if b else PALETTE["positivo"] for b in below]
    ax.scatter(xh, ym, s=sizes, c=cols, alpha=0.78, edgecolors="#222222", linewidth=0.9, zorder=3)

    # Posiciones absolutas limpias sin solapamiento
    pos_c = {
        "P": (-14.0, -19.5),
        "I": (8.3, 2.8),
        "N": (5.2, -1.5),
        "O": (4.6, -4.3),
        "R": (3.2, -7.2),
        "Q": (-2.5, 5.8),
        "G": (-7.8, 3.0),
        "F": (-8.5, -0.4),
        "C": (-7.5, -2.5),
        "M": (-8.5, -4.6),
        "S": (-7.8, -6.7),
        "E": (5.8, 4.3),
        "T": (3.2, 10.2),
    }
    for _, r in df.iterrows():
        cod = r["cnae_cod"]
        if cod in pos_c:
            tx, ty = pos_c[cod]
            lbl = r["cnae"] if cod in ("P", "I", "Q", "N", "O", "R", "S", "F", "G") else f"{cod}. {r['cnae'].split('. ',1)[1][:18]}"
            txt = (
                f"{lbl}\n({fmt_es(r['var_pct_mujeres'],1)}% M vs {fmt_es(r['var_pct_hombres'],1)}% H)"
                if cod in ("P", "I", "N", "O", "R")
                else lbl
            )
            ax.annotate(
                txt,
                xy=(r["var_pct_hombres"], r["var_pct_mujeres"]),
                xytext=(tx, ty),
                fontsize=8.3,
                fontweight="bold" if cod in ("P", "I", "N", "O", "R") else "normal",
                color="#222222",
                arrowprops=dict(arrowstyle="-", color="#888888", lw=0.65),
            )

    n_below = int(np.sum(below))
    ax.set_xlim(xlims)
    ax.set_ylim(ylims)
    ax.xaxis.set_major_formatter(pct_formatter(0))
    ax.yaxis.set_major_formatter(pct_formatter(0))
    ax.grid(True)
    ax.set_xlabel("Variación % media junio → agosto de HOMBRES en el sector")
    ax.set_ylabel("Variación % media junio → agosto de MUJERES en el sector")
    ax.set_title("Gráfico C. Variación estival de mujeres frente a hombres dentro del mismo sector CNAE-09", loc="left", pad=22)
    ax.text(
        0.0,
        1.015,
        f"En {n_below} de las 21 secciones (incluidas Educación, Hostelería, Admón. Pública, Auxiliares y Recreativas) las mujeres tienen peor evolución estival que los hombres.",
        transform=ax.transAxes,
        fontsize=9.2,
        color="#555555",
    )
    ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#CCCCCC", fontsize=8.8)
    fig.subplots_adjust(bottom=0.11)
    add_footer(fig, FUENTE_SS_RG, y=0.01)
    save_fig(fig, "p2_07_grafico_C_mujeres_vs_hombres_mismo_sector")


def plot_p2_descomposicion_anual(dec_ja: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(11.0, 5.6))
    x = dec_ja["ano"].to_numpy()
    comp = dec_ja["efecto_composicion_pct"].to_numpy()
    intra = dec_ja["efecto_intrasectorial_pct"].to_numpy()
    tot = dec_ja["diff_gM_gH_pct"].to_numpy()

    w = 0.36
    ax.bar(x - w / 2, comp, width=w, color="#C2A5CF", edgecolor="#5E3C99", linewidth=0.7, label="Efecto composición: Σ (m_i − h_i)·g_i")
    ax.bar(x + w / 2, intra, width=w, color=PALETTE["mujeres"], label="Efecto intrasectorial: Σ [m_i(g_Mi − g_i) − h_i(g_Hi − g_i)]")
    ax.plot(x, tot, color="#111111", marker="o", linewidth=2.0, markersize=5, label="Brecha total (g_M − g_H)")

    ax.axhline(0, color="#333333", linewidth=0.9)
    ax.set_xticks(x)
    ax.set_ylim(-2.22, 0.56)
    ax.yaxis.set_major_formatter(pp_formatter(1, plus=True))
    ax.grid(True, axis="y")
    ax.set_ylabel("Puntos porcentuales (g_M − g_H)")
    ax.set_title("Descomposición exacta de la brecha estival entre mujeres y hombres (g_M − g_H, junio → agosto)", loc="left", pad=22)
    ax.text(
        0.0,
        1.02,
        f"Media 2012–2025 a 1 letra CNAE: brecha = {fmt_es(tot.mean(), 2)} pp = composición ({fmt_es(comp.mean(), 2)} pp; Sanidad compensa parte de Educación) + intrasectorial ({fmt_es(intra.mean(), 2)} pp).",
        transform=ax.transAxes,
        fontsize=9.1,
        color="#555555",
    )
    ax.legend(loc="lower left", frameon=True, facecolor="white", edgecolor="#CCCCCC", fontsize=9.0, ncol=2)
    fig.subplots_adjust(bottom=0.14)
    add_footer(fig, FUENTE_SS_RG, y=0.01)
    save_fig(fig, "p2_08_descomposicion_gM_gH_anual")


def plot_p2_aportacion_cuota(mean_sec: pd.DataFrame) -> None:
    df = mean_sec.sort_values("aport_cuota_pp", ascending=False).copy()
    tot_cuota = df["aport_cuota_pp"].sum()

    fig, ax = plt.subplots(figsize=(10.8, 7.6))
    colors = [PALETTE["mujeres"] if v < 0 else PALETTE["positivo"] for v in df["aport_cuota_pp"]]
    bars = ax.barh(df["cnae"], df["aport_cuota_pp"], color=colors, height=0.68, alpha=0.88)
    ax.axvline(0, color="#333333", linewidth=1.0)
    ax.grid(True, axis="x")

    for bar, (_, r) in zip(bars, df.iterrows()):
        v = r["aport_cuota_pp"]
        if abs(v) >= 0.004:
            lbl = f" {fmt_es(v, 3, plus=True)} pp "
            if v < 0:
                ax.text(v - 0.003, bar.get_y() + bar.get_height() / 2, lbl, va="center", ha="right", fontsize=8.5)
            else:
                ax.text(v + 0.003, bar.get_y() + bar.get_height() / 2, lbl, va="center", ha="left", fontsize=8.5)

    ax.set_xlim(-0.31, 0.19)
    ax.xaxis.set_major_formatter(pp_formatter(2, plus=True))
    ax.set_xlabel("Aportación media a Δcuota femenina junio → agosto (puntos porcentuales)")
    ax.set_title(
        f"Aportación exacta de cada sección CNAE-09 a la caída estival de la cuota de mujeres (Σ = {fmt_es(tot_cuota, 2)} pp)",
        loc="left",
        pad=22,
    )
    ax.text(
        0.0,
        1.015,
        "Identidad exacta Δcuota = Σ (ΔM_i − s_0·ΔT_i) / T_1 (media 2012–2025). Educación (−0,248 pp) y Hostelería/comedores (−0,108 pp) lideran la caída; Sanidad (+0,134 pp) la amortigua.",
        transform=ax.transAxes,
        fontsize=9.0,
        color="#555555",
    )
    fig.subplots_adjust(bottom=0.11)
    add_footer(fig, FUENTE_SS_RG, y=0.01)
    save_fig(fig, "p2_09_aportacion_sectores_caida_cuota")


def plot_p2_detalle_2dig() -> None:
    d2 = pd.read_csv(TABLES_DIR / "p2_divisiones_2dig_jun_ago_media_2012_2025.csv")
    sel_codes = ["85", "56", "55", "84", "82", "81", "78", "93", "94", "88", "87", "86", "46", "47"]
    sub = d2[d2["cnae_cod"].astype(str).str.zfill(2).isin(sel_codes)].copy()
    sub["cnae_cod"] = sub["cnae_cod"].astype(str).str.zfill(2)
    sub = sub.sort_values("aport_cuota_pp", ascending=False).reset_index(drop=True)

    short_2d = {
        "85": "[P] 85. Educación (docencia reglada y no reglada)",
        "56": "[I] 56. Comidas y bebidas (incl. comedores escolares)",
        "55": "[I] 55. Servicios de alojamiento (hoteles)",
        "84": "[O] 84. Administración Pública",
        "82": "[N] 82. Act. administrativas de oficina y aux.",
        "81": "[N] 81. Limpieza de edificios y jardinería",
        "78": "[N] 78. Actividades relacionadas con el empleo (ETT)",
        "93": "[R] 93. Act. deportivas, recreativas y extraescolares",
        "94": "[S] 94. Actividades asociativas",
        "88": "[Q] 88. Servicios sociales sin alojamiento",
        "87": "[Q] 87. Asistencia en establecimientos residenciales",
        "86": "[Q] 86. Actividades sanitarias (hospitales/centros)",
        "46": "[G] 46. Comercio al por mayor",
        "47": "[G] 47. Comercio al por menor",
    }
    sub["lbl"] = [f"{short_2d[c]} ({fmt_es(f, 0)}% muj.)" for c, f in zip(sub["cnae_cod"], sub["feminizacion_pct"])]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.6, 7.2), sharey=True, gridspec_kw={"width_ratios": [1.22, 1.03]})
    y = np.arange(len(sub))
    h = 0.36

    ax1.barh(y + h / 2, sub["var_abs_mujeres"] / 1_000.0, height=h, color=PALETTE["mujeres"], label="Mujeres (miles)")
    ax1.barh(y - h / 2, sub["var_abs_hombres"] / 1_000.0, height=h, color=PALETTE["hombres_alt"], label="Hombres (miles)")
    ax1.axvline(0, color="#333333", linewidth=0.9)
    ax1.grid(True, axis="x")
    ax1.set_yticks(y)
    ax1.set_yticklabels(sub["lbl"], fontsize=9.0)
    ax1.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{fmt_es(x, 0)} mil"))
    ax1.set_xlabel("Variación absoluta media junio → agosto (miles)")
    ax1.set_title("Variación de afiliados por sexo (miles)", fontsize=11)
    ax1.legend(loc="lower left", frameon=True, facecolor="white", edgecolor="#CCCCCC")

    cols2 = [PALETTE["mujeres"] if v < 0 else PALETTE["positivo"] for v in sub["aport_cuota_pp"]]
    bars2 = ax2.barh(y, sub["aport_cuota_pp"], height=0.62, color=cols2, alpha=0.88)
    ax2.axvline(0, color="#333333", linewidth=0.9)
    ax2.grid(True, axis="x")
    ax2.set_xlim(-0.33, 0.18)
    ax2.xaxis.set_major_formatter(pp_formatter(2, plus=True))
    ax2.set_xlabel("Aportación a Δcuota femenina (pp)")
    ax2.set_title("Impacto en la cuota de mujeres (pp)", fontsize=11)

    for bar, v in zip(bars2, sub["aport_cuota_pp"]):
        ha = "right" if v < 0 else "left"
        off = -0.005 if v < 0 else 0.005
        ax2.text(v + off, bar.get_y() + bar.get_height() / 2, f"{fmt_es(v, 3, plus=True)} pp", va="center", ha=ha, fontsize=8.3)

    fig.suptitle(
        "Radiografía a 2 dígitos CNAE-09: docencia, comedores/hostelería, limpieza, ocio y sanidad (media 2012–2025)",
        fontsize=13,
        fontweight="bold",
        x=0.015,
        ha="left",
        y=0.98,
    )
    fig.text(
        0.015,
        0.938,
        "Dentro de Hostelería (I), 56. Comidas y bebidas pierde −13,3 mil mujeres en verano (comedores escolares) mientras gana +27,6 mil hombres; en Q, 88. Servicios sociales cae en mujeres mientras 86. Sanidad sube.",
        fontsize=9.2,
        color="#555555",
    )
    fig.subplots_adjust(top=0.88, bottom=0.10, wspace=0.09)
    add_footer(fig, FUENTE_SS_RG, y=0.01)
    save_fig(fig, "p2_10_detalle_2dig_educacion_y_top_secciones")


def plot_p2_recuperacion_septiembre(mean_ja: pd.DataFrame, mean_as: pd.DataFrame) -> None:
    m = mean_ja[["cnae_cod", "cnae", "aport_cuota_pp", "var_abs_mujeres"]].merge(
        mean_as[["cnae_cod", "aport_cuota_pp", "var_abs_mujeres"]],
        on="cnae_cod",
        suffixes=("_ja", "_as"),
    )
    m["abs_mov"] = m["aport_cuota_pp_ja"].abs() + m["aport_cuota_pp_as"].abs()
    m = m.sort_values("aport_cuota_pp_ja", ascending=False).copy()
    m = m[m["abs_mov"] >= 0.012].reset_index(drop=True)

    fig, ax = plt.subplots(figsize=(11.2, 6.4))
    y = np.arange(len(m))
    h = 0.37

    ax.barh(y + h / 2, m["aport_cuota_pp_ja"], height=h, color=PALETTE["mujeres"], label="Caída de verano: junio → agosto (pp)")
    ax.barh(y - h / 2, m["aport_cuota_pp_as"], height=h, color=PALETTE["acento_verano"], alpha=0.88, label="Recuperación: agosto → septiembre (pp)")
    ax.axvline(0, color="#333333", linewidth=1.0)
    ax.grid(True, axis="x")

    ax.set_yticks(y)
    ax.set_yticklabels(m["cnae"], fontsize=9.3)
    ax.xaxis.set_major_formatter(pp_formatter(2, plus=True))
    ax.set_xlabel("Aportación a la variación de la cuota femenina (puntos porcentuales)")
    ax.set_title(
        "Efecto espejo entre la caída de verano (junio → agosto) y el rebote de septiembre (agosto → septiembre)",
        loc="left",
        pad=22,
    )
    tot_ja = mean_ja["aport_cuota_pp"].sum()
    tot_as = mean_as["aport_cuota_pp"].sum()
    ax.text(
        0.0,
        1.02,
        f"Media 2012–2025 en RG: la cuota femenina cae {fmt_es(tot_ja, 2)} pp en jun→ago y rebota {fmt_es(tot_as, 2, plus=True)} pp ya en ago→sep (el resto se completa en octubre con el inicio universitario y extraescolar).",
        transform=ax.transAxes,
        fontsize=9.1,
        color="#555555",
    )
    ax.legend(loc="lower left", frameon=True, facecolor="white", edgecolor="#CCCCCC")
    fig.subplots_adjust(bottom=0.12)
    add_footer(fig, FUENTE_SS_RG, y=0.01)
    save_fig(fig, "p2_11_caida_verano_vs_recuperacion_septiembre")


# ===========================================================================
# PARTE 3: Gráficos D, E, Pre vs Post reforma y Cruce SEPE sectorial
# ===========================================================================
def plot_p3_grafico_D() -> None:
    m_cont = pd.read_csv(TABLES_DIR / "p3_contrato_mensual_nacional_sexo.csv")
    m_cont["dt"] = pd.to_datetime(m_cont["fecha"] + "-01")
    c_ver = pd.read_csv(TABLES_DIR / "p3_contrato_caida_verano_anual.csv")

    fig = plt.figure(figsize=(14.5, 9.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1.0], hspace=0.34, wspace=0.14)

    order_c = [
        ("Indefinido T. Completo", PALETTE["indef_tc"]),
        ("Indefinido T. Parcial", PALETTE["indef_tp"]),
        ("Temporal", PALETTE["temporal"]),
        ("Fijo discontinuo", PALETTE["fijo_disc"]),
        ("Otros (funcionarios RG/asim.)", "#999999"),
    ]

    for col_idx, sexo in enumerate(["Mujeres", "Hombres"]):
        ax = fig.add_subplot(gs[0, col_idx])
        sub = m_cont[m_cont["sexo"] == sexo]
        ax.axvline(pd.Timestamp("2022-01-01"), color="#B2182B", linestyle="--", linewidth=1.2, zorder=4)
        ax.text(pd.Timestamp("2022-02-15"), 3.65 if sexo == "Mujeres" else 5.55, "Reforma laboral\n(RDL 32/2021)", fontsize=8.3, color="#B2182B", fontweight="bold")
        for cname, col in order_c:
            sc = sub[sub["grupo_contrato"] == cname].sort_values("dt")
            lw = 2.2 if cname in ("Fijo discontinuo", "Temporal") else 1.5
            ax.plot(sc["dt"], sc["afiliados"] / 1e6, color=col, linewidth=lw, label=cname)
        ax.set_title(f"Afiliación mensual RG por tipo de contrato — {sexo.upper()}", fontsize=11)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{fmt_es(x, 1)} M"))
        ax.xaxis.set_major_locator(mdates.YearLocator(2))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        ax.grid(True, axis="y")
        if col_idx == 0:
            ax.set_ylabel("Millones de afiliados medios")
            ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#CCCCCC", fontsize=8.3)

    for col_idx, sexo in enumerate(["Mujeres", "Hombres"]):
        ax = fig.add_subplot(gs[1, col_idx])
        sub_v = c_ver[c_ver["sexo"] == sexo].copy()
        years = sorted(sub_v["ano"].unique())
        pos_bottom = np.zeros(len(years))
        neg_bottom = np.zeros(len(years))

        for cname, col in [
            ("Fijo discontinuo", PALETTE["fijo_disc"]),
            ("Temporal", PALETTE["temporal"]),
            ("Indefinido T. Parcial", PALETTE["indef_tp"]),
            ("Otros (funcionarios RG/asim.)", "#BDBDBD"),
            ("Indefinido T. Completo", PALETTE["indef_tc"]),
        ]:
            vals = sub_v[sub_v["grupo_contrato"] == cname].set_index("ano").reindex(years)["var_abs_jun_ago"].to_numpy() / 1_000.0
            pos_v = np.where(vals > 0, vals, 0.0)
            neg_v = np.where(vals < 0, vals, 0.0)
            ax.bar(years, pos_v, bottom=pos_bottom, color=col, width=0.66, label=cname, alpha=0.9)
            ax.bar(years, neg_v, bottom=neg_bottom, color=col, width=0.66, alpha=0.9)
            pos_bottom += pos_v
            neg_bottom += neg_v

        net = sub_v.groupby("ano")["var_abs_jun_ago"].sum().reindex(years).to_numpy() / 1_000.0
        ax.plot(years, net, color="#111111", marker="o", markersize=4.5, linewidth=1.8, label="Saldo neto jun→ago RG")
        ax.axhline(0, color="#333333", linewidth=0.9)
        ax.axvline(2021.5, color="#B2182B", linestyle="--", linewidth=1.2)
        ax.set_xticks(years)
        ax.set_xticklabels([str(y)[2:] for y in years], fontsize=8.8)
        ax.set_ylim(-215, 225)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{fmt_es(x, 0)} mil"))
        ax.grid(True, axis="y")
        ax.set_xlabel("Año (transición junio → agosto)")
        ax.set_title(f"Variación junio → agosto por modalidad de contrato — {sexo.upper()}", fontsize=11)
        if col_idx == 0:
            ax.set_ylabel("Variación jun → ago (miles)")
        if col_idx == 1:
            ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#CCCCCC", fontsize=8.2, ncol=2)

    fig.suptitle(
        "Gráfico D. Afiliación por tipo de contrato y origen contractual de la caída de verano antes y después de 2022",
        fontsize=13.5,
        fontweight="bold",
        x=0.015,
        ha="left",
        y=0.985,
    )
    fig.text(
        0.015,
        0.948,
        "Tras la reforma de 2022, la caída estival de mujeres fijas discontinuas en alta salta de −91,7 mil (media 2012–2021) a −141,0 mil (media 2022–2025), mientras se reduce el colchón temporal de verano.",
        fontsize=9.4,
        color="#555555",
    )
    fig.subplots_adjust(top=0.90, bottom=0.08)
    add_footer(fig, FUENTE_SS_RG, y=0.01)
    save_fig(fig, "p3_12_grafico_D_afiliacion_contrato_y_caida_verano")


def plot_p3_grafico_E() -> None:
    comp_m = pd.read_csv(TABLES_DIR / "p3_series_y_variaciones_mensuales_afiliacion_sepe.csv")
    ver = pd.read_csv(TABLES_DIR / "p3_verano_afiliacion_vs_sepe_anual.csv")

    sub_m = comp_m[comp_m["fecha"] >= "2022-02"].copy()
    sub_m["dt"] = pd.to_datetime(sub_m["fecha"] + "-01")

    fig, axes = plt.subplots(2, 2, figsize=(14.6, 8.9), gridspec_kw={"width_ratios": [1.35, 1.0]})

    for row_idx, sexo in enumerate(["Mujeres", "Hombres"]):
        ax_l = axes[row_idx, 0]
        sm = sub_m[sub_m["sexo"] == sexo].sort_values("dt")
        for yr in range(2022, 2026):
            ax_l.axvspan(pd.Timestamp(f"{yr}-07-01"), pd.Timestamp(f"{yr}-08-31"), color="#FDE0C5", alpha=0.5, zorder=0)

        ax_l.axhline(0, color="#333333", linewidth=0.9)
        ax_l.plot(
            sm["dt"],
            sm["d1m_afiliados_rg_fijo_disc"] / 1_000.0,
            color=PALETTE["mujeres"] if sexo == "Mujeres" else PALETTE["hombres_alt"],
            linewidth=2.0,
            marker="o",
            markersize=3.5,
            label="Δ mensual afiliación Fijos Discontinuos en alta (SS)",
        )
        ax_l.plot(
            sm["dt"],
            sm["d1m_demandantes_rel_laboral"] / 1_000.0,
            color=PALETTE["acento_verano"],
            linewidth=2.0,
            linestyle="--",
            marker="s",
            markersize=3.5,
            label="Δ mensual demandantes con relación laboral (SEPE, inactivos)",
        )
        ax_l.set_ylim(-145, 175) if sexo == "Mujeres" else ax_l.set_ylim(-112, 112)
        ax_l.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{fmt_es(x, 0, plus=True)} mil"))
        ax_l.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
        ax_l.xaxis.set_major_formatter(es_month_year_formatter())
        ax_l.grid(True, axis="y")
        ax_l.set_ylabel(f"{sexo.upper()}\nVariación mensual (miles)")
        if row_idx == 0:
            ax_l.set_title("Espejo mensual (2022–2025): bajas en alta SS vs altas en inactividad SEPE", fontsize=11)
        ax_l.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#CCCCCC", fontsize=8.3)

        ax_r = axes[row_idx, 1]
        sv = ver[(ver["sexo"] == sexo) & (ver["ano"] >= 2022)].sort_values("ano")
        yrs = sv["ano"].to_numpy()
        x = np.arange(len(yrs))
        w = 0.26

        ax_r.bar(x - w, sv["d_jun_ago_asalariados"] / 1_000.0, width=w, color="#8C6BB1" if sexo == "Mujeres" else "#6BAED6", label="Δ Afiliación asalariada total (SS)")
        ax_r.bar(x, sv["d_jun_ago_rg_fijo_disc"] / 1_000.0, width=w, color=PALETTE["mujeres"] if sexo == "Mujeres" else PALETTE["hombres_alt"], label="Δ Fijos discontinuos en alta (SS)")
        ax_r.bar(x + w, sv["d_jun_ago_sepe_rel_laboral"] / 1_000.0, width=w, color=PALETTE["acento_verano"], label="Δ Demandantes con rel. laboral (SEPE)")

        ax_r.axhline(0, color="#333333", linewidth=0.9)
        ax_r.set_xticks(x)
        ax_r.set_xticklabels([str(y) for y in yrs])
        ax_r.set_ylim(-235, 115) if sexo == "Mujeres" else ax_r.set_ylim(-140, 115)
        ax_r.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{fmt_es(x, 0, plus=True)} mil"))
        ax_r.grid(True, axis="y")
        if row_idx == 0:
            ax_r.set_title("Saldo acumulado junio → agosto (2022–2025)", fontsize=11)
        ax_r.legend(loc="lower left", frameon=True, facecolor="white", edgecolor="#CCCCCC", fontsize=8.0)

    fig.suptitle(
        "Gráfico E. Caída estival de afiliación frente a subida de fijos discontinuos inactivos (variaciones mensuales, 2022–2025)",
        fontsize=13,
        fontweight="bold",
        x=0.015,
        ha="left",
        y=0.985,
    )
    fig.text(
        0.015,
        0.946,
        "Nota metodológica: se comparan exclusivamente variaciones mensuales (nunca niveles), dado que SS mide afiliación media diaria y SEPE mide demandantes inscritos a fin de mes (no toda inactividad se inscribe en SEPE).",
        fontsize=9.0,
        color="#555555",
    )
    fig.subplots_adjust(top=0.89, bottom=0.08, hspace=0.26, wspace=0.18)
    add_footer(fig, FUENTE_SS_SEPE, y=0.01)
    save_fig(fig, "p3_13_grafico_E_caida_afiliacion_vs_subida_inactivos_sepe")


def plot_p3_pre_vs_post_reforma() -> None:
    comp_sec = pd.read_csv(TABLES_DIR / "p3_comparacion_pre_post_reforma_sectores.csv")
    foco = ["P", "R", "S", "O", "M", "I", "N", "Q"]
    sub_m = comp_sec[(comp_sec["sexo"] == "Mujeres") & (comp_sec["cnae_cod"].isin(foco))].copy()
    piv = sub_m.pivot(index=["cnae_cod", "cnae"], columns="periodo", values="var_pct_jun_ago").reset_index()
    piv = piv.sort_values("2022-2025", ascending=False).reset_index(drop=True)

    ver = pd.read_csv(TABLES_DIR / "p3_verano_afiliacion_vs_sepe_anual.csv")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.4, 6.4), gridspec_kw={"width_ratios": [0.88, 1.32]})

    periods = [
        ("2012–2019\n(pre-COVID)", ver[ver["ano"] <= 2019]),
        ("2012–2021\n(pre-reforma)", ver[ver["ano"] <= 2021]),
        ("2022–2025\n(post-reforma)", ver[ver["ano"] >= 2022]),
    ]
    x = np.arange(len(periods))
    w = 0.36
    m_vals = [d[d["sexo"] == "Mujeres"]["pct_jun_ago_asalariados"].mean() for _, d in periods]
    h_vals = [d[d["sexo"] == "Hombres"]["pct_jun_ago_asalariados"].mean() for _, d in periods]

    b1 = ax1.bar(x - w / 2, m_vals, width=w, color=PALETTE["mujeres"], label="Mujeres asalariadas")
    b2 = ax1.bar(x + w / 2, h_vals, width=w, color=PALETTE["hombres_alt"], label="Hombres asalariados")
    ax1.axhline(0, color="#333333", linewidth=0.9)
    ax1.set_xticks(x)
    ax1.set_xticklabels([p[0] for p in periods])
    ax1.set_ylim(-2.25, 0.85)
    ax1.yaxis.set_major_formatter(pct_formatter(1))
    ax1.grid(True, axis="y")
    ax1.set_ylabel("Variación % media junio → agosto")
    ax1.set_title("Total asalariados en España por sexo", fontsize=11)
    ax1.legend(loc="lower left", frameon=True, facecolor="white", edgecolor="#CCCCCC")

    for is_men, bars in [(False, b1), (True, b2)]:
        for bar in bars:
            v = bar.get_height()
            va = "top" if v < 0 else "bottom"
            off = -0.06 if v < 0 else 0.05
            dx = 0.04 if (is_men and -0.4 < v < 0) else 0.0
            ax1.text(bar.get_x() + bar.get_width() / 2 + dx, v + off, f"{fmt_es(v, 2, plus=True)} %", ha="center", va=va, fontsize=8.4, fontweight="bold")

    y = np.arange(len(piv))
    h = 0.26
    ax2.barh(y + h, piv["2012-2019 (sin COVID)"], height=h, color="#BDBDBD", label="2012–2019 (pre-reforma sin COVID)")
    ax2.barh(y, piv["2012-2021"], height=h, color="#8C96C6", label="2012–2021 (pre-reforma completo)")
    ax2.barh(y - h, piv["2022-2025"], height=h, color=PALETTE["mujeres"], label="2022–2025 (post-reforma)")
    ax2.axvline(0, color="#333333", linewidth=0.9)
    ax2.set_yticks(y)
    ax2.set_yticklabels(piv["cnae"], fontsize=9.2)
    ax2.xaxis.set_major_formatter(pct_formatter(0))
    ax2.grid(True, axis="x")
    ax2.set_xlabel("Variación % media junio → agosto de la afiliación femenina (RG)")
    ax2.set_title("Afiliación femenina en secciones clave antes y después de 2022", fontsize=11)
    ax2.legend(loc="lower left", frameon=True, facecolor="white", edgecolor="#CCCCCC", fontsize=8.6)

    fig.suptitle(
        "¿Redujo la reforma laboral de 2022 el hueco estival de afiliación? Comparación 2012–2021 frente a 2022–2025",
        fontsize=13,
        fontweight="bold",
        x=0.015,
        ha="left",
        y=0.98,
    )
    fig.text(
        0.015,
        0.935,
        f"La caída estival relativa de las mujeres asalariadas no disminuye en 2022–2025 ({fmt_es(m_vals[2], 2)} % frente a {fmt_es(m_vals[1], 2)} % en 2012–2021 y {fmt_es(m_vals[0], 2)} % en 2012–2019).",
        fontsize=9.3,
        color="#555555",
    )
    fig.subplots_adjust(top=0.87, bottom=0.11, wspace=0.35)
    add_footer(fig, FUENTE_SS, y=0.01)
    save_fig(fig, "p3_14_amplitud_verano_pre_vs_post_reforma")


def plot_p3_cruce_sepe_sectores() -> None:
    df = pd.read_csv(TABLES_DIR / "p3_sepe_inactivos_sectores_feminizacion_2022_2025.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.6, 6.4), gridspec_kw={"width_ratios": [1.02, 1.18]})

    x = df["feminizacion_2022_2025_pct"].to_numpy()
    y = df["subida_sepe_rel_lab_total"].to_numpy() / 1_000.0
    w = df["jun_rg_total"].to_numpy()
    sizes = (w / 1_000.0) * 0.40 + 28.0

    ax1.axhline(0, color="#666666", linestyle="--", linewidth=0.8)
    ax1.axvline(50, color="#BBBBBB", linestyle=":", linewidth=0.8)
    ax1.scatter(x, y, s=sizes, c=PALETTE["acento_verano"], alpha=0.76, edgecolors="#222222", linewidth=0.9)

    pos_s = {
        "P": (47.0, 25.5),
        "N": (18.0, 15.6),
        "I": (58.0, 11.4),
        "A": (18.5, 13.0),
        "G": (24.0, 9.5),
        "C": (24.5, 8.2),
        "R": (22.0, 6.2),
        "O": (54.5, 6.3),
        "F": (13.5, 6.2),
        "Q": (60.0, 6.5),
    }
    for _, r in df.iterrows():
        c = r["cnae_cod"]
        if c in pos_s:
            tx, ty = pos_s[c]
            ax1.annotate(
                r["cnae"] if c in ("P", "N", "I", "A", "G", "R", "Q") else c,
                xy=(r["feminizacion_2022_2025_pct"], r["subida_sepe_rel_lab_total"] / 1_000.0),
                xytext=(tx, ty),
                fontsize=8.2,
                fontweight="bold" if c in ("P", "N", "I") else "normal",
                arrowprops=dict(arrowstyle="-", color="#999999", lw=0.6),
            )

    ax1.set_xlim(8, 84)
    ax1.set_ylim(-1.5, 29.0)
    ax1.xaxis.set_major_formatter(pct_formatter(0))
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{fmt_es(v, 0, plus=True)} mil"))
    ax1.grid(True)
    ax1.set_xlabel("Feminización del sector en RG (%, media 2022–2025)")
    ax1.set_ylabel("Subida junio → agosto de demandantes con rel. laboral (miles)")
    ax1.set_title("Subida estival de inactivos SEPE frente a feminización", fontsize=11)

    top10 = df.head(10).iloc[::-1].copy()
    yp = np.arange(len(top10))
    h = 0.38
    ax2.barh(yp + h / 2, top10["subida_sepe_rel_lab_mujeres"] / 1_000.0, height=h, color=PALETTE["mujeres"], label="Mujeres (+ inactivas SEPE)")
    ax2.barh(yp - h / 2, top10["subida_sepe_rel_lab_hombres"] / 1_000.0, height=h, color=PALETTE["hombres_alt"], label="Hombres (+ inactivos SEPE)")
    ax2.axvline(0, color="#333333", linewidth=0.9)
    ax2.set_yticks(yp)
    ax2.set_yticklabels([f"{r['cnae']} ({fmt_es(r['feminizacion_2022_2025_pct'],0)}% muj.)" for _, r in top10.iterrows()], fontsize=8.8)
    ax2.xaxis.set_major_locator(mticker.MultipleLocator(5))
    ax2.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{fmt_es(v, 0, plus=True)} mil"))
    ax2.grid(True, axis="x")
    ax2.set_xlabel("Subida media junio → agosto (miles de demandantes, 2022–2025)")
    ax2.set_title("Top 10 secciones con mayor salto de demandantes con relación laboral", fontsize=11)
    ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#CCCCCC")

    fig.suptitle(
        "¿En qué sectores aumentan los fijos discontinuos inactivos (demandantes con relación laboral) en verano? (2022–2025)",
        fontsize=12.8,
        fontweight="bold",
        x=0.015,
        ha="left",
        y=0.98,
    )
    fig.text(
        0.015,
        0.935,
        "Educación (+21,1 mil mujeres vs +5,7 mil hombres), Hostelería/comedores (+10,4 mil mujeres vs +1,6 mil hombres) y Auxiliares (+8,8 mil mujeres) lideran el salto femenino en julio–agosto.",
        fontsize=9.2,
        color="#555555",
    )
    fig.subplots_adjust(top=0.87, bottom=0.12, wspace=0.46)
    add_footer(fig, FUENTE_SS_SEPE, y=0.01)
    save_fig(fig, "p3_15_inactivos_sepe_vs_feminizacion_sectores")


def main() -> None:
    print("\n=== Generando todos los gráficos (PNG 200 dpi + SVG) en output/ ===")
    piv_p1 = pd.read_csv(TABLES_DIR / "p1_serie_mensual_ccaa.csv")
    r2025 = pd.read_csv(TABLES_DIR / "p1_ranking_ccaa_2025.csv")
    mat_amp = pd.read_csv(TABLES_DIR / "p1_amplitud_estacional_matriz.csv")

    plot_p1_espana(piv_p1)
    plot_p1_pequenos_multiplos(piv_p1, r2025)
    plot_p1_ranking_2025(r2025)
    plot_p1_heatmap_amplitud(mat_amp)

    mean_sec_ja = pd.read_csv(TABLES_DIR / "p2_secciones_jun_ago_media_2012_2025.csv")
    dec_ja = pd.read_csv(TABLES_DIR / "p2_descomposicion_gM_gH_y_cuota_anual_jun_ago.csv")
    mean_sec_as = pd.read_csv(TABLES_DIR / "p2_secciones_ago_sep_media_2012_2025.csv")

    plot_p2_grafico_A(mean_sec_ja)
    plot_p2_grafico_B(mean_sec_ja)
    plot_p2_grafico_C(mean_sec_ja)
    plot_p2_descomposicion_anual(dec_ja)
    plot_p2_aportacion_cuota(mean_sec_ja)
    plot_p2_detalle_2dig()
    plot_p2_recuperacion_septiembre(mean_sec_ja, mean_sec_as)

    plot_p3_grafico_D()
    plot_p3_grafico_E()
    plot_p3_pre_vs_post_reforma()
    plot_p3_cruce_sepe_sectores()

    print("\n=== 15 gráficos generados con éxito en PNG y SVG en output/ ===")


if __name__ == "__main__":
    main()
