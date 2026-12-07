"""Etapa 6: junta tudo numa tabela município × mês e faz a primeira comparação.

Precisa das etapas 1, 2 e 4 (a 5 é opcional).
Saídas:
  data/processed/painel_municipio_mes.csv
  data/processed/matriz_seca_x_decreto.csv  (por município × ano)
"""
import pandas as pd

from config import LIMIAR_SECA, MESES_MIN_SECA, PROCESSADOS
from utils import normalizar


def main():
    muni = pd.read_csv(PROCESSADOS / "municipios_ba.csv")
    spi = pd.read_csv(PROCESSADOS / "spi_ba.csv")
    dec = pd.read_csv(PROCESSADOS / "decretos_seca_ba.csv")

    # Decretos com código de 6 dígitos -> converte para o de 7 do IBGE
    mapa6 = dict(zip(muni["cod_ibge"] // 10, muni["cod_ibge"]))
    dec["cod_ibge"] = dec["cod_ibge"].map(lambda c: mapa6.get(c, c) if c < 1_000_000 else c)
    dec_mes = (dec.groupby(["cod_ibge", "ano", "mes"]).size()
                  .rename("n_decretos").reset_index())

    painel = (spi.merge(muni, on="cod_ibge", how="left")
                 .merge(dec_mes, on=["cod_ibge", "ano", "mes"], how="left"))
    painel["n_decretos"] = painel["n_decretos"].fillna(0).astype(int)

    gs_arq = PROCESSADOS / "garantia_safra_ba.csv"
    if gs_arq.exists():
        # O Portal da Transparência usa código SIAFI, então a junção é pelo nome
        gs = pd.read_csv(gs_arq)
        gs["nome_norm"] = gs["municipio"].map(normalizar)
        gs = gs.groupby(["nome_norm", "ano", "mes"])[["valor", "beneficiarios"]].sum().reset_index()
        painel["nome_norm"] = painel["municipio"].map(normalizar)
        painel = painel.merge(gs.rename(columns={"valor": "garantia_safra_rs"}),
                              on=["nome_norm", "ano", "mes"], how="left").drop(columns="nome_norm")

    painel.to_csv(PROCESSADOS / "painel_municipio_mes.csv", index=False)
    print(f"Painel: {len(painel)} linhas, {painel['cod_ibge'].nunique()} municípios.")

    # Comparação anual: houve seca (>= MESES_MIN_SECA meses com SPI-6 <= limiar) x houve decreto
    painel["mes_seco"] = painel["spi_6"] <= LIMIAR_SECA
    anual = (painel.groupby(["cod_ibge", "municipio", "semiarido", "ano"], dropna=False)
                   .agg(spi6_min=("spi_6", "min"), meses_secos=("mes_seco", "sum"),
                        decretos=("n_decretos", "sum"))
                   .reset_index())
    anual = anual[anual["ano"] >= dec["ano"].min()]
    anual["seca_spi"] = anual["meses_secos"] >= MESES_MIN_SECA
    anual["teve_decreto"] = anual["decretos"] > 0
    anual.to_csv(PROCESSADOS / "matriz_seca_x_decreto.csv", index=False)

    tab = pd.crosstab(anual["seca_spi"], anual["teve_decreto"], margins=True)
    tab.index = tab.index.map({True: "Seca pelo SPI", False: "Sem seca pelo SPI", "All": "Total"})
    tab.columns = tab.columns.map({True: "Com decreto", False: "Sem decreto", "All": "Total"})
    print("\nMunicípio-ano: seca medida × decreto")
    print(tab)


if __name__ == "__main__":
    main()
