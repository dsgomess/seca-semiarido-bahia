"""Etapa 1: malha municipal da Bahia (IBGE) + marcação do semiárido.

Saídas:
  data/processed/municipios_ba.gpkg  (geometria)
  data/processed/municipios_ba.csv   (tabela sem geometria)

Semiárido: baixe a lista oficial de municípios do semiárido no site da SUDENE
(delimitação mais recente) e salve em data/raw/semiarido/ como .xlsx ou .csv.
Se a pasta estiver vazia, a coluna `semiarido` fica vazia e o resto funciona.
"""
import geopandas as gpd
import pandas as pd

from config import COD_UF, PROCESSADOS, RAW_SEMIARIDO, UF
from utils import achar_coluna, ler_tabela

# Malha municipal oficial do IBGE (2022), baixada direto do servidor
URL_MALHA = ("https://geoftp.ibge.gov.br/organizacao_do_territorio/malhas_territoriais/"
             "malhas_municipais/municipio_2022/UFs/{uf}/{uf}_Municipios_2022.zip")


def carregar_semiarido() -> set[int]:
    arquivos = [p for p in RAW_SEMIARIDO.iterdir() if p.suffix.lower() in (".csv", ".xlsx", ".xls")]
    if not arquivos:
        print("Aviso: nenhuma lista do semiárido em data/raw/semiarido/.")
        return set()
    df = ler_tabela(arquivos[0])
    col = achar_coluna(df, ["cod_ibge", "codigo ibge", "cod. ibge", "geocodigo", "cd_mun", "codigo"])
    # Algumas listas usam o código de 6 dígitos (sem o verificador): main() testa os dois
    return set(pd.to_numeric(df[col], errors="coerce").dropna().astype(int))


def main():
    muni = gpd.read_file(URL_MALHA.format(uf=UF))
    muni = muni.rename(columns={"CD_MUN": "cod_ibge", "NM_MUN": "municipio"})
    muni["cod_ibge"] = muni["cod_ibge"].astype(int)
    muni = muni[muni["cod_ibge"] // 100_000 == COD_UF]

    semi = carregar_semiarido()
    if semi:
        cod6 = muni["cod_ibge"] // 10
        muni["semiarido"] = muni["cod_ibge"].isin(semi) | cod6.isin(semi)
    else:
        muni["semiarido"] = pd.NA

    muni = muni[["cod_ibge", "municipio", "semiarido", "geometry"]]
    muni.to_file(PROCESSADOS / "municipios_ba.gpkg", driver="GPKG")
    muni.drop(columns="geometry").to_csv(PROCESSADOS / "municipios_ba.csv", index=False)
    print(f"{len(muni)} municípios salvos. Semiárido: {muni['semiarido'].sum() if semi else 'não marcado'}")


if __name__ == "__main__":
    main()

