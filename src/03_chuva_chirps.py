"""Etapa 3: chuva mensal por município (CHIRPS) via Google Earth Engine.

Antes de rodar (uma vez só):
  1. Crie uma conta gratuita em https://earthengine.google.com (uso não comercial)
     e um projeto no Google Cloud com a Earth Engine API ativada.
  2. No terminal: earthengine authenticate
  3. Coloque o ID do projeto em GEE_PROJECT, no arquivo config.py.

Precisa da etapa 1 (municipios_ba.gpkg).
Saída: data/processed/chuva_mensal_ba.csv  (cod_ibge, ano, mes, chuva_mm)

Pode demorar alguns minutos: faz uma consulta por ano.
Se cair no meio, rode de novo: os anos já baixados ficam em cache.
"""
import json

import ee
import geopandas as gpd
import pandas as pd

from config import ANO_FIM, ANO_INICIO, GEE_PROJECT, PROCESSADOS

CACHE = PROCESSADOS / "chuva_cache"
CACHE.mkdir(exist_ok=True)


def municipios_ee() -> ee.FeatureCollection:
    muni = gpd.read_file(PROCESSADOS / "municipios_ba.gpkg")[["cod_ibge", "geometry"]]
    muni = muni.to_crs(4326)
    # Simplifica a geometria para a consulta não ficar pesada (~1 km de tolerância)
    muni["geometry"] = muni.geometry.simplify(0.01, preserve_topology=True)
    return ee.FeatureCollection(json.loads(muni.to_json()))


def chuva_do_ano(ano: int, fc: ee.FeatureCollection) -> pd.DataFrame:
    chirps = ee.ImageCollection("UCSB-CHG/CHIRPS/PENTAD")
    meses = []
    for mes in range(1, 13):
        inicio = ee.Date.fromYMD(ano, mes, 1)
        img = chirps.filterDate(inicio, inicio.advance(1, "month")).sum().rename("chuva")
        meses.append(img.set("mes", mes))

    linhas = []
    for img in meses:
        mes = img.get("mes").getInfo()
        res = img.reduceRegions(collection=fc, reducer=ee.Reducer.mean(), scale=5566).getInfo()
        for f in res["features"]:
            p = f["properties"]
            linhas.append({"cod_ibge": int(p["cod_ibge"]), "ano": ano, "mes": mes, "chuva_mm": p.get("mean")})
    return pd.DataFrame(linhas)


def main():
    if GEE_PROJECT == "SEU-PROJETO-GEE":
        raise SystemExit("Defina GEE_PROJECT em src/config.py antes de rodar.")
    ee.Initialize(project=GEE_PROJECT)
    fc = municipios_ee()

    partes = []
    for ano in range(ANO_INICIO, ANO_FIM + 1):
        arq = CACHE / f"{ano}.csv"
        if arq.exists():
            partes.append(pd.read_csv(arq))
            continue
        print(f"Baixando {ano}...")
        df = chuva_do_ano(ano, fc)
        df.to_csv(arq, index=False)
        partes.append(df)

    chuva = pd.concat(partes, ignore_index=True).sort_values(["cod_ibge", "ano", "mes"])
    chuva.to_csv(PROCESSADOS / "chuva_mensal_ba.csv", index=False)
    print(f"{len(chuva)} linhas salvas ({chuva['cod_ibge'].nunique()} municípios).")


if __name__ == "__main__":
    main()
