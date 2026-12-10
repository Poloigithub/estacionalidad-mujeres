# Estacionalidad de la cuota de mujeres en la afiliación asalariada (España, 2012–2025)

Análisis mensual del % de mujeres sobre el total de afiliados asalariados a la Seguridad Social, en España, por comunidad autónoma y por sector CNAE-09, y del papel del contrato fijo discontinuo tras la reforma laboral de 2022 (RDL 32/2021).

Preguntas:
1. ¿Cómo evoluciona la cuota de mujeres en España y en cada comunidad?
2. ¿Qué trabajos explican la caída de verano? ¿Son feminizados? ¿Les pasa lo mismo a los hombres?
3. ¿El fijo discontinuo ha cerrado el hueco del verano o sigue ahí con otro nombre?
4. ¿La caída de Educación en verano es de la enseñanza pública o de la privada?

**Resultados**: [`output/resumen.md`](output/resumen.md) · **Web interactiva**: <https://poloigithub.github.io/estacionalidad-mujeres/>

## Estructura

```
src/
  config.py          Constantes (regímenes asalariados, CC.AA., CNAE, paleta, rutas)
  01_download.py     Descarga PXWeb Seguridad Social (CSV) y SEPE (xls mensuales) a data/raw/
  01b_inspect.py     Inspección: codificación, separador, períodos, huecos, cuadre CC.AA. vs total
  02_clean.py        Formato largo (fecha, ccaa, regimen, sexo, cnae, tipo_contrato, afiliados) -> data/clean/
  03_indicators.py   Cuotas, medias móviles, amplitud estacional, descomposiciones exactas -> output/tablas/
  04_charts.py       15 gráficos (PNG 200 dpi + SVG) -> output/
  05_web.py          Datos de la web (docs/datos.js) a partir de output/tablas/
run.py / Makefile    Pipeline completo
data/raw/            Datos originales sin modificar (CSV de PXWeb)
data/clean/          Datos limpios (.parquet; los .csv se regeneran)
output/              Gráficos, tablas intermedias (output/tablas/) y resumen.md
docs/                Web estática para GitHub Pages (index.html, estilos.css, graficos.js, app.js, datos.js)
```

## Uso

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
make all                       # o: .venv/bin/python run.py
.venv/bin/python run.py --force  # fuerza la redescarga
```

> Los 168 ficheros mensuales del SEPE (`data/raw/sepe_demandantes/`, ~265 MB) y los CSV de `data/clean/` no se versionan por tamaño; `make all` los descarga y regenera (~1 min con caché, más la descarga inicial del SEPE).

## Fuentes

- Seguridad Social, PXWeb: afiliados medios por sexo, CC.AA. y régimen; por sección y división CNAE-09 y régimen; Régimen General por tipo de contrato; bajas por causa; afiliados en ERTE.
- Seguridad Social, PXWeb: afiliados medios de empleo público por CNAE-09 a 2 dígitos y ámbito (tabla 14m09, oct-2013 a dic-2025, sin sexo).
- SEPE, Estadística de demandantes de empleo (tabla de demandantes no parados con relación laboral), 2012-01 a 2025-12.

## Definiciones y cautelas

- **Asalariados** = Régimen General + S.E. Agrario + S.E. Empleados de Hogar + R.E. Mar cuenta ajena + R.E. Minería del Carbón (`ASALARIADOS_REGIMENES` en `src/config.py`). Se excluyen RETA y Mar cuenta propia.
- Las series por CNAE y por tipo de contrato corresponden al Régimen General estricto (sin S.E. Agrario ni Hogar).
- CNAE-09 hasta dic-2025; no se empalma con CNAE-2025.
- La categoría SEPE "con relación laboral" incluye fijos discontinuos inactivos y ERTE (muy contaminada en 2020–2021). Entre Seguridad Social y SEPE solo se comparan variaciones, nunca niveles.
