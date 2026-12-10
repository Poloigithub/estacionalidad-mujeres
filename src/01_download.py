#!/usr/bin/env python3
"""
01_download.py
Descarga reproducible de todos los conjuntos de datos crudos a data/raw/ sin modificar:
1. Seguridad Social (PXWeb CSV, consultas guardadas / datos.gob.es):
   - 01_afiliados_ccaa_sexo_regimen.csv (ene-2012 en adelante)
   - 02_afiliados_cnae09_seccion_sexo_regimen.csv (ene-2009 a dic-2025)
   - 03_afiliados_cnae09_2dig_sexo_regimen.csv (ene-2009 a dic-2025)
   - 04a_afiliados_rg_contrato_cnae09_seccion_sexo.csv (ene-2009 a dic-2025)
   - 04b_afiliados_rg_contrato_ccaa_sexo.csv (ene-2009 en adelante)
   - 04c_afiliados_rg_contrato_cnae09_2dig_sexo.csv (ene-2009 a dic-2025)
   - Auxiliares SS para contraste en Parte 3:
     * 04d_bajas_medias_rg_causa_contrato.csv (incluye cód. 94: pase a inactividad fijos discontinuos)
     * 04e_afiliados_erte_contrato_sexo_abr22.csv (para acotar peso de ERTE en demandantes con relación laboral desde abr-2022)
2. SEPE - Estadística mensual de Demandantes de Empleo (2012-01 a 2025-12):
   - data/raw/sepe_demandantes/sepe_YYYY_MM.xls (168 ficheros mensuales originales sin modificar,
     con tablas 1.1, 1.4.1/1.4.2 y 6.11.1/6.11.2 de demandantes NO PARADOS -> CON RELAC. LABORAL
     desglosados por sexo, sección/división CNAE-09 y CC.AA.).
"""

from __future__ import annotations

import concurrent.futures
import os
import re
import sys
import time
from pathlib import Path

import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
SEPE_DIR = RAW_DIR / "sepe_demandantes"

SS_DATASETS = [
    (
        "01_afiliados_ccaa_sexo_regimen.csv",
        "https://w6.seg-social.es/PXWeb/sq/0708f938-0031-438a-8c2d-00fdb99b16a8",
    ),
    (
        "02_afiliados_cnae09_seccion_sexo_regimen.csv",
        "https://w6.seg-social.es/PXWeb/sq/c974780a-6008-406e-9801-d2cf3cf3f131",
    ),
    (
        "03_afiliados_cnae09_2dig_sexo_regimen.csv",
        "https://w6.seg-social.es/PXWeb/sq/da2c672d-51b4-414e-9055-9f2f0da9ea4f",
    ),
    (
        "04a_afiliados_rg_contrato_cnae09_seccion_sexo.csv",
        "https://w6.seg-social.es/PXWeb/sq/da8dc839-811c-4c16-b4c3-b2a50ab8e88e",
    ),
    (
        "04b_afiliados_rg_contrato_ccaa_sexo.csv",
        "https://w6.seg-social.es/PXWeb/sq/4a78668c-0fa1-4d82-9892-c0bae1292532",
    ),
    (
        "04c_afiliados_rg_contrato_cnae09_2dig_sexo.csv",
        "https://w6.seg-social.es/PXWeb/sq/2d02459a-b40a-4d44-9842-e8bf4faa6bb1",
    ),
    (
        "04d_bajas_medias_rg_causa_contrato.csv",
        "https://w6.seg-social.es/PXWeb/sq/9579448c-3d95-4e80-a20d-4ceb5bac4cd8",
    ),
    (
        "04e_afiliados_erte_contrato_sexo_abr22.csv",
        "https://w6.seg-social.es/PXWeb/sq/73298aad-5f5e-43db-a64e-4bd34ce1803d",
    ),
    (
        # 14m09: afiliados medios de EMPLEO PÚBLICO por CNAE-09 a 2 dígitos y ámbito (oct-2013 a dic-2025)
        "05_afiliados_empleo_publico_cnae09_ambito.csv",
        "https://w6.seg-social.es/PXWeb/sq/dc9d6033-e6e7-40de-8832-2ae3dbaa1fd9",
    ),
]

MESES_ES = {
    1: "enero",
    2: "febrero",
    3: "marzo",
    4: "abril",
    5: "mayo",
    6: "junio",
    7: "julio",
    8: "agosto",
    9: "septiembre",
    10: "octubre",
    11: "noviembre",
    12: "diciembre",
}


def make_session() -> requests.Session:
    sess = requests.Session()
    adapter = requests.adapters.HTTPAdapter(pool_connections=10, pool_maxsize=10, max_retries=3)
    sess.mount("https://", adapter)
    sess.mount("http://", adapter)
    sess.headers.update({"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AntigravityDataPipeline/1.0"})
    return sess


def download_ss_datasets(sess: requests.Session, force: bool = False) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    print("=== Descargando series de Seguridad Social (PXWeb CSV) ===")
    for fname, url in SS_DATASETS:
        dest = RAW_DIR / fname
        if dest.exists() and dest.stat().st_size > 1000 and not force:
            print(f"  [OK existe] {fname} ({dest.stat().st_size:,} B)")
            continue
        r = sess.get(url, timeout=60)
        r.raise_for_status()
        if b"<html" in r.content[:500].lower():
            raise RuntimeError(f"La URL {url} devolvió HTML en lugar de CSV.")
        dest.write_bytes(r.content)
        print(f"  [Descargado] {fname} ({len(r.content):,} B)")


def download_one_sepe_month(sess: requests.Session, year: int, month: int, force: bool = False) -> tuple[str, str, int]:
    ym = f"{year:04d}_{month:02d}"
    dest = SEPE_DIR / f"sepe_{ym}.xls"
    if dest.exists() and dest.stat().st_size > 100_000 and not force:
        return (ym, "cached", dest.stat().st_size)

    mes_slug = MESES_ES[month]
    page_url = f"https://www.sepe.es/HomeSepe/que-es-el-sepe/estadisticas/empleo/estadisticas-nuevas/{year}/{mes_slug}.html"
    for attempt in range(4):
        try:
            resp_html = sess.get(page_url, verify=False, timeout=25)
            resp_html.raise_for_status()
            matches = re.findall(r"(/SiteSepe/[^\s\"'<>]+\.xls[x]?)", resp_html.text, flags=re.I)
            if not matches:
                raise RuntimeError(f"No se encontró enlace .xls en {page_url}")
            xls_url = "https://www.sepe.es" + matches[0]
            resp_xls = sess.get(xls_url, verify=False, timeout=45)
            resp_xls.raise_for_status()
            dest.write_bytes(resp_xls.content)
            return (ym, "downloaded", len(resp_xls.content))
        except Exception as exc:
            if attempt == 3:
                raise RuntimeError(f"Fallo en SEPE {ym}: {exc}") from exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Fallo inesperado en {ym}")


def download_sepe_series(sess: requests.Session, start_year: int = 2012, end_year: int = 2025, force: bool = False) -> None:
    SEPE_DIR.mkdir(parents=True, exist_ok=True)
    tasks = [(y, m) for y in range(start_year, end_year + 1) for m in range(1, 13)]
    print(f"\n=== Descargando ficheros mensuales SEPE ({start_year}-01 a {end_year}-12: {len(tasks)} meses) ===")
    t0 = time.time()
    done = 0
    errors = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        fut_map = {ex.submit(download_one_sepe_month, sess, y, m, force): (y, m) for y, m in tasks}
        for fut in concurrent.futures.as_completed(fut_map):
            y, m = fut_map[fut]
            try:
                ym, status, sz = fut.result()
                done += 1
                if done % 24 == 0 or done == len(tasks):
                    print(f"  Progreso SEPE: {done}/{len(tasks)} ({time.time() - t0:.1f}s) - último {ym} [{status}, {sz:,} B]")
            except Exception as e:
                errors.append(f"{y:04d}-{m:02d}: {e}")
                print(f"  [ERROR] {y:04d}-{m:02d}: {e}", file=sys.stderr)

    if errors:
        print(f"ATENCIÓN: {len(errors)} meses con error:", errors, file=sys.stderr)
        sys.exit(1)
    print(f"=== Descarga SEPE completada: {done}/{len(tasks)} ficheros en {time.time() - t0:.1f}s ===")


def main() -> None:
    force = "--force" in sys.argv
    sess = make_session()
    download_ss_datasets(sess, force=force)
    download_sepe_series(sess, start_year=2012, end_year=2025, force=force)


if __name__ == "__main__":
    main()
