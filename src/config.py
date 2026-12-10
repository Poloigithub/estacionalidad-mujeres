"""
config.py
Constantes configurables, definiciones de regímenes asalariados, etiquetas normalizadas
de CC.AA. y CNAE-09, y paleta gráfica sobria y accesible.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
SEPE_RAW_DIR = RAW_DIR / "sepe_demandantes"
CLEAN_DIR = ROOT / "data" / "clean"
OUTPUT_DIR = ROOT / "output"
TABLES_DIR = OUTPUT_DIR / "tablas"

# ---------------------------------------------------------------------------
# Definición configurable de "Asalariados/as" en el Dataset 1 (por CC.AA.)
# ---------------------------------------------------------------------------
# En el CSV 01_afiliados_ccaa_sexo_regimen.csv, la columna "REGIMEN GENERAL"
# recoge exclusivamente el Régimen General estricto (sin Sistemas Especiales),
# de modo que los 8 subregímenes son mutuamente excluyentes y suman
# exactamente "TODOS LOS REGÍMENES".
#
# Incluimos en ASALARIADOS_REGIMENES los 5 regímenes/sistemas por cuenta ajena:
#   1. REGIMEN GENERAL (estricto, sin sistemas especiales)
#   2. R.G.(S.E.AGRARIO) (Sistema Especial Agrario por cuenta ajena)
#   3. R.G.(S.E. EM. HOGAR) (Sistema Especial de Empleados de Hogar)
#   4. R.E.MAR(CUENTA AJENA) (Régimen Especial del Mar por cuenta ajena)
#   5. R.E. MINERIA CARBON (Régimen Especial de la Minería del Carbón)
#
# Excluimos los 3 regímenes por cuenta propia:
#   - R.E.AUTONOMOS (NO SETA)
#   - REG.E. AUTONOMOS (SETA)
#   - R.E.MAR(C. PROPIA)
ASALARIADOS_REGIMENES: tuple[str, ...] = (
    "REGIMEN GENERAL",
    "R.G.(S.E.AGRARIO)",
    "R.G.(S.E. EM. HOGAR)",
    "R.E.MAR(CUENTA AJENA)",
    "R.E. MINERIA CARBON",
)

CUENTA_PROPIA_REGIMENES: tuple[str, ...] = (
    "R.E.AUTONOMOS (NO SETA)",
    "REG.E. AUTONOMOS (SETA)",
    "R.E.MAR(C. PROPIA)",
)

# Ventana común con CNAE-09 homogénea (ene-2012 a dic-2025)
START_YM = "2012-01"
END_YM_CNAE09 = "2025-12"

# Mapeo de nombres de CC.AA. en PXWeb -> nombre corto limpio
CCAA_MAP: dict[str, tuple[str, str]] = {
    "Total Nacional": ("00", "España"),
    "Total Nacional (Régimen General)": ("00", "España"),
    "1. Andalucía": ("01", "Andalucía"),
    "2. Aragón": ("02", "Aragón"),
    "3. Asturias, Principado de": ("03", "Asturias"),
    "4. Balears, Illes": ("04", "Illes Balears"),
    "5. Canarias": ("05", "Canarias"),
    "6. Cantabria": ("06", "Cantabria"),
    "7. Castilla y León": ("07", "Castilla y León"),
    "8. Castilla - La Mancha": ("08", "Castilla-La Mancha"),
    "9. Cataluña": ("09", "Cataluña"),
    "10. Comunitat Valenciana": ("10", "C. Valenciana"),
    "11. Extremadura": ("11", "Extremadura"),
    "12. Galicia": ("12", "Galicia"),
    "13. Madrid, Comunidad de": ("13", "Comunidad de Madrid"),
    "14. Murcia, Region de": ("14", "Región de Murcia"),
    "15. Navarra, Comunidad foral de": ("15", "Navarra"),
    "16. País Vasco": ("16", "País Vasco"),
    "17. Rioja, La": ("17", "La Rioja"),
    "18. Ceuta": ("18", "Ceuta"),
    "19. Melilla": ("19", "Melilla"),
}

# Nombres cortos y legibles de secciones CNAE-09 para gráficos
CNAE_SECTION_SHORT: dict[str, str] = {
    "A": "A. Agricultura, ganadería y pesca",
    "B": "B. Industrias extractivas",
    "C": "C. Industria manufacturera",
    "D": "D. Energía eléctrica y gas",
    "E": "E. Agua y saneamiento",
    "F": "F. Construcción",
    "G": "G. Comercio y reparación",
    "H": "H. Transporte y almacenamiento",
    "I": "I. Hostelería",
    "J": "J. Información y comunicaciones",
    "K": "K. Actividades financieras y seguros",
    "L": "L. Actividades inmobiliarias",
    "M": "M. Act. profesionales y técnicas",
    "N": "N. Act. administrativas y auxiliares",
    "O": "O. Administración Pública",
    "P": "P. Educación",
    "Q": "Q. Sanidad y servicios sociales",
    "R": "R. Act. artísticas y recreativas",
    "S": "S. Otros servicios",
    "T": "T. Hogares empleadores (RG)",
    "U": "U. Organismos extraterritoriales",
}

# Correspondencia división CNAE-09 (2 dígitos) -> letra de sección CNAE-09
def division_to_section(div_code: str) -> str:
    n = int(div_code)
    if 1 <= n <= 3:
        return "A"
    if 5 <= n <= 9:
        return "B"
    if 10 <= n <= 33:
        return "C"
    if n == 35:
        return "D"
    if 36 <= n <= 39:
        return "E"
    if 41 <= n <= 43:
        return "F"
    if 45 <= n <= 47:
        return "G"
    if 49 <= n <= 53:
        return "H"
    if 55 <= n <= 56:
        return "I"
    if 58 <= n <= 63:
        return "J"
    if 64 <= n <= 66:
        return "K"
    if n == 68:
        return "L"
    if 69 <= n <= 75:
        return "M"
    if 77 <= n <= 82:
        return "N"
    if n == 84:
        return "O"
    if n == 85:
        return "P"
    if 86 <= n <= 88:
        return "Q"
    if 90 <= n <= 93:
        return "R"
    if 94 <= n <= 96:
        return "S"
    if 97 <= n <= 98:
        return "T"
    if n == 99:
        return "U"
    return "?"


# Paleta sobria y accesible (Okabe-Ito / Tol adaptada, alto contraste, apta para daltonismo)
PALETTE = {
    "mujeres": "#7B3294",        # Violeta profundo
    "mujeres_light": "#C2A5CF",  # Violeta suave
    "hombres": "#008837",        # Verde bosque profundo (o azul petróleo abajo)
    "hombres_alt": "#1F78B4",    # Azul acero sobrio (contraste clásico con violeta/ocre)
    "espana": "#2B2B2B",         # Gris carbón
    "gris_fondo": "#9E9E9E",     # Gris referencia
    "gris_suave": "#E0E0E0",     # Rejilla suave
    "acento_verano": "#D95F02",  # Naranja teja / alerta estacional
    "positivo": "#1B7837",       # Diferencial positivo
    "negativo": "#B2182B",       # Diferencial negativo / caída
    "fijo_disc": "#D95F02",      # Naranja teja para fijo discontinuo
    "temporal": "#2166AC",       # Azul profundo para temporal
    "indef_tc": "#4D4D4D",       # Gris oscuro para indefinido TC
    "indef_tp": "#878787",       # Gris medio para indefinido TP
    "otros": "#BDBDBD",          # Gris claro para otros/formación
}
